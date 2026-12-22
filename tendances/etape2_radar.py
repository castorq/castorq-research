"""
Tendances sectorielles (Marchés › Financement) — étape 2 : le radar sectoriel
=================================================================

Pour chaque secteur et chaque mois m (le dernier mois connu de l'indice de
chiffre d'affaires de l'Insee) :
  - chiffre d'affaires : variation sur 12 mois, en %, moyenne des mois m, m−1, m−2 ;
  - activité réelle = chiffre d'affaires corrigé des prix du secteur
    (ACTIVITE_REELLE dans referentiel.py) : volume de l'Insee pour les services,
    chiffre d'affaires − prix de production pour l'industrie et le génie civil,
    chiffre d'affaires − prix du pain pour la boulangerie ;
  - prix = chiffre d'affaires − activité réelle (hausse des prix du secteur) ;
  - prix relatif = prix à la consommation du poste − inflation d'ensemble (secteurs qui vendent
    aux ménages seulement) ;
  - crédit bancaire de la section : variation sur 12 mois de l'encours, même moyenne ;
  - défaillances et créations de sociétés commerciales du secteur : cumul
    12 mois à fin m comparé aux 12 mois précédents (indice 1, NAF 2025) ;
  - emplois touchés : salariés des sociétés défaillantes du secteur, cumul 12 mois
    comparé aux 12 mois précédents ; concentration = taux en emplois ÷ taux en
    nombre (indice 1, V1.8) ;
  - constats (règles fixées dans referentiel.py avant tout calcul) : « défaillances
    concentrées sur les grandes entreprises », « contraction du tissu d'entreprises », « afflux de nouveaux entrants » ;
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


def activite_reelle(secteur, ca, poste_prix, correction, mois):
    """Variation du chiffre d'affaires corrigée des prix du secteur."""
    nature = R.ACTIVITE_REELLE[secteur][0]
    if nature == "ipch":
        return ca - poste_prix
    v = var12(mensuel(correction[correction.secteur == secteur], "mois", "indice", mois))
    if nature == "volume":
        return v
    return ca - v.ffill(limit=R.PROLONGATION_PRIX)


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


def constats(ligne, nb_defaillances):
    """Liste des constats du mois (règles de referentiel.py, fixées avant calcul)."""
    c = []
    if (pd.notna(ligne["concentration"]) and pd.notna(nb_defaillances)
            and nb_defaillances >= R.MIN_DEFAILLANCES_CONCENTRATION
            and ligne["concentration"] >= R.SEUIL_CONCENTRATION):
        c.append("concentration")
    d, cr, reel = ligne["defaillances_var"], ligne["creations_var"], ligne["activite_reelle"]
    if pd.notna(d) and pd.notna(cr) and d >= R.SEUIL_HAUSSE_DEFAILLANCES and cr <= 0:
        c.append("se_vide")
    if (pd.notna(cr) and pd.notna(reel) and cr >= R.SEUIL_HAUSSE_CREATIONS
            and cr - reel >= R.ECART_CREATIONS_ACTIVITE):
        c.append("attire")
    return ";".join(c)


def main():
    ica = pd.read_csv(D / "ica.csv")
    ipch = pd.read_csv(D / "ipch.csv")
    correction = pd.read_csv(D / "correction_prix.csv")
    credit = pd.read_csv(D / "credit.csv") if (D / "credit.csv").exists() else pd.DataFrame(
        columns=["section", "mois", "encours_mds"])
    taux = pd.read_csv(INDICE1 / "taux_secteurs.csv")
    creas = pd.read_csv(INDICE1 / "sirene_creations_mensuelles.csv")
    fichier_eff = INDICE1 / "taux_effectifs.csv"
    eff = pd.read_csv(fichier_eff) if fichier_eff.exists() else pd.DataFrame(
        columns=["mois", "niveau", "groupe", "perimetre", "emplois_12m", "taux_emplois_12m"])
    eff = eff[(eff.niveau == "secteur") & (eff.perimetre == "societes_commerciales")]
    dernier = ica.mois.max()
    mois = pd.period_range("2013-01", dernier, freq="M")

    inflation = var12(mensuel(ipch[ipch.poste == "TOTAL"], "mois", "indice", mois))
    lignes = []
    for secteur, (libelle, _j, _c, poste, section, libelle_section) in R.SECTEURS.items():
        ca = var12(mensuel(ica[ica.secteur == secteur], "mois", "ica", mois))
        poste_prix = var12(mensuel(ipch[ipch.poste == poste], "mois", "indice", mois)) if poste else None
        reelle = activite_reelle(secteur, ca, poste_prix, correction, mois)
        prix = ca - reelle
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
        # emplois touchés (cumul 12 mois) et taux en nombre / en emplois, sociétés
        e = eff[eff.groupe == secteur]
        emp = mensuel(e, "mois", "emplois_12m", mois) if len(e) else pd.Series(np.nan, index=mois)
        temp = mensuel(e, "mois", "taux_emplois_12m", mois) if len(e) else pd.Series(np.nan, index=mois)
        tnb = mensuel(t, "mois", "taux_12m", mois)
        n12 = mensuel(t, "mois", "nb_ouvertures_12m", mois)
        for m in mois[mois >= pd.Period("2015-01", "M")]:
            reel = reelle[m]
            ligne = {
                "secteur": secteur, "libelle": libelle, "mois": str(m),
                "chiffre_affaires": ca[m], "prix": prix[m], "activite_reelle": reel,
                "prix_relatif": poste_prix[m] - inflation[m] if poste else np.nan,
                "credit_section": section, "credit_libelle": libelle_section,
                "credit": cr[m],
                "defaillances_12m": d12.get(m, np.nan),
                "defaillances_var": (d12[m] / d12[m - 12] - 1) * 100
                if pd.notna(d12.get(m)) and pd.notna(d12.get(m - 12)) and d12[m - 12] > 0 else np.nan,
                "creations_var": (c12[m] / c12[m - 12] - 1) * 100
                if pd.notna(c12.get(m)) and pd.notna(c12.get(m - 12)) and c12[m - 12] > 0 else np.nan,
                "emplois_var": (emp[m] / emp[m - 12] - 1) * 100
                if pd.notna(emp.get(m)) and pd.notna(emp.get(m - 12)) and emp[m - 12] > 0 else np.nan,
                "concentration": temp[m] / tnb[m]
                if pd.notna(temp.get(m)) and pd.notna(tnb.get(m)) and tnb[m] > 0 else np.nan,
            }
            ligne["constats"] = constats(ligne, n12.get(m))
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
