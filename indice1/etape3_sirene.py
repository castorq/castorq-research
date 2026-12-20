"""
Indice 1 — Étape 3 : stock d'entreprises actives et créations (Sirene)
=====================================================================

Ce que fait ce script, dans l'ordre :
  1. Trouve sur data.gouv.fr les derniers fichiers stock Sirene au format
     Parquet et les télécharge (unités légales, historique des unités
     légales, établissements). Aucune clé d'API n'est nécessaire.
  2. Construit une table « une ligne par entreprise » (unité légale = SIREN) :
     date de création, date de cessation, code d'activité NAF 2025 (ou
     NAF rév. 2 si l'entreprise est cessée), secteur suivi, département
     du siège.
  3. Compte, au 1er de chaque mois, les entreprises ACTIVES par mois,
     département, secteur et sous-secteur (dénominateur des taux).
  4. Compte les créations d'entreprises par mois (dont la série holdings).

Règles de méthode (voir CLAUDE.md et secteurs.py) :
  - Unité de compte : l'unité légale (SIREN), pas l'établissement.
  - Département : celui de l'établissement siège.
  - Entreprises « en sommeil » : actives dans Sirene mais sans code NAF 2025
    (l'Insee ne les a pas reclassées). Elles sont EXCLUES du stock actif,
    car ce sont surtout des entreprises mortes jamais radiées.
  - Forme juridique : « entreprise_individuelle » (catégorie 1000),
    « societe_commerciale » (catégories 5xxx : SARL, SAS, SA…) ou « autre »
    (sociétés civiles, associations…). Sert au taux « sociétés ».
  - Une entreprise est active au jour J si une période de l'historique
    Sirene marquée « A » couvre ce jour (la date de fin est incluse).

Fichiers produits :
  - cache/sirene/AAAA-MM-JJ/*.parquet              fichiers bruts (jamais publiés)
  - cache/sirene_unites_legales.parquet            une ligne par entreprise (jamais publié)
  - data/indice1/sirene_stock_actif.csv            agrégats publiés (secteurs suivis)
  - data/indice1/sirene_stock_grands_secteurs.csv  agrégats publiés (22 grands secteurs NAF 2025)
  - data/indice1/sirene_stock_anciennete.csv       agrégats publiés (par classe d'ancienneté)
  - data/indice1/sirene_creations_mensuelles.csv   agrégats publiés
  - data/indice1/sources_sirene.json               adresse et date exactes des fichiers utilisés

Lancement :  python indice1/etape3_sirene.py
"""

import json
import sys
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from secteurs import case_sql  # noqa: E402

# ---------------------------------------------------------------------------
# Paramètres
# ---------------------------------------------------------------------------

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_CACHE = RACINE / "cache" / "sirene"
FICHIER_ENTREPRISES = RACINE / "cache" / "sirene_unites_legales.parquet"
DOSSIER_SORTIE = RACINE / "data" / "indice1"

URL_JEU_DE_DONNEES = (
    "https://www.data.gouv.fr/api/1/datasets/"
    "base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret/"
)

# Fichiers nécessaires : nom court -> début exact du titre sur data.gouv.fr
FICHIERS = {
    "unites_legales": "Sirene : Fichier StockUniteLegale - ",
    "historique": "Sirene : Fichier StockUniteLegaleHistorique - ",
    "etablissements": "Sirene : Fichier StockEtablissement - ",
}

# Référentiels Insee (Licence Ouverte), extraits une fois des fichiers de l'Insee :
#  - division NAF 2025 (2 chiffres) -> grand secteur (section A à V) ;
#  - code NAF rév. 2 -> code NAF 2025 principal (pour les entreprises cessées).
REFERENTIELS = Path(__file__).resolve().parent / "referentiels"

# Classes d'ancienneté (âge de l'entreprise à la date considérée). Mêmes bornes
# qu'à l'étape 4 (CLASSES_AGE) : moins d'1 an, 1-2 ans, 2-3 ans, 3-5 ans, 5-10 ans, 10 ans et plus.
CLASSE_AGE_SQL = """CASE
    WHEN date_creation IS NULL THEN 'inconnue'
    WHEN date_diff('month', date_creation, DATE '{jour}') < 12 THEN '1_moins_1_an'
    WHEN date_diff('month', date_creation, DATE '{jour}') < 24 THEN '2_1_2_ans'
    WHEN date_diff('month', date_creation, DATE '{jour}') < 36 THEN '3_2_3_ans'
    WHEN date_diff('month', date_creation, DATE '{jour}') < 60 THEN '4_3_5_ans'
    WHEN date_diff('month', date_creation, DATE '{jour}') < 120 THEN '5_5_10_ans'
    ELSE '6_10_ans_et_plus' END"""

