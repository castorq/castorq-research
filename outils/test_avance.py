"""
Test de l'avantage (principe 7) — l'indice 1 précède-t-il la Banque de France ?
==============================================================================

Deux questions, testées sur l'historique BODACC depuis 2015 :

A. AVANCE DE PUBLICATION
   La Banque de France publie le mois M vers le 4-9 du mois M+2.
   CastorQ publie le mois M en provisoire le 3 du mois M+1, avec les annonces
   parues jusqu'au 2. On reconstitue, pour chaque mois passé, ce que CastorQ
   aurait publié ce jour-là (seules les annonces déjà parues comptent), et on le
   compare au chiffre définitif :
     - écart sur le cumul 12 mois (redressements + liquidations) ;
     - le provisoire donne-t-il le bon sens d'évolution (hausse ou baisse sur un
       mois, et sur un an) ?
   Deux versions : brute, et corrigée du retard de publication habituel
   (chaque mois incomplet est rehaussé du taux de complétude médian observé
   sur les 24 mois précédents, donc sans regarder le futur).

B. VRAIE AVANCE STATISTIQUE
   Une sous-série (sauvegardes, sociétés commerciales, un secteur…) annonce-t-elle
   l'évolution du total 6 mois plus tard, mieux que le total lui-même ?
   Corrélation entre la variation passée (6 mois) du glissement annuel de la
   sous-série et la variation future (6 mois) du glissement annuel du total.
   Les périodes touchées par le Covid (jugements gelés en 2020-2021) sont exclues.

Sorties : data/indice1/test_avance/*.csv (agrégats uniquement).
Lancement : python outils/test_avance.py
"""

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
CACHE = RACINE / "cache"
SORTIE = RACINE / "data" / "indice1" / "test_avance"
DERNIER_MOIS_STABLE = "2026-09"      # mois dont les annonces sont toutes parues
COVID = (pd.Period("2020-03", "M"), pd.Period("2022-12", "M"))


def charger():
    d = pd.read_csv(CACHE / "bodacc_ouvertures.csv", dtype={"siren": str},
                    usecols=["siren", "type", "date_jugement", "date_parution"],
                    parse_dates=["date_jugement", "date_parution"])
    d = d[d["date_jugement"] >= "2015-01-01"].copy()
    d["mois"] = d["date_jugement"].dt.to_period("M")
    return d


# ---------------------------------------------------------------------------
# A. Avance de publication
# ---------------------------------------------------------------------------
def vintages(d):
    """Pour chaque mois M : cumul 12 mois RJ+LJ tel que connu le 3 de M+1 (provisoire),
    le 3 de M+2 (définitif CastorQ) et aujourd'hui (final)."""
    rjlj = d[d["type"].isin(["redressement", "liquidation"])]
    final = rjlj.groupby("mois").size()
    lignes = []
    mois_liste = pd.period_range("2016-01", DERNIER_MOIS_STABLE, freq="M")
    for m in mois_liste:
        for nom, decalage in (("provisoire", 1), ("definitif", 2)):
            coupure = (m + decalage).to_timestamp() + pd.Timedelta(days=2)   # le 3 à 0 h
            connu = rjlj[rjlj["date_parution"] < coupure]
            par_mois = connu[connu["mois"] > m - 12].groupby("mois").size()
            par_mois = par_mois[par_mois.index <= m]
            lignes.append({"mois": m, "version": nom, "coupure": coupure.date(),
                           **{f"m{k}": int(par_mois.get(m - k, 0)) for k in range(12)}})
    v = pd.DataFrame(lignes)
    v["final_12m"] = v["mois"].map(lambda m: int(final.loc[m - 11:m].sum()))
    v["final_mois"] = v["mois"].map(lambda m: int(final.get(m, 0)))
    v["brut_12m"] = v[[f"m{k}" for k in range(12)]].sum(axis=1)

    # Correction : taux de complétude médian du mois M (et M-1, M-2) à la coupure,
    # mesuré sur les 24 mois précédents déjà complets — aucune information future.
    for nom in ("provisoire", "definitif"):
        sel = v["version"] == nom
        sous = v[sel].set_index("mois")
        corrige = []
        for m, r in sous.iterrows():
            passes = [p for p in sous.index if m - 27 <= p <= m - 3]
            total = 0.0
            for k in range(12):
                if k <= 2 and passes:
                    taux = np.median([sous.loc[p, f"m{k}"] / max(final.get(p - k, 1), 1) for p in passes])
                    total += r[f"m{k}"] / taux if taux > 0 else r[f"m{k}"]
                else:
                    total += r[f"m{k}"]
            corrige.append(total)
        v.loc[sel, "corrige_12m"] = corrige
    v["completude_mois"] = v["m0"] / v["final_mois"]
    return v


