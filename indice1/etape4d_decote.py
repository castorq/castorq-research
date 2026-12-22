"""
Indice 1 — Étape 4 quater : la décote des fonds de commerce vendus en procédure
==============================================================================

DÉFINITION (en clair)
  Décote de cession en procédure : de combien le prix d'un fonds de commerce
  vendu par une entreprise en liquidation est inférieur au prix des fonds vendus
  hors procédure, dans le même secteur et sur la même période.
  Décote = 1 − (prix médian en procédure ÷ prix médian hors procédure).

COMMENT ON REPÈRE UNE VENTE EN PROCÉDURE
  - le vendeur (SIREN) est en liquidation à la date de la vente : entre le début
    de sa liquidation et sa clôture (au plus 36 mois si la clôture n'est pas
    publiée) ;
  - ou le texte de l'annonce mentionne la procédure (juge-commissaire,
    liquidateur, plan de cession…).

DEUX CALCULS
  1. Décote simple : médianes par secteur et période.
  2. Décote à département égal : chaque vente en procédure est comparée au prix
     médian hors procédure du même secteur, du même département et de la même
     période (au moins 10 ventes de comparaison) ; on publie la médiane de ces
     rapports. Le prix d'un fonds dépend beaucoup de son emplacement : ce calcul
     retire une partie de cet effet.

LIMITE À NE JAMAIS OUBLIER
  Le BODACC donne le prix, pas le chiffre d'affaires ni la taille du fonds.
  Un fonds vendu en liquidation est souvent plus petit ou moins rentable : la
  décote mesurée mélange l'effet de la vente forcée et celui de la qualité du
  fonds. C'est un plafond de la décote « pure ».

Entrées :  cache/bodacc_ventes.csv, cache/bodacc_ouvertures.csv,
           cache/bodacc_suites.csv, cache/sirene_unites_legales.parquet
Sortie  :  data/indice1/decote_cession.csv

Lancement :  python indice1/etape4d_decote.py
"""

import sys
from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from etape4c_liquidations import debuts_de_liquidation  # noqa: E402
from secteurs import type_fonds_sql  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
CACHE = RACINE / "cache"
DOSSIER = RACINE / "data" / "indice1"

PERIODES = {"2015-2019": (2015, 2019), "2020-2022": (2020, 2022), "2023-2026": (2023, 2026),
            "2015-2026": (2015, 2026)}
MINIMUM_PROCEDURE = 30      # ventes en procédure minimum pour publier un secteur
MINIMUM_COMPARAISON = 10    # ventes hors procédure minimum pour un secteur × département
DUREE_MAX = pd.Timedelta(days=36 * 30)


def ventes_avec_statut():
    ventes = pd.read_csv(CACHE / "bodacc_ventes.csv",
                         dtype={"siren_vendeur": str, "siren_acheteur": str,
                                "departement_bodacc": str},
                         parse_dates=["date_vente"])
    ventes = ventes[(ventes["date_vente"] >= "2015-01-01")
                    & (ventes["date_vente"] <= pd.Timestamp(date.today()))].copy()

    # Liquidations (début et clôture), comme à l'étape 4 ter
    ouv = pd.read_csv(CACHE / "bodacc_ouvertures.csv", dtype={"siren": str},
                      usecols=["siren", "type", "date_jugement"], parse_dates=["date_jugement"])
    suites = pd.read_csv(CACHE / "bodacc_suites.csv", dtype={"siren": str},
                         usecols=["siren", "evenement", "date_evenement"],
                         parse_dates=["date_evenement"])
    ouv, suites = ouv[ouv["siren"].notna()], suites[suites["siren"].notna()]
    liq = debuts_de_liquidation(ouv, suites).sort_values("debut")
    clot = suites[suites["evenement"].isin(["cloture_insuffisance_actif",
                                            "cloture_extinction_passif"])].sort_values("date_evenement")
    liq = pd.merge_asof(liq, clot[["siren", "date_evenement"]].rename(
        columns={"date_evenement": "cloture"}), left_on="debut", right_on="cloture",
        by="siren", direction="forward")
    liq["fin"] = liq["cloture"].fillna(liq["debut"] + DUREE_MAX)

    # Le vendeur était-il en liquidation à la date de la vente ? (dernière liquidation
    # ouverte avant la vente, et vente avant sa fin)
    avec_vendeur = ventes[ventes["siren_vendeur"].notna()].sort_values("date_vente")
    m = pd.merge_asof(avec_vendeur, liq[["siren", "debut", "fin"]].rename(
        columns={"siren": "siren_vendeur"}).sort_values("debut"),
        left_on="date_vente", right_on="debut", by="siren_vendeur", direction="backward")
    en_liquidation = (m["fin"] >= m["date_vente"]).fillna(False).values
    ventes["en_liquidation"] = False
    ventes.loc[avec_vendeur.index, "en_liquidation"] = en_liquidation
    ventes["procedure"] = ventes["en_liquidation"] | ventes["mention_procedure"]

    # Secteur : celui du vendeur (Sirene), à défaut celui de l'acheteur
    utiles = pd.DataFrame({"siren": pd.concat([ventes["siren_vendeur"],
                                               ventes["siren_acheteur"]]).dropna().unique()})
    sirene = duckdb.sql(f"""
        SELECT s.siren, s.secteur, s.grand_secteur, s.departement,
               {type_fonds_sql("s.code_naf25", "s.code_rev2")} AS type_fonds
        FROM '{CACHE / "sirene_unites_legales.parquet"}' s JOIN utiles u ON u.siren = s.siren
    """).df().set_index("siren")
    for col in ["secteur", "grand_secteur", "type_fonds"]:
        ventes[col] = ventes["siren_vendeur"].map(sirene[col]).fillna(
            ventes["siren_acheteur"].map(sirene[col]))
    ventes["departement"] = ventes["departement_bodacc"]
    ventes["annee"] = ventes["date_vente"].dt.year
    return ventes


