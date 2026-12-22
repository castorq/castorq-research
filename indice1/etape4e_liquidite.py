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

DEUX POPULATIONS (colonne « population »)
  - « toutes » : toutes les liquidations, y compris celles d'entreprises sans fonds.
  - « fonds_achete » : entreprises dont le BODACC prouve qu'elles ont acheté un fonds
    dans les 7 ans avant leur liquidation, sans revente publiée entre-temps. La
    fenêtre de 7 ans est la même pour toutes les générations (le BODACC en ligne
    commence en 2008), sinon les générations récentes auraient plus d'acheteurs.
    Ce n'est PAS l'ensemble des détenteurs : un fonds créé par l'entreprise, ou
    acheté plus tôt, n'est pas repéré.

PLANS DE CESSION : une cession décidée par un plan de cession (art. L. 642-5 du
code de commerce) est dispensée de l'annonce de vente. Elle est ajoutée à part
(« part_vendue_ou_plan_24m ») grâce au jugement publié au BODACC : plan arrêté
entre 12 mois avant et 24 mois après l'ouverture de la liquidation.

Les apports, fusions et donations ne sont pas comptés comme des ventes.

On ne garde que les années de liquidation entièrement observées à 24 mois,
et les groupes d'au moins 300 liquidations (100 pour les fonds achetés).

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
from secteurs import type_fonds_sql  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
CACHE = RACINE / "cache"
SORTIE = RACINE / "data" / "indice1" / "liquidite_garanties.csv"
HORIZONS = [12, 24]
MINIMUM = {"toutes": 300, "fonds_achete": 100}
FENETRE_ACHAT = pd.DateOffset(years=7)


def fonds_achete(liq, annonces):
    """Vrai si l'entreprise a acheté un fonds dans les 7 ans avant sa liquidation, sans
    revente publiée depuis (voir « DEUX POPULATIONS » en tête)."""
    # Achat prouvé : le vendeur ou le prix est connu
    ventes = annonces[(annonces["nature"] == "vente")
                      & (annonces["siren_vendeur"].notna() | annonces["prix"].notna())]
    achats = (ventes[ventes["siren_acheteur"].notna() & (ventes["siren_acheteur"] != ventes["siren_vendeur"])]
              [["siren_acheteur", "date_parution"]]
              .rename(columns={"siren_acheteur": "siren", "date_parution": "achat"}).sort_values("achat"))
    reventes = (annonces[annonces["siren_vendeur"].notna()][["siren_vendeur", "date_parution"]]
                .rename(columns={"siren_vendeur": "siren", "date_parution": "revente"}).sort_values("revente"))
    # Strictement avant le jugement : une annonce du jour même est une suite, pas un achat
    m = pd.merge_asof(liq[["siren", "debut"]], achats, left_on="debut", right_on="achat", by="siren",
                      allow_exact_matches=False)
    m = pd.merge_asof(m, reventes, left_on="debut", right_on="revente", by="siren", allow_exact_matches=False)
    return ((m["achat"] >= m["debut"] - FENETRE_ACHAT) & ~(m["revente"] >= m["achat"])).values


def main():
    ouv = pd.read_csv(CACHE / "bodacc_ouvertures.csv", dtype={"siren": str},
                      usecols=["siren", "type", "date_jugement"], parse_dates=["date_jugement"])
    suites = pd.read_csv(CACHE / "bodacc_suites.csv", dtype={"siren": str},
                         usecols=["siren", "evenement", "date_evenement"], parse_dates=["date_evenement"])
    liq = debuts_de_liquidation(ouv[ouv["siren"].notna()], suites[suites["siren"].notna()])
    ventes = pd.read_csv(CACHE / "bodacc_ventes_toutes.csv", 
                         dtype={"siren_vendeur": str, "siren_acheteur": str, "departement_bodacc": str},
                         parse_dates=["date_parution"])
    fin_donnees = ventes["date_parution"].max()

    # Première vente publiée après l'ouverture de la liquidation
    liq = liq.sort_values("debut")
    v = ventes[(ventes["nature"] != "apport") & ventes["siren_vendeur"].notna()].rename(columns={"siren_vendeur": "siren"})[["siren", "date_parution"]].sort_values("date_parution")
    m = pd.merge_asof(liq, v, left_on="debut", right_on="date_parution", by="siren", direction="forward")
    m["delai_jours"] = (m["date_parution"] - m["debut"]).dt.days
    for h in HORIZONS:
        m[f"vendu_{h}m"] = m["delai_jours"].between(0, h * 30.44)
    # Plan de cession : le plus proche de l'ouverture, entre 12 mois avant et 24 mois après
    plans = suites.loc[(suites["evenement"] == "plan_cession") & suites["siren"].notna(), ["siren", "date_evenement"]]
    p = liq[["siren", "debut"]].reset_index(names="i").merge(plans, on="siren")
    p = p[p["date_evenement"].between(p["debut"] - pd.DateOffset(months=12), p["debut"] + pd.DateOffset(months=24))]
    m["vendu_ou_plan"] = m["vendu_24m"] | liq.index.isin(p["i"])
    m["fonds_achete"] = fonds_achete(liq, ventes)
    m["generation"] = m["debut"].dt.year

    # Secteur et forme (sociétés commerciales) depuis Sirene
    con = duckdb.connect()
    con.register("sirens", pd.DataFrame({"siren": m["siren"].unique()}))
    sir = con.sql(f"""SELECT s.siren, s.secteur, s.grand_secteur, s.categorie_juridique,
                             {type_fonds_sql("s.code_naf25", "s.code_rev2")} AS type_fonds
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
    for perimetre, base in (("toutes_entreprises", m), ("societes_commerciales", m[m["societe"]])):
        for population, sous in (("toutes", base), ("fonds_achete", base[base["fonds_achete"]])):
            for niveau in ("ensemble", "grand_secteur", "secteur", "type_fonds"):
                groupes = [("ensemble", sous)] if niveau == "ensemble" else list(sous.groupby(niveau))
                for groupe, g in groupes:
                    for gen, gg in [("toutes", g)] + list(g.groupby("generation")):
                        if len(gg) < MINIMUM[population] or groupe in ("autres", "inconnu"):
                            continue
                        vendus = gg[gg["vendu_24m"]]
                        lignes.append({"perimetre": perimetre, "population": population, "niveau": niveau,
                                       "groupe": groupe, "generation": gen, "nb_liquidations": len(gg),
                                       "part_vendue_12m": round(100 * gg["vendu_12m"].mean(), 2),
                                       "part_vendue_24m": round(100 * gg["vendu_24m"].mean(), 2),
                                       "part_vendue_ou_plan_24m": round(100 * gg["vendu_ou_plan"].mean(), 2),
                                       "delai_median_jours": None if vendus.empty else int(vendus["delai_jours"].median())})
    t = pd.DataFrame(lignes)
    t.to_csv(SORTIE, index=False)
    s = t[(t["generation"] == "toutes") & t["niveau"].isin(["ensemble", "type_fonds"])
          & (t["perimetre"] == "societes_commerciales")]
    print(s.drop(columns=["perimetre", "generation"]).to_string(index=False))


if __name__ == "__main__":
    main()
