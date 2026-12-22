"""
Test du site public (docs/)
===========================

À lancer avant de proposer une branche qui touche au site. Ouvre chaque page dans
un navigateur invisible, en largeur ordinateur (1280 px) et téléphone (375 et
320 px), et vérifie :
  1. chaque page s'affiche sans erreur et sans donnée manquante ;
  2. aucun débordement horizontal ; sur téléphone, onglet ouvert et noms de secteurs visibles ;
  3. chaque lien interne mène à une page et à une section qui existent ;
  4. même menu partout, fil d'Ariane partout (sauf l'accueil) ;
  5. rubrique Actifs : aucun lien vers Marchés hors du bloc « Contexte de marché » ;
  6. chaque page d'actif suit le gabarit, dans l'ordre ;
  7. les anciennes adresses mènent toujours au bon endroit ;
  8. les fichiers de style et de script portent leur numéro de version ;
  9. la mosaïque des secteurs reste compacte ;
  10. les contrôles de toutes les séries sont affichés dans Données et méthode.

Préparation (une fois) :  pip install playwright && playwright install chromium
Lancement              :  python outils/test_site.py
Sortie : la liste des problèmes et un code d'erreur s'il y en a.
"""

import functools
import http.server
import sys
import threading
from pathlib import Path
from urllib.parse import urldefrag, urljoin

from playwright.sync_api import sync_playwright

from version_fichiers import pages_perimees

DOCS = Path(__file__).resolve().parents[1] / "docs"
LARGEURS = [1280, 375, 320]
ONGLETS = ["ensemble", "secteurs", "territoires", "survie", "apres", "procedures"]
MENU = ["Accueil", "Actifs et garanties", "Marchés", "Recherche", "Données et méthode"]
GABARIT = ["Chiffres clés", "1. L'actif", "2. Valeur hors difficulté", "3. Nantissement", "4. Liquidité",
           "5. Valeur récupérée", "Sources, limites et fiabilité", "Contexte de marché"]
ANCIENNES = {
    "indice1/#tendances": "marches/financement/",
    "indice1/#methode": "donnees-methode/#defaillances",
    "ipch/#methode": "ipch/#methode",
    "actifs/fonds-de-commerce/#titre-decote": "actifs/fonds-de-commerce/#titre-decote",
}
SERIES = ["defaillances", "financement", "prix"]

# Éléments qui dépassent à droite, sauf dans une zone prévue pour défiler
DEBORDEMENT = """() => {
  const L = document.documentElement.clientWidth;
  const coupables = [...document.querySelectorAll('body *')].filter(e => {
    const r = e.getBoundingClientRect();
    if (!r.width || r.right <= L + 1) return false;
    for (let p = e.parentElement; p && p !== document.body; p = p.parentElement)
      if (getComputedStyle(p).overflowX !== 'visible') return false;
    return true;
  });
  return { exces: document.documentElement.scrollWidth - L,
           premier: coupables.length ? coupables[0].tagName + ' #' + coupables[0].id : '' };
}"""


