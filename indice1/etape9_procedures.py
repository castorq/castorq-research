"""
Indice 1 — Étape 9 : les procédures à suivre
============================================

Ce que fait ce script :
  Il liste les procédures collectives ouvertes au cours des 12 derniers mois
  dans des entreprises d'une certaine taille, pour que chacun puisse suivre
  les dossiers importants de son secteur ou de son département.

Qui est retenu :
  - une société (personne morale) : jamais un entrepreneur individuel, dont
    le nom est celui d'une personne ;
  - au moins 20 salariés selon Sirene (tranche d'effectif, millésime indiqué) ;
  - une ouverture de sauvegarde, de redressement ou de liquidation publiée au
    BODACC depuis 12 mois.

Ce qui est publié : uniquement des faits publics (BODACC, Sirene). Nom de la
société, secteur, département du siège, tranche d'effectif, procédure, date,
tribunal, dernier événement publié au BODACC. Aucun commentaire.

Classement : par tranche d'effectif (la plus grande d'abord), puis par date
d'ouverture (la plus récente d'abord). La page filtre ensuite par secteur,
département et taille, et affiche les 10 premières (ou toutes).

Entrées :  cache/bodacc_ouvertures.csv, cache/bodacc_suites.csv,
           cache/sirene/<date>/unites_legales.parquet (fichier Sirene brut),
           cache/sirene_unites_legales.parquet (secteur, département)
Sorties :  data/indice1/procedures_a_suivre.csv, docs/donnees/procedures.json

Lancement : python indice1/etape9_procedures.py
"""

import json
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
CACHE = RACINE / "cache"
SORTIE_CSV = RACINE / "data" / "indice1" / "procedures_a_suivre.csv"
SORTIE_JSON = RACINE / "docs" / "donnees" / "procedures.json"
REF = Path(__file__).resolve().parent / "referentiels" / "naf2025_divisions_sections.csv"

TRANCHES = {"12": "20 à 49", "21": "50 à 99", "22": "100 à 199", "31": "200 à 249",
            "32": "250 à 499", "41": "500 à 999", "42": "1 000 à 1 999", "51": "2 000 à 4 999",
            "52": "5 000 à 9 999", "53": "10 000 et plus"}
EVENEMENTS = {"plan_redressement": "Plan de redressement adopté", "plan_sauvegarde": "Plan de sauvegarde adopté",
              "plan_cession": "Plan de cession arrêté", "conversion_liquidation": "Conversion en liquidation",
              "resolution_plan_liquidation": "Résolution du plan et liquidation",
              "cloture_insuffisance_actif": "Clôture pour insuffisance d'actif",
              "cloture_extinction_passif": "Clôture pour extinction du passif",
              "depot_repartition": "Projet de répartition déposé", "fin_redressement": "Fin du redressement"}
PROCEDURES = {"sauvegarde": "Sauvegarde", "redressement": "Redressement judiciaire", "liquidation": "Liquidation judiciaire"}


def fichier_sirene_brut() -> Path:
    dossiers = sorted(p for p in (CACHE / "sirene").iterdir() if (p / "unites_legales.parquet").exists())
    return dossiers[-1] / "unites_legales.parquet"


