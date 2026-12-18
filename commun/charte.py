"""
Charte graphique CastorQ (Brand Identity V8) pour les graphiques PNG
===================================================================

Utilisé par tous les indices. Règles :
  - format carré 1000 × 1000 pixels ;
  - titres en Inter ExtraBold (graisse 800), texte courant en Inter ;
  - chiffres en IBM Plex Mono ;
  - bleu CastorQ #0052CC pour la donnée principale ;
  - ambre #FF8B00 pour les lignes de référence ;
  - source en pied d'image.

Les polices (licence libre SIL OFL) sont dans commun/polices/.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # dessin sans écran (indispensable sur GitHub Actions)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

DOSSIER_POLICES = Path(__file__).resolve().parent / "polices"
for fichier in DOSSIER_POLICES.glob("*.ttf"):
    font_manager.fontManager.addfont(str(fichier))

# Couleurs (palette vérifiée : contraste et daltonisme)
BLEU = "#0052CC"          # donnée principale
BLEU_CLAIR = "#4C9AFF"    # deuxième série (toujours avec sa valeur écrite)
AMBRE = "#FF8B00"         # lignes de référence
GRIS_TEXTE = "#172B4D"    # texte principal
GRIS_SECONDAIRE = "#5E6C84"
GRIS_FOND = "#DFE1E6"     # grilles, séries de contexte
BLANC = "#FFFFFF"

TITRE = {"family": "Inter", "weight": 800}
TEXTE = {"family": "Inter", "weight": 400}
TEXTE_FORT = {"family": "Inter", "weight": 600}
CHIFFRE = {"family": "IBM Plex Mono", "weight": 400}
CHIFFRE_FORT = {"family": "IBM Plex Mono", "weight": 600}


def nouvelle_figure():
    """Crée une figure carrée de 1000 × 1000 pixels, fond blanc."""
    fig = plt.figure(figsize=(10, 10), dpi=100, facecolor=BLANC)
    return fig


def entete(fig, titre: str, sous_titre: str):
    """Titre (Inter 800) et sous-titre en haut à gauche."""
    fig.text(0.06, 0.945, titre, fontsize=27, color=GRIS_TEXTE, va="top", **TITRE)
    fig.text(0.06, 0.885, sous_titre, fontsize=15, color=GRIS_SECONDAIRE, va="top",
             linespacing=1.4, **TEXTE)


def pied(fig, source: str, note: str = ""):
    """Pied d'image : note de méthode éventuelle, puis source et signature."""
    y = 0.035
    if note:
        fig.text(0.06, y + 0.035, note, fontsize=11.5, color=GRIS_SECONDAIRE,
                 va="bottom", linespacing=1.4, **TEXTE)
    fig.text(0.06, y, source, fontsize=11.5, color=GRIS_SECONDAIRE, va="bottom", **TEXTE)
    fig.text(0.94, y, "CastorQ Research", fontsize=13, color=BLEU, va="bottom",
             ha="right", **TITRE)


def axes_sobres(ax):
    """Axes discrets : pas de cadre, grille légère, chiffres en Plex Mono."""
    for cote in ["top", "right", "left"]:
        ax.spines[cote].set_visible(False)
    ax.spines["bottom"].set_color(GRIS_FOND)
    ax.tick_params(colors=GRIS_SECONDAIRE, length=0, labelsize=12)
    for etiquette in ax.get_xticklabels() + ax.get_yticklabels():
        etiquette.set_fontfamily("IBM Plex Mono")


def nombre_fr(valeur: float, decimales: int = 2) -> str:
    """Écrit un nombre à la française : 2,41."""
    return f"{valeur:.{decimales}f}".replace(".", ",")


def format_fr(decimales: int):
    """Graduations d'axe à la française (virgule décimale)."""
    from matplotlib.ticker import FuncFormatter
    return FuncFormatter(lambda v, _: nombre_fr(v, decimales))


def mois_fr(mois: str) -> str:
    """« 2026-10 » -> « octobre 2026 »."""
    noms = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
            "septembre", "octobre", "novembre", "décembre"]
    annee, numero = mois.split("-")
    return f"{noms[int(numero) - 1]} {annee}"
