"""
Indice 1 — Étape 4 sexies : défaillances pondérées par les effectifs (V1.8)
==========================================================================

Le taux en nombre compte une boulangerie de 3 salariés comme une usine de 400.
Ce script mesure, en plus, la part des EMPLOIS des entreprises actives qui se
trouvent dans une entreprise entrée en procédure collective sur 12 mois.

Méthode
-------
- Effectif : tranche d'effectif salarié de l'unité légale dans Sirene
  (déclarations sociales ; l'année est en général N-2, donc l'effectif AVANT les
  difficultés : on mesure les emplois exposés, pas les salariés présents le jour
  du jugement). Les unités « non employeuses ou effectif inconnu » (NN) et
  « 0 salarié » comptent zéro.
- Chiffre principal : milieu de tranche. Plancher : bas de tranche.
  Recoupement : sur 12 mois à fin octobre 2026, 213 000 (plancher) à 312 000
  (milieu) emplois ; Altares publie 267 200 emplois menacés pour 2025.
- Numérateur : salariés des entreprises défaillantes (une ouverture par épisode,
  comme le taux en nombre), cumulés sur 12 mois. Dénominateur : salariés des
  entreprises actives, en moyenne sur les mêmes 12 mois.
- Concentration : nombre de défaillances d'entreprises de 50 salariés et plus,
  et leur part en nombre et en emplois.
- Le dernier mois (provisoire) n'est pas corrigé du retard de publication :
  le site n'affiche que le dernier mois définitif.

Banque de France : la série « poids des défaillances en termes d'encours de
crédit » est CITÉE, jamais recalculée (fichier bdf_encours.json, étape 8).

Entrées :  cache/bodacc_ouvertures.csv, cache/sirene_unites_legales.parquet,
           data/indice1/sirene_stock_actif.csv, sirene_stock_grands_secteurs.csv
Sorties :  data/indice1/taux_effectifs.csv
           data/indice1/concentration_effectifs.csv
Lancement : python indice1/etape4f_effectifs.py
"""

from datetime import date

import duckdb
import pandas as pd

import etape4_taux as E          # mêmes ouvertures, même règle d'épisode
from secteurs import FILIERES

DOSSIER = E.DOSSIER
SEUIL_GRANDE = 50                # salariés (bas de tranche) : « grande défaillance »


def ouvertures_avec_effectifs():
    ouv = E.charger_ouvertures()
    ouv = ouv[ouv["mois"] < date.today().strftime("%Y-%m")]
    eff = duckdb.sql(f"""
        SELECT siren, salaries_bas, salaries_milieu FROM '{E.FICHIER_ENTREPRISES}'
        WHERE siren IN (SELECT siren FROM ouv WHERE siren IS NOT NULL)""").df()
    ouv = ouv.merge(eff, on="siren", how="left")
    ouv[["salaries_bas", "salaries_milieu"]] = ouv[["salaries_bas", "salaries_milieu"]].fillna(0)
    return ouv


def taux_emplois(ouv, stock, cles):
    """Taux 12 mois en emplois (milieu et plancher) pour un découpage."""
    num = (ouv.groupby(["mois"] + cles)
           .agg(nb_ouvertures=("siren", "size"), emplois_milieu=("salaries_milieu", "sum"),
                emplois_bas=("salaries_bas", "sum")).reset_index())
    den = stock.groupby(["mois"] + cles)[["salaries_milieu", "salaries_bas"]].sum().reset_index()
    t = den.merge(num, on=["mois"] + cles, how="left").fillna(
        {"nb_ouvertures": 0, "emplois_milieu": 0, "emplois_bas": 0})
    t = t[t["mois"].isin(sorted(ouv["mois"].unique()))].sort_values(cles + ["mois"])
    g = t.groupby(cles, sort=False) if cles else t.groupby(lambda _: 0)
    roule = lambda col, f: g[col].transform(lambda x: getattr(x.rolling(12), f)())  # noqa: E731
    t["nb_ouvertures_12m"] = roule("nb_ouvertures", "sum")
    t["emplois_12m"] = roule("emplois_milieu", "sum").round(0)
    t["emplois_bas_12m"] = roule("emplois_bas", "sum").round(0)
    t["salaries_moyen_12m"] = roule("salaries_milieu", "mean").round(0)
    t["taux_emplois_12m"] = t["emplois_12m"] / t["salaries_moyen_12m"] * 100
    t["taux_emplois_bas_12m"] = t["emplois_bas_12m"] / roule("salaries_bas", "mean") * 100
    return t


def les_deux(ouv, stock, cles):
    toutes = taux_emplois(ouv, stock, cles).assign(perimetre="toutes_entreprises")
    soc = taux_emplois(ouv[ouv["forme"] == "societe_commerciale"],
                       stock[stock["forme"] == "societe_commerciale"], cles
                       ).assign(perimetre="societes_commerciales")
    return pd.concat([toutes, soc], ignore_index=True)


