"""
Série de diffusion IPCH — étape 2 : secteurs et paniers
=======================================================

1. Prix des secteurs suivis : variation sur 12 mois de chaque poste,
   et écart en points avec l'inflation d'ensemble du même pays.
2. Paniers thématiques : indice chaîné, calculé comme Eurostat calcule l'IPCH.

Méthode des paniers (indice de Laspeyres chaîné chaque année) :
  - pour l'année A, on prend les poids officiels d'Eurostat de l'année A ;
  - chaque poste est rapporté à son niveau de décembre A-1 (mois de chaînage) ;
  - le panier du mois m = somme(poids × indice du poste en m / indice en
    décembre A-1) / somme des poids des postes disponibles ;
  - on enchaîne les années, puis on ramène l'indice à 2025 = 100 ;
  - si les postes publiés représentent moins de 80 % du poids du panier
    dans un pays et une année, le panier n'est pas calculé (case vide) ;
    la chaîne repart ensuite de 100 l'année suivante ;
  - l'indice n'est ramené à 2025 = 100 que si 2025 est complète.

Sorties dans data/ipch/ : secteurs.csv, paniers_indices.csv, paniers_couverture.csv

Lancement : python ipch/etape2_paniers.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402

DONNEES = Path(__file__).resolve().parents[1] / "data" / "ipch"


def variation_12m(serie: pd.Series) -> pd.Series:
    """Variation sur 12 mois en %, à partir d'un indice mensuel indexé par mois."""
    serie = serie.sort_index()
    mois = pd.PeriodIndex(serie.index, freq="M")
    s = pd.Series(serie.values, index=mois)
    precedent = s.reindex(mois - 12).values.astype(float)
    precedent[precedent <= 0] = np.nan          # indice nul ou absent : pas de calcul
    with np.errstate(invalid="ignore"):
        return pd.Series((s.values / precedent - 1) * 100, index=serie.index)


def indice_panier(indices: pd.DataFrame, poids: pd.DataFrame, zone: str, postes: list[str]):
    """Indice chaîné d'un panier pour une zone. Renvoie (indice, couverture par année)."""
    tab = indices[(indices.zone == zone) & (indices.poste.isin(postes))] \
        .pivot(index="mois", columns="poste", values="indice").sort_index()
    if tab.empty:
        return pd.Series(dtype=float), {}
    p = poids[(poids.zone == zone) & (poids.poste.isin(postes))] \
        .pivot(index="annee", columns="poste", values="poids_pour_mille")
    niveau = {}            # mois -> niveau chaîné
    couverture = {}
    base = 100.0           # niveau du panier en décembre de l'année précédente
    annees = sorted({int(m[:4]) for m in tab.index if m[5:] != "12" or True})
    for annee in range(int(R.DEBUT[:4]) + 1, max(annees) + 1):
        lien = f"{annee - 1}-12"
        mois_annee = [m for m in tab.index if m.startswith(f"{annee}-")]
        if lien not in tab.index or not mois_annee or annee not in p.index:
            base = np.nan
            continue
        w = p.loc[annee].reindex(postes).fillna(0.0)
        poids_total = w.sum()
        disponibles = [c for c in postes if c in tab.columns
                       and pd.notna(tab.at[lien, c]) and w[c] > 0]
        couverture[annee] = (w[disponibles].sum() / poids_total) if poids_total > 0 else 0.0
        if couverture[annee] < R.COUVERTURE_MIN_PANIER:
            base = np.nan
            for m in mois_annee:
                niveau[m] = np.nan
            continue
        if np.isnan(base):
            # après une année manquante, la chaîne repart de 100 : les niveaux ne
            # sont pas comparables à travers le trou, mais les variations sur
            # 12 mois redeviennent exactes dès que 12 mois sont disponibles
            base = 100.0
        for m in mois_annee:
            ok = [c for c in disponibles if pd.notna(tab.at[m, c])]
            if sum(w[c] for c in ok) / poids_total < R.COUVERTURE_MIN_PANIER:
                niveau[m] = np.nan
                continue
            rel = sum(w[c] * tab.at[m, c] / tab.at[lien, c] for c in ok) / sum(w[c] for c in ok)
            niveau[m] = base * rel
        base = niveau.get(f"{annee}-12", np.nan)
    serie = pd.Series(niveau).sort_index()
    # ramener à 2025 = 100
    m2025 = [m for m in serie.index if m.startswith("2025-")]
    if len(m2025) == 12 and serie[m2025].notna().all():
        serie = serie / serie[m2025].mean() * 100
    return serie, couverture


