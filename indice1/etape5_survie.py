"""
Indice 1 — Étape 5 : courbes de survie par cohorte de création
=============================================================

DÉFINITION (en clair)
  Taux de survie à N mois : sur 100 entreprises créées une année donnée,
  combien sont encore en vie N mois après leur création.
  Même logique que les courbes de défaut par génération en crédit structuré :
  chaque année de création est une « génération » suivie dans le temps.

QUAND UNE ENTREPRISE EST-ELLE « MORTE » ?
  À la première de ces deux dates :
    1. sa date de cessation dans Sirene ;
    2. la date de son jugement d'ouverture de LIQUIDATION judiciaire (BODACC,
       étape 2), même si Sirene la dit encore active. Une entreprise en
       liquidation peut rester « active » dans Sirene pendant des mois,
       jusqu'à sa radiation. Un redressement ou une sauvegarde ne valent PAS
       décès : l'entreprise peut s'en sortir.

RÈGLES
  - Une génération n'est publiée à N mois que si TOUTES ses entreprises ont
    atteint N mois à la date du fichier Sirene (pas de génération incomplète).
  - Secteur : celui de l'étape 3. Les entreprises cessées sont classées avec
    leur ancien code NAF rév. 2 — sinon la génération ne contiendrait que les
    survivantes et la survie afficherait 100 %.
  - Deux périmètres, comme pour les taux : toutes entreprises, et sociétés
    commerciales seules (SARL, SAS, SA…).
  - Les entreprises en sommeil (environ 1 % de chaque génération) sont
    comptées comme vivantes, faute de date de décès.

Entrées :  cache/sirene_unites_legales.parquet, cache/bodacc_ouvertures.csv,
           data/indice1/sources_sirene.json (date d'observation)
Sortie  :  data/indice1/survie_cohortes.csv

Lancement :  python indice1/etape5_survie.py
"""

import json
from pathlib import Path

import duckdb

RACINE = Path(__file__).resolve().parent.parent
FICHIER_ENTREPRISES = RACINE / "cache" / "sirene_unites_legales.parquet"
FICHIER_OUVERTURES = RACINE / "cache" / "bodacc_ouvertures.csv"
DOSSIER = RACINE / "data" / "indice1"

PREMIERE_GENERATION = 2015  # le BODACC structuré commence en janvier 2015
HORIZONS_MOIS = [12, 24, 36, 60]


def main():
    # Date d'observation = date du fichier Sirene utilisé à l'étape 3
    sources = json.loads((DOSSIER / "sources_sirene.json").read_text(encoding="utf-8"))
    observation = sources["unites_legales"]["date"]
    print(f"Date d'observation (fichier Sirene) : {observation}")

    colonnes_horizons = ",\n".join(
        f"""CASE WHEN make_date(generation, 12, 31) + INTERVAL {n} MONTH <= DATE '{observation}'
                 THEN round(100.0 * avg(CASE WHEN date_deces IS NULL
                                               OR date_deces > date_creation + INTERVAL {n} MONTH
                                          THEN 1 ELSE 0 END), 2)
            END AS survie_{n}m"""
        for n in HORIZONS_MOIS)

    requete = f"""
        WITH liquidations AS (
            -- Première liquidation judiciaire connue de chaque entreprise
            SELECT siren, min(CAST(date_jugement AS DATE)) AS date_liquidation
            FROM read_csv('{FICHIER_OUVERTURES}', types={{'siren': 'VARCHAR'}})
            WHERE type = 'liquidation' AND siren IS NOT NULL
            GROUP BY siren
        ),
        entreprises AS (
            SELECT e.siren, e.date_creation,
                   year(e.date_creation) AS generation,
                   coalesce(e.secteur, 'autres_secteurs') AS secteur,
                   e.sous_secteur,
                   CASE WHEN e.categorie_juridique LIKE '5%' THEN TRUE ELSE FALSE END AS societe,
                   -- décès = la première des deux dates (cessation Sirene, liquidation BODACC)
                   least(e.date_cessation, l.date_liquidation) AS date_deces,
                   (l.date_liquidation IS NOT NULL
                    AND (e.date_cessation IS NULL OR l.date_liquidation < e.date_cessation))
                       AS deces_par_bodacc
            FROM '{FICHIER_ENTREPRISES}' e
            LEFT JOIN liquidations l USING (siren)
            WHERE e.date_creation >= DATE '{PREMIERE_GENERATION}-01-01'
              AND e.date_creation <  DATE '{observation}'
        ),
        deux_perimetres AS (
            SELECT *, 'toutes_entreprises' AS perimetre FROM entreprises
            UNION ALL
            SELECT *, 'societes_commerciales' AS perimetre FROM entreprises WHERE societe
        ),
        avec_ensemble AS (
            SELECT * FROM deux_perimetres
            UNION ALL
            SELECT * REPLACE ('ensemble' AS secteur) FROM deux_perimetres
            UNION ALL
            -- Sous-indice restauration rapide (fixe + mobile ; les cessées sont toutes
            -- classées en fixe, faute de code mobile en NAF rév. 2)
            SELECT * REPLACE ('restauration_rapide' AS secteur) FROM deux_perimetres
            WHERE sous_secteur IN ('restauration_rapide_fixe', 'restauration_mobile')
        )
        SELECT generation, secteur, perimetre,
               count(*) AS nb_creations,
               count(*) FILTER (WHERE deces_par_bodacc) AS nb_deces_dates_par_bodacc,
               {colonnes_horizons}
        FROM avec_ensemble
        GROUP BY generation, secteur, perimetre
        ORDER BY secteur, perimetre, generation
    """
    resultat = duckdb.sql(requete).df()
    resultat.to_csv(DOSSIER / "survie_cohortes.csv", index=False)

    # Résumé lisible
    vue = resultat[(resultat["secteur"] == "ensemble")]
    print("\nSurvie de l'ensemble des entreprises, par génération (en %) :")
    print(vue.drop(columns=["secteur"]).to_string(index=False))
    print(f"\nDécès datés au jugement de liquidation (avant la radiation Sirene) : "
          f"{int(vue.loc[vue['perimetre'] == 'toutes_entreprises', 'nb_deces_dates_par_bodacc'].sum())}")


if __name__ == "__main__":
    main()
