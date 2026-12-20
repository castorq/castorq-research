"""
Indice 1 — Étape 6 : les deux graphiques PNG du mois (charte CastorQ)
====================================================================

Graphique 1 — Taux de défaillance par secteur, deux points par secteur :
  toutes entreprises (bleu clair) et sociétés commerciales (bleu).
  Les lignes ambre donnent l'ensemble de l'économie pour chaque périmètre.

Graphique 2 — Survie des sociétés commerciales par génération de création.
  Ligne ambre = moyenne des générations 2016 à 2019 (référence d'avant 2020).
  Les générations récentes sont en bleu ; les autres en gris.

Entrées :  data/indice1/taux_secteurs.csv, data/indice1/survie_cohortes.csv
Sorties :  graphiques/indice1/AAAA-MM_taux_defaillance_secteurs.png
           graphiques/indice1/AAAA-MM_survie_generations.png

Lancement :  python indice1/etape6_graphiques.py
"""

import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
from commun import charte as c  # noqa: E402

DONNEES = RACINE / "data" / "indice1"
SORTIE = RACINE / "graphiques" / "indice1"

SOURCE = "Source : CastorQ Research, d'après BODACC (DILA) et Sirene (Insee), Licence Ouverte."

NOMS_SECTEURS = {
    "hebergement_restauration": "Hébergement-restauration",
    "boulangerie_patisserie": "Boulangerie-pâtisserie",
    "films_tv_musique": "Films, TV et musique",
    "edition": "Édition",
    "publicite_medias_en_ligne": "Publicité et médias en ligne",
    "telecoms_informatique": "Télécoms et informatique",
    "location_materiel": "Location de matériel",
    "energie_infrastructures": "Énergie et infrastructures",
    "naval_aeronautique": "Naval et aéronautique",
    "tourisme_loisirs": "Tourisme et loisirs",
    "biens_equipement": "Biens d'équipement",
}


# ---------------------------------------------------------------------------
# Graphique 1 — taux de défaillance par secteur
# ---------------------------------------------------------------------------

def graphique_taux():
    t = pd.read_csv(DONNEES / "taux_secteurs.csv")
    mois = t.loc[t["statut"] == "definitif", "mois"].max()
    t = t[t["mois"] == mois].copy()
    # Clé d'affichage : le secteur, ou le sous-secteur pour la restauration rapide
    t["cle"] = t["secteur"].where(t["sous_secteur"] == "total", t["sous_secteur"])
    t = t[(t["sous_secteur"] == "total") | (t["sous_secteur"] == "restauration_rapide")]
    vue = t.pivot_table(index="cle", columns="perimetre", values="taux_12m")
    ensemble = vue.loc["ensemble"]
    vue = vue.loc[list(NOMS_SECTEURS)].sort_values("societes_commerciales")

    fig = c.nouvelle_figure()
    c.entete(fig, "Le risque change selon qui on compte",
             "Part des entreprises placées en procédure collective sur 12 mois,\n"
             f"à fin {c.mois_fr(mois)}, en %")
    ax = fig.add_axes([0.30, 0.17, 0.62, 0.58])

    y = range(len(vue))
    toutes, societes = vue["toutes_entreprises"], vue["societes_commerciales"]
    # Trait gris entre les deux points : l'écart est le message
    ax.hlines(y, toutes, societes, color=c.GRIS_FOND, linewidth=2, zorder=1)
    ax.scatter(toutes, y, s=170, color=c.BLEU_CLAIR, edgecolor=c.BLANC, linewidth=2,
               zorder=3, label="Toutes entreprises")
    ax.scatter(societes, y, s=170, color=c.BLEU, edgecolor=c.BLANC, linewidth=2,
               zorder=3, label="Sociétés commerciales (SARL, SAS, SA…)")

    # Valeurs écrites : à gauche du point le plus bas, à droite du plus haut
    for i, (a, b) in enumerate(zip(toutes, societes)):
        bas, haut = min(a, b), max(a, b)
        if bas < 0.45:   # trop près de l'axe : la valeur passe au-dessus du point
            ax.text(bas, i + 0.28, c.nombre_fr(bas), ha="center", va="bottom", fontsize=11,
                    color=c.GRIS_TEXTE, **c.CHIFFRE)
        else:
            ax.text(bas - 0.08, i, c.nombre_fr(bas), ha="right", va="center", fontsize=12,
                    color=c.GRIS_TEXTE, **c.CHIFFRE)
        ax.text(haut + 0.08, i, c.nombre_fr(haut), ha="left", va="center", fontsize=12,
                color=c.GRIS_TEXTE, **c.CHIFFRE_FORT)

    # Lignes de référence ambre : ensemble de l'économie
    for perimetre, nom in [("toutes_entreprises", "Ensemble, toutes"),
                           ("societes_commerciales", "Ensemble, sociétés")]:
        x = ensemble[perimetre]
        ax.axvline(x, color=c.AMBRE, linewidth=2, linestyle=(0, (4, 3)), zorder=0)
        ax.text(x, len(vue) - 0.35, f"{nom}\n{c.nombre_fr(x)}", ha="center", va="bottom",
                fontsize=11, color=c.GRIS_TEXTE, **c.TEXTE_FORT)

    c.axes_sobres(ax)
    ax.set_yticks(list(y))
    ax.set_yticklabels([NOMS_SECTEURS[s] for s in vue.index])
    for etiquette in ax.get_yticklabels():
        etiquette.set_fontfamily("Inter")
        etiquette.set_fontsize(14)
        etiquette.set_color(c.GRIS_TEXTE)
    ax.set_xlim(0, max(societes.max(), toutes.max()) * 1.18)
    ax.set_ylim(-0.7, len(vue) + 0.6)
    ax.xaxis.set_major_formatter(c.format_fr(1))
    ax.grid(axis="x", color=c.GRIS_FOND, linewidth=0.8)
    ax.set_axisbelow(True)
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.05, 0.815),
               ncol=2, frameon=False, prop={"family": "Inter", "size": 13},
               handletextpad=0.3, columnspacing=2)

    c.pied(fig, SOURCE,
           "Procédure collective : sauvegarde, redressement ou liquidation judiciaire. "
           "Une entreprise = un SIREN.\nSecteurs en nomenclature NAF 2025. "
           "Entreprises en sommeil exclues du dénominateur.")
    fichier = SORTIE / f"{mois}_taux_defaillance_secteurs.png"
    fig.savefig(fichier, dpi=100, facecolor=c.BLANC)
    return fichier


