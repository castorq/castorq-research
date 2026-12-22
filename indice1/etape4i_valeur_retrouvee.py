"""
Indice 1 — Étape 4 nonies : valeur retrouvée société par société, et sort des acheteurs
=====================================================================================

QUESTION 1 : sur 100 € payés pour acheter un fonds, combien sont retrouvés par la
vente du fonds quand l'acheteur est liquidé, SI L'ON COMPTE AUSSI les fonds invendus ?
QUESTION 2 : ce prix couvre-t-il ce qui resterait dû sur un prêt d'acquisition ?
QUESTION 3 : que deviennent les entreprises qui achètent un fonds en procédure ?

MÉTHODE (questions 1 et 2)
  - Population : sociétés commerciales liquidées de 2015 à la dernière année observée
    24 mois, ayant UN SEUL achat de fonds publié dans les 7 ans avant la liquidation,
    avec son prix, et sans revente entre-temps.
  - Prix retrouvé : somme des ventes de fonds publiées dans les 24 mois après l'ouverture.
  - Quatre issues : vendu avec prix ; vendu sans prix ; plan de cession sans annonce ;
    aucune vente publiée (comptée à zéro).
  - Prix inconnus (2e et 3e issues) : valeur basse = zéro ; valeur centrale = moyenne des
    ventes avec prix du même type de fonds (à défaut, de l'ensemble).
  - Chaque rapport prix de vente / prix d'achat est plafonné à 100 % : un prêteur ne
    récupère jamais plus que sa créance, et la moyenne ne dépend plus de cas extrêmes.
  - Prêt THÉORIQUE (hypothèses, pas des données) : 70 % du prix d'achat, 7 ans, 4 %,
    échéances constantes, payées jusqu'à l'ouverture de la liquidation.

MÉTHODE (question 3)
  - Acheteurs identifiés par leur SIREN, sociétés commerciales, premier achat de la
    période 2015-2022 ; vente en procédure ou non (étape 4 quater).
  - Défaillance : ouverture d'une procédure publiée dans les 36 mois après l'achat.
  - « comparable » : taux des acheteurs hors procédure de même type de fonds, de même
    ancienneté (société de moins d'un an ou non) et de même année d'achat.
  - Revente : achats de 2015 à 2021, société qui n'a acheté qu'un fonds ; revente avec prix
    dans les 5 ans, même département, par une société sans aucune procédure publiée.
    BIAIS DE SÉLECTION fort : seules les reprises réussies sont revendues ainsi, et les
    travaux ou apports faits entre-temps ne sont pas connus.
  - Marché : ventes de fonds en procédure avec prix, par an et par tranche de prix.

LIMITES : prix de vente AVANT frais de justice et créanciers prioritaires ; ce n'est pas
un taux de récupération. Les fonds créés par l'entreprise ne sont pas couverts.

Sorties :  data/indice1/valeur_retrouvee.csv, valeur_retrouvee_pret.csv,
           valeur_retrouvee_structures.csv, acheteurs_procedure.csv,
           acheteurs_revente.csv, marche_procedure.csv
Calcul lancé à la main pour la note de recherche n° 1 (données au 22 décembre 2026) ; il ne fait
pas partie de la mise à jour mensuelle, pour que les chiffres de la note restent reproductibles.

Lancement :  python indice1/etape4i_valeur_retrouvee.py
"""

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from etape4c_liquidations import debuts_de_liquidation  # noqa: E402
from etape4d_decote import ventes_avec_statut  # noqa: E402
from secteurs import type_fonds_sql  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
CACHE = RACINE / "cache"
DOSSIER = RACINE / "data" / "indice1"
HORIZON = pd.Timedelta(days=round(24 * 30.44))
QUOTITE, DUREE_MOIS, TAUX = 0.70, 84, 0.04     # prêt théorique
MINIMUM = 100


def capital_restant(mois, duree=DUREE_MOIS):
    """Part du capital encore due après `mois` échéances constantes."""
    i = TAUX / 12
    n = np.clip(duree - np.floor(mois), 0, duree)
    return (1 - (1 + i) ** -n) / (1 - (1 + i) ** -duree)


def sirene(sirens):
    con = duckdb.connect()
    con.register("u", pd.DataFrame({"siren": pd.unique(sirens)}))
    return con.sql(f"""SELECT s.siren, s.categorie_juridique LIKE '5%' AS societe, s.date_creation,
                              coalesce({type_fonds_sql("s.code_naf25", "s.code_rev2")}, 'autres') AS type_fonds
                       FROM '{CACHE / "sirene_unites_legales.parquet"}' s JOIN u USING (siren)""").df()