class Silencieux(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    problemes = [f"{p.relative_to(DOCS)} : version périmée, lancer python outils/version_fichiers.py" for p in pages_perimees()]
    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Silencieux, directory=str(DOCS)))
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{serveur.server_port}/"
    pages = sorted(str(p.parent.relative_to(DOCS)).replace(".", "", 1) for p in DOCS.rglob("index.html"))
    pages = [p + "/" if p else "" for p in pages]
    vues = [v for p in pages for v in ([p + "#" + o for o in ONGLETS] if p == "indice1/" else [p])]
    liens, ancres = [], {}

    with sync_playwright() as pw:
        navigateur = pw.chromium.launch()

        def ouvrir(adresse, largeur=1280):
            page = navigateur.new_page(viewport={"width": largeur, "height": 800})
            page.on("pageerror", lambda e: problemes.append(f"{adresse} ({largeur} px) : erreur de script — {e}"))
            page.on("response", lambda r: r.status >= 400 and not r.url.endswith("favicon.ico")
                    and problemes.append(f"{adresse} : fichier introuvable — {r.url.replace(base, '')}"))
            page.goto(base + adresse, wait_until="networkidle")
            return page

        for vue in vues:
            for largeur in LARGEURS:
                page = ouvrir(vue, largeur)
                d = page.evaluate(DEBORDEMENT)
                if d["exces"] > 0 or d["premier"]:
                    problemes.append(f"{vue or 'accueil'} ({largeur} px) : déborde de {d['exces']} px ({d['premier']})")
                caches = page.evaluate("""() => [...document.querySelectorAll('.onglets [aria-current="page"], .mos-nom')].filter(e => {
                  const r = e.getBoundingClientRect();
                  return r.left < 0 || r.right > document.documentElement.clientWidth; }).length""")
                if caches:
                    problemes.append(f"{vue} ({largeur} px) : {caches} onglet(s) ou nom(s) de secteur hors écran")
                mosaique = page.locator(".mosaique")
                if mosaique.count() and mosaique.bounding_box()["height"] > 400:
                    problemes.append(f"{vue} ({largeur} px) : mosaïque trop haute")
                if largeur == LARGEURS[0]:
                    texte = page.inner_text("body")
                    for signe in ("Chargement", "n'ont pas pu être chargées", "undefined", "NaN"):
                        if signe in texte:
                            problemes.append(f"{vue or 'accueil'} : « {signe} » affiché")
                    vides = page.evaluate("[...document.querySelectorAll('.valeur, .chiffre, .grand')]"
                                          ".filter(e => e.offsetParent && ['', '–'].includes(e.textContent.trim())).length")
                    if vides:
                        problemes.append(f"{vue or 'accueil'} : {vides} chiffre(s) clé(s) vide(s)")
                    adresse = urldefrag(vue)[0]
                    ancres.setdefault(adresse, set()).update(
                        page.evaluate("[...document.querySelectorAll('[id], [data-vue]')].flatMap(e => [e.id, e.dataset.vue]).filter(Boolean)"))
                    liens += [(vue, h) for h in page.evaluate("[...document.querySelectorAll('a[href]')].map(a => a.href)")]
                    if page.locator(".nav nav a").all_inner_texts() != MENU:
                        problemes.append(f"{vue or 'accueil'} : menu différent")
                    if adresse and page.locator("nav.fil li").count() < 2:
                        problemes.append(f"{vue} : fil d'Ariane absent")
                    if adresse.startswith("actifs/"):
                        dehors = page.evaluate("[...document.querySelectorAll('.page a')].filter(a => !a.closest('.nav, .contexte')"
                                               " && /\\/(marches|indice1|ipch)\\//.test(a.pathname)).map(a => a.textContent)")
                        problemes += [f"{vue} : lien vers Marchés hors du bloc de contexte — {t}" for t in dehors]
                        if page.locator(".contexte").count() != 1:
                            problemes.append(f"{vue} : il faut un seul bloc « Contexte de marché »")
                        if adresse != "actifs/" and page.locator("h2").all_inner_texts() != GABARIT:
                            problemes.append(f"{vue} : gabarit d'actif non respecté")
                    if adresse == "donnees-methode/":
                        for s in SERIES:
                            if not page.locator(f"#controles-{s} li").count():
                                problemes.append(f"{vue} : contrôles absents — {s}")
                page.close()

        for ancienne, attendue in ANCIENNES.items():
            page = ouvrir(ancienne)
            if page.url != base + attendue:
                problemes.append(f"ancienne adresse {ancienne} : arrive sur {page.url.replace(base, '')}")
            page.close()
        # Même vérification quand on change d'onglet sans recharger la page
        page = ouvrir("indice1/")
        page.evaluate("location.hash = '#tendances'")
        try:
            page.wait_for_url(base + ANCIENNES["indice1/#tendances"], timeout=5000)
        except Exception:
            problemes.append("indice1/ : #tendances sans rechargement ne redirige pas")
        navigateur.close()

    internes = {(v, h) for v, h in liens if h.startswith(base)}
    for vue, href in sorted(internes):
        adresse, ancre = urldefrag(urljoin(base, href)[len(base):])
        if adresse.endswith(".pdf") and (DOCS / adresse).is_file():
            continue
        if adresse not in ancres:
            problemes.append(f"{vue or 'accueil'} : lien vers une page absente — {adresse}")
        elif ancre and ancre not in ancres[adresse]:
            problemes.append(f"{vue or 'accueil'} : lien vers une section absente — {adresse}#{ancre}")

    serveur.shutdown()
    print(f"{len(vues)} vues × {len(LARGEURS)} largeurs, {len(internes)} liens internes, {len(ANCIENNES)} anciennes adresses.")
    if problemes:
        print("\n".join(f"[ÉCHEC] {p}" for p in dict.fromkeys(problemes)))
        sys.exit(1)
    print("Aucun problème.")


if __name__ == "__main__":
    main()