# Nombre de mois couverts, plus le mois en cours
NB_MOIS = 36  # 3 ans : 24 mois de taux sur 12 mois glissants, donc une comparaison sur un an


# ---------------------------------------------------------------------------
# 1. Téléchargement
# ---------------------------------------------------------------------------

def trouver_fichiers() -> dict:
    """Interroge data.gouv.fr et renvoie, pour chaque fichier utile, son adresse et sa date."""
    ressources = requests.get(URL_JEU_DE_DONNEES, timeout=60).json()["resources"]
    trouves = {}
    for nom, debut_titre in FICHIERS.items():
        candidats = [
            r for r in ressources
            if r["title"].startswith(debut_titre) and r.get("format") == "parquet"
        ]
        if not candidats:
            sys.exit(f"Fichier introuvable sur data.gouv.fr : {debut_titre}")
        dernier = max(candidats, key=lambda r: r.get("last_modified", ""))
        trouves[nom] = {
            "titre": dernier["title"],
            "url": dernier["url"],
            "date": dernier.get("last_modified", "")[:10],
            "taille_octets": dernier.get("filesize"),
        }
    return trouves


def telecharger(nom: str, info: dict) -> Path:
    """Télécharge un fichier (sauf s'il est déjà dans le cache)."""
    dossier = DOSSIER_CACHE / info["date"]
    dossier.mkdir(parents=True, exist_ok=True)
    fichier = dossier / f"{nom}.parquet"
    if fichier.exists() and fichier.stat().st_size == info.get("taille_octets", -1):
        print(f"   {nom} : déjà en cache")
        return fichier
    print(f"   {nom} : téléchargement ({(info.get('taille_octets') or 0) / 1e9:.2f} Go)…")
    temporaire = fichier.with_suffix(".tmp")
    with requests.get(info["url"], stream=True, timeout=1800) as reponse:
        reponse.raise_for_status()
        with open(temporaire, "wb") as sortie:
            for morceau in reponse.iter_content(chunk_size=16 * 1024 * 1024):
                sortie.write(morceau)
    temporaire.rename(fichier)
    return fichier


# ---------------------------------------------------------------------------
# 2. Table « une ligne par entreprise »
# ---------------------------------------------------------------------------