def charger():
    ouv = pd.read_csv(CACHE / "bodacc_ouvertures.csv", dtype={"siren": str},
                      usecols=["siren", "type", "date_jugement"], parse_dates=["date_jugement"])
    suites = pd.read_csv(CACHE / "bodacc_suites.csv", dtype={"siren": str},
                         usecols=["siren", "evenement", "date_evenement"], parse_dates=["date_evenement"])
    typ = {"siren_vendeur": str, "siren_acheteur": str, "departement_bodacc": str}
    toutes = pd.read_csv(CACHE / "bodacc_ventes_toutes.csv", dtype=typ, parse_dates=["date_parution"])
    prix = pd.read_csv(CACHE / "bodacc_ventes.csv", dtype=typ, parse_dates=["date_parution"])
    return ouv[ouv["siren"].notna()], suites[suites["siren"].notna()], toutes, prix


def dossiers(ouv, suites, toutes, prix):
    """Une ligne par liquidation d'une société qui a acheté un seul fonds, à prix connu."""
    liq = debuts_de_liquidation(ouv, suites)
    fin = toutes["date_parution"].max()
    derniere = max(a for a in liq["debut"].dt.year.unique() if pd.Timestamp(a, 12, 31) + HORIZON <= fin)
    liq = liq[liq["debut"].dt.year.between(2015, derniere)].reset_index(drop=True)
    liq["i"] = liq.index

    # Achats de la fenêtre de 7 ans : un seul fonds (vendeur distinct), prix connu
    a = toutes[(toutes["nature"] == "vente") & toutes["siren_acheteur"].notna()
               & (toutes["siren_acheteur"] != toutes["siren_vendeur"])
               & (toutes["siren_vendeur"].notna() | toutes["prix"].notna())]
    a = liq.merge(a[["siren_acheteur", "siren_vendeur", "date_parution", "prix"]],
                  left_on="siren", right_on="siren_acheteur")
    a = a[(a["date_parution"] < a["debut"]) & (a["date_parution"] >= a["debut"] - pd.DateOffset(years=7))]
    a["cle"] = a["siren_vendeur"].fillna(a["prix"].astype(str))
    g = a.groupby("i").agg(nb_fonds=("cle", "nunique"), nb_prix=("prix", "nunique"),
                           prix_achat=("prix", "max"), achat=("date_parution", "min"))
    d = liq.merge(g[(g["nb_fonds"] == 1) & (g["nb_prix"] == 1)], left_on="i", right_index=True)

    # Sans vente publiée entre l'achat et la liquidation
    v = toutes[(toutes["nature"] != "apport") & toutes["siren_vendeur"].notna()]
    v = d[["i", "siren", "achat", "debut"]].merge(
        v[["siren_vendeur", "date_parution"]], left_on="siren", right_on="siren_vendeur")
    avant = v[(v["date_parution"] >= v["achat"]) & (v["date_parution"] < v["debut"])]["i"]
    d = d[~d["i"].isin(avant)]
    apres = v[(v["date_parution"] >= v["debut"]) & (v["date_parution"] <= v["debut"] + HORIZON)]
    d["vendu"] = d["i"].isin(apres["i"])
    p = d[["i", "siren", "debut"]].merge(prix[["siren_vendeur", "date_parution", "prix"]],
                                         left_on="siren", right_on="siren_vendeur")
    p = p[(p["date_parution"] >= p["debut"]) & (p["date_parution"] <= p["debut"] + HORIZON)]
    # Même prix publié deux fois (acheteur non identifié la première fois) = une vente
    p = p.drop_duplicates(["i", "prix"])
    d["prix_vente"] = d["i"].map(p.groupby("i")["prix"].sum())
    plans = d[["i", "siren", "debut"]].merge(suites[suites["evenement"] == "plan_cession"], on="siren")
    plans = plans[plans["date_evenement"].between(plans["debut"] - pd.DateOffset(months=12),
                                                  plans["debut"] + pd.DateOffset(months=24))]
    d["issue"] = np.select([d["prix_vente"].notna(), d["vendu"], d["i"].isin(plans["i"])],
                           ["vendu_prix", "vendu_sans_prix", "plan_sans_annonce"], "aucune_vente")
    d = d.merge(sirene(d["siren"]), on="siren")
    d = d[d["societe"]].copy()
    d["annees"] = (d["debut"] - d["achat"]).dt.days / 365.25
    d["brut"] = d["prix_vente"] / d["prix_achat"]
    d["rapport"] = d["brut"].clip(upper=1)
    return d


def valeurs(d):
    """Rapport par dossier : bas (prix inconnu = 0) et central (prix inconnu = moyenne du type)."""
    bas = d["rapport"].fillna(0)
    moy = d.groupby("type_fonds")["rapport"].transform(lambda x: x.mean() if x.count() >= 30 else np.nan)
    inconnu = d["issue"].isin(["vendu_sans_prix", "plan_sans_annonce"])
    return bas, bas.where(~inconnu, moy.fillna(d["rapport"].mean()))