def concentration(ouv):
    """Défaillances de 50 salariés et plus : nombre et parts, sur 12 mois."""
    lignes = []
    for perimetre, o in (("toutes_entreprises", ouv),
                         ("societes_commerciales", ouv[ouv["forme"] == "societe_commerciale"])):
        o = o.assign(grande=o["salaries_bas"] >= SEUIL_GRANDE)
        m = (o.groupby("mois").agg(
                nb=("siren", "size"), emplois=("salaries_milieu", "sum"),
                nb_grandes=("grande", "sum"),
                emplois_grandes=("salaries_milieu", lambda s: s[o.loc[s.index, "grande"]].sum()))
             .sort_index())
        r = m.rolling(12).sum()
        r["part_nombre_grandes"] = r["nb_grandes"] / r["nb"] * 100
        r["part_emplois_grandes"] = r["emplois_grandes"] / r["emplois"] * 100
        lignes.append(r.dropna().reset_index().assign(perimetre=perimetre))
    c = pd.concat(lignes, ignore_index=True).rename(columns={
        "nb": "nb_ouvertures_12m", "emplois": "emplois_12m",
        "nb_grandes": "nb_grandes_12m", "emplois_grandes": "emplois_grandes_12m"})
    return c


def main():
    print("1. Ouvertures avec la tranche d'effectif Sirene")
    ouv = ouvertures_avec_effectifs()
    stock = pd.read_csv(DOSSIER / "sirene_stock_actif.csv", dtype={"departement": str})
    stock = stock[stock["departement"].isin(E.DEPARTEMENTS)]
    stock["secteur"] = stock["secteur"].replace("autres", "autres_secteurs")
    stock_g = pd.read_csv(DOSSIER / "sirene_stock_grands_secteurs.csv", dtype={"departement": str})
    stock_g = stock_g[stock_g["departement"].isin(E.DEPARTEMENTS)]
    if "salaries_milieu" not in stock.columns:
        raise SystemExit("Stock sans effectifs : relancer etape3_sirene.py (V1.8)")

    print("2. Taux en emplois : ensemble, secteurs suivis, filières, grands secteurs")
    morceaux = [les_deux(ouv, stock, []).assign(niveau="ensemble", groupe="ensemble"),
                les_deux(ouv, stock, ["secteur"]).rename(columns={"secteur": "groupe"})
                .assign(niveau="secteur"),
                les_deux(ouv, stock, ["secteur", "sous_secteur"])
                .assign(groupe=lambda d: d["secteur"] + "/" + d["sous_secteur"], niveau="sous_secteur")
                .drop(columns=["secteur", "sous_secteur"]),
                les_deux(ouv, stock_g, ["grand_secteur"]).rename(columns={"grand_secteur": "groupe"})
                .assign(niveau="grand_secteur")]
    for secteur, nom, membres in E.GROUPES:       # ex. restauration rapide = fixe + mobile
        morceaux.append(les_deux(ouv[ouv["sous_secteur"].isin(membres)],
                                 stock[stock["sous_secteur"].isin(membres)], [])
                        .assign(niveau="sous_secteur", groupe=f"{secteur}/{nom}"))
    for f, membres in FILIERES.items():
        morceaux.append(les_deux(ouv[ouv["sous_secteur"].isin(membres)],
                                 stock[stock["sous_secteur"].isin(membres)], [])
                        .assign(niveau="secteur", groupe=f))
    t = pd.concat(morceaux, ignore_index=True)
    dernier = t["mois"].max()
    t["statut"] = (t["mois"] == dernier).map({True: "provisoire", False: "definitif"})
    colonnes = ["mois", "niveau", "groupe", "perimetre", "nb_ouvertures_12m", "emplois_12m",
                "emplois_bas_12m", "salaries_moyen_12m", "taux_emplois_12m",
                "taux_emplois_bas_12m", "statut"]
    t = t.dropna(subset=["taux_emplois_12m"])[colonnes]
    t.to_csv(DOSSIER / "taux_effectifs.csv", index=False)

    print("3. Concentration (défaillances de 50 salariés et plus)")
    c = concentration(ouv)
    c.to_csv(DOSSIER / "concentration_effectifs.csv", index=False)

    # Résumé lisible
    d = sorted(t["mois"].unique())[-2]
    v = t[(t["mois"] == d) & (t["niveau"] == "ensemble")]
    for _, r in v.iterrows():
        print(f"   {d} {r['perimetre']:22s} : {r['emplois_12m']:>9,.0f} emplois touchés "
              f"(plancher {r['emplois_bas_12m']:,.0f}) sur {r['salaries_moyen_12m']:,.0f} "
              f"= {r['taux_emplois_12m']:.2f} % (plancher {r['taux_emplois_bas_12m']:.2f} %)")
    for _, r in c[c["mois"] == d].iterrows():
        print(f"   {d} {r['perimetre']:22s} : {r['nb_grandes_12m']:.0f} défaillances de 50 salariés "
              f"et plus = {r['part_nombre_grandes']:.1f} % en nombre, "
              f"{r['part_emplois_grandes']:.1f} % des emplois")


if __name__ == "__main__":
    main()