def decotes(ventes, cle):
    lignes = []
    for periode, (debut, fin) in PERIODES.items():
        v = ventes[ventes["annee"].between(debut, fin)]
        groupes = [("ensemble", v)] if cle is None else list(v.groupby(cle))
        for groupe, g in groupes:
            proc, hors = g[g["procedure"]], g[~g["procedure"]]
            if len(proc) < MINIMUM_PROCEDURE:
                continue
            med_p, med_h = proc["prix"].median(), hors["prix"].median()
            # Décote à département égal
            ref = (hors.groupby("departement")["prix"]
                   .agg(["median", "size"]).query(f"size >= {MINIMUM_COMPARAISON}")["median"])
            rapports = proc["prix"] / proc["departement"].map(ref)
            rapports = rapports.dropna()
            lignes.append({
                "periode": periode, "niveau": "ensemble" if cle is None else cle, "groupe": groupe,
                "nb_ventes_procedure": len(proc), "nb_ventes_hors_procedure": len(hors),
                "prix_median_procedure": round(med_p), "prix_median_hors_procedure": round(med_h),
                "decote_pct": round(100 * (1 - med_p / med_h), 1),
                "nb_ventes_comparees_departement": len(rapports),
                "decote_meme_departement_pct": round(100 * (1 - rapports.median()), 1)
                if len(rapports) >= MINIMUM_PROCEDURE else np.nan,
            })
    return lignes


def main():
    ventes = ventes_avec_statut()
    print(f"Ventes avec prix (2015 et après) : {len(ventes)} ; en procédure : "
          f"{ventes['procedure'].sum()} ({ventes['procedure'].mean():.1%}) dont repérées par "
          f"le SIREN du vendeur : {ventes['en_liquidation'].sum()}, par le texte seul : "
          f"{(ventes['mention_procedure'] & ~ventes['en_liquidation']).sum()}")
    lignes = decotes(ventes, None) + decotes(ventes, "secteur") + decotes(ventes, "grand_secteur") \
        + decotes(ventes, "type_fonds")
    t = pd.DataFrame(lignes)
    t = t[~t["groupe"].isin(["inconnu", "autres"])]
    t.to_csv(DOSSIER / "decote_cession.csv", index=False)
    print(t[t["periode"] == "2015-2026"].sort_values("decote_pct")
          [["niveau", "groupe", "nb_ventes_procedure", "prix_median_procedure",
            "prix_median_hors_procedure", "decote_pct", "decote_meme_departement_pct"]]
          .to_string(index=False))
    print(t[t["niveau"] == "ensemble"][["periode", "nb_ventes_procedure", "decote_pct",
                                         "decote_meme_departement_pct"]].to_string(index=False))


if __name__ == "__main__":
    main()