def acheteurs(ouv, suites, ventes):
    v = ventes
    v = v[v["siren_acheteur"].notna() & (v["siren_acheteur"] != v["siren_vendeur"])
          & v["date_vente"].dt.year.between(2015, 2022)]
    v = v.sort_values("date_parution").drop_duplicates("siren_acheteur")
    v = v.drop(columns=["type_fonds"]).merge(sirene(v["siren_acheteur"]), left_on="siren_acheteur", right_on="siren")
    v = v[v["societe"]]
    o = pd.concat([ouv[["siren", "date_jugement"]],
                   suites.loc[suites["evenement"] == "conversion_liquidation", ["siren", "date_evenement"]]
                   .rename(columns={"date_evenement": "date_jugement"})])
    m = v[["siren_acheteur", "date_vente"]].merge(o, left_on="siren_acheteur", right_on="siren")
    avant = set(m.loc[m["date_jugement"] <= m["date_vente"], "siren_acheteur"])
    dans = set(m.loc[(m["date_jugement"] > m["date_vente"])
                     & (m["date_jugement"] <= m["date_vente"] + pd.DateOffset(months=36)), "siren_acheteur"])
    v = v[~v["siren_acheteur"].isin(avant)].copy()
    v["defaut"] = v["siren_acheteur"].isin(dans)
    v["neuve"] = (v["date_vente"] - pd.to_datetime(v["date_creation"])).dt.days < 365
    return v


def reventes(v, toutes, prix, connues):
    """Acheteurs de 2015-2021 : part ayant revendu hors difficulté en 5 ans, et à quel prix."""
    nb = toutes[toutes["siren_acheteur"].notna() & (toutes["nature"] == "vente")].groupby(
        "siren_acheteur")["siren_vendeur"].nunique()
    v = v[(v["siren_acheteur"].map(nb).fillna(0) <= 1) & (v["annee"] <= 2021)].copy()
    v["date_parution"] = pd.to_datetime(v["date_parution"])
    p = prix[prix["siren_vendeur"].notna() & (prix["siren_vendeur"] != prix["siren_acheteur"])]
    p = p.drop_duplicates("siren_vendeur", keep=False).set_index("siren_vendeur")[
        ["date_parution", "prix", "departement_bodacc", "mention_procedure"]]
    r = v.join(p, on="siren_acheteur", rsuffix="_revente")
    r["revendu"] = ((r["date_parution_revente"] > r["date_parution"])
                    & (r["date_parution_revente"] <= r["date_parution"] + pd.DateOffset(years=5))
                    & (r["departement_bodacc"] == r["departement_bodacc_revente"])
                    & ~r["siren_acheteur"].isin(connues)
                    & (r["mention_procedure_revente"].astype(str) != "True"))
    r["rapport"] = r["prix_revente"] / r["prix"]
    lignes = []
    for proc, g in r.groupby("procedure"):
        z = g[g["revendu"]]
        q = z["rapport"].quantile([.25, .5, .75])
        lignes.append({"achat": "en_procedure" if proc else "hors_procedure", "nb_acheteurs": len(g),
                       "nb_reventes": len(z), "part_revendue_5_ans_pct": round(100 * len(z) / len(g), 1),
                       "prix_achat_median": round(z["prix"].median()), "prix_revente_median": round(z["prix_revente"].median()),
                       "rapport_q1": round(q[.25], 2), "rapport_median": round(q[.5], 2), "rapport_q3": round(q[.75], 2)})
    return pd.DataFrame(lignes)


def marche(ventes):
    """Taille du marché des fonds vendus en procédure (prix publiés), par an."""
    p = ventes[ventes["procedure"]]
    return p.groupby("annee")["prix"].agg(
        nb_ventes="size", prix_median="median", total_meur=lambda x: round(x.sum() / 1e6, 1),
        nb_250k_et_plus=lambda x: (x >= 250_000).sum(), nb_1m_et_plus=lambda x: (x >= 1_000_000).sum(),
        total_hors_1m_meur=lambda x: round(x[x < 1_000_000].sum() / 1e6, 1)).reset_index()