def main():
    indices = pd.read_csv(DONNEES / "indices_postes_suivis.csv", dtype={"mois": str})
    poids = pd.read_csv(DONNEES / "ponderations.csv")
    dernier = (DONNEES / "dernier_mois.txt").read_text().strip()

    # Inflation d'ensemble (variation sur 12 mois) par zone et par mois
    total = {}
    for zone, g in indices[indices.poste == R.TOTAL].groupby("zone"):
        total[zone] = variation_12m(g.set_index("mois")["indice"])

    # 1. Secteurs
    lignes = []
    for zone in R.ZONES:
        for secteur, code, libelle in R.SECTEURS:
            g = indices[(indices.zone == zone) & (indices.poste == code)]
            if g.empty:
                continue
            v = variation_12m(g.set_index("mois")["indice"])
            for mois, val in v.dropna().items():
                if mois < R.DEBUT_PUBLICATION:
                    continue
                t = total.get(zone, pd.Series(dtype=float)).get(mois, np.nan)
                lignes.append({"zone": zone, "secteur": secteur, "poste": code,
                               "libelle": libelle, "mois": mois,
                               "variation_12m": round(val, 2),
                               "inflation_ensemble": round(t, 2) if pd.notna(t) else None,
                               "ecart_points": round(val - t, 2) if pd.notna(t) else None})
    secteurs = pd.DataFrame(lignes)
    secteurs.to_csv(DONNEES / "secteurs.csv", index=False)
    print(f"Secteurs : {len(secteurs):,} lignes")

    # 2. Paniers
    lignes, cov = [], []
    for cle, panier in R.PANIERS.items():
        postes = list(panier["postes"])
        for zone in R.ZONES:
            serie, couverture = indice_panier(indices, poids, zone, postes)
            for annee, c in couverture.items():
                cov.append({"panier": cle, "zone": zone, "annee": annee,
                            "couverture_poids": round(c, 3)})
            if serie.empty:
                continue
            v = variation_12m(serie)
            for mois in serie.index:
                if mois < R.DEBUT_PUBLICATION or pd.isna(serie[mois]):
                    continue
                t = total.get(zone, pd.Series(dtype=float)).get(mois, np.nan)
                val = v.get(mois, np.nan)
                lignes.append({"panier": cle, "zone": zone, "mois": mois,
                               "indice_2025_100": round(serie[mois], 2),
                               "variation_12m": round(val, 2) if pd.notna(val) else None,
                               "inflation_ensemble": round(t, 2) if pd.notna(t) else None,
                               "ecart_points": round(val - t, 2)
                               if pd.notna(val) and pd.notna(t) else None})
    paniers = pd.DataFrame(lignes)
    paniers.to_csv(DONNEES / "paniers_indices.csv", index=False)
    pd.DataFrame(cov).to_csv(DONNEES / "paniers_couverture.csv", index=False)
    print(f"Paniers : {len(paniers):,} lignes")

    # Aperçu du dernier mois, France et UE
    for zone in ["FR", R.UE]:
        apercu = paniers[(paniers.zone == zone) & (paniers.mois == dernier)]
        print(f"\n{R.NOMS_PAYS[zone]}, {dernier} (inflation d'ensemble "
              f"{total[zone].get(dernier, np.nan):.1f} %) :")
        for _, r in apercu.iterrows():
            print(f"  {R.PANIERS[r.panier]['nom']:45} {r.variation_12m:+6.1f} %  "
                  f"(écart {r.ecart_points:+.1f} pt)")


if __name__ == "__main__":
    main()
