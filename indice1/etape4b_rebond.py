"""
Indice 1 — Étape 4 bis : que deviennent les entreprises en redressement ?
========================================================================

DÉFINITIONS (en clair)
  Taux de rebond : sur 100 redressements judiciaires ouverts une année donnée,
  combien ont abouti à un plan de redressement (l'entreprise continue, avec
  ses dirigeants) dans les 12 ou 18 mois.
  Issues suivies : plan de redressement, plan de cession (l'activité est
  reprise par un tiers), liquidation (conversion du redressement, ou nouveau
  jugement d'ouverture de liquidation), fin du redressement, ou « en cours »
  (aucune issue publiée à cette date).

  Rechute après plan : sur 100 entreprises qui ont obtenu un plan de
  redressement une année donnée, combien ont fini en liquidation dans les
  36 mois. C'est l'équivalent du taux de re-défaut après restructuration.

RÈGLES
  - Une génération (année d'ouverture ou année du plan) n'est publiée à un
    horizon que si toutes ses entreprises ont atteint cet horizon, avec 2 mois
    de marge pour les publications tardives au BODACC.
  - Secteur, grand secteur et forme juridique : Sirene (étape 3), via le SIREN.
  - Les sauvegardes sont traitées à part (France entière seulement : trop peu
    nombreuses par secteur).

Entrées :  cache/bodacc_ouvertures.csv, cache/bodacc_suites.csv,
           cache/sirene_unites_legales.parquet
Sorties :  data/indice1/rebond_redressements.csv
           data/indice1/rechute_apres_plan.csv

Lancement :  python indice1/etape4b_rebond.py
"""

from datetime import date
from pathlib import Path

import duckdb
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
CACHE = RACINE / "cache"
DOSSIER = RACINE / "data" / "indice1"

HORIZONS = [12, 18]          # mois après l'ouverture
HORIZON_RECHUTE = 36         # mois après le plan
MARGE_MOIS = 2               # publications tardives au BODACC
MINIMUM_PUBLIE = 100         # générations plus petites : non publiées par secteur

ISSUES = {  # événement BODACC -> issue
    "plan_redressement": "plan",
    "plan_sauvegarde": "plan",
    "plan_cession": "cession",
    "conversion_liquidation": "liquidation",
    "fin_redressement": "fin_procedure",
}


def charger():
    ouv = pd.read_csv(CACHE / "bodacc_ouvertures.csv", dtype={"siren": str},
                      parse_dates=["date_jugement"])
    ouv = ouv[ouv["siren"].notna()]
    suites = pd.read_csv(CACHE / "bodacc_suites.csv", dtype={"siren": str},
                         usecols=["siren", "evenement", "date_evenement"],
                         parse_dates=["date_evenement"])
    suites = suites[suites["siren"].notna()]

    # Événements de sortie : suites classées + nouveaux jugements d'ouverture de
    # liquidation (certains tribunaux publient ainsi l'échec d'un redressement)
    sorties = suites[suites["evenement"].isin(ISSUES)].assign(
        issue=lambda d: d["evenement"].map(ISSUES))[["siren", "date_evenement", "issue"]]
    lj = ouv[ouv["type"] == "liquidation"].rename(columns={"date_jugement": "date_evenement"})
    sorties = pd.concat([sorties, lj[["siren", "date_evenement"]].assign(issue="liquidation")])

    # Liquidations après un plan (pour la rechute)
    fins_plan = pd.concat([
        suites[suites["evenement"].isin(["resolution_plan_liquidation",
                                         "conversion_liquidation"])][["siren", "date_evenement"]],
        lj[["siren", "date_evenement"]],
    ])

    # Seulement les entreprises passées en redressement ou en sauvegarde (mémoire réduite)
    utiles = pd.DataFrame({"siren": pd.concat([
        ouv.loc[ouv["type"].isin(["redressement", "sauvegarde"]), "siren"],
        suites.loc[suites["evenement"] == "plan_redressement", "siren"]]).unique()})
    sirene = duckdb.sql(f"""
        SELECT s.siren, coalesce(s.secteur, 'autres_secteurs') AS secteur, s.grand_secteur,
               s.categorie_juridique LIKE '5%' AS societe
        FROM '{CACHE / "sirene_unites_legales.parquet"}' s
        JOIN utiles u ON u.siren = s.siren
    """).df()
    return ouv, suites, sorties, fins_plan, sirene


def premiere_issue(depart: pd.DataFrame, evenements: pd.DataFrame, cle_date: str) -> pd.DataFrame:
    """Pour chaque ligne de départ, trouve le premier événement du même SIREN
    survenu le jour même ou après (même entreprise, même épisode)."""
    depart = depart.sort_values(cle_date)
    evenements = evenements.sort_values("date_evenement")
    return pd.merge_asof(depart, evenements, left_on=cle_date, right_on="date_evenement",
                         by="siren", direction="forward", allow_exact_matches=True)


