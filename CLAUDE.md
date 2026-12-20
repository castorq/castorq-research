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
