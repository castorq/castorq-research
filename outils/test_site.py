"""
Test du site public (docs/)
===========================

À lancer avant de proposer une branche qui touche au site. Ouvre chaque page dans
un navigateur invisible, en largeur ordinateur (1280 px) et téléphone (375 et
320 px), et vérifie :
  1. chaque page s'affiche sans erreur et sans donnée manquante ;
  2. aucun débordement horizontal ; sur téléphone, onglet ouvert et noms de secteurs visibles ;
  3. chaque lien interne mène à une page et à une section qui existent ;
  4. même en-tête et même menu partout, fil d'Ariane partout (sauf l'accueil) ;
  5. rubrique Actifs : aucun lien vers Marchés hors du bloc « Contexte de marché » ;
  6. chaque page d'actif suit le gabarit, dans l'ordre ;
  7. les anciennes adresses mènent toujours au bon endroit ;
  8. les fichiers de style et de script portent leur numéro de version ;
  9. la mosaïque des secteurs reste compacte ;
  10. les contrôles de toutes les séries sont affichés dans Données et méthode ;
  11. chaque bloc : chaque vue s'affiche, le CSV et le PNG se téléchargent ;
  12. une vue partagée par son adresse s'ouvre avec les bons filtres ;
  13. page d'actif : le sélecteur de type pilote tous les blocs ;
  14. une série externe est toujours à côté d'une série CastorQ, avec source et licence ;
  15. la chronologie est bien remplie (date, catégorie, phrase courte, lien officiel) ;
  16. les dates de prochaine publication suivent les calendriers GitHub.

Préparation (une fois) :  pip install playwright && playwright install chromium
Lancement              :  python outils/test_site.py
Sortie : la liste des problèmes et un code d'erreur s'il y en a.
"""

import csv
import functools
import http.server
import json
import re
import sys
import tempfile
import threading
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse

from playwright.sync_api import sync_playwright

from version_fichiers import pages_perimees

DOCS = Path(__file__).resolve().parents[1] / "docs"
LARGEURS = [1280, 375, 320]
ONGLETS = ["ensemble", "secteurs", "territoires", "survie", "apres", "procedures"]
MENU = ["Accueil", "Europe", "Frontier", "Données et méthode"]   # en-tête V3 (assets/entete.js)
GABARIT = ["Chiffres clés", "1. L'actif", "2. Valeur hors difficulté", "3. Nantissement", "4. Liquidité",
           "5. Valeur récupérée", "Sources, limites et fiabilité", "Contexte de marché"]
ANCIENNES = {
    "indice1/#tendances": "marches/financement/",
    "indice1/#methode": "donnees-methode/#defaillances",
    "ipch/#methode": "ipch/#methode",
    "actifs/fonds-de-commerce/#titre-decote": "actifs/fonds-de-commerce/#titre-decote",
    # Page Frontier unique (janvier 2027) découpée en une page par produit
    "frontier/#eau": "frontier/eau/",
    "frontier/#courant": "frontier/coupures/",
    "frontier/#chantiers": "frontier/chantiers/",
    "frontier/#zones": "frontier/zones/",
    "frontier/#mare-aux-vacoas": "frontier/eau/#mare-aux-vacoas",
    "frontier/#methode": "donnees-methode/#frontier",
}
SERIES = ["defaillances", "financement", "prix", "contexte"]
THEMES = ["Vue d'ensemble", "Défaillances", "Financement", "Prix", "Taux contexte", "Crédit contexte"]
RUBRIQUE_MARCHES = ("marches/", "indice1/", "ipch/")
# Vues partagées par un lien : (adresse, ce que la page doit afficher)
VUES_PARTAGEES = [
    ("indice1/?departement=75&perimetre=societes#territoires", "document.querySelector('#fiche h3').textContent.includes('Paris') && document.querySelector('[data-perimetre=societes]').ariaPressed === 'true'"),
    ("indice1/?secteur=edition#secteurs", "document.getElementById('choix-secteur').value === 'edition' && document.getElementById('choix-age').value === 'edition'"),
    ("indice1/?departement=59&taille=21#procedures", "document.getElementById('filtre-departement').value === '59' && document.getElementById('filtre-taille').value === '21'"),
    ("indice1/?groupe=equipement#secteurs", "[...document.querySelectorAll('#graph-secteurs text.lib')].some(t => t.textContent.startsWith('▾'))"),
    ("indice1/?secteur=inconnu&departement=zz", "document.getElementById('grand').textContent.includes('%')"),
    ("marches/financement/?secteur=edition&periode=60", "document.getElementById('tend-zoom').open && document.querySelector('.periodes [data-n=\"60\"]').ariaPressed === 'true'"),
    ("marches/credit/?secteur=edition", "document.getElementById('nom-secteur').textContent === 'Édition'"),
    ("ipch/?pays=DE", "document.getElementById('zone').value === 'DE' && document.getElementById('compare-ue').textContent.includes('Allemagne')"),
]
CATEGORIES = {"Droit", "Soutien public", "Politique monétaire", "Choc économique"}
OFFICIELS = ("gouv.fr", "vie-publique.fr", "ccomptes.fr", "ecb.europa.eu", "europa.eu", "banque-france.fr", "insee.fr", "senat.fr", "assemblee-nationale.fr")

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