def main():
    ouv = pd.read_csv(CACHE / "bodacc_ouvertures.csv", dtype={"siren": str},
                      usecols=["siren", "type", "date_jugement", "tribunal"], parse_dates=["date_jugement"])
    fin = ouv["date_jugement"].max()
    debut = (fin - pd.DateOffset(months=12)).normalize()
    ouv = ouv[(ouv["date_jugement"] > debut) & ouv["siren"].notna()]
    # Dernière ouverture de chaque entreprise sur la période
    ouv = ouv.sort_values("date_jugement").groupby("siren").tail(1)

    con = duckdb.connect()
    con.register("ouv", ouv)
    brut = fichier_sirene_brut()
    t = con.sql(f"""
        SELECT o.siren, o.type, o.date_jugement, o.tribunal,
               coalesce(u.denominationUniteLegale, u.denominationUsuelle1UniteLegale) AS nom,
               u.sigleUniteLegale AS sigle,
               u.trancheEffectifsUniteLegale AS tranche, u.anneeEffectifsUniteLegale AS annee_effectif,
               u.categorieEntreprise AS categorie,
               e.grand_secteur, e.departement
        FROM ouv o
        JOIN read_parquet('{brut}') u ON u.siren = o.siren
        LEFT JOIN read_parquet('{CACHE / "sirene_unites_legales.parquet"}') e ON e.siren = o.siren
        WHERE CAST(u.categorieJuridiqueUniteLegale AS VARCHAR) NOT LIKE '1%'      -- pas d'entrepreneur individuel
          AND u.trancheEffectifsUniteLegale IN ({", ".join(f"'{k}'" for k in TRANCHES)})
          AND coalesce(u.denominationUniteLegale, u.denominationUsuelle1UniteLegale) IS NOT NULL
    """).df()

    # Dernier événement publié au BODACC après l'ouverture
    suites = pd.read_csv(CACHE / "bodacc_suites.csv", dtype={"siren": str},
                         usecols=["siren", "evenement", "date_evenement"], parse_dates=["date_evenement"])
    suites = suites[suites["siren"].isin(t["siren"])].merge(t[["siren", "date_jugement"]], on="siren")
    suites = suites[suites["date_evenement"] >= suites["date_jugement"]].sort_values("date_evenement")
    dernier = suites.groupby("siren").tail(1).set_index("siren")
    t["dernier_evenement"] = t["siren"].map(dernier["evenement"]).map(EVENEMENTS).fillna("")
    t["date_dernier_evenement"] = t["siren"].map(dernier["date_evenement"]).dt.date.astype("string").fillna("")

    sections = pd.read_csv(REF, dtype=str).drop_duplicates("section").set_index("section")["libelle_section"]
    t["secteur"] = t["grand_secteur"].map(sections).str.capitalize().fillna("Non classé")
    t["effectif"] = t["tranche"].map(TRANCHES)
    t["procedure"] = t["type"].map(PROCEDURES)
    t["date_ouverture"] = t["date_jugement"].dt.date.astype(str)
    t["rang_taille"] = t["tranche"].astype(int)
    t = t.sort_values(["rang_taille", "date_jugement"], ascending=[False, False])

    colonnes = ["siren", "nom", "sigle", "secteur", "departement", "effectif", "annee_effectif", "categorie",
                "procedure", "date_ouverture", "tribunal", "dernier_evenement", "date_dernier_evenement"]
    t[colonnes].to_csv(SORTIE_CSV, index=False)

    # Liste complète, compacte, filtrée sur la page (secteur, département, taille)
    liste = []
    for r in t.itertuples():
        liste.append({"s": r.siren, "n": r.nom, "sec": r.secteur, "dep": r.departement or "",
                      "t": int(r.rang_taille), "eff": r.effectif, "an": None if pd.isna(r.annee_effectif) else int(r.annee_effectif),
                      "p": r.procedure, "o": r.date_ouverture,
                      "ev": r.dernier_evenement, "dev": r.date_dernier_evenement})
    resultat = {
        "mise_a_jour": date.today().isoformat(),
        "periode": {"debut": (debut + pd.Timedelta(days=1)).date().isoformat(), "fin": fin.date().isoformat()},
        "nb_entreprises": int(len(t)),
        "nb_50_et_plus": int((t["rang_taille"] >= 21).sum()),
        "liste": liste,
    }
    SORTIE_JSON.write_text(json.dumps(resultat, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(t)} entreprises d'au moins 20 salariés en procédure depuis le {resultat['periode']['debut']}, "
          f"dont {resultat['nb_50_et_plus']} d'au moins 50 et {int((t['rang_taille'] >= 32).sum())} d'au moins 250")


if __name__ == "__main__":
    main()