def evaluer(v):
    res = []
    for nom in ("provisoire", "definitif"):
        s = v[v["version"] == nom].set_index("mois").sort_index()
        f = s["final_12m"]
        for variante in ("brut_12m", "corrige_12m"):
            x = s[variante]
            ecart = 100 * (x / f - 1)
            # Sens de l'évolution sur un mois : provisoire du mois M comparé au chiffre
            # définitif du mois M-1 (connu à la même date), contre la réalité finale.
            dm_est = x - f.shift(1)
            dm_vrai = f - f.shift(1)
            ga_est = x / f.shift(12) - 1
            ga_vrai = f / f.shift(12) - 1
            hors_covid = [not (COVID[0] <= m <= COVID[1] + 12) for m in s.index]
            ok = pd.Series(hors_covid, index=s.index) & dm_vrai.notna() & ga_vrai.notna()
            grands = ok & (dm_vrai.abs() / f > 0.005)    # mouvements de plus de 0,5 %
            res.append({
                "version": nom, "calcul": variante.replace("_12m", ""),
                "nb_mois": int(ok.sum()),
                "ecart_moyen_pct": round(float(ecart[ok].mean()), 2),
                "ecart_absolu_moyen_pct": round(float(ecart[ok].abs().mean()), 2),
                "ecart_max_pct": round(float(ecart[ok].abs().max()), 2),
                "bon_sens_sur_1_mois_pct": round(100 * float((np.sign(dm_est) == np.sign(dm_vrai))[ok].mean()), 1),
                "bon_sens_mouvements_sup_0_5pct": round(100 * float((np.sign(dm_est) == np.sign(dm_vrai))[grands].mean()), 1),
                "nb_mouvements_sup_0_5pct": int(grands.sum()),
                "bon_sens_sur_1_an_pct": round(100 * float((np.sign(ga_est) == np.sign(ga_vrai))[ok].mean()), 1),
                "erreur_glissement_annuel_pts": round(float((100 * (ga_est - ga_vrai)).abs()[ok].mean()), 2),
            })
    return pd.DataFrame(res)


# ---------------------------------------------------------------------------
# B. Avance statistique des sous-séries
# ---------------------------------------------------------------------------
def sous_series(d):
    utiles = pd.DataFrame({"siren": d["siren"].dropna().unique()})   # lecture limitée (mémoire)
    sirene = duckdb.sql(f"""SELECT s.siren, s.categorie_juridique, s.grand_secteur
                            FROM '{CACHE / "sirene_unites_legales.parquet"}' s
                            JOIN utiles u ON u.siren = s.siren""").df().set_index("siren")
    d = d.join(sirene, on="siren")
    fin = pd.Period(DERNIER_MOIS_STABLE, "M")
    d = d[d["mois"] <= fin]
    rjlj = d["type"].isin(["redressement", "liquidation"])
    series = {
        "total (RJ+LJ)": d[rjlj],
        "sauvegardes": d[d["type"] == "sauvegarde"],
        "redressements": d[d["type"] == "redressement"],
        "sociétés commerciales": d[rjlj & d["categorie_juridique"].astype(str).str.startswith("5")],
        "hébergement-restauration": d[rjlj & (d["grand_secteur"] == "I")],
        "construction": d[rjlj & (d["grand_secteur"] == "F")],
        "commerce": d[rjlj & (d["grand_secteur"] == "G")],
        "industrie": d[rjlj & (d["grand_secteur"] == "C")],
        "services aux entreprises": d[rjlj & d["grand_secteur"].isin(["N", "O"])],
    }
    idx = pd.period_range("2015-01", fin, freq="M")
    ga = {}
    for nom, s in series.items():
        cumul = s.groupby("mois").size().reindex(idx, fill_value=0).rolling(12).sum()
        ga[nom] = 100 * (cumul / cumul.shift(12) - 1)
    ga = pd.DataFrame(ga)

    h = 6
    y_futur = ga["total (RJ+LJ)"].shift(-h) - ga["total (RJ+LJ)"]
    # Exclure toute date dont la fenêtre (passé 6 mois + glissement annuel 24 mois
    # + futur 6 mois) touche la période Covid
    garder = [not (COVID[0] - h <= t + 0 and t - (h + 23) <= COVID[1]) for t in ga.index]
    garder = pd.Series(garder, index=ga.index) & y_futur.notna()
    lignes = []
    for nom in ga.columns:
        x_passe = ga[nom] - ga[nom].shift(h)
        ok = garder & x_passe.notna()
        lignes.append({"sous_serie": nom, "nb_mois": int(ok.sum()),
                       "correlation_avec_total_6_mois_plus_tard": round(float(x_passe[ok].corr(y_futur[ok])), 2),
                       "bon_sens_pct": round(100 * float((np.sign(x_passe[ok]) == np.sign(y_futur[ok])).mean()), 1)})
    return pd.DataFrame(lignes), ga


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    d = charger()
    v = vintages(d)
    ev = evaluer(v)
    completude = (v[v["version"] == "provisoire"].assign(annee=lambda t: t["mois"].dt.year)
                  .groupby("annee")["completude_mois"].median().round(3))
    b, ga = sous_series(d)
    ev.to_csv(SORTIE / "avance_publication.csv", index=False)
    b.to_csv(SORTIE / "avance_sous_series.csv", index=False)
    completude.to_csv(SORTIE / "completude_mois_provisoire.csv")
    print("A. Avance de publication\n", ev.to_string(index=False))
    print("\nComplétude du mois provisoire le 3 de M+1 (médiane par année)\n", completude.to_string())
    print("\nB. Sous-séries : variation 6 mois passés vs total 6 mois plus tard\n", b.to_string(index=False))


if __name__ == "__main__":
    main()
