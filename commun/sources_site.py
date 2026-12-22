"""
Répertoire des sources affiché sur le site (rubrique « Données et méthode »)
===========================================================================

Lit sources_licences.csv, la liste tenue à la main de toutes les sources, et
écrit le petit fichier lu par docs/donnees-methode/index.html.

Entrée :  sources_licences.csv
Sortie :  docs/donnees/sources.json

Lancement :  python commun/sources_site.py
"""

import csv
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
COLONNES = ["source", "producteur", "couverture", "fiabilite", "limite", "etiquette", "lien_licence"]
NIVEAUX = {"Élevée", "Moyenne", "Indicative"}


def main():
    with open(RACINE / "sources_licences.csv", encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
    sources = []
    for ligne in lignes:
        # Une source sans niveau de fiabilité ne doit pas arriver sur le site
        if ligne["fiabilite"] not in NIVEAUX or not ligne["couverture"] or not ligne["limite"]:
            raise SystemExit(f"Couverture, fiabilité ou limite à compléter : {ligne['source']}")
        sources.append({c: ligne[c] for c in COLONNES} | {"utilisee_par": ligne["utilisee_par"].split(";")})
    sortie = RACINE / "docs" / "donnees" / "sources.json"
    sortie.write_text(json.dumps({"sources": sources}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(sources)} sources écrites dans {sortie.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
