"""
Numéro de version des fichiers de style et de script du site
============================================================

Un navigateur garde en mémoire castorq.css et les scripts pendant plusieurs
minutes. Juste après une mise à jour, il peut donc afficher une nouvelle page avec
un ancien style, ce qui casse la mise en page. Ce script ajoute à chaque adresse
une empreinte du contenu (castorq.css?v=1a2b3c4d) : dès que le fichier change,
son adresse change et le navigateur recharge la bonne version.

À lancer après toute modification de docs/assets/ ; outils/test_site.py vérifie.
Lancement :  python outils/version_fichiers.py
"""

import hashlib
import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
ADRESSE = re.compile(r'((?:href|src)="(?:\.\./)*assets/([\w-]+\.(?:css|js)))(?:\?v=\w+)?"')


def versionner(html):
    def remplacer(m):
        empreinte = hashlib.sha256((DOCS / "assets" / m[2]).read_bytes()).hexdigest()[:8]
        return f'{m[1]}?v={empreinte}"'
    return ADRESSE.sub(remplacer, html)


def pages_perimees():
    return [p for p in sorted(DOCS.rglob("*.html")) if versionner(p.read_text(encoding="utf-8")) != p.read_text(encoding="utf-8")]


if __name__ == "__main__":
    perimees = pages_perimees()
    for page in perimees:
        page.write_text(versionner(page.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"{len(perimees)} page(s) mise(s) à jour.")