def construire_entreprises(con, chemins: dict):
    ul, etab = chemins["unites_legales"], chemins["etablissements"]

    # Avant le 5 janvier 2027, le code NAF 2025 est dans une colonne à part.
    # Après, il passe dans la colonne principale (nomenclature « NAF25 »).
    colonnes = {r[0] for r in con.sql(f"DESCRIBE SELECT * FROM '{ul}'").fetchall()}
    if "activitePrincipaleNAF25UniteLegale" in colonnes:
        expr_naf25 = "activitePrincipaleNAF25UniteLegale"
    else:
        expr_naf25 = ("CASE WHEN nomenclatureActivitePrincipaleUniteLegale = 'NAF25' "
                      "THEN activitePrincipaleUniteLegale END")
    expr_rev2 = ("CASE WHEN nomenclatureActivitePrincipaleUniteLegale = 'NAFRev2' "
                 "THEN activitePrincipaleUniteLegale END")

    con.sql(f"""
        CREATE OR REPLACE TABLE entreprises AS
        WITH ul AS (
            SELECT
                siren,
                dateCreationUniteLegale                       AS date_creation,
                etatAdministratifUniteLegale                  AS etat,
                CASE WHEN etatAdministratifUniteLegale = 'C'
                     THEN dateDebut END                       AS date_cessation,
                CAST(categorieJuridiqueUniteLegale AS VARCHAR) AS categorie_juridique,
                {expr_naf25}                                  AS code_naf25,
                {expr_rev2}                                   AS code_rev2,
                nicSiegeUniteLegale                           AS nic_siege,
                -- Tranche d'effectif salarié (déclarations sociales, année indiquée
                -- dans anneeEffectifsUniteLegale, en général N-2) : V1.8
                coalesce(trancheEffectifsUniteLegale, 'NN')   AS tranche_effectif
            FROM '{ul}'
        ),
        sieges AS (
            -- Département du siège, tiré du code commune Insee :
            -- 2 caractères en métropole et en Corse (2A, 2B), 3 en outre-mer (97x),
            -- « etranger » quand le siège est hors de France
            SELECT siren, nic,
                   CASE WHEN codePaysEtrangerEtablissement IS NOT NULL THEN 'etranger'
                        WHEN codeCommuneEtablissement LIKE '97%'
                        THEN substr(codeCommuneEtablissement, 1, 3)
                        ELSE substr(codeCommuneEtablissement, 1, 2) END AS departement
            FROM '{etab}'
            WHERE etablissementSiege
        )
        SELECT
            ul.siren, ul.date_creation, ul.etat, ul.date_cessation,
            ul.categorie_juridique, ul.code_naf25, ul.code_rev2,
            (ul.etat = 'A' AND ul.code_naf25 IS NULL)            AS en_sommeil,
            CASE WHEN ul.code_naf25 IS NOT NULL THEN 'naf25'
                 WHEN ul.code_rev2  IS NOT NULL THEN 'rev2' END  AS classe_par,
            {case_sql('ul.code_naf25', 'ul.code_rev2', 'secteur', 'ul.categorie_juridique')}      AS secteur,
            {case_sql('ul.code_naf25', 'ul.code_rev2', 'sous_secteur', 'ul.categorie_juridique')} AS sous_secteur,
            sieges.departement,
            ul.tranche_effectif,
            -- Salariés estimés : bas et milieu de la tranche (« NN » et 00 comptent zéro)
            coalesce(te.salaries_bas, 0)                         AS salaries_bas,
            coalesce(te.salaries_milieu, 0)                      AS salaries_milieu,
            -- Grand secteur (section NAF 2025) : par le code NAF 2025, ou pour les
            -- entreprises cessées par le code NAF 2025 principal de leur ancien code
            coalesce(s.section, 'inconnu')                       AS grand_secteur
        FROM ul
        LEFT JOIN sieges ON sieges.siren = ul.siren AND sieges.nic = ul.nic_siege
        LEFT JOIN read_csv('{REFERENTIELS / "tranches_effectif.csv"}', types={{'tranche': 'VARCHAR'}}) te
               ON te.tranche = ul.tranche_effectif
        LEFT JOIN read_csv('{REFERENTIELS / "naf_rev2_vers_naf2025_principal.csv"}') r
               ON r.rev2 = ul.code_rev2
        LEFT JOIN read_csv('{REFERENTIELS / "naf2025_divisions_sections.csv"}',
                           types={{'division': 'VARCHAR'}}) s
               ON s.division = substr(coalesce(ul.code_naf25, r.naf25), 1, 2)
    """)
    con.sql(f"COPY entreprises TO '{FICHIER_ENTREPRISES}' (FORMAT PARQUET)")


# ---------------------------------------------------------------------------
# 3. Stock actif au 1er de chaque mois
# ---------------------------------------------------------------------------

def calculer_stock(con, chemins: dict, mois: list) -> pd.DataFrame:
    """Compte les entreprises actives au 1er de chaque mois.

    Les périodes « actives » d'une même entreprise ne se chevauchent pas dans
    l'historique Sirene : on peut donc compter sans dédoublonner. On traite un
    mois à la fois pour que la mémoire utilisée reste faible.
    """
    histo = chemins["historique"]
    con.sql(f"""
        CREATE OR REPLACE TEMP TABLE periodes_actives AS
        SELECT p.debut, p.fin,
               coalesce(e.departement, 'inconnu')      AS departement,
               coalesce(e.secteur, 'autres')           AS secteur,
               coalesce(e.sous_secteur, 'autres')      AS sous_secteur,
               e.grand_secteur, e.date_creation, e.salaries_bas, e.salaries_milieu,
               CASE WHEN e.categorie_juridique = '1000' THEN 'entreprise_individuelle'
                    WHEN e.categorie_juridique LIKE '5%' THEN 'societe_commerciale'
                    ELSE 'autre' END                AS forme
        FROM (
            SELECT siren, coalesce(dateDebut, DATE '1900-01-01') AS debut, dateFin AS fin
            FROM '{histo}'
            WHERE etatAdministratifUniteLegale = 'A'
              AND (dateFin IS NULL OR dateFin >= DATE '{mois[0]}')
        ) p
        JOIN entreprises e USING (siren)
        WHERE NOT e.en_sommeil
    """)
    morceaux, grands, ages = [], [], []
    for jour in mois:
        actives = f"""FROM periodes_actives
            WHERE debut <= DATE '{jour}' AND (fin IS NULL OR fin >= DATE '{jour}')"""
        morceaux.append(con.sql(f"""
            SELECT '{jour:%Y-%m}' AS mois, departement, secteur, sous_secteur, forme,
                   count(*) AS nb_actives_debut_mois,
                   sum(salaries_bas) AS salaries_bas, sum(salaries_milieu) AS salaries_milieu
            {actives} GROUP BY ALL""").df())
        grands.append(con.sql(f"""
            SELECT '{jour:%Y-%m}' AS mois, departement, grand_secteur, forme,
                   count(*) AS nb_actives_debut_mois,
                   sum(salaries_bas) AS salaries_bas, sum(salaries_milieu) AS salaries_milieu
            {actives} GROUP BY ALL""").df())
        ages.append(con.sql(f"""
            SELECT '{jour:%Y-%m}' AS mois, secteur, forme,
                   {CLASSE_AGE_SQL.format(jour=jour)} AS anciennete,
                   count(*) AS nb_actives_debut_mois
            {actives} GROUP BY ALL""").df())
    stock = (pd.concat(morceaux, ignore_index=True)
             .sort_values(["mois", "departement", "secteur", "sous_secteur", "forme"])
             .reset_index(drop=True))
    stock_grands = (pd.concat(grands, ignore_index=True)
                    .sort_values(["mois", "departement", "grand_secteur", "forme"])
                    .reset_index(drop=True))
    stock_ages = (pd.concat(ages, ignore_index=True)
                  .sort_values(["mois", "secteur", "forme", "anciennete"]).reset_index(drop=True))
    return stock, stock_grands, stock_ages


