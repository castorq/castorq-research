"""
Onglet « Tendances » de l'indice 1 — étape 2 : le radar sectoriel
=================================================================

Pour chaque secteur et chaque mois m (le dernier mois connu de l'indice de
chiffre d'affaires de l'Insee) :
  - chiffre d'affaires : variation sur 12 mois, en %, moyenne des mois m, m−1, m−2 ;
  - prix : variation sur 12 mois du prix du poste (ou de l'inflation d'ensemble
    pour les secteurs qui ne vendent pas aux ménages), même moyenne ;
  - activité réelle = chiffre d'affaires − prix ;
  - prix relatif = prix du poste − inflation d'ensemble (secteurs qui vendent
    aux ménages seulement) ;
  - crédit bancaire de la section : variation sur 12 mois de l'encours, même moyenne ;
  - défaillances et créations de sociétés commerciales du secteur : cumul
    12 mois à fin m comparé aux 12 mois précédents (indice 1, NAF 2025) ;
  - état : expansion financée / expansion peu financée / tension / stable,
    selon les seuils de referentiel.py. Les défaillances et le prix relatif sont
    affichés mais ne fixent pas l'état. L'état est un constat, pas une prévision.

Sortie : data/tendances/radar.csv

Lancement : python tendances/etape2_radar.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402

D = RACINE / "data" / "tendances"
INDICE1 = RACINE / "data" / "indice1"


def var12(s: pd.Series) -> pd.Series:
    """Variation sur 12 mois en %, puis moyenne des 3 derniers mois."""
    v = (s / s.shift(12) - 1) * 100
    return v.rolling(3).mean()


def mensuel(df, col_mois, col_val, mois):
    s = df.set_index(col_mois)[col_val]
    s.index = pd.PeriodIndex(s.index, freq="M")
    return s.groupby(level=0).sum().reindex(mois)


def etat(reel, ca, credit):
    if pd.isna(reel):
        return None
    if reel >= R.SEUIL_EXPANSION:
        if pd.isna(credit):
            return "expansion"
        return "expansion_financee" if credit >= ca - R.ECART_FINANCEMENT else "expansion_peu_financee"
    if reel <= R.SEUIL_TENSION:
        return "tension"
    return "stable"


def main():
    ica = pd.read_csv(D / "ica.csv")
    ipch = pd.read_csv(D / "ipch.csv")
    credit = pd.read_csv(D / "credit.csv") if (D / "credit.csv").exists() else pd.DataFrame(
        columns=["section", "mois", "encours_mds"])
    taux = pd.read_csv(INDICE1 / "taux_secteurs.csv")
    creas = pd.read_csv(INDICE1 / "sirene_creations_mensuelles.csv")
    dernier = ica.mois.max()
    mois = pd.period_range("2013-01", dernier, freq="M")

    inflation = var12(mensuel(ipch[ipch.poste == "TOTAL"], "mois", "indice", mois))
    lignes = []
    for secteur, (libelle, _j, _c, poste, section, libelle_section) in R.SECTEURS.items():
        ca = var12(mensuel(ica[ica.secteur == secteur], "mois", "ica", mois))
        prix = var12(mensuel(ipch[ipch.poste == poste], "mois", "indice", mois)) if poste else inflation
        cr = var12(mensuel(credit[credit.section == section], "mois", "encours_mds", mois)) \
            if (credit.section == section).any() else pd.Series(np.nan, index=mois)
        # défaillances et créations de sociétés commerciales (indice 1, depuis décembre 2023)
        t = taux[(taux.secteur == secteur) & (taux.perimetre == "societes_commerciales")
                 & (taux.sous_secteur == "total")]
        d = mensuel(t, "mois", "nb_rj_lj", mois)
        d12 = d.rolling(12, min_periods=12).sum()
        c = creas[(creas.secteur == secteur) & (creas.forme == "societe_commerciale")]
        c = mensuel(c, "mois", "nb_creations", mois) if len(c) else pd.Series(np.nan, index=mois)
        c12 = c.rolling(12, min_periods=12).sum()
        for m in mois[mois >= pd.Period("2015-01", "M")]:
            reel = ca[m] - prix[m] if pd.notna(ca[m]) and pd.notna(prix[m]) else np.nan
            ligne = {
                "secteur": secteur, "libelle": libelle, "mois": str(m),
                "chiffre_affaires": ca[m], "prix": prix[m], "activite_reelle": reel,
                "prix_relatif": prix[m] - inflation[m] if poste else np.nan,
                "credit_section": section, "credit_libelle": libelle_section,
                "credit": cr[m],
                "defaillances_12m": d12.get(m, np.nan),
                "defaillances_var": (d12[m] / d12[m - 12] - 1) * 100
                if pd.notna(d12.get(m)) and pd.notna(d12.get(m - 12)) and d12[m - 12] > 0 else np.nan,
                "creations_var": (c12[m] / c12[m - 12] - 1) * 100
                if pd.notna(c12.get(m)) and pd.notna(c12.get(m - 12)) and c12[m - 12] > 0 else np.nan,
            }
            ligne["etat"] = etat(reel, ca[m], cr[m])
            lignes.append(ligne)
    radar = pd.DataFrame(lignes).round(2)
    radar.to_csv(D / "radar.csv", index=False)
    der = radar[radar.mois == dernier]
    print(f"Radar à fin {dernier} :")
    for _, r in der.iterrows():
        print(f"  {r.libelle:30} CA {r.chiffre_affaires:+6.1f}  réel {r.activite_reelle:+6.1f}  "
              f"crédit {r.credit:+6.1f}  défaillances {r.defaillances_var:+6.1f}  → {R.ETATS.get(r.etat, '–')}")


if __name__ == "__main__":
    main()