# ---------------------------------------------------------------------------
# Graphique 2 — survie des sociétés par génération
# ---------------------------------------------------------------------------

def graphique_survie():
    s = pd.read_csv(DONNEES / "survie_cohortes.csv")
    s = s[(s["secteur"] == "ensemble") & (s["perimetre"] == "societes_commerciales")]
    s = s.set_index("generation")
    horizons = [0, 12, 24, 36, 60]
    colonnes = ["survie_12m", "survie_24m", "survie_36m", "survie_60m"]

    def courbe(gen):
        valeurs = [100.0] + [s.loc[gen, col] for col in colonnes]
        points = [(h, v) for h, v in zip(horizons, valeurs) if pd.notna(v)]
        return [p[0] for p in points], [p[1] for p in points]

    generations = [g for g in range(2016, 2024) if g in s.index]
    reference = s.loc[2016:2019, colonnes].mean()
    recentes = {2022: c.BLEU, 2023: c.BLEU_CLAIR}

    fig = c.nouvelle_figure()
    c.entete(fig, "Les sociétés récentes meurent plus vite",
             "Part des sociétés commerciales encore en vie après leur création,\n"
             "par année de création, en %")
    ax = fig.add_axes([0.10, 0.20, 0.80, 0.59])

    # Générations de contexte, en gris fin
    for g in generations:
        if g not in recentes:
            x, v = courbe(g)
            ax.plot(x, v, color=c.GRIS_FOND, linewidth=1.5, zorder=1)

    # Référence ambre : moyenne 2016-2019
    xr = horizons
    vr = [100.0] + list(reference.values)
    ax.plot(xr, vr, color=c.AMBRE, linewidth=2.5, linestyle=(0, (4, 3)), zorder=2)
    ax.text(61.5, vr[-1], f"Moyenne 2016-2019\n{c.nombre_fr(vr[-1], 1)}",
            va="center", fontsize=11.5, color=c.GRIS_TEXTE, **c.TEXTE_FORT)

    # Générations récentes, en bleu, avec leur dernière valeur écrite
    for g, couleur in recentes.items():
        x, v = courbe(g)
        ax.plot(x, v, color=couleur, linewidth=2.5, marker="o", markersize=8,
                markeredgecolor=c.BLANC, markeredgewidth=2, zorder=3)
        ecart = v[-1] - vr[horizons.index(x[-1])]
        texte = (f"Génération {g}\n{c.nombre_fr(v[-1], 1)} "
                 f"({c.nombre_fr(ecart, 1).replace('-', '−')} pt)")
        if g == 2023:  # à gauche et en dessous, pour ne pas croiser la courbe 2022
            ax.text(x[-1] - 1.5, v[-1] - 1.6, texte, va="center", ha="right", fontsize=11.5,
                    color=c.GRIS_TEXTE, **c.TEXTE_FORT)
        else:
            ax.text(x[-1] + 1.5, v[-1], texte, va="center", fontsize=11.5,
                    color=c.GRIS_TEXTE, **c.TEXTE_FORT)

    ax.set_xticks(horizons)
    ax.set_xticklabels(["Création", "1 an", "2 ans", "3 ans", "5 ans"])
    ax.set_xlim(-3, 75)
    ax.set_ylim(72, 101)
    c.axes_sobres(ax)
    ax.yaxis.set_major_formatter(c.format_fr(0))
    for etiquette in ax.get_xticklabels():
        etiquette.set_fontfamily("Inter")
        etiquette.set_fontsize(13)
    ax.grid(axis="y", color=c.GRIS_FOND, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.text(0, 73.5, "En gris : générations 2016 à 2021", fontsize=11.5,
            color=c.GRIS_SECONDAIRE, **c.TEXTE)

    c.pied(fig, SOURCE,
           "Attention : survie ADMINISTRATIVE. Une société morte mais jamais radiée est comptée "
           "vivante :\nces taux sont un plafond. Décès = radiation Sirene ou liquidation "
           "judiciaire (BODACC), au premier des deux.")
    observation = pd.read_json(DONNEES / "sources_sirene.json")["unites_legales"]["date"][:7]
    fichier = SORTIE / f"{observation}_survie_generations.png"
    fig.savefig(fichier, dpi=100, facecolor=c.BLANC)
    return fichier


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    for f in [graphique_taux(), graphique_survie()]:
        print(f"Graphique enregistré : {f.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
