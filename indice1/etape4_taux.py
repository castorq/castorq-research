"""
Indice 1 — Étape 4 : taux de défaillance par secteur et par département
======================================================================

DÉFINITIONS (en clair)
  Taux de défaillance : sur 100 entreprises actives, combien ont été placées
  en procédure collective (sauvegarde, redressement ou liquidation judiciaire)
  au cours des 12 derniers mois.

  Taux « sociétés » : le même calcul, limité aux sociétés commerciales
  (SARL, SAS, SA…), c'est-à-dire sans les entrepreneurs individuels ni les
  micro-entrepreneurs. Plus proche de ce qui intéresse un prêteur, et moins
  faussé par les micro-entreprises inactives qui restent inscrites.

CALCUL
  - Numérateur : jugements d'ouverture de l'étape 2 (BODACC). Une seule
    ouverture par entreprise sur 12 mois : un redressement suivi d'une
    liquidation 4 mois plus tard reste UNE défaillance.
  - Secteur, département (siège) et forme juridique : pris dans Sirene
    (étape 3), via le SIREN. Jamais dans le texte du BODACC.
  - Dénominateur : entreprises actives au 1er du mois (étape 3), hors
    entreprises en sommeil, hors sièges à l'étranger et hors collectivités
    d'outre-mer (qui ne publient pas au BODACC).
  - Taux mensuel annualisé = ouvertures du mois ÷ actives au 1er du mois × 12.
  - Taux 12 mois = ouvertures des 12 derniers mois ÷ moyenne des actives
    sur ces 12 mois. C'est le taux principal : le taux mensuel est très
    saisonnier (creux d'août, vacations judiciaires).
  - Le dernier mois calculé est « provisoire » : le jour du calcul, environ
    30 % de ses jugements ne sont pas encore parus au BODACC. Ses ouvertures
    (et celles des deux mois précédents dans son cumul 12 mois) sont donc
    corrigées du taux de complétude habituel (voir correction_provisoire.py).
    Les autres mois sont « définitifs » et restent bruts.
  - Secteur × département : publié seulement en 12 mois glissants, et
    masqué si le secteur compte moins de 1 000 entreprises dans le département.

Entrées :  cache/bodacc_ouvertures.csv, cache/sirene_unites_legales.parquet,
           data/indice1/sirene_stock_actif.csv, data/indice1/sirene_stock_grands_secteurs.csv
Sorties :  data/indice1/taux_secteurs.csv
           data/indice1/taux_departements.csv
           data/indice1/taux_secteurs_departements_12m.csv
           data/indice1/taux_grands_secteurs.csv (22 grands secteurs NAF 2025)
           data/indice1/taux_grands_secteurs_departements_12m.csv
           data/indice1/taux_anciennete.csv (par classe d'ancienneté)

Lancement :  python indice1/etape4_taux.py
"""

from datetime import date
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from correction_provisoire import coefficients
from secteurs import FILIERES

RACINE = Path(__file__).resolve().parent.parent
FICHIER_OUVERTURES = RACINE / "cache" / "bodacc_ouvertures.csv"
FICHIER_ENTREPRISES = RACINE / "cache" / "sirene_unites_legales.parquet"
DOSSIER = RACINE / "data" / "indice1"

SEUIL_MASQUAGE = 1000      # entreprises minimum pour publier un secteur × département
DUREE_EPISODE_JOURS = 365  # deux ouvertures à moins d'un an d'écart = un seul épisode
COMPLETUDE = {}            # {mois: taux de complétude}, rempli dans main()

# Territoire couvert : départements de métropole et d'outre-mer (DOM).
# Les collectivités d'outre-mer (Polynésie, Nouvelle-Calédonie, Saint-Pierre-
# et-Miquelon…) ont leur propre droit commercial et ne publient pas au BODACC :
# elles sont exclues du numérateur ET du dénominateur.
# Regroupements de sous-secteurs publiés en plus (secteur, nom, sous-secteurs réunis)
GROUPES = [
    ("hebergement_restauration", "restauration_rapide",
     ["restauration_rapide_fixe", "restauration_mobile"]),
]