def main():
    ouv, suites, toutes, prix = charger()
    d = dossiers(ouv, suites, toutes, prix)
    d["bas"], d["central"] = valeurs(d)
    lignes = []
    for niveau, groupes in (("ensemble", [("ensemble", d)]), ("type_fonds", list(d.groupby("type_fonds"))),
                            ("generation", list(d.groupby(d["debut"].dt.year)))):
        for nom, g in groupes:
            if len(g) < MINIMUM or nom == "autres":
                continue
            part = g["issue"].value_counts(normalize=True) * 100
            r = g["rapport"].dropna()
            lignes.append({"niveau": niveau, "groupe": nom, "nb_dossiers": len(g),
                           **{f"part_{k}": round(part.get(k, 0), 1) for k in
                              ("vendu_prix", "vendu_sans_prix", "plan_sans_annonce", "aucune_vente")},
                           "prix_achat_median": round(g["prix_achat"].median()),
                           "rapport_median_si_vendu_pct": round(100 * g["brut"].median(), 1) if len(r) >= 30 else None,
                           "rapport_moyen_si_vendu_pct": round(100 * r.mean(), 1) if len(r) >= 30 else None,
                           "valeur_moyenne_basse_pct": round(100 * g["bas"].mean(), 1),
                           "valeur_moyenne_centrale_pct": round(100 * g["central"].mean(), 1)})
    t = pd.DataFrame(lignes)
    t.to_csv(DOSSIER / "valeur_retrouvee.csv", index=False)
    print(t.to_string(index=False))

    d["du"] = QUOTITE * capital_restant(d["annees"] * 12)
    d["tranche"] = np.floor(d["annees"]).clip(0, 6).astype(int)
    lignes = []
    for tr, g in [("ensemble", d)] + list(d.groupby("tranche")):
        ok = g[g["du"] > 0]
        s = ok[ok["rapport"].notna()]
        lignes.append({"annees_apres_achat": tr if tr == "ensemble" else f"{tr}-{tr + 1}", "nb_dossiers": len(ok),
                       "dette_restante_moyenne_pct_prix": round(100 * ok["du"].mean(), 1), "nb_vendus_prix": len(s),
                       "rapport_median_si_vendu_pct": round(100 * s["brut"].median(), 1),
                       "dette_couverte_moyenne_si_vendu_pct": round(100 * (s["rapport"] / s["du"]).clip(upper=1).mean(), 1),
                       "part_dette_entierement_couverte_si_vendu_pct": round(100 * (s["brut"] >= s["du"]).mean(), 1),
                       "dette_couverte_moyenne_tous_pct": round(100 * (ok["central"] / ok["du"]).clip(upper=1).mean(), 1)})
    t = pd.DataFrame(lignes)
    t.to_csv(DOSSIER / "valeur_retrouvee_pret.csv", index=False)
    print(t.to_string(index=False))

    # Trois structures de prêt sur les mêmes dossiers (à dates de défaillance inchangées)
    lignes = []
    for quotite, duree in ((0.70, 84), (0.70, 60), (0.50, 84), (0.50, 60)):
        du = quotite * capital_restant(d["annees"] * 12, duree)
        couvert = np.minimum(d["central"], du)
        lignes.append({"quotite_pct": round(100 * quotite), "duree_ans": duree // 12,
                       "dette_restante_moyenne_pct_prix": round(100 * du.mean(), 1),
                       "couvert_par_la_vente_pct_prix": round(100 * couvert.mean(), 1),
                       "non_couvert_pct_prix": round(100 * (du - couvert).mean(), 1)})
    t = pd.DataFrame(lignes)
    t.to_csv(DOSSIER / "valeur_retrouvee_structures.csv", index=False)
    print(t.to_string(index=False))

    ventes = ventes_avec_statut()
    v = acheteurs(ouv, suites, ventes)
    cle = ["type_fonds", "neuve", "annee"]
    hors = v[~v["procedure"]].groupby(cle)["defaut"].mean().rename("comparable")
    v = v.join(hors, on=cle)
    lignes = []
    for nom, g in [("ensemble", v)] + list(v.groupby("type_fonds")):
        p, h = g[g["procedure"]], g[~g["procedure"]]
        if len(p) < MINIMUM or nom == "autres":
            continue
        lignes.append({"type_fonds": nom, "nb_acheteurs_procedure": len(p), "nb_acheteurs_hors_procedure": len(h),
                       "defaillance_36m_procedure_pct": round(100 * p["defaut"].mean(), 1),
                       "defaillance_36m_hors_procedure_pct": round(100 * h["defaut"].mean(), 1),
                       "defaillance_36m_comparable_pct": round(100 * p["comparable"].mean(), 1)})
    t = pd.DataFrame(lignes)
    t.to_csv(DOSSIER / "acheteurs_procedure.csv", index=False)
    print(t.to_string(index=False))

    t = reventes(v, toutes, prix, set(ouv["siren"]) | set(suites["siren"]))
    t.to_csv(DOSSIER / "acheteurs_revente.csv", index=False)
    print(t.to_string(index=False))
    t = marche(ventes)
    t.to_csv(DOSSIER / "marche_procedure.csv", index=False)
    print(t.to_string(index=False))


if __name__ == "__main__":
    main()