# ---------------------------------------------------------------------------
# 4. Créations par mois
# ---------------------------------------------------------------------------

def calculer_creations(con, mois: list) -> pd.DataFrame:
    return con.sql(f"""
        SELECT strftime(date_creation, '%Y-%m')   AS mois,
               coalesce(departement, 'inconnu')   AS departement,
               coalesce(secteur, 'autres')        AS secteur,
               coalesce(sous_secteur, 'autres')   AS sous_secteur,
               CASE WHEN categorie_juridique = '1000' THEN 'entreprise_individuelle'
                    WHEN categorie_juridique LIKE '5%' THEN 'societe_commerciale'
                    ELSE 'autre' END                AS forme,
               count(*)                           AS nb_creations
        FROM entreprises
        WHERE date_creation >= DATE '{mois[0]}' AND date_creation < date_trunc('month', current_date)
        GROUP BY ALL
        ORDER BY ALL
    """).df()


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def main():
    print("1. Recherche et téléchargement des fichiers Sirene")
    infos = trouver_fichiers()
    chemins = {nom: telecharger(nom, info) for nom, info in infos.items()}

    DOSSIER_SORTIE.mkdir(parents=True, exist_ok=True)
    (DOSSIER_SORTIE / "sources_sirene.json").write_text(
        json.dumps(infos, ensure_ascii=False, indent=2), encoding="utf-8")

    con = duckdb.connect()
    print("2. Construction de la table des entreprises")
    construire_entreprises(con, chemins)

    debut_mois_courant = date.today().replace(day=1)
    mois = [d.date() for d in pd.date_range(
        pd.Timestamp(debut_mois_courant) - pd.DateOffset(months=NB_MOIS),
        debut_mois_courant, freq="MS")]

    print("3. Stock actif au 1er de chaque mois")
    stock, stock_grands, stock_ages = calculer_stock(con, chemins, mois)
    stock_ages.to_csv(DOSSIER_SORTIE / "sirene_stock_anciennete.csv", index=False)
    stock.to_csv(DOSSIER_SORTIE / "sirene_stock_actif.csv", index=False)
    stock_grands.to_csv(DOSSIER_SORTIE / "sirene_stock_grands_secteurs.csv", index=False)

    print("4. Créations mensuelles")
    creations = calculer_creations(con, mois)
    creations.to_csv(DOSSIER_SORTIE / "sirene_creations_mensuelles.csv", index=False)

    # Résumé lisible
    resume = con.sql("""
        SELECT count(*) AS total, count(*) FILTER (WHERE etat = 'A') AS actives,
               count(*) FILTER (WHERE en_sommeil) AS en_sommeil,
               count(*) FILTER (WHERE etat = 'A' AND NOT en_sommeil AND departement IS NULL)
                   AS actives_sans_departement
        FROM entreprises""").df().iloc[0]
    print()
    print(f"Entreprises dans Sirene : {resume.total:,}".replace(",", " "))
    print(f"   actives : {resume.actives:,}  dont en sommeil (exclues) : {resume.en_sommeil:,}"
          .replace(",", " "))
    print(f"   actives sans département de siège : {resume.actives_sans_departement:,}"
          .replace(",", " "))
    dernier = stock[stock["mois"] == stock["mois"].max()]
    print(f"Stock actif au {stock['mois'].max()}-01 par secteur :")
    print(dernier.groupby("sous_secteur")["nb_actives_debut_mois"].sum().to_string())


if __name__ == "__main__":
    main()
