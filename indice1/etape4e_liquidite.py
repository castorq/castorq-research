"""
Indice 1 — Étape 4 quinquies : la liquidité des garanties en liquidation
======================================================================

QUESTION : quand une entreprise est liquidée, son fonds de commerce trouve-t-il
un acheteur, et en combien de temps ?

DÉFINITIONS (en clair)
  - Liquidation : liquidation directe, conversion d'un redressement ou
    liquidation après un plan (comme à l'étape 4 ter), une par entreprise.
  - Fonds vendu : une vente de fonds publiée au BODACC dont le vendeur (SIREN)
    est l'entreprise liquidée, dans les 24 mois qui suivent l'ouverture de la
    liquidation (avec ou sans prix publié).
  - Part vendue à 12 et 24 mois, et délai médian entre l'ouverture de la
    liquidation et la parution de la vente.

On ne garde que les années de liquidation entièrement observées à 24 mois,
et les secteurs d'au moins 300 liquidations.

LIMITE : seules les ventes de fonds publiées au BODACC sont vues. Le matériel
vendu aux enchères, les stocks, les ventes d'actifs isolés (machines,
véhicules, marques) n'y apparaissent pas. C'est un plancher de la liquidité
réelle des actifs d'une entreprise liquidée.

Entrées :  cache/bodacc_ouvertures.csv, cache/bodacc_suites.csv,
           cache/bodacc_ventes_toutes.csv, cache/sirene_unites_legales.parquet
Sortie  :  data/indice1/liquidite_garanties.csv

Lancement : python indice1/etape4e_liquidite.py
"""

import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from etape4c_liquidations import debuts_de_liquidation  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
CACHE = RACINE / "cache"
SORTIE = RACINE / "data" / "indice1" / "liquidite_garanties.csv"
HORIZONS = [12, 24]
MINIMUM = 300


def main():
    ouv = pd.read_csv(CACHE / "bodacc_ouvertures.csv", dtype={"siren": str},
                      usecols=["siren", "type", "date_jugement"], parse_dates=["date_jugement"])
    suites = pd.read_csv(CACHE / "bodacc_suites.csv", dtype={"siren": str},
                         usecols=["siren", "evenement", "date_evenement"], parse_dates=["date_evenement"])
    liq = debuts_de_liquidation(ouv[ouv["siren"].notna()], suites[suites["siren"].notna()])
    ventes = pd.read_csv(CACHE / "bodacc_ventes_toutes.csv", dtype={"siren_vendeur": str},
                         parse_dates=["date_parution"])
    fin_donnees = ventes["date_parution"].max()

    # Première vente publiée après l'ouverture de la liquidation
    liq = liq.sort_values("debut")
    v = ventes.rename(columns={"siren_vendeur": "siren"})[["siren", "date_parution"]].sort_values("date_parution")
    m = pd.merge_asof(liq, v, left_on="debut", right_on="date_parution", by="siren", direction="forward")
    m["delai_jours"] = (m["date_parution"] - m["debut"]).dt.days
    for h in HORIZONS:
        m[f"vendu_{h}m"] = m["delai_jours"].between(0, h * 30.44)
    m["generation"] = m["debut"].dt.year

    # Secteur et forme (sociétés commerciales) depuis Sirene
    con = duckdb.connect()
    con.register("sirens", pd.DataFrame({"siren": m["siren"].unique()}))
    sir = con.sql(f"""SELECT s.siren, s.secteur, s.grand_secteur, s.categorie_juridique
                      FROM '{CACHE / "sirene_unites_legales.parquet"}' s JOIN sirens USING (siren)""").df()
    m = m.merge(sir, on="siren", how="left")
    m["societe"] = m["categorie_juridique"].astype(str).str.startswith("5")

    # Générations complètes : 24 mois observés
    complete = m["debut"] + pd.DateOffset(months=24) <= fin_donnees
    gens_ok = m.loc[complete].groupby("generation").size()
    gens_ok = set(gens_ok.index[gens_ok > 0]) - {g for g in m["generation"].unique()
                                                  if (~complete[m["generation"] == g]).any()}
    m = m[m["generation"].isin(gens_ok)]

    lignes = []
    for perimetre, sous in (("toutes_entreprises", m), ("societes_commerciales", m[m["societe"]])):
        for niveau, cle in (("ensemble", None), ("grand_secteur", "grand_secteur"), ("secteur", "secteur")):
            groupes = [("ensemble", sous)] if cle is None else list(sous.groupby(cle))
            for groupe, g in groupes:
                for gen, gg in [("toutes", g)] + list(g.groupby("generation")):
                    if len(gg) < MINIMUM or groupe in ("autres", "inconnu"):
                        continue
                    vendus = gg[gg["vendu_24m"]]
                    lignes.append({"perimetre": perimetre, "niveau": niveau, "groupe": groupe,
                                   "generation": gen, "nb_liquidations": len(gg),
                                   "part_vendue_12m": round(100 * gg["vendu_12m"].mean(), 2),
                                   "part_vendue_24m": round(100 * gg["vendu_24m"].mean(), 2),
                                   "delai_median_jours": None if vendus.empty else int(vendus["delai_jours"].median())})
    t = pd.DataFrame(lignes)
    t.to_csv(SORTIE, index=False)
    e = t[(t["niveau"] == "ensemble") & (t["perimetre"] == "toutes_entreprises")]
    print(e[["generation", "nb_liquidations", "part_vendue_12m", "part_vendue_24m", "delai_median_jours"]].to_string(index=False))
    s = t[(t["niveau"] == "grand_secteur") & (t["generation"] == "toutes") & (t["perimetre"] == "societes_commerciales")]
    print(s.sort_values("part_vendue_24m", ascending=False)[["groupe", "nb_liquidations", "part_vendue_24m", "delai_median_jours"]].to_string(index=False))


if __name__ == "__main__":
    main()