CLASSES_AGE = ["1_moins_1_an", "2_1_2_ans", "3_2_3_ans", "4_3_5_ans", "5_5_10_ans",
               "6_10_ans_et_plus"]

DEPARTEMENTS = ([f"{i:02d}" for i in range(1, 96) if i != 20]
                + ["2A", "2B", "971", "972", "973", "974", "976"])


# ---------------------------------------------------------------------------
# 1. Numérateur : ouvertures enrichies avec Sirene
# ---------------------------------------------------------------------------

def un_par_episode(ouvertures: pd.DataFrame) -> pd.DataFrame:
    """Garde la première ouverture de chaque épisode (même SIREN, moins d'un an)."""
    avec = ouvertures[ouvertures["siren"].notna()].sort_values(["siren", "date_jugement"])
    garder = []
    dernier_siren, derniere_date = None, None
    for siren, jour in zip(avec["siren"], avec["date_jugement"]):
        nouveau = (siren != dernier_siren
                   or (jour - derniere_date).days > DUREE_EPISODE_JOURS)
        garder.append(nouveau)
        if nouveau:
            dernier_siren, derniere_date = siren, jour
    retenues = avec[np.array(garder)]
    sans = ouvertures[ouvertures["siren"].isna()]
    print(f"   épisodes : {len(avec) - len(retenues)} ouvertures répétées retirées")
    return pd.concat([retenues, sans], ignore_index=True)


def charger_ouvertures() -> pd.DataFrame:
    ouv = pd.read_csv(FICHIER_OUVERTURES, dtype={"siren": str, "departement_bodacc": str},
                      parse_dates=["date_jugement"])
    ouv = un_par_episode(ouv)

    sirene = duckdb.sql(f"""
        SELECT siren, secteur, sous_secteur, departement, grand_secteur, date_creation,
               CASE WHEN categorie_juridique = '1000' THEN 'entreprise_individuelle'
                    WHEN categorie_juridique LIKE '5%' THEN 'societe_commerciale'
                    ELSE 'autre' END AS forme
        FROM '{FICHIER_ENTREPRISES}'
        WHERE siren IN (SELECT siren FROM ouv WHERE siren IS NOT NULL)
    """).df()
    ouv = ouv.merge(sirene, on="siren", how="left")

    # Entreprise introuvable dans Sirene (ou sans SIREN) : secteur inconnu,
    # département de l'annonce BODACC. Comptée dans les totaux « ensemble ».
    ouv["departement"] = ouv["departement"].fillna(ouv["departement_bodacc"])
    ouv["secteur"] = ouv["secteur"].fillna("autres_secteurs")
    ouv["sous_secteur"] = ouv["sous_secteur"].fillna("autres")
    ouv["forme"] = ouv["forme"].fillna("autre")
    ouv["grand_secteur"] = ouv["grand_secteur"].fillna("inconnu")
    # Ancienneté au jour du jugement (mêmes classes qu'à l'étape 3)
    mois_age = ((ouv["date_jugement"] - pd.to_datetime(ouv["date_creation"])).dt.days / 30.4375)
    ouv["anciennete"] = pd.cut(mois_age, [-1e9, 12, 24, 36, 60, 120, 1e9], right=False,
                               labels=CLASSES_AGE).astype(str).replace("nan", "inconnue")
    ouv["rj_lj"] = ouv["type"].isin(["redressement", "liquidation"]).astype(int)
    ouv["mois"] = ouv["date_jugement"].dt.strftime("%Y-%m")
    return ouv[ouv["departement"].isin(DEPARTEMENTS)]


# ---------------------------------------------------------------------------
# 2. Calcul des taux
# ---------------------------------------------------------------------------

