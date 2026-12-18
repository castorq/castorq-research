# CastorQ Research

Laboratoire indépendant qui publie des indicateurs avancés du risque de crédit sur les actifs servant de garantie (fonds de commerce, propriété intellectuelle, catalogues de droits), à partir de données ouvertes.

> Ce fichier sera complété à l'étape 8 (méthode, sources, limites).

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `commun/` | Code partagé par tous les indices (accès BODACC, charte graphique) |
| `indice1/` | Scripts de l'Indice 1 — Défaillances et survie des entreprises (France) |
| `data/indice1/` | Résultats publiés de l'Indice 1 (CSV agrégés uniquement) |
| `graphiques/indice1/` | Graphiques PNG de l'Indice 1 |
| `.github/workflows/` | Calendriers d'exécution automatique (un par indice) |

Les fichiers bruts téléchargés (BODACC, Sirene) sont stockés dans `cache/`, qui n'est jamais versionné : seuls les agrégats sont publiés.

## Sources

- BODACC (DILA) — Licence Ouverte
- Base Sirene (Insee) — Licence Ouverte 2.0

## Licence

Code sous licence MIT. Les données sources restent sous leur licence d'origine.
