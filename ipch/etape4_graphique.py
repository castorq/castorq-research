"""
Série de diffusion IPCH — étape 4 : graphique du mois (PNG, charte CastorQ)
===========================================================================

Un graphique carré pour les réseaux : en France, la hausse des prix sur
12 mois de chaque panier, comparée à l'inflation d'ensemble (ligne ambre).

Sortie : graphiques/ipch/AAAA-MM_paniers_france.png

Lancement : python ipch/etape4_graphique.py
"""

import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402
from commun import charte as C  # noqa: E402

DONNEES = RACINE / "data" / "ipch"
SORTIE = RACINE / "graphiques" / "ipch"
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre"]


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    dernier = (DONNEES / "dernier_mois.txt").read_text().strip()
    p = pd.read_csv(DONNEES / "paniers_indices.csv", dtype={"mois": str})
    p = p[(p.zone == "FR") & (p.mois == dernier)].dropna(subset=["variation_12m"])
    # le réveillon n'apparaît qu'en novembre et décembre
    if dernier[5:] not in ("11", "12"):
        p = p[~p.panier.map(lambda k: R.PANIERS[k].get("saisonnier", False))]
    p = p.sort_values("variation_12m")
    ensemble = p["inflation_ensemble"].iloc[0]

    fig = C.nouvelle_figure()
    annee, mois = dernier.split("-")
    C.entete(fig, "Ce que coûtent nos petites habitudes",
             f"France, hausse des prix sur 12 mois à fin {MOIS[int(mois) - 1]} {annee},\n"
             f"par panier, comparée à l'inflation d'ensemble ({C.nombre_fr(ensemble, 1)} %)")
    # une ligne par panier : nom au-dessus de la barre, valeur dans une colonne à droite
    ax = fig.add_axes([0.06, 0.17, 0.72, 0.62])
    noms = [R.PANIERS[k]["nom"] for k in p.panier]
    valeurs = p["variation_12m"].tolist()
    ax.barh(range(len(p)), valeurs, color=C.BLEU, height=0.42)
    ax.axvline(ensemble, color=C.AMBRE, linewidth=2.5, zorder=3)
    ax.axvline(0, color=C.GRIS_SECONDAIRE, linewidth=1)
    C.axes_sobres(ax)
    ax.set_yticks([])
    bas = min(0, min(valeurs)) - 0.6
    haut = max(valeurs + [ensemble]) * 1.08 + 0.3
    ax.set_xlim(bas, haut)
    ax.set_ylim(-0.6, len(p) - 0.2)
    for i, (nom, v) in enumerate(zip(noms, valeurs)):
        ax.text(bas, i + 0.33, nom, fontsize=16, color=C.GRIS_TEXTE, va="bottom",
                ha="left", zorder=5, bbox={"facecolor": C.BLANC, "edgecolor": "none", "pad": 1},
                **C.TEXTE_FORT)
        ax.text(1.03, i, f"{'+' if v > 0 else ''}{C.nombre_fr(v, 1)} %",
                transform=ax.get_yaxis_transform(), va="center", ha="left",
                fontsize=18, color=C.BLEU if v >= ensemble else C.GRIS_TEXTE,
                **C.CHIFFRE_FORT)
    ax.text(ensemble, -0.62, f" inflation d'ensemble {C.nombre_fr(ensemble, 1)} %",
            color=C.AMBRE, fontsize=12, ha="left", va="top", **C.TEXTE_FORT)
    ax.xaxis.set_major_formatter(lambda x, _: f"{C.nombre_fr(x, 0)} %")
    ax.tick_params(axis="x", pad=26)
    C.pied(fig, "Source : Eurostat, IPCH (ECOICOP v2), calculs CastorQ Research",
           "Paniers pondérés avec les poids officiels d'Eurostat pour l'année en cours.")
    chemin = SORTIE / f"{dernier}_paniers_france.png"
    fig.savefig(chemin, dpi=100)
    print(f"Graphique : {chemin.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