def verifier_chronologie(problemes):
    with open(DOCS / "donnees" / "evenements.csv", encoding="utf-8", newline="") as f:
        lignes = list(csv.reader(f, delimiter=";"))
    if lignes[0] != ["date", "categorie", "phrase", "lien"]:
        problemes.append("evenements.csv : première ligne modifiée")
    for n, x in enumerate(lignes[1:], 2):
        if len(x) != 4:
            problemes.append(f"evenements.csv, ligne {n} : il faut 4 colonnes (pas de point-virgule dans la phrase)")
            continue
        hote = urlparse(x[3]).hostname or ""
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", x[0]) or x[1] not in CATEGORIES or not 0 < len(x[2]) <= 140 \
                or not any(hote == d or hote.endswith("." + d) for d in OFFICIELS):
            problemes.append(f"evenements.csv, ligne {n} : date, catégorie, longueur (140 signes) ou lien officiel à corriger")


def verifier_calendrier(problemes):
    code = (DOCS / "assets" / "composants.js").read_text(encoding="utf-8")
    dossier = DOCS.parent / ".github" / "workflows"
    for serie, fichier in (("indice1", "indice1_mensuel"), ("tendances", "tendances_mensuel"), ("ipch", "ipch_mensuel"), ("contexte", "contexte_bimensuel")):
        jours = re.search(r'cron: "\S+ \S+ (\S+) ', (dossier / f"{fichier}.yml").read_text(encoding="utf-8"))[1]
        ligne = re.search(rf"^    {serie}: (.*)$", code, re.M)[1]
        if serie == "contexte":
            ok = [int(j) for j in jours.split(",")] == json.loads(re.search(r"jours: (\[.*?\])", ligne)[1])
        else:
            de, a = (jours.split("-") * 2)[:2]
            ok = f"de: {de}, a: {a} " in ligne
        if not ok:
            problemes.append(f"calendrier de {serie} : composants.js et {fichier}.yml ne donnent pas les mêmes jours")