def table_rebond(base: pd.DataFrame, cles: list, fin_donnees: pd.Timestamp) -> pd.DataFrame:
    sorties = []
    for h in HORIZONS:
        limite = fin_donnees - pd.DateOffset(months=h + MARGE_MOIS)
        b = base.assign(generation=base["date_jugement"].dt.year)
        # Génération complète seulement : toute l'année d'ouverture a atteint l'horizon
        fin_generation = pd.to_datetime(b["generation"].astype(str) + "-12-31")
        b = b[fin_generation + pd.DateOffset(months=h) <= limite].copy()
        delai = b["date_evenement"] - b["date_jugement"]
        dans_horizon = b["issue"].notna() & (delai <= pd.Timedelta(days=round(h * 30.4375)))
        b["issue_h"] = b["issue"].where(dans_horizon, "en_cours")
        t = (b.groupby(cles + ["generation", "issue_h"]).size().unstack(fill_value=0))
        for col in ["plan", "cession", "liquidation", "fin_procedure", "en_cours"]:
            if col not in t:
                t[col] = 0
        t["nb_procedures"] = t[["plan", "cession", "liquidation", "fin_procedure", "en_cours"]].sum(axis=1)
        for col in ["plan", "cession", "liquidation", "fin_procedure", "en_cours"]:
            t[f"part_{col}"] = (100 * t[col] / t["nb_procedures"]).round(2)
        t = t.reset_index().assign(horizon_mois=h)
        sorties.append(t)
    return pd.concat(sorties, ignore_index=True)


def main():
    ouv, suites, sorties, fins_plan, sirene = charger()
    fin_donnees = pd.Timestamp(date.today().replace(day=1))

    rj = ouv[ouv["type"].isin(["redressement", "sauvegarde"])][["siren", "type", "date_jugement"]]
    # Le jour même de l'ouverture, seule une issue publiée par un autre jugement compte :
    # on décale d'un jour pour ne pas prendre l'ouverture elle-même
    rj = rj.assign(depart=rj["date_jugement"] + pd.Timedelta(days=1))
    issues = premiere_issue(rj, sorties, "depart").merge(sirene, on="siren", how="left")
    issues["secteur"] = issues["secteur"].fillna("autres_secteurs")
    issues["grand_secteur"] = issues["grand_secteur"].fillna("inconnu")

    morceaux = []
    for type_proc, base in issues.groupby("type"):
        for perimetre, sous in [("toutes_entreprises", base),
                                ("societes_commerciales", base[base["societe"] == True])]:  # noqa: E712
            ens = table_rebond(sous, [], fin_donnees).assign(niveau="ensemble", groupe="ensemble")
            morceaux.append(ens.assign(procedure=type_proc, perimetre=perimetre))
            if type_proc == "redressement":
                sec = table_rebond(sous, ["secteur"], fin_donnees).rename(columns={"secteur": "groupe"})
                gs = table_rebond(sous, ["grand_secteur"], fin_donnees).rename(columns={"grand_secteur": "groupe"})
                morceaux.append(sec.assign(niveau="secteur", procedure=type_proc, perimetre=perimetre))
                morceaux.append(gs.assign(niveau="grand_secteur", procedure=type_proc, perimetre=perimetre))
    rebond = pd.concat(morceaux, ignore_index=True)
    rebond = rebond[(rebond["niveau"] == "ensemble") | (rebond["nb_procedures"] >= MINIMUM_PUBLIE)]
    colonnes = ["procedure", "perimetre", "niveau", "groupe", "generation", "horizon_mois",
                "nb_procedures", "plan", "cession", "liquidation", "fin_procedure", "en_cours",
                "part_plan", "part_cession", "part_liquidation", "part_fin_procedure", "part_en_cours"]
    rebond[colonnes].sort_values(colonnes[:6]).to_csv(DOSSIER / "rebond_redressements.csv", index=False)

    # Rechute après un plan de redressement
    plans = suites[suites["evenement"] == "plan_redressement"][["siren", "date_evenement"]] \
        .rename(columns={"date_evenement": "date_plan"})
    plans = plans.assign(depart=plans["date_plan"] + pd.Timedelta(days=1))
    rechutes = premiere_issue(plans, fins_plan.assign(issue="liquidation"), "depart") \
        .merge(sirene, on="siren", how="left")
    limite = fin_donnees - pd.DateOffset(months=HORIZON_RECHUTE + MARGE_MOIS)
    rechutes["generation"] = rechutes["date_plan"].dt.year
    rechutes = rechutes[pd.to_datetime(rechutes["generation"].astype(str) + "-12-31")
                        + pd.DateOffset(months=HORIZON_RECHUTE) <= limite]
    delai = rechutes["date_evenement"] - rechutes["date_plan"]
    rechutes["rechute"] = rechutes["date_evenement"].notna() & \
        (delai <= pd.Timedelta(days=round(HORIZON_RECHUTE * 30.4375)))
    lignes = []
    for perimetre, sous in [("toutes_entreprises", rechutes),
                            ("societes_commerciales", rechutes[rechutes["societe"] == True])]:  # noqa: E712
        g = sous.groupby("generation").agg(nb_plans=("rechute", "size"), nb_rechutes=("rechute", "sum"))
        g["part_rechute_36m"] = (100 * g["nb_rechutes"] / g["nb_plans"]).round(2)
        lignes.append(g.reset_index().assign(perimetre=perimetre))
    pd.concat(lignes).to_csv(DOSSIER / "rechute_apres_plan.csv", index=False)

    # Résumé lisible
    vue = rebond[(rebond["procedure"] == "redressement") & (rebond["niveau"] == "ensemble")
                 & (rebond["horizon_mois"] == 18)]
    print("Redressements : issue à 18 mois, par année d'ouverture (en %)")
    print(vue.pivot_table(index="generation", columns="perimetre",
                          values=["part_plan", "part_cession", "part_liquidation", "part_en_cours"])
          .round(1).to_string())
    print("\nRechute dans les 36 mois après un plan de redressement (en %)")
    print(pd.concat(lignes).pivot_table(index="generation", columns="perimetre",
                                        values="part_rechute_36m").to_string())


if __name__ == "__main__":
    main()
