"""
Tendances sectorielles (Marchés › Financement) — étape 4 : données du site
==============================================================

Sortie : docs/donnees/tendances.json, lu par
docs/marches/financement/index.html (script docs/assets/tendances.js) et, pour les
contrôles du mois, par docs/donnees-methode/index.html.
"""

import json
import math
import sys
from datetime import date
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402

D = RACINE / "data" / "tendances"
SITE = RACINE / "docs" / "donnees" / "tendances.json"
DEBUT = "2016-01"
COLONNES = ["chiffre_affaires", "prix", "activite_reelle", "prix_relatif", "credit",
            "defaillances_var", "creations_var", "emplois_var", "concentration"]


def propre(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return round(float(x), 1)


def main():
    radar = pd.read_csv(D / "radar.csv")
    radar = radar[radar.mois >= DEBUT]
    dernier = radar.mois.max()
    mois = sorted(radar.mois.unique())
    credit_mois = None
    if (D / "credit.csv").exists():
        credit_mois = pd.read_csv(D / "credit.csv").mois.max()
    sortie = {
        "mois": dernier, "mis_a_jour": date.today().isoformat(), "mois_liste": mois,
        "credit_dernier_mois": credit_mois,
        "seuils": {"expansion": R.SEUIL_EXPANSION, "tension": R.SEUIL_TENSION,
                   "ecart_financement": R.ECART_FINANCEMENT},
        "etats": R.ETATS, "constats": R.CONSTATS,
        "regles_constats": {"concentration": R.SEUIL_CONCENTRATION,
                            "min_defaillances": R.MIN_DEFAILLANCES_CONCENTRATION,
                            "hausse_defaillances": R.SEUIL_HAUSSE_DEFAILLANCES,
                            "hausse_creations": R.SEUIL_HAUSSE_CREATIONS,
                            "ecart_creations": R.ECART_CREATIONS_ACTIVITE},
        "secteurs": [],
    }
    for secteur, (libelle, _j, code_ica, poste, section, libelle_section) in R.SECTEURS.items():
        g = radar[radar.secteur == secteur].set_index("mois").reindex(mois)
        der = g.loc[dernier]
        sortie["secteurs"].append({
            "secteur": secteur, "libelle": libelle, "code_insee": code_ica, "poste_prix": poste,
            "credit_libelle": libelle_section,
            "dernier": {c: propre(der[c]) for c in COLONNES} | {
                "etat": der["etat"] if isinstance(der["etat"], str) else None,
                "constats": der["constats"].split(";") if isinstance(der["constats"], str) and der["constats"] else []},
            "hist": {c: [propre(v) for v in g[c]] for c in COLONNES} | {
                "etat": [e if isinstance(e, str) else None for e in g["etat"]],
                "constats": [x.split(";") if isinstance(x, str) and x else [] for x in g["constats"]]},
        })
    # Contrôles du mois (étape 3), affichés dans « Données et méthode »
    sortie["controles"] = json.loads((D / "controles.json").read_text())["controles"]
    SITE.write_text(json.dumps(sortie, ensure_ascii=False, separators=(",", ":")))
    print(f"Site : {SITE.relative_to(RACINE)} ({SITE.stat().st_size / 1024:.0f} Ko)")


if __name__ == "__main__":
    main()