def taux(ouv: pd.DataFrame, stock: pd.DataFrame, cles: list) -> pd.DataFrame:
    """Calcule les taux pour un découpage donné (cles = colonnes de regroupement)."""
    num = (ouv.groupby(["mois"] + cles)
           .agg(nb_ouvertures=("type", "size"), nb_rj_lj=("rj_lj", "sum")).reset_index())
    den = stock.groupby(["mois"] + cles)["nb_actives_debut_mois"].sum().reset_index()
    t = den.merge(num, on=["mois"] + cles, how="left").fillna(
        {"nb_ouvertures": 0, "nb_rj_lj": 0})
    t = t[t["mois"].isin(sorted(ouv["mois"].unique()))].sort_values(cles + ["mois"])

    t["taux_mensuel_annualise"] = t["nb_ouvertures"] / t["nb_actives_debut_mois"] * 12 * 100

    # 12 mois glissants, calculés groupe par groupe
    groupe = t.groupby(cles, sort=False) if cles else t.groupby(lambda _: 0)
    somme12 = groupe["nb_ouvertures"].transform(lambda x: x.rolling(12).sum())
    somme12_rjlj = groupe["nb_rj_lj"].transform(lambda x: x.rolling(12).sum())
    stock12 = groupe["nb_actives_debut_mois"].transform(lambda x: x.rolling(12).mean())
    t["nb_ouvertures_12m"] = somme12
    t["stock_moyen_12m"] = stock12.round(0)
    t["taux_12m"] = somme12 / stock12 * 100
    t["taux_12m_rj_lj"] = somme12_rjlj / stock12 * 100

    # Mois provisoire : ouvertures corrigées du retard de publication
    # (divisées par le taux de complétude habituel des 3 derniers mois)
    if COMPLETUDE:
        dernier = max(COMPLETUDE)
        poids = 1 / t["mois"].map(COMPLETUDE).fillna(1.0)
        corr = t.assign(n=t["nb_ouvertures"] * poids, r=t["nb_rj_lj"] * poids)
        g2 = corr.groupby(cles, sort=False) if cles else corr.groupby(lambda _: 0)
        somme12_c = g2["n"].transform(lambda x: x.rolling(12).sum())
        somme12_rjlj_c = g2["r"].transform(lambda x: x.rolling(12).sum())
        p = t["mois"] == dernier
        t.loc[p, "nb_ouvertures"] = corr.loc[p, "n"].round(0)
        t.loc[p, "nb_rj_lj"] = corr.loc[p, "r"].round(0)
        t.loc[p, "taux_mensuel_annualise"] = corr.loc[p, "n"] / t.loc[p, "nb_actives_debut_mois"] * 12 * 100
        t.loc[p, "nb_ouvertures_12m"] = somme12_c[p].round(0)
        t.loc[p, "taux_12m"] = somme12_c[p] / stock12[p] * 100
        t.loc[p, "taux_12m_rj_lj"] = somme12_rjlj_c[p] / stock12[p] * 100
    return t


def ajouter_statut(t: pd.DataFrame) -> pd.DataFrame:
    dernier = t["mois"].max()
    t["statut"] = np.where(t["mois"] == dernier, "provisoire", "definitif")
    for col in ["taux_mensuel_annualise", "taux_12m", "taux_12m_rj_lj"]:
        t[col] = t[col].round(3)
    return t


