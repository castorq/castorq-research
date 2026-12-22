# Règles du dépôt castorq-research (pour Claude)

- Le fondateur, Martin, ne code pas : tout le code est écrit par Claude, commenté en français, un script par étape.
- Référence méthodologique : Note méthodologique V1 (17 décembre 2026). En cas de doute, elle fait foi.
- Indice 1 : unité de compte = unité légale (SIREN), pas l'établissement. Secteur et département pris dans Sirene (siège), jamais dans le texte du BODACC.
- Défaillances : une seule ouverture par entreprise et par épisode ; une conversion (RJ → LJ) n'est pas une nouvelle défaillance. Deux séries : « tous jugements d'ouverture » et « RJ + LJ » (comparable Banque de France).
- Nomenclature : NAF 2025 uniquement pour les chiffres publiés (premier stock Sirene en NAF 2025 : 5-6 janvier 2027).
- Secteur × département : publié seulement en cumul 12 mois glissants, avec seuil minimal ; sinon secteur × France et département × tous secteurs.
- Ne jamais versionner de données individuelles (Sirene, BODACC brut) : uniquement des agrégats. Les fichiers bruts vont dans `cache/` (ignoré par Git).
- Aucune clé d'API dans le code : uniquement dans les Secrets GitHub.
- Pas d'insinuation : on publie des taux, jamais de lien suggéré entre un secteur et une activité illégale.
- Indice 3 : aucune donnée interne à l'employeur de Martin, jamais.
- Licences : toute nouvelle source a sa ligne dans `sources_licences.csv` (étiquette Etalab / ODbL / non commerciale / conditions d'utilisation, usage commercial, mention) AVANT d'écrire le code ; le contrôle n° 8 bloque sinon. La vitrine n'utilise que des sources compatibles avec un usage commercial.
- Site : quatre rubriques au menu (Accueil, Actifs et garanties, Marchés, Données et méthode) ; « Recherche » s'ajoute avec la première note. Un chiffre qui porte sur un actif va dans Actifs et garanties, un chiffre qui porte sur un secteur ou une population d'entreprises va dans Marchés. Les rubriques sont une navigation, pas de nouvelles séries. Une classe d'actifs n'a sa page que lorsqu'elle a du contenu ; sinon, elle figure seulement dans le tableau de couverture (`docs/actifs/index.html`).
- La décote des fonds de commerce ne s'affiche jamais sans la part des fonds vendus : elle ne porte que sur les fonds qui ont trouvé un acheteur.
- Toute nouvelle source renseigne aussi `couverture`, `fiabilite` (Élevée / Moyenne / Indicative) et `limite` dans `sources_licences.csv`.
- Structure du site : trois niveaux au maximum (rubrique > page > section), fil d'Ariane partout, un lien annonce où il mène. Dans Actifs et garanties, aucun lien vers Marchés hors du bloc « Contexte de marché » en bas de page.
- Gabarit d'une page d'actif : copier `docs/actifs/fonds-de-commerce/index.html` ; sections dans le même ordre, une section sans donnée affiche « Non mesuré à ce jour ».
- Sources, méthode et contrôles de toutes les séries : uniquement dans Données et méthode ; les autres pages y renvoient et ne gardent que les définitions utiles à la lecture.
- Avant de pousser une branche qui touche à `docs/` : `python outils/test_site.py` doit passer. Une adresse supprimée doit continuer de mener au bon endroit.
