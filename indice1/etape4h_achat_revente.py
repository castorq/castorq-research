"""
Indice 1 — Étape 4 octies : prix d'achat et prix de revente d'un même fonds
=========================================================================

QUESTION : une entreprise achète un fonds de commerce, puis elle est liquidée et
le fonds est vendu. Quelle part du prix d'achat retrouve-t-on ?

POURQUOI CE CALCUL
  La décote de l'étape 4 quater compare des fonds DIFFÉRENTS : une partie de
  l'écart vient de fonds plus petits ou moins rentables. Ici, on compare le même
  fonds à lui-même. Le biais de taille à l'achat disparaît.

MÉTHODE
  - Paire : une entreprise (SIREN) qui a UN SEUL achat et UNE SEULE vente avec prix
    au BODACC, dans le même département, la vente après l'achat.
  - « liquidation » : vente dans les 24 mois qui suivent l'ouverture de la liquidation.
  - « hors_procedure » (comparaison) : entreprises sans aucune procédure collective
    publiée depuis 2015, et sans mention d'une procédure dans l'annonce.
  - On publie la médiane et les quartiles du rapport prix de revente ÷ prix d'achat.

LIMITES
  - Seuls les fonds revendus sont comptés : à lire avec la part vendue (étape 4e).
  - Le fonds a pu se dégrader avant la liquidation : l'écart mesure la perte de valeur
    depuis l'achat, pas le seul effet de la vente forcée.
  - Le BODACC n'identifie pas le fonds lui-même : même entreprise, même département et
    une seule opération de chaque côté le rendent très probable, pas certain.
  - Prix en euros courants, non corrigés de l'inflation.

Entrées :  cache/bodacc_ventes.csv, cache/bodacc_ouvertures.csv, cache/bodacc_suites.csv,
           cache/sirene_unites_legales.parquet
Sortie  :  data/indice1/fonds_achat_revente.csv

Lancement :  python indice1/etape4h_achat_revente.py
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
SORTIE = RACINE / "data" / "indice1" / "fonds_achat_revente.csv"
MINIMUM = 100          # paires minimum pour publier un type
HORIZON_JOURS = 730    # 24 mois, comme la part vendue


def paires():
    v = pd.read_csv(CACHE / "bodacc_ventes.csv", parse_dates=["date_vente", "date_parution"],
                    dtype={"siren_vendeur": str, "siren_acheteur": str, "departement_bodacc": str})
    v = v[v["siren_vendeur"].notna() & v["siren_acheteur"].notna() & (v["siren_vendeur"] != v["siren_acheteur"])]
    achats = v.drop_duplicates("siren_acheteur", keep=False).set_index("siren_acheteur")
    ventes = v.drop_duplicates("siren_vendeur", keep=False).set_index("siren_vendeur")
    p = achats[["prix", "date_parution", "departement_bodacc"]].join(
        ventes[["prix", "date_parution", "departement_bodacc", "mention_procedure"]],
        how="inner", lsuffix="_achat", rsuffix="_vente").rename_axis("siren").reset_index()
    p = p[(p["departement_bodacc_achat"] == p["departement_bodacc_vente"])
          & (p["date_parution_vente"] > p["date_parution_achat"]) & (p["date_parution_vente"] >= "2015-01-01")]
    p["rapport"] = 100 * p["prix_vente"] / p["prix_achat"]
    p["annees"] = (p["date_parution_vente"] - p["date_parution_achat"]).dt.days / 365.25
    return p


def main():
    ouv = pd.read_csv(CACHE / "bodacc_ouvertures.csv", dtype={"siren": str},
                      usecols=["siren", "type", "date_jugement"], parse_dates=["date_jugement"])
    suites = pd.read_csv(CACHE / "bodacc_suites.csv", dtype={"siren": str},
                         usecols=["siren", "evenement", "date_evenement"], parse_dates=["date_evenement"])
    ouv, suites = ouv[ouv["siren"].notna()], suites[suites["siren"].notna()]
    liq = debuts_de_liquidation(ouv, suites).sort_values("debut")
    p = pd.merge_asof(paires().sort_values("date_parution_vente"), liq[["siren", "debut"]],
                      left_on="date_parution_vente", right_on="debut", by="siren")
    en_liquidation = (p["date_parution_vente"] - p["debut"]).dt.days.between(0, HORIZON_JOURS)
    connues = set(ouv["siren"]) | set(suites["siren"])
    saines = ~p["siren"].isin(connues) & ~p["mention_procedure"].astype(bool)
    p.loc[saines, "situation"] = "hors_procedure"
    p.loc[en_liquidation, "situation"] = "liquidation"
    p = p[p["situation"].notna()]

    con = duckdb.connect()
    con.register("paires", p)
    p = con.sql(f"""SELECT p.*, coalesce({type_fonds_sql("s.code_naf25", "s.code_rev2")}, 'autres') AS type_fonds
                    FROM paires p LEFT JOIN '{CACHE / "sirene_unites_legales.parquet"}' s USING (siren)""").df()
    lignes = []
    for situation, s in p.groupby("situation"):
        for niveau, groupes in (("ensemble", [("ensemble", s)]), ("type_fonds", list(s.groupby("type_fonds")))):
            for groupe, g in groupes:
                if len(g) < MINIMUM or groupe == "autres":
                    continue
                q = g["rapport"].quantile([.25, .5, .75])
                lignes.append({"situation": situation, "niveau": niveau, "groupe": groupe, "nb_paires": len(g),
                               "prix_median_achat": round(g["prix_achat"].median()),
                               "prix_median_vente": round(g["prix_vente"].median()),
                               "rapport_q1_pct": round(q[.25], 1), "rapport_median_pct": round(q[.5], 1),
                               "rapport_q3_pct": round(q[.75], 1),
                               "duree_mediane_annees": round(g["annees"].median(), 1)})
    t = pd.DataFrame(lignes)
    t.to_csv(SORTIE, index=False)
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