def verifier_blocs(page, vue, problemes, dossier):
    """Ouvre chaque vue de chaque bloc visible et télécharge ses fichiers."""
    nb = 0
    for bloc in page.locator(".bloc-vues:visible").all():
        nb += 1
        nom = f"{vue} #{bloc.get_attribute('id')}"
        for bouton in bloc.locator(".vues button").all():
            bouton.click()
            v = bouton.get_attribute("data-vue")
            attendu = {"tableau": ".bloc-zone tbody tr", "carte": ".bloc-zone svg.carte path", "graphique": ".bloc-zone svg"}[v]
            try:
                bloc.locator(attendu).first.wait_for(state="attached", timeout=4000)
            except Exception:
                problemes.append(f"{nom} : vue {v} vide")
                continue
            for extension in ("csv",) if v == "tableau" else ("png",):
                with page.expect_download(timeout=8000) as t:
                    bloc.locator(f"[data-f={extension}]").click()
                chemin = Path(dossier) / t.value.suggested_filename
                t.value.save_as(chemin)
                if extension == "png" and (chemin.read_bytes()[:4] != b"\x89PNG" or chemin.stat().st_size < 8000):
                    problemes.append(f"{nom} : PNG vide")
                if extension == "csv":
                    lignes = list(csv.reader(chemin.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
                    if len(lignes) < 2 or lignes[0][-1] != "Source" or not lignes[1][-1] or len({len(x) for x in lignes}) != 1:
                        problemes.append(f"{nom} : CSV incomplet")
        if "Source :" not in bloc.locator(".bloc-pied").inner_text():
            problemes.append(f"{nom} : source absente")
    return nb


# --- Contrôle de la version anglaise : aucune phrase française ne doit rester ---
MOTS_FR = set("le la les des du une et pour sur avec dans est sont aux par ou pas qui que au ces cette entre depuis selon mois taux jours données chiffres".split())
# Noms propres et titres officiels laissés en français (lieux, sources, licences)
NOMS_PROPRES = ["Banque de France", "Licence Ouverte", "Licence ouverte", "Journal officiel", "Rivière du Rempart", "Rivière des Anguilles",
    "Rivière Noire", "Rivière", "Trou aux Biches", "Trou d'Eau Douce", "Baie du Tombeau", "Centre de Flacq", "Pointe aux Piments", "Mare aux Vacoas",
    "Côte d'Or", "Flic-en-Flac", "Le Morne", "La Gaulette", "La Ferme", "La Cambuse", "Saint-Pierre", "Saint Pierre", "Grande Rivière Sud-Est",
    "Bel Ombre", "Bel Air", "Chemin Grenier", "Quartier Militaire", "Roches Noires", "Poste Lafayette", "Terre Rouge", "Petite Rivière", "Plaines Wilhems",
    "Répertoire des entreprises", "Bulletin officiel des annonces civiles et commerciales", "Fichier des entreprises", "Données et méthode", "La Réunion", "Réunion"]
def phrases_francaises(texte):
    """Lignes de la version anglaise qui ressemblent à du français."""
    trouvees = []
    for ligne in texte.splitlines():
        brut = ligne
        if re.match(r"^\s*\d+[AB]?\s+—\s", ligne):      # liste des départements : noms propres
            continue
        ligne = re.sub(r"[A-ZÀ-Ý][\w'’]*(?:-[\w'’]+)+", " ", ligne)   # noms composés : Seine-et-Marne, Bouches-du-Rhône
        for n in NOMS_PROPRES:
            ligne = ligne.replace(n, " ")
        if re.search(r"https?://", ligne):
            continue
        mots = re.findall(r"[a-zàâçéèêëîïôûùüÿœ']+", ligne.lower())
        fr = [m for m in mots if m in MOTS_FR]
        accents = [m for m in mots if re.search(r"[àâçéèêëîïôûùüœ]", m)]
        if len(fr) >= 2 or (fr and accents) or len(accents) >= 2:
            trouvees.append(brut.strip()[:90])
    return trouvees


def main():
    problemes = [f"{p.relative_to(DOCS)} : version périmée, lancer python outils/version_fichiers.py" for p in pages_perimees()]
    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Silencieux, directory=str(DOCS)))
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{serveur.server_port}/"
    pages = sorted(str(p.parent.relative_to(DOCS)).replace(".", "", 1) for p in DOCS.rglob("index.html"))
    pages = [p + "/" if p else "" for p in pages]
    verifier_chronologie(problemes)
    verifier_calendrier(problemes)
    vues = [v for p in pages for v in ([p + "#" + o for o in ONGLETS] if p == "indice1/" else [p])]
    liens, ancres = [], {}

    nb_blocs, telechargements = 0, tempfile.mkdtemp()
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
                caches = page.evaluate("""() => [...document.querySelectorAll('.onglets [aria-current="page"], .themes [aria-current="page"], .mos-nom')].filter(e => {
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
                    liens += [(vue, h) for h in page.evaluate("[...document.querySelectorAll('a[href]')].map(a => new URL(a.getAttribute('href'), location.href).href)")]
                    if [t.strip() for t in page.locator(".hdr nav .it > a").all_inner_texts()] != MENU:
                        problemes.append(f"{vue or 'accueil'} : menu différent")
                    if adresse and page.locator("nav.fil li").count() < 2:
                        problemes.append(f"{vue} : fil d'Ariane absent")
                    if adresse.startswith("actifs/"):
                        dehors = page.evaluate("[...document.querySelectorAll('.page a')].filter(a => !a.closest('.nav, .hdr, .contexte')"
                                               " && /\\/(marches|indice1|ipch)\\//.test(a.pathname)).map(a => a.textContent)")
                        problemes += [f"{vue} : lien vers Marchés hors du bloc de contexte — {t}" for t in dehors]
                        if page.locator(".contexte").count() != 1:
                            problemes.append(f"{vue} : il faut un seul bloc « Contexte de marché »")
                        if adresse != "actifs/" and page.locator("h2").all_inner_texts() != GABARIT:
                            problemes.append(f"{vue} : gabarit d'actif non respecté")
                    if adresse.startswith(RUBRIQUE_MARCHES):
                        if page.locator(".themes a").all_inner_texts() != THEMES or page.locator('.themes [aria-current="page"]').count() != 1:
                            problemes.append(f"{vue} : onglets de Marchés différents")
                    externes = page.evaluate("""() => [...document.querySelectorAll('.bloc-externe')].filter(e => !e.hidden && e.offsetParent).map(e =>
                      !!e.closest('.paire')?.querySelector('.bloc-castorq svg, .bloc-castorq table') && /Source :/.test(e.textContent) && /Licence :/.test(e.textContent)
                      && !!e.querySelector('.fraicheur') && getComputedStyle(e).borderTopStyle === 'dashed')""")
                    if not all(externes):
                        problemes.append(f"{vue} : série externe seule, ou sans source, licence ou date")
                    if adresse in ("marches/taux/", "marches/credit/") and not externes:
                        problemes.append(f"{vue} : bloc de contexte absent")
                    if adresse.startswith(("indice1/", "marches/", "ipch/", "actifs/fonds")) and not page.locator(".fraicheur").count():
                        problemes.append(f"{vue} : date des données absente")
                    nb_blocs += verifier_blocs(page, vue, problemes, telechargements)
                    if adresse == "donnees-methode/":
                        for s in SERIES:
                            if not page.locator(f"#controles-{s} li").count():
                                problemes.append(f"{vue} : contrôles absents — {s}")
                page.close()
            # Version anglaise de la même vue (?lang=en), à la largeur ordinateur
            adresse, ancre = urldefrag(vue)
            page = ouvrir(adresse + "?lang=en" + ("#" + ancre if ancre else ""))
            if page.evaluate("document.documentElement.lang") != "en":
                problemes.append(f"{vue or 'accueil'} (EN) : la page ne passe pas en anglais")
            problemes += [f"{vue or 'accueil'} (EN) : reste en français — {t}" for t in phrases_francaises(page.inner_text("body"))]
            problemes += [f"{vue or 'accueil'} (EN) : libellé non traduit — {t}" for t in page.evaluate("typeof MANQUANTS === 'undefined' ? [] : [...MANQUANTS]")]
            page.evaluate("localStorage.removeItem('cq-langue')")   # la vue suivante repart en français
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
        for partagee, condition in VUES_PARTAGEES:
            page = ouvrir(partagee)
            if not page.evaluate(f"!!({condition})"):
                problemes.append(f"vue partagée {partagee} : filtres non repris")
            page.close()
        # Sélecteur unique : les chiffres et chaque bloc doivent réagir, et l'adresse aussi
        page = ouvrir("actifs/fonds-de-commerce/")
        etat = "[...document.querySelectorAll('.reperes .valeur')].map(e => e.textContent).join() "
        avant = page.evaluate(etat)
        page.select_option("#choix-type", "restaurant")
        attenues = page.evaluate("[...document.querySelectorAll('#graph-valeur, #graph-liquidite, #graph-achat-revente, #graph-decote')].filter(b => b.querySelectorAll('g[opacity]').length).length")
        if page.evaluate(etat) == avant or attenues != 4 or "secteur=restaurant" not in page.url \
                or "Restaurant" not in page.inner_text("#note-annees") or not page.locator("#graph-achat tr.actif").count():
            problemes.append("actifs/fonds-de-commerce/ : le sélecteur ne pilote pas tous les blocs")
        page.select_option("#choix-type", "optique")   # type absent de certaines mesures
        if "n.p." not in page.evaluate(etat) or not page.locator(".absence:visible").count():
            problemes.append("actifs/fonds-de-commerce/ : un type non publié doit être signalé")
        page.close()
        navigateur.close()

    internes = {(v, h) for v, h in liens if h.startswith(base)}
    for vue, href in sorted(internes):
        adresse, ancre = urldefrag(urljoin(base, href)[len(base):])
        adresse = adresse.split("?")[0]
        if adresse not in ancres:
            problemes.append(f"{vue or 'accueil'} : lien vers une page absente — {adresse}")
        elif ancre and ancre not in ancres[adresse]:
            problemes.append(f"{vue or 'accueil'} : lien vers une section absente — {adresse}#{ancre}")

    serveur.shutdown()
    print(f"{len(vues)} vues × {len(LARGEURS)} largeurs, {nb_blocs} blocs, {len(internes)} liens internes, {len(ANCIENNES)} anciennes adresses.")
    if problemes:
        print("\n".join(f"[ÉCHEC] {p}" for p in dict.fromkeys(problemes)))
        sys.exit(1)
    print("Aucun problème.")


if __name__ == "__main__":
    main()
