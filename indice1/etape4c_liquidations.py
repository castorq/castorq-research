"""
Indice 1 — Étape 4 ter : combien de temps dure une liquidation, et reste-t-il
quelque chose à répartir ?
===========================================================================

DÉFINITIONS (en clair)
  Durée de liquidation : temps entre le début de la liquidation (jugement
  d'ouverture, conversion d'un redressement ou liquidation après un plan) et
  le jugement de clôture. On publie la part des liquidations clôturées à
  12, 24 et 36 mois : plus elle est faible, plus l'argent des créanciers
  reste longtemps bloqué.

  Part avec répartition : part des liquidations pour lesquelles un projet de
  répartition (ou un état de collocation, après la vente d'un bien immobilier)
  a été déposé dans les 36 mois. Ce dépôt signifie qu'il restait de l'argent à
  distribuer aux créanciers. C'est un indicateur approché de « récupération
  non nulle » : il ne dit pas combien a été récupéré.

  Les clôtures « pour extinction du passif » (toutes les dettes payées) sont
  aussi comptées, mais elles sont rares (environ 1 clôture sur 50).

RÈGLES
  - Une entreprise = une liquidation : si plusieurs débuts de liquidation sont
    publiés à moins de 3 ans d'écart pour le même SIREN, on garde le premier.
  - Une génération (année du début de la liquidation) n'est publiée à un
    horizon que si toutes ses liquidations ont atteint cet horizon (+ 2 mois
    de marge pour les publications tardives).
  - Secteurs publiés seulement au-delà de 100 liquidations par génération.

Entrées :  cache/bodacc_ouvertures.csv, cache/bodacc_suites.csv,
           cache/sirene_unites_legales.parquet
Sortie  :  data/indice1/issues_liquidations.csv

Lancement :  python indice1/etape4c_liquidations.py
"""

from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
CACHE = RACINE / "cache"
DOSSIER = RACINE / "data" / "indice1"

HORIZONS = [12, 24, 36]
MARGE_MOIS = 2
MINIMUM_PUBLIE = 100
ECART_EPISODE = pd.Timedelta(days=3 * 365)


def debuts_de_liquidation(ouv, suites):
    """Toutes les dates de début de liquidation, une par épisode et par entreprise."""
    debuts = pd.concat([
        ouv.loc[ouv["type"] == "liquidation", ["siren", "date_jugement"]]
           .rename(columns={"date_jugement": "debut"}).assign(origine="liquidation_directe"),
        suites.loc[suites["evenement"] == "conversion_liquidation", ["siren", "date_evenement"]]
              .rename(columns={"date_evenement": "debut"}).assign(origine="conversion"),
        suites.loc[suites["evenement"] == "resolution_plan_liquidation", ["siren", "date_evenement"]]
              .rename(columns={"date_evenement": "debut"}).assign(origine="apres_plan"),
    ]).sort_values(["siren", "debut"])
    garder, dernier_siren, dernier_debut = [], None, None
    for siren, debut in zip(debuts["siren"], debuts["debut"]):
        nouveau = siren != dernier_siren or debut - dernier_debut > ECART_EPISODE
        garder.append(nouveau)
        if nouveau:
            dernier_siren, dernier_debut = siren, debut
    return debuts[np.array(garder)].reset_index(drop=True)


