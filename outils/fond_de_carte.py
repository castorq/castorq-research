"""
Fond de carte des départements pour le site (à lancer une seule fois)
====================================================================

Source des tracés : IGN Admin Express COG, Licence Ouverte, via le projet
github.com/gregoiredavid/france-geojson (fichier « departements-avec-outre-mer »,
où les départements d'outre-mer sont placés en encart près de la métropole).

Simplification faite avant ce script avec l'outil Mapshaper :
  npx mapshaper departements-avec-outre-mer.geojson -simplify 4% weighted keep-shapes \
      -o format=geojson precision=0.001 departements_ign_simplifie.geojson

Ce script convertit les tracés en chemins SVG (coordonnées en pixels, largeur
600) : la métropole à droite, les cinq départements d'outre-mer en encarts à gauche,
chacun à sa propre échelle, et les écrit dans docs/assets/departements.json.
Lancement :  python outils/fond_de_carte.py
"""

import json
import math
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
ENTREE = RACINE / "outils" / "departements_ign_simplifie.geojson"
SORTIE = RACINE / "docs" / "assets" / "departements.json"
TAILLE, MARGE = 600, 10


def anneaux(geometrie):
    if geometrie["type"] == "Polygon":
        return [geometrie["coordinates"]]
    return geometrie["coordinates"]  # MultiPolygon


DOM = ["971", "972", "973", "974", "976"]   # placés en encarts, à gauche
LARGEUR_ENCARTS = 120                       # colonne des encarts, en pixels


def cadre(features, facteur):
    points = [(lon * facteur, -lat) for f in features for poly in anneaux(f["geometry"])
              for ring in poly for lon, lat in ring]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), max(xs), min(ys), max(ys)


def chemins(features, facteur, boite, x0, y0, largeur, hauteur):
    """Projette des départements pour qu'ils tiennent dans une boîte (x0, y0, largeur, hauteur)."""
    xmin, xmax, ymin, ymax = boite
    echelle = min(largeur / (xmax - xmin), hauteur / (ymax - ymin))
    dx = x0 + (largeur - (xmax - xmin) * echelle) / 2
    dy = y0 + (hauteur - (ymax - ymin) * echelle) / 2
    sortie = []
    for f in features:
        morceaux = []
        for poly in anneaux(f["geometry"]):
            for ring in poly:
                pts = [(dx + (lon * facteur - xmin) * echelle, dy + (-lat - ymin) * echelle)
                       for lon, lat in ring]
                morceaux.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
        sortie.append({"code": f["properties"]["code"], "nom": f["properties"]["nom"],
                       "d": "".join(morceaux)})
    return sortie


def main():
    carte = json.loads(ENTREE.read_text(encoding="utf-8"))
    metro = [f for f in carte["features"] if f["properties"]["code"] not in DOM]
    outremer = {f["properties"]["code"]: f for f in carte["features"]
                if f["properties"]["code"] in DOM}

    # Métropole (avec la Corse) : à droite de la colonne des encarts
    facteur = math.cos(math.radians(46.5))
    boite = cadre(metro, facteur)
    largeur_metro = TAILLE - LARGEUR_ENCARTS - 2 * MARGE
    hauteur = round((boite[3] - boite[2]) / (boite[1] - boite[0]) * largeur_metro) + 2 * MARGE
    departements = chemins(metro, facteur, boite, LARGEUR_ENCARTS + MARGE, MARGE,
                           largeur_metro, hauteur - 2 * MARGE)

    # Départements d'outre-mer : un encart chacun, empilés à gauche, chacun à sa propre échelle
    encarts = []
    pas = (hauteur - 2 * MARGE) / len(DOM)
    for i, code in enumerate(DOM):
        f = outremer[code]
        lat = sum(p[1] for poly in anneaux(f["geometry"]) for ring in poly for p in ring)
        n = sum(len(ring) for poly in anneaux(f["geometry"]) for ring in poly)
        fac = math.cos(math.radians(lat / n))
        y0 = MARGE + i * pas
        departements += chemins([f], fac, cadre([f], fac), MARGE, y0 + 4, LARGEUR_ENCARTS - 30,
                                pas - 22)
        encarts.append({"code": code, "nom": f["properties"]["nom"],
                        "x": MARGE, "y": round(y0, 1), "largeur": LARGEUR_ENCARTS - 30,
                        "hauteur": round(pas - 8, 1)})

    SORTIE.write_text(json.dumps({"largeur": TAILLE, "hauteur": hauteur,
                                  "source": "IGN Admin Express COG (Licence Ouverte)",
                                  "encarts": encarts, "departements": departements},
                                 ensure_ascii=False), encoding="utf-8")
    print(f"{len(departements)} départements écrits dans {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
