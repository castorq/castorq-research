"""
Test de lecture du fichier de l'Urssaf (contexte/urssaf.py)
=================================================================

Reprend la présentation réelle du fichier (relevée le 31/12/2026) et les deux
autres présentations possibles. Toute erreur de lecture découverte devient un cas.
Lancement : python contexte/test_urssaf.py  (lancé aussi par l'automatisation)
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from urssaf import lire  # noqa: E402


def verifier(nom, df, attendu):
    t = lire(df).dropna(subset=["nombre"])
    obtenu = {(r.trimestre, r.procedure, r.nature): r.nombre for r in t.itertuples()}
    if obtenu != attendu:
        sys.exit(f"[ÉCHEC] {nom} : obtenu {obtenu}")
    print(f"[OK] {nom}")


# Cas 1 : présentation réelle ; l'année et le numéro du trimestre ne sont pas des nombres
# de procédures (erreur du premier passage : ils s'ajoutaient aux données brutes)
reel = pd.DataFrame({
    "nature_de_procedure": ["Redressement judiciaire", "Sauvegarde", "Liquidation judiciaire"],
    "annee": ["2004"] * 3, "trimestre": ["1"] * 3,
    "dernier_jour_du_trimestre": ["2004-03-31"] * 3,
    "nombre_de_procedures_brut": [4118.0, None, 9000.0],
    "nombre_de_procedures_cvs": [4044.0, None, 8800.0]})
verifier("présentation réelle (31/12/2026)", reel, {
    ("2004-T1", "redressement", "brut"): 4118, ("2004-T1", "redressement", "cvs"): 4044,
    ("2004-T1", "liquidation", "brut"): 9000, ("2004-T1", "liquidation", "cvs"): 8800})

# Cas 2 : une colonne par série
large = pd.DataFrame({"trimestre": ["2024-T1"], "liquidations_brutes": [10], "liquidations_cvs": [11],
                      "redressements_brutes": [5], "sauvegardes_brutes": [1]})
verifier("une colonne par série", large, {
    ("2024-T1", "liquidation", "brut"): 10, ("2024-T1", "liquidation", "cvs"): 11,
    ("2024-T1", "redressement", "brut"): 5, ("2024-T1", "sauvegarde", "brut"): 1})

# Cas 3 : une colonne « données brutes / CVS » et une seule colonne de valeurs
long = pd.DataFrame({"trimestre": ["2024T2"] * 2, "serie": ["Sauvegardes"] * 2,
                     "donnees": ["Brutes", "CVS"], "valeur": [3, 4]})
verifier("colonne brut / CVS", long, {("2024-T2", "sauvegarde", "brut"): 3, ("2024-T2", "sauvegarde", "cvs"): 4})