def pour_les_deux_perimetres(ouv, stock, cles):
    """Renvoie les taux « toutes entreprises » et « sociétés » empilés."""
    toutes = taux(ouv, stock, cles).assign(perimetre="toutes_entreprises")
    soc = taux(ouv[ouv["forme"] == "societe_commerciale"],
               stock[stock["forme"] == "societe_commerciale"], cles
               ).assign(perimetre="societes_commerciales")
    return pd.concat([toutes, soc], ignore_index=True)


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def main():
    print("1. Ouvertures BODACC enrichies avec Sirene")
    ouv = charger_ouvertures()

    stock = pd.read_csv(DOSSIER / "sirene_stock_actif.csv", dtype={"departement": str})
    stock = stock[stock["departement"].isin(DEPARTEMENTS)]
    stock["secteur"] = stock["secteur"].replace("autres", "autres_secteurs")

    # Ne garder que les mois complets de jugements (comme l'étape 2)
    mois_courant = date.today().strftime("%Y-%m")
    ouv = ouv[ouv["mois"] < mois_courant]

    # Taux de complétude du mois provisoire et des deux précédents
    COMPLETUDE.update(coefficients(ouv["mois"].max()))
    print("   complétude utilisée pour la correction du provisoire : "
          + ", ".join(f"{m} {c:.0%}" for m, c in sorted(COMPLETUDE.items())))

    print("2. Taux par secteur et sous-secteur (France)")
    par_secteur = pour_les_deux_perimetres(ouv, stock, ["secteur"]).assign(sous_secteur="total")
    par_sous = pour_les_deux_perimetres(ouv, stock, ["secteur", "sous_secteur"])
    # Un sous-secteur identique à son secteur n'apporte rien : on ne le répète pas
    nb_sous = stock.groupby("secteur")["sous_secteur"].nunique()
    par_sous = par_sous[par_sous["secteur"].map(nb_sous) > 1]
    # Les coiffeurs cessés n'ont pas de code NAF 2025 et ne peuvent pas être
    # répartis salon / hors salon : ils restent dans le total coiffure, mais
    # cette ligne technique n'est pas publiée. Conséquence : les taux salon et
    # hors salon sont légèrement sous-estimés (environ 4 % des ouvertures).
    par_sous = par_sous[par_sous["sous_secteur"] != "coiffure_non_ventile"]
    # Regroupements (ex. restauration rapide = fixe + mobile)
    for secteur, nom, membres in GROUPES:
        o = ouv[ouv["sous_secteur"].isin(membres)].assign(sous_secteur=nom)
        st = stock[stock["sous_secteur"].isin(membres)].assign(sous_secteur=nom)
        par_sous = pd.concat([par_sous, pour_les_deux_perimetres(o, st, ["secteur", "sous_secteur"])],
                             ignore_index=True)
    # Filières transversales (ex. filière médias) : sous-secteurs pris dans plusieurs
    # familles, calculés en plus ; secteur = nom de la filière, sous-secteur = total
    par_filiere = pd.concat(
        [pour_les_deux_perimetres(ouv[ouv["sous_secteur"].isin(m)].assign(secteur=f, sous_secteur="total"),
                                  stock[stock["sous_secteur"].isin(m)].assign(secteur=f, sous_secteur="total"),
                                  ["secteur", "sous_secteur"])
         for f, m in FILIERES.items()], ignore_index=True)
    par_sous = pd.concat([par_sous, par_filiere], ignore_index=True)
    ensemble = pour_les_deux_perimetres(ouv, stock, []).assign(secteur="ensemble",
                                                               sous_secteur="total")
    secteurs = ajouter_statut(pd.concat([ensemble, par_secteur, par_sous], ignore_index=True))
    colonnes = ["mois", "secteur", "sous_secteur", "perimetre", "nb_ouvertures", "nb_rj_lj",
                "nb_actives_debut_mois", "taux_mensuel_annualise", "nb_ouvertures_12m",
                "stock_moyen_12m", "taux_12m", "taux_12m_rj_lj", "statut"]
    secteurs[colonnes].to_csv(DOSSIER / "taux_secteurs.csv", index=False)

    print("3. Taux par département (tous secteurs)")
    deps = ajouter_statut(pour_les_deux_perimetres(ouv, stock, ["departement"]))
    deps[["mois", "departement"] + colonnes[3:]].to_csv(
        DOSSIER / "taux_departements.csv", index=False)

    print("4. Taux secteur × département (12 mois glissants, avec masquage)")
    croise = ajouter_statut(pour_les_deux_perimetres(
        ouv[ouv["secteur"] != "autres_secteurs"], stock[stock["secteur"] != "autres_secteurs"],
        ["departement", "secteur"]))
    # Filières × département (même règle de masquage)
    for f, m in FILIERES.items():
        croise = pd.concat([croise, ajouter_statut(pour_les_deux_perimetres(
            ouv[ouv["sous_secteur"].isin(m)].assign(secteur=f),
            stock[stock["sous_secteur"].isin(m)].assign(secteur=f),
            ["departement", "secteur"]))], ignore_index=True)
    croise = croise.dropna(subset=["taux_12m"])
    trop_petit = croise["stock_moyen_12m"] < SEUIL_MASQUAGE
    croise["masque"] = trop_petit
    croise.loc[trop_petit, ["nb_ouvertures_12m", "taux_12m", "taux_12m_rj_lj"]] = np.nan
    croise[["mois", "departement", "secteur", "perimetre", "stock_moyen_12m",
            "nb_ouvertures_12m", "taux_12m", "taux_12m_rj_lj", "masque", "statut"]].to_csv(
        DOSSIER / "taux_secteurs_departements_12m.csv", index=False)

    print("5. Taux par grand secteur (22 sections NAF 2025), France et départements")
    stock_g = pd.read_csv(DOSSIER / "sirene_stock_grands_secteurs.csv", dtype={"departement": str})
    stock_g = stock_g[stock_g["departement"].isin(DEPARTEMENTS)]
    grands = ajouter_statut(pour_les_deux_perimetres(ouv, stock_g, ["grand_secteur"]))
    grands[["mois", "grand_secteur"] + colonnes[3:]].to_csv(
        DOSSIER / "taux_grands_secteurs.csv", index=False)
    g_dep = ajouter_statut(pour_les_deux_perimetres(ouv, stock_g, ["departement", "grand_secteur"]))
    g_dep = g_dep.dropna(subset=["taux_12m"])
    petit = g_dep["stock_moyen_12m"] < SEUIL_MASQUAGE
    g_dep["masque"] = petit
    g_dep.loc[petit, ["taux_12m", "taux_12m_rj_lj"]] = np.nan   # le nombre reste publié
    g_dep[["mois", "departement", "grand_secteur", "perimetre", "stock_moyen_12m",
           "nb_ouvertures_12m", "taux_12m", "taux_12m_rj_lj", "masque", "statut"]].to_csv(
        DOSSIER / "taux_grands_secteurs_departements_12m.csv", index=False)

    print("6. Taux par ancienneté de l'entreprise (France, ensemble et secteurs suivis)")
    stock_a = pd.read_csv(DOSSIER / "sirene_stock_anciennete.csv")
    stock_a["secteur"] = stock_a["secteur"].replace("autres", "autres_secteurs")
    o = ouv[ouv["anciennete"] != "inconnue"]
    sa = stock_a[stock_a["anciennete"] != "inconnue"]
    age_ens = pour_les_deux_perimetres(o, sa, ["anciennete"]).assign(secteur="ensemble")
    age_sect = pour_les_deux_perimetres(o, sa, ["secteur", "anciennete"])
    ages = ajouter_statut(pd.concat([age_ens, age_sect], ignore_index=True))
    ages[["mois", "secteur", "anciennete"] + colonnes[3:]].to_csv(
        DOSSIER / "taux_anciennete.csv", index=False)

    # Résumé lisible : dernier mois définitif
    dernier_def = secteurs.loc[secteurs["statut"] == "definitif", "mois"].max()
    vue = secteurs[(secteurs["mois"] == dernier_def)]
    vue = vue.pivot_table(index=["secteur", "sous_secteur"], columns="perimetre",
                          values="taux_12m")
    print(f"\nTaux de défaillance 12 mois à fin {dernier_def} (en % des entreprises actives) :")
    print(vue.round(2).to_string())
    print(f"\nCases secteur × département masquées : {int(trop_petit.sum())} sur {len(croise)}")


if __name__ == "__main__":
    main()
