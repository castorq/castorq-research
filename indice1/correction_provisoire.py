"""
Indice 1 — Correction du mois provisoire
========================================

LE PROBLÈME
  Le 3 du mois, quand l'indice est calculé, seuls 70 % environ des jugements
  du mois précédent sont déjà publiés au BODACC (délai médian de publication :
  10 jours). Sans correction, le dernier mois est sous-estimé et le cumul
  12 mois l'est d'environ 3 % : assez pour annoncer une baisse qui n'existe pas.

LA CORRECTION
  Pour chacun des 3 derniers mois (le provisoire M, puis M-1 et M-2, presque
  complets), on mesure le taux de complétude habituel : sur les 24 mois
  complets précédents, quelle part des jugements était déjà publiée au même
  stade (même nombre de jours après la fin du mois) ? On prend la médiane.
  Le nombre de jugements connus est ensuite divisé par ce taux.

  Exemple : 3 700 jugements connus pour novembre, taux de complétude habituel
  0,70 → estimation 3 700 / 0,70 ≈ 5 290.

  La correction ne regarde jamais le futur : elle n'utilise que des mois passés.
  Elle ne s'applique qu'au mois provisoire ; les mois définitifs restent bruts.
  Testée sur 2016-2026 (outils/test_avance.py) : écart moyen au chiffre final
  ramené de −2,8 % à ±0,8 % sur le cumul 12 mois, bon sens d'évolution annuelle
  dans 100 % des cas.

  Limite : le taux est national. Un tribunal ou un secteur qui publie plus
  lentement que la moyenne reste un peu sous-estimé dans son propre taux.

Entrée :  cache/bodacc_ouvertures.csv (dates de jugement et de parution)
Sortie :  data/indice1/correction_provisoire.csv (mois, taux de complétude)
"""

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
FICHIER = RACINE / "cache" / "bodacc_ouvertures.csv"
SORTIE = RACINE / "data" / "indice1" / "correction_provisoire.csv"

NB_MOIS_CORRIGES = 3     # le provisoire et les deux mois précédents
NB_MOIS_REFERENCE = 24   # mois complets servant à mesurer la complétude habituelle


def coefficients(dernier_mois: str) -> dict:
    """Renvoie {mois 'AAAA-MM': taux de complétude} pour les 3 derniers mois."""
    d = pd.read_csv(FICHIER, usecols=["date_jugement", "date_parution"],
                    parse_dates=["date_jugement", "date_parution"])
    d["mois"] = d["date_jugement"].dt.to_period("M")
    # Date de coupure : le jour du calcul, sans dépasser les données disponibles
    coupure = min(pd.Timestamp(date.today()), d["date_parution"].max() + timedelta(days=1))
    dernier = pd.Period(dernier_mois, "M")
    final = d.groupby("mois").size()
    # Position de la coupure par rapport à la fin du dernier mois (en jours)
    jours_apres = (coupure - (dernier + 1).to_timestamp()).days

    resultat, lignes = {}, []
    for k in range(NB_MOIS_CORRIGES):
        cible = dernier - k
        taux = []
        for recul in range(3, 3 + NB_MOIS_REFERENCE):       # mois de référence déjà complets
            ref = dernier - recul                            # joue le rôle du dernier mois
            coupure_ref = (ref + 1).to_timestamp() + timedelta(days=jours_apres)
            mois_ref = ref - k
            n_final = final.get(mois_ref, 0)
            if n_final:
                connus = ((d["mois"] == mois_ref) & (d["date_parution"] < coupure_ref)).sum()
                taux.append(connus / n_final)
        t = float(np.median(taux)) if taux else 1.0
        resultat[str(cible)] = t
        lignes.append({"mois": str(cible), "taux_completude": round(t, 4),
                       "coupure": coupure.date().isoformat(),
                       "min_reference": round(float(min(taux)), 4) if taux else None,
                       "max_reference": round(float(max(taux)), 4) if taux else None})
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(lignes).to_csv(SORTIE, index=False)
    return resultat


if __name__ == "__main__":
    print(coefficients((pd.Period(date.today(), "M") - 1).strftime("%Y-%m")))