def main():
    ouv = pd.read_csv(CACHE / "bodacc_ouvertures.csv", dtype={"siren": str},
                      usecols=["siren", "type", "date_jugement"], parse_dates=["date_jugement"])
    suites = pd.read_csv(CACHE / "bodacc_suites.csv", dtype={"siren": str},
                         usecols=["siren", "evenement", "date_evenement"],
                         parse_dates=["date_evenement"])
    ouv, suites = ouv[ouv["siren"].notna()], suites[suites["siren"].notna()]

    liq = debuts_de_liquidation(ouv, suites)

    # Clôture (premier jugement de clôture après le début), et son motif
    clotures = suites[suites["evenement"].isin(["cloture_insuffisance_actif",
                                               "cloture_extinction_passif"])]
    liq = liq.sort_values("debut").reset_index(drop=True)
    tri_c = clotures.sort_values("date_evenement")
    m = pd.merge_asof(liq, tri_c.rename(columns={"date_evenement": "date_cloture"}),
                      left_on="debut", right_on="date_cloture", by="siren", direction="forward")
    liq["date_cloture"], liq["motif_cloture"] = m["date_cloture"], m["evenement"]
    # Premier dépôt de répartition après le début
    rep = suites[suites["evenement"] == "depot_repartition"].sort_values("date_evenement")
    m = pd.merge_asof(liq, rep.rename(columns={"date_evenement": "date_repartition"})[
        ["siren", "date_repartition"]], left_on="debut", right_on="date_repartition",
        by="siren", direction="forward")
    liq["date_repartition"] = m["date_repartition"]

    # Secteur, grand secteur, forme juridique (Sirene), pour ces entreprises seulement
    utiles = pd.DataFrame({"siren": liq["siren"].unique()})
    sirene = duckdb.sql(f"""
        SELECT s.siren, coalesce(s.secteur, 'autres_secteurs') AS secteur, s.grand_secteur,
               s.categorie_juridique LIKE '5%' AS societe
        FROM '{CACHE / "sirene_unites_legales.parquet"}' s JOIN utiles u ON u.siren = s.siren
    """).df()
    liq = liq.merge(sirene, on="siren", how="left")
    liq["secteur"] = liq["secteur"].fillna("autres_secteurs")
    liq["grand_secteur"] = liq["grand_secteur"].fillna("inconnu")
    liq["generation"] = liq["debut"].dt.year

    fin_donnees = pd.Timestamp(date.today().replace(day=1))
    lignes = []
    for h in HORIZONS:
        limite = fin_donnees - pd.DateOffset(months=h + MARGE_MOIS)
        fin_generation = pd.to_datetime(liq["generation"].astype(str) + "-12-31")
        base = liq[fin_generation + pd.DateOffset(months=h) <= limite].copy()
        jours = pd.Timedelta(days=round(h * 30.4375))
        base["cloturee"] = (base["date_cloture"] - base["debut"]) <= jours
        base["extinction"] = base["cloturee"] & (base["motif_cloture"] == "cloture_extinction_passif")
        base["repartition"] = (base["date_repartition"] - base["debut"]) <= jours
        for perimetre, sous in [("toutes_entreprises", base),
                                ("societes_commerciales", base[base["societe"] == True])]:  # noqa: E712
            for niveau, cle in [("ensemble", None), ("secteur", "secteur"),
                                ("grand_secteur", "grand_secteur")]:
                cles = ["generation"] + ([cle] if cle else [])
                g = sous.groupby(cles).agg(nb_liquidations=("siren", "size"),
                                           nb_cloturees=("cloturee", "sum"),
                                           nb_extinction_passif=("extinction", "sum"),
                                           nb_avec_repartition=("repartition", "sum")).reset_index()
                g["groupe"] = g[cle] if cle else "ensemble"
                g = g.drop(columns=[cle]) if cle else g
                lignes.append(g.assign(perimetre=perimetre, niveau=niveau, horizon_mois=h))
    t = pd.concat(lignes, ignore_index=True)
    t = t[(t["niveau"] == "ensemble") | (t["nb_liquidations"] >= MINIMUM_PUBLIE)]
    for col, nom in [("nb_cloturees", "part_cloturees"), ("nb_extinction_passif", "part_extinction_passif"),
                     ("nb_avec_repartition", "part_avec_repartition")]:
        t[nom] = (100 * t[col] / t["nb_liquidations"]).round(2)
    colonnes = ["perimetre", "niveau", "groupe", "generation", "horizon_mois", "nb_liquidations",
                "nb_cloturees", "nb_extinction_passif", "nb_avec_repartition",
                "part_cloturees", "part_extinction_passif", "part_avec_repartition"]
    t[colonnes].sort_values(colonnes[:5]).to_csv(DOSSIER / "issues_liquidations.csv", index=False)

    # Résumé lisible
    vue = t[(t["niveau"] == "ensemble") & (t["perimetre"] == "toutes_entreprises")]
    print("Liquidations, toutes entreprises (en %)")
    print(vue.pivot_table(index="generation", columns="horizon_mois",
                          values=["part_cloturees", "part_avec_repartition"]).round(1).to_string())
    print(f"\nLiquidations suivies : {len(liq)} ; origine : "
          f"{liq['origine'].value_counts().to_dict()}")


if __name__ == "__main__":
    main()
