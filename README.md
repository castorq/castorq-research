# CastorQ Research

Laboratoire indépendant qui publie des indicateurs avancés du risque de crédit sur les actifs servant de garantie (fonds de commerce, propriété intellectuelle, catalogues de droits), à partir de données ouvertes. Une seule question guide tout : **combien vaut une garantie quand l'emprunteur va mal ?**

Ce dépôt contient le code complet et les résultats publiés. Chaque chiffre peut être recalculé à partir des sources publiques en lançant les scripts.

**Site public : https://castorq.github.io/castorq-research/** — mis à jour automatiquement chaque mois.

---

# Indice 1 — Défaillances et survie des entreprises (France)

**Méthode version 1.1 — décembre 2026.** Publication mensuelle automatique, le 3 de chaque mois.

## ⚠️ À lire avant d'utiliser les chiffres

1. **La survie publiée est une survie ADMINISTRATIVE.** Une entreprise qui a cessé toute activité mais n'a jamais été radiée est comptée vivante. Les taux de survie sont donc un **plafond** : la survie économique réelle est plus faible. À titre de repère, nous trouvons 77 % de sociétés encore en vie 5 ans après leur création en 2018 ; l'Insee, qui interroge directement les entreprises, publie environ 71 % pour la même génération.
2. **Deux taux de défaillance, qui ne disent pas la même chose.** Le taux « toutes entreprises » est très bas dans les secteurs remplis de micro-entrepreneurs, qui s'arrêtent sans procédure collective. Pour un prêteur, le taux « sociétés » est généralement le plus pertinent.
3. **Le dernier mois est une estimation corrigée.** Le jour du calcul (le 3), environ 30 % de ses jugements ne sont pas encore parus au BODACC. Ses ouvertures sont corrigées du rythme de publication habituel (voir Méthode, § 3). Il devient définitif le mois suivant.

## Définitions, en clair

| Terme | Définition |
|---|---|
| **Entreprise** | Une unité légale, identifiée par son numéro SIREN. Une chaîne de 40 boulangeries détenue par une seule société compte pour **une** entreprise. |
| **Procédure de sauvegarde** | L'entreprise a des difficultés mais peut encore payer ses dettes ; elle demande la protection du tribunal pour se réorganiser. |
| **Redressement judiciaire** | L'entreprise ne peut plus payer ses dettes exigibles (cessation des paiements), mais un redressement paraît possible. Le tribunal ouvre une période d'observation, qui débouche sur un plan ou sur une liquidation. |
| **Liquidation judiciaire** | L'entreprise est en cessation des paiements et son redressement est manifestement impossible. L'activité s'arrête et ses biens sont vendus pour payer les créanciers. |
| **Défaillance** | L'ouverture de l'une de ces trois procédures. Une entreprise ne compte qu'une fois sur 12 mois : un redressement suivi d'une liquidation quatre mois plus tard reste **une** défaillance. |
| **Taux de défaillance** | Sur 100 entreprises actives, combien ont été placées en procédure collective (sauvegarde, redressement ou liquidation judiciaire) au cours des 12 derniers mois. |
| **Taux « sociétés »** | Le même calcul, limité aux sociétés commerciales (SARL, SAS, SA…), sans les entrepreneurs individuels ni les micro-entrepreneurs. |
| **Taux de survie à N mois** | Sur 100 entreprises créées une année donnée, combien sont encore en vie N mois après leur création. |
| **Génération** | L'ensemble des entreprises créées la même année, suivies dans le temps (même logique que les courbes de défaut par génération en crédit structuré). |

## Sources

| Source | Producteur | Ce qu'on en utilise | Accès | Licence |
|---|---|---|---|---|
| BODACC — annonces commerciales | DILA | Jugements d'ouverture de procédures collectives, depuis janvier 2015 | API OpenDataSoft, sans clé | Licence Ouverte |
| Base Sirene — fichiers stock | Insee | Entreprises : dates de création et de cessation, activité (NAF 2025), forme juridique, département du siège | Fichiers Parquet sur data.gouv.fr, sans clé | Licence Ouverte 2.0 |
| Table de correspondance NAF rév. 2 → NAF 2025 | Insee | Choix des codes des secteurs suivis | insee.fr | — |
| Défaillances d'entreprises | Banque de France | Contrôle de cohérence uniquement (non republié) | API Webstat (clé gratuite, rangée dans les Secrets GitHub) | — |

L'adresse et la date exactes des fichiers Sirene utilisés chaque mois sont enregistrées dans [`data/indice1/sources_sirene.json`](data/indice1/sources_sirene.json).

## Méthode

### 1. Défaillances (numérateur) — `indice1/etape2_bodacc.py`
- On télécharge les annonces BODACC de la famille « procédures collectives » et l'on garde les jugements d'ouverture de sauvegarde, de redressement et de liquidation. Les conversions (redressement → liquidation), résolutions de plan, extensions et clôtures ne sont pas comptées.
- Depuis mi-2025, les tribunaux judiciaires (Alsace-Moselle, non-commerçants) publient leurs ouvertures sous l'étiquette générique « Autre jugement et ordonnance » : le script les retrouve en lisant le début du texte de l'annonce. Chaque ligne indique si elle a été classée par l'étiquette officielle ou par le texte.
- Les défaillances sont datées par le **jour du jugement**, pas par la date de publication.

### 2. Entreprises actives (dénominateur) — `indice1/etape3_sirene.py`
- Une entreprise est active au 1er du mois si l'historique Sirene la marque « active » ce jour-là.
- **Entreprises en sommeil exclues** : 1,5 million d'unités légales sont « actives » dans Sirene mais n'ont reçu aucun code NAF 2025, car l'Insee ne reclasse pas les unités en sommeil. Ce sont surtout des entreprises mortes jamais radiées ; les garder ferait baisser artificiellement les taux.
- Département = celui de l'établissement siège.

### 3. Taux — `indice1/etape4_taux.py`
- Secteur, département et forme juridique viennent de Sirene, via le SIREN — jamais du texte du BODACC.
- Taux 12 mois = défaillances des 12 derniers mois ÷ moyenne des entreprises actives sur ces 12 mois. C'est le taux principal ; le taux mensuel annualisé est aussi publié mais il est très saisonnier (creux d'août, vacations judiciaires).
- Secteur × département : publié uniquement en 12 mois glissants, et masqué si le secteur compte moins de 1 000 entreprises dans le département.
- **Correction du mois provisoire** (`indice1/correction_provisoire.py`). Le délai médian entre un jugement et sa parution au BODACC est de 10 jours : le 3 du mois, on ne connaît qu'environ 70 % des jugements du mois précédent. Sans correction, le cumul 12 mois serait sous-estimé d'environ 3 %, et le sens d'évolution d'un mois sur l'autre serait faux 6 fois sur 10. Pour le mois provisoire et les deux précédents, on mesure le taux de complétude habituel : sur les 24 mois complets antérieurs, la part des jugements déjà parus au même nombre de jours après la fin du mois (médiane). Les ouvertures connues sont divisées par ce taux. La correction n'utilise que le passé ; elle ne s'applique qu'au mois provisoire, les mois définitifs restent bruts. Le taux est national : un tribunal ou un secteur qui publie plus lentement que la moyenne reste un peu sous-estimé.
- **Test de la correction** (`outils/test_avance.py`, résultats dans `data/indice1/test_avance/`). On reconstitue, pour chaque mois de 2016 à 2026 hors Covid, ce qui aurait été publié le 3 du mois suivant, et on le compare au chiffre final :

  | Version | Écart moyen au cumul 12 mois final | Bon sens d'évolution sur 1 mois (mouvements > 0,5 %) | Bon sens sur 1 an |
  |---|---|---|---|
  | Provisoire brut | −2,8 % | 38 % | 96 % |
  | Provisoire corrigé | ±0,75 % | 82 % | 100 % |
  | Définitif (le 3 de M+2) | ±0,3 % | 100 % | 99 % |

  La Banque de France publie le mois M vers le 4 à 9 du mois M+2 : l'estimation corrigée de CastorQ la précède d'environ un mois. Les deux séries comptent les mêmes jugements : l'avance est une avance de publication, pas une prévision.

### 4. Survie — `indice1/etape5_survie.py`
- Une entreprise est morte à la **première** de ces deux dates : sa radiation dans Sirene, ou son jugement de **liquidation** au BODACC (Sirene radie en moyenne 8 mois après le jugement). Un redressement ou une sauvegarde ne valent pas décès.
- Une génération n'est publiée à N mois que si toutes ses entreprises ont atteint cet âge.

### 5. Secteurs suivis (nomenclature NAF 2025) — `indice1/secteurs.py`

| Secteur | Codes NAF 2025 | Remarque |
|---|---|---|
| Hébergement et restauration | 55.xx et 56.xx | Famille complète : hôtels (55.10Y), autres hébergements (55.20Y à 55.90Y), restauration traditionnelle (56.11G, 56.11H), restauration rapide fixe (56.11J), restauration mobile (56.12Y), traiteurs et restauration collective (56.21Y, 56.22Y, 56.40Y), bars et débits de boissons (56.30Y) |
| ↳ Restauration rapide (sous-indice) | 56.11J + 56.12Y | Regroupement fixe + mobile, recalculé à l'étape 4 |
| Boulangerie-pâtisserie | 10.71H + 10.71J | |
| Films, télévision et musique | 59.11G à 59.11K, 59.12Y à 59.14Y, 59.20Y, 60.10Y, 60.20G, 60.20H | Production audiovisuelle, films publicitaires, cinéma, animation, post-production, distribution, salles, musique, radio, télévision, vidéo à la demande |
| Édition | 58.11Y à 58.21Y | Livres, journaux, revues, autres éditions, jeux vidéo (logiciels classés en télécoms et informatique) |
| Publicité et médias en ligne | 73.11Y, 73.12Y, 60.31Y, 60.39Y, 63.91Y, 63.92Y | Agences, régies, agences de presse, portails et contenus en ligne |
| Télécoms et informatique | 61.xx, 58.29Y, 62.xx, 63.10Y | Télécoms, logiciels, programmation, conseil, infogérance, data centers et hébergement |
| Location de matériel | 77.11Y à 77.40H (sauf biens personnels), 77.51Y, 77.52Y | **SNC exclues** (catégorie juridique 5202) : en voitures et « autres équipements », ce sont surtout des sociétés de portage créées en série, sans flotte exploitée (47 % des sociétés de 77.11Y, 82 % de 77.39Y) |
| Énergie et infrastructures | 35.11Y à 35.16Y, 42.11Y à 42.99Y, 52.21Y à 52.23Y | Production d'électricité (renouvelable et non renouvelable réunis : les sociétés classées « non renouvelable » portent surtout des noms solaires et éoliens), réseaux, génie civil, services aux transports |
| Naval, nautisme et aéronautique | 30.11Y à 30.13Y, 30.31Y, 30.32Y, 33.15Y, 33.16Y, 50.xx, 51.xx | Construction et réparation, transport maritime, fluvial et aérien |
| Tourisme et loisirs | 79.11Y, 79.12Y, 79.90Y, 93.11Y à 93.19Y, 93.21Y, 93.29Y, 90.20Y, 90.31G, 90.31H, 90.39G, 90.39H | Agences de voyage et voyagistes, sport et salles de remise en forme, parcs et loisirs (parcs d'attractions, escape games, bowlings, discothèques), spectacle vivant ; hôtels et campings restent dans l'hébergement-restauration ; fidélité des codes rév. 2 de 91 à 100 % |
| Biens d'équipement | divisions 28 et 29 | Machines et automobile |
| *Filière médias (regroupement)* | 59.11G à 59.14Y, 59.20Y, 58.21Y | Calculée en plus des familles : production, post-production, distribution et projection de films et de programmes, musique, jeux vidéo. 7 entreprises sur 10 sont des indépendants : lire de préférence le taux des sociétés commerciales |
| Holdings (série complémentaire) | 64.21Y | Ex-64.20Z |

**Règle de publication** : un secteur ou un sous-secteur n'affiche son taux que s'il compte au moins 20 défaillances sur 12 mois.

Les codes NAF rév. 2 (entreprises cessées) ne sont retenus que si au moins 80 % de leurs entreprises actives tombent dans le sous-secteur en NAF 2025. Les sous-secteurs créés par la NAF 2025 (animation, télévision, vidéo à la demande, camions, routes et autoroutes) n'ont donc pas d'historique fiable avant 2027 : leur taux est sous-estimé.

**Lecture pour l'infrastructure** : les sociétés de projet (parcs éoliens, concessions, data centers) passent rarement par le tribunal ; leur dette se restructure en privé. Le taux mesure surtout les PME qui les entourent (génie civil, réseaux, maintenance) : c'est un indicateur de tension de la chaîne, pas du risque des actifs eux-mêmes.

En plus de ces secteurs suivis, les taux sont publiés pour les **22 grands secteurs** de la NAF 2025 (sections A à V), qui couvrent toute l'économie. Les tables de passage utilisées sont dans `indice1/referentiels/` (Insee, Licence Ouverte) : division → section, et code NAF rév. 2 → code NAF 2025 principal pour les entreprises cessées.

Les entreprises **cessées** n'ont jamais de code NAF 2025 : elles sont classées avec leur ancien code NAF rév. 2. Sans cette règle, une génération ne contiendrait que ses survivantes et la survie afficherait 100 %.

## Limites connues

- **Survie administrative** (voir en tête) : les taux de survie sont un plafond.
- **Écart avec la Banque de France** : notre série « redressements + liquidations » représente environ 96 % de celle de la Banque de France (cumul 12 mois, 2026), de façon stable. L'écart restant vient probablement des autres canaux d'alimentation de la base FIBEN et de sa méthode de révision.
- **Construction** (grand secteur F) : environ 85 % du chiffre de la Banque de France, en partie parce que la NAF 2025 sort la promotion immobilière du secteur.
- **Sous-secteurs** (restauration mobile, animation, télévision, vidéo à la demande, camions, routes et autoroutes) sous-estimés : une entreprise radiée perd son code NAF 2025 et ne peut plus être rattachée à son sous-secteur. Elle reste comptée dans le total du secteur. Ce biais disparaît pour les entreprises fermées après janvier 2027.
- **Radiations de fin d'année** : environ 400 000 entreprises, surtout des micro-entrepreneurs, sont radiées d'un coup chaque 31 décembre. Elles gonflent le dénominateur « toutes entreprises » pendant l'année.
- **Entreprises en sommeil** : environ 1 % des défaillances visent des entreprises en sommeil, comptées au numérateur mais pas au dénominateur (léger biais à la hausse).
- **Mayotte** : couverture incertaine (14 défaillances par an pour près de 32 000 entreprises, dix fois moins que la moyenne), probablement une sous-publication au BODACC.
- **Collectivités d'outre-mer** (Polynésie, Nouvelle-Calédonie, Saint-Pierre-et-Miquelon…) exclues : elles ne publient pas au BODACC.
- **Rupture de nomenclature** : le passage à la NAF 2025 (fichiers Sirene des 5 et 6 janvier 2027) rend les secteurs non directement comparables aux séries publiées en NAF rév. 2.

## Contrôles automatiques

Avant chaque publication, `indice1/etape7_controles.py` vérifie la série. **Si un contrôle bloquant échoue, rien n'est publié.** Le résultat est publié dans [`data/indice1/controles.json`](data/indice1/controles.json).

| Contrôle | Alarme si… |
|---|---|
| Volume | le cumul 12 mois des défaillances bouge de plus de 5 % en un mois |
| Mois isolé | le dernier mois s'écarte de plus de 40 % du même mois un an avant |
| Tribunal disparu | un tribunal habituellement actif (≥ 20 ouvertures par mois) tombe à zéro |
| SIREN | plus de 10 % des défaillances n'ont pas de SIREN |
| Stock Sirene | le nombre d'entreprises actives bouge de plus de 5 % en un mois |
| Banque de France | le rapport CastorQ / Banque de France sort de la fourchette 93–99 % |
| Lecture des prix de vente | moins de 95 % des prix cités dans les annonces de vente sont lus, pour une année depuis 2015 |
| Correction du provisoire (non bloquant) | le taux de complétude sort de 50–100 %, ou varie de plus de 40 points sur les 24 mois de référence (l’écart habituel, autour de 30 points, vient des jours fériés et des fins de semaine) |

## Fichiers publiés (`data/indice1/`)

| Fichier | Contenu |
|---|---|
| `taux_secteurs.csv` | Taux par secteur et sous-secteur, France, deux périmètres, par mois |
| `taux_departements.csv` | Taux par département, tous secteurs, deux périmètres, par mois |
| `taux_secteurs_departements_12m.csv` | Taux secteur × département, 12 mois glissants, avec masquage |
| `survie_cohortes.csv` | Survie à 12, 24, 36 et 60 mois par génération et secteur |
| `bodacc_ouvertures_mensuelles.csv` | Défaillances par mois, département (BODACC) et type, depuis 2015 |
| `sirene_stock_actif.csv` | Entreprises actives au 1er du mois, par département, secteur, forme juridique |
| `sirene_creations_mensuelles.csv` | Créations d'entreprises par mois (dont holdings) |
| `taux_anciennete.csv` | Taux par ancienneté de l'entreprise au jugement (moins d'1 an, 1-2, 2-3, 3-5, 5-10, 10 ans et plus), ensemble et secteurs suivis |
| `sirene_stock_anciennete.csv` | Entreprises actives au 1er du mois, par secteur, forme juridique et ancienneté |
| `rebond_redressements.csv` | Issue des redressements (et sauvegardes) à 12 et 18 mois, par année d'ouverture : plan, cession, liquidation, en cours ; ensemble, secteurs suivis, grands secteurs |
| `rechute_apres_plan.csv` | Part des plans de redressement suivis d'une liquidation dans les 36 mois, par année du plan |
| `issues_liquidations.csv` | Liquidations par année de début : part clôturée à 12, 24 et 36 mois, part avec dépôt d'un projet de répartition (il restait de l'argent à distribuer), part clôturée pour extinction du passif |
| `correction_provisoire.csv` | Taux de complétude utilisés pour corriger le mois provisoire et les deux précédents, avec les extrêmes observés sur les 24 mois de référence |
| `test_avance/` | Résultats du test de l'avantage : précision du provisoire (brut et corrigé) contre le chiffre final, et test des sous-séries avancées |
| `decote_cession.csv` | Décote des fonds de commerce vendus par une entreprise en liquidation : prix médian en procédure contre hors procédure, par secteur, type de fonds et période, avec une variante à département égal. Apports, fusions et donations exclus. **Corrigé le 22 décembre 2026** : environ 150 000 prix écrits avec un point décimal depuis 2019 n'étaient pas lus (décote médiane 2015-2026 : 68 % au lieu de 65 %). **Plafond** de la décote due à la vente forcée : le BODACC ne donne ni le chiffre d'affaires ni la taille du fonds, et les fonds vendus en liquidation sont souvent plus petits ou moins rentables |
| `liquidite_garanties.csv` | Liquidité des garanties : part des entreprises liquidées dont le fonds de commerce est vendu (vente publiée au BODACC, vendeur identifié par son SIREN) dans les 12 et 24 mois, et délai médian jusqu'à la vente, par année d'ouverture, secteur et type de fonds. Colonne `population` : `toutes` les liquidations, ou `fonds_achete` (achat d'un fonds publié au BODACC dans les 7 ans avant la liquidation, sans revente entre-temps ; ce n'est pas l'ensemble des détenteurs). `part_vendue_ou_plan_24m` ajoute les plans de cession, dispensés d'annonce de vente. **Plancher** : le matériel vendu aux enchères, les stocks et les actifs vendus à l'unité n'apparaissent pas au BODACC |
| `fonds_achat_revente.csv` | Prix de revente d'un même fonds en part de son prix d'achat, en liquidation et hors procédure, par type de fonds : médiane et quartiles. Entreprises ayant un seul achat et une seule vente publiés, dans le même département |
| `ventes_lecture_prix.csv` | Par année : annonces de vente qui citent un prix, et part des prix effectivement lus (contrôle n° 9) |
| `procedures_a_suivre.csv` | Sociétés et associations d'au moins 20 salariés (tranche Sirene) ayant ouvert une sauvegarde, un redressement ou une liquidation dans les 12 derniers mois : nom, secteur, département du siège, tranche d'effectif et son année, procédure, date, tribunal, dernier événement publié au BODACC. Jamais d'entrepreneur individuel (le nom serait celui d'une personne). Faits publics uniquement, sans commentaire |
| `bodacc_suites_mensuelles.csv` | Suites des procédures publiées au BODACC (plans, conversions, clôtures, répartitions), par mois |
| `taux_grands_secteurs.csv` | Taux par grand secteur (22 sections NAF 2025), France, deux périmètres, par mois |
| `taux_grands_secteurs_departements_12m.csv` | Grand secteur × département, 12 mois glissants (nombre toujours publié ; taux masqué sous 1 000 entreprises) |
| `sirene_stock_grands_secteurs.csv` | Entreprises actives au 1er du mois, par département, grand secteur, forme juridique |
| `sources_sirene.json` | Fichiers Sirene utilisés (adresse, date) |
| `controles.json` | Résultat des contrôles du mois |

Seuls des agrégats sont publiés. Les données individuelles téléchargées restent dans `cache/`, qui n'est jamais versionné. Les graphiques du mois sont dans `graphiques/indice1/`.

## Site public (`docs/`)

Le site est publié par GitHub Pages depuis le dossier `docs/`, sans dépendance externe : une page d'accueil (`docs/index.html`), les rubriques Actifs et garanties (`docs/actifs/`, dont `fonds-de-commerce/`), Marchés (`docs/marches/`, qui mène aux trois thèmes Défaillances `docs/indice1/`, Financement `docs/marches/financement/` et Prix `docs/ipch/`, puis à deux pages de contexte, `taux/` et `credit/`) et Données et méthode (`docs/donnees-methode/` : répertoire des sources écrit par `commun/sources_site.py`, méthode et contrôles du mois de toutes les séries), des fonctions communes (`docs/assets/commun.js`) et une feuille de style commune (`docs/assets/castorq.css`) que remplacera la future identité de marque. La page de l'indice 1 lit deux fichiers préparés à l'avance : `docs/donnees/indice1.json` (écrit chaque mois par `indice1/etape8_site.py`) et `docs/assets/departements.json` (fond de carte, IGN Admin Express, Licence Ouverte, généré une fois par `outils/fond_de_carte.py`). La page ne refait aucun calcul.

**Composants communs** (`docs/assets/composants.js`, objet `CQ`) : bloc graphique / tableau / carte avec source, CSV et PNG ; badge « données au … / prochaine publication » ; filtres dans l'adresse (`?secteur=`, `departement`, `periode`, `perimetre`, `pays`) ; courbes avec événements repérés ; séries de contexte.

**Séries de contexte** (`contexte/`, `data/contexte/`) : séries d'Eurostat, de la BCE (dont l'enquête sur la distribution du crédit bancaire, France) et de l'Urssaf (procédures collectives des entreprises employeuses, sous ODbL : fichiers à part `data/contexte/urssaf_procedures.csv` et `docs/donnees/contexte_urssaf.json`, réunis seulement à l'affichage), reprises sans modification et affichées à côté d'une série CastorQ. Les chiffres de la Banque de France (nombre de défaillances et poids en crédits sur 12 mois) sont cités, sans recalcul, à côté des chiffres CastorQ (section « Repères officiels » de la page Défaillances). Liste dans `contexte/referentiel.py`, mise à jour les 8 et 22 de chaque mois par [`.github/workflows/contexte_bimensuel.yml`](.github/workflows/contexte_bimensuel.yml).

**Chronologie des événements** (`docs/donnees/evenements.csv`) : tenue à la main. Une ligne par événement, quatre colonnes séparées par des points-virgules : date (AAAA-MM-JJ), catégorie (Droit, Soutien public, Politique monétaire, Choc économique), une phrase de 140 signes au plus sans point-virgule, lien officiel.

Avant de proposer une modification du site : `python outils/test_site.py` (pages, liens, gabarit, anciennes adresses, affichage sur téléphone). Les anciennes adresses `indice1/#tendances` et `indice1/#methode` renvoient vers les nouvelles pages.

Le graphique de survie du site montre toujours les sociétés commerciales : pour l'ensemble des entreprises, la survie est faussée par les radiations massives de micro-entrepreneurs en fin d'année.

## Refaire les calculs

```bash
pip install -r requirements.txt
python indice1/etape2_bodacc.py      # environ 7 min la première fois (historique depuis 2015)
python indice1/etape3_sirene.py      # télécharge environ 4 Go de fichiers Sirene
python indice1/etape4_taux.py
python indice1/etape5_survie.py
python indice1/etape6_graphiques.py
python indice1/etape7_controles.py
python indice1/etape8_site.py
```

L'automatisation mensuelle est décrite dans [`.github/workflows/indice1_mensuel.yml`](.github/workflows/indice1_mensuel.yml).

## Sources et licences

Chaque source interrogée par le code est étiquetée dans [`sources_licences.csv`](sources_licences.csv) : licence, étiquette (Etalab / ODbL / non commerciale / conditions d'utilisation), usage commercial permis ou non, mention obligatoire, date de vérification. Le contrôle n° 8 bloque la publication si le code interroge un domaine absent de ce fichier. Règle : la vitrine n'utilise que des sources compatibles avec un usage commercial ; une source non commerciale reste au labo. À ce jour, les données de la Banque de France sont signalées « à vérifier » : elles ne servent qu'à un contrôle, à une citation et à la page Financement, et la licence de leur jeu de données est relevée automatiquement chaque mois.

## Historique de la méthode

| Version | Date | Changement | Effet sur la série |
|---|---|---|---|
| 1.0 | 17/12/2026 | Note méthodologique initiale | — |
| 1.9 | 20/12/2026 | Lisibilité : filière médias retirée du site (toujours calculée dans les données) ; Territoires : tableau par département pour chaque secteur suivi (seuil 1 000 entreprises) ; Tendances : rapport emplois / nombre et trois constats à règles fixées avant calcul (« défaillances concentrées sur les grandes entreprises », « contraction du tissu d'entreprises », « afflux de nouveaux entrants », `tendances/referentiel.py`) | Aucun sur les séries |
| 1.8 | 20/12/2026 | Défaillances pondérées par les effectifs (`etape4f_effectifs.py`) : part des salariés des entreprises actives employés par une entreprise entrée en procédure sur 12 mois ; tranche d'effectif Sirene (en général année N-2 : emplois exposés avant les difficultés), milieu de tranche (plancher : bas de tranche) ; recoupé avec les emplois menacés publiés par Altares. Concentration : défaillances de 50 salariés et plus (nombre, part en nombre et en emplois). Poids des défaillances en encours de crédit : série de la Banque de France citée, pas recalculée (`etape4g_bdf_encours.py`) | Aucun sur les taux en nombre ; nouvelle mesure en plus |
| 1.7 | 20/12/2026 | Filière médias (regroupement transversal) : division 59.1 entière (production, post-production, distribution et projection de films et de programmes), musique (59.20), jeux vidéo (58.21) ; radio et chaînes exclues. Table de passage NAF rév. 2 → NAF 2025 : `indice1/referentiels/filiere_medias_naf.csv` (fidélité à la filière ≥ 95 % pour chaque code rév. 2 retenu), contrôle n° 7 de cohérence. Par département : publiée seulement à partir de 1 000 entreprises de la filière | Aucun sur les séries existantes ; la filière ne s'additionne pas aux familles (une entreprise reste dans sa famille) |
| 1.6 | 20/12/2026 | Ajout du secteur « Tourisme et loisirs » (4 sous-secteurs) | Aucun sur l'ensemble, les départements, les grands secteurs et les autres secteurs ; historique recalculé depuis 2015 pour ce secteur |
| 1.5 | 20/12/2026 | Nouvelle liste de secteurs suivis : films-TV-musique, édition, publicité et médias en ligne, télécoms et informatique, location de matériel (hors SNC), énergie et infrastructures, naval et aéronautique, biens d'équipement ; retrait de la coiffure, des instituts de beauté, du tabac-presse, des auto-écoles et de la construction (toujours dans les grands secteurs) ; taux affiché à partir de 20 défaillances sur 12 mois | Aucun sur l'ensemble, les départements et les grands secteurs ; historique recalculé depuis 2015 pour les nouvelles familles |
| 1.4 | 18/12/2026 | Mois provisoire corrigé des jugements pas encore parus au BODACC (taux de complétude habituel) | Dernier mois relevé d'environ 3 % sur le cumul 12 mois le 3 du mois ; mois définitifs inchangés |
| 1.3 | 18/12/2026 | Ajout des taux par ancienneté de l'entreprise | Aucun sur les séries existantes |
| 1.2 | 18/12/2026 | Ajout des taux par grand secteur (22 sections NAF 2025), France et départements ; famille « hébergement et restauration » détaillée (la restauration rapide en devient un sous-indice, inchangé) | Aucun sur les séries existantes |
| 1.1 | 18/12/2026 | Unité de compte = entreprise (SIREN) et non établissement ; ajout du taux « sociétés » ; sous-indices restauration mobile, coiffure salon / hors salon, presse et papeterie ; tabac-presse = 47.26Y + 47.92H ; exclusion des entreprises en sommeil ; ouvertures des tribunaux judiciaires retrouvées par le texte | Écart avec la Banque de France ramené de 12,6 % à 4 % ; taux plus élevés qu'avec un dénominateur en établissements |

---

---

# Tendances sectorielles (Marchés › Financement)

Chaque mois, pour les 11 secteurs suivis par l'indice 1 (holdings exclus) : activité réelle, crédit bancaire, défaillances et créations de sociétés, et un état parmi quatre. **Un constat, pas une prévision** : le banc d'essai du 20 décembre 2026 (labo) a montré qu'une activité en baisse n'annonce pas, à elle seule, une hausse des défaillances.

- **Activité réelle** : variation sur 12 mois de l'indice de chiffre d'affaires de l'Insee (séries brutes, base 2021 ; indice de la division qui pèse le plus dans les défaillances du secteur), corrigée de la hausse des prix du secteur : indice de production dans les services (Insee) pour les services, prix ou coûts de production (Insee) pour l'industrie et le génie civil, prix du pain (IPCH) pour la boulangerie. Choix par secteur : `ACTIVITE_REELLE` dans `tendances/referentiel.py`. Méthode corrigée le 22 décembre 2026 (auparavant, prix à la consommation pour tous) ; historique recalculé, seuils inchangés. Moyenne des 3 derniers mois.
- **Crédit bancaire** : encours des crédits mobilisés et mobilisables (Banque de France, Webstat, série `DIREN.M.FR.CR.LME.EN.01.N.{section}.TT`) de la section NAF du secteur ; la Banque de France ne publie pas plus fin.
- **États** (seuils fixés avant tout calcul, `tendances/referentiel.py`) : expansion si activité réelle ≥ +2 %, financée si le crédit progresse au moins aussi vite que le chiffre d'affaires moins 3 points, peu financée sinon ; tension si activité réelle ≤ −2 % ; stable entre les deux. Défaillances et prix relatif sont affichés mais ne fixent pas l'état.
- **Vérification sur l'historique** : en mai et juin 2020, 10 secteurs sur 11 en tension (télécoms-informatique stable) ; en 2023, hébergement-restauration en « expansion peu financée », période où la Banque de France décrivait le désendettement du secteur. En 2021, les fortes hausses sont un rebond mécanique par rapport à 2020.

Scripts : `tendances/etape1_sources.py` → `etape2_radar.py` → `etape3_controles.py` (5 contrôles bloquants) → `etape4_site.py`. Automatisation : [`.github/workflows/tendances_mensuel.yml`](.github/workflows/tendances_mensuel.yml) regarde chaque jour du 15 au 28 si l'Insee a publié un nouveau mois, et ne publie que dans ce cas.

# Série de diffusion — Observatoire des prix détaillés (IPCH)

Chaque mois, à partir de l'indice des prix à la consommation harmonisé (IPCH) d'Eurostat, pour les 27 pays de l'UE, l'Islande, la Norvège et la Suisse : le prix que facturent les secteurs suivis par l'indice 1, des paniers thématiques, et les postes qui bougent le plus. Chaque prix est comparé à l'inflation d'ensemble du même pays, en points. Cette série sert la diffusion ; elle ne porte pas la thèse crédit. Page : `docs/ipch/`.

## Source

API publique d'Eurostat (sans clé), jeux `prc_hicp_minr` (indices et variations mensuels) et `prc_hicp_iw` (pondérations par poste, en pour mille). Nomenclature ECOICOP version 2, en vigueur depuis les données de janvier 2026 et rétropolée par Eurostat ; base 2025 = 100. Réutilisation libre avec mention « Source : Eurostat ».

## Ce qu'on suit (`ipch/referentiel.py`)

- **Secteurs** : 23 postes rattachés aux secteurs de l'indice 1 (liste V1.6). Publicité et biens d'équipement n'ont pas d'équivalent dans les prix à la consommation.
- **Paniers thématiques** : Services de réparation, Garde d'enfants et aide aux aînés, Animaux de compagnie, Apéritif, Repas de fêtes (mis en avant en novembre et décembre). Chaque chiffre est une hausse des prix sur 12 mois (dernier mois comparé au même mois de l'année précédente), pas une moyenne annuelle. Le panier « Obsèques » prévu dans la note méthodologique est abandonné : Eurostat ne publie aucun indice des services funéraires en ECOICOP v2.
- **Classement** : 5 plus fortes hausses et baisses sur 12 mois, tous postes et hors énergie, parmi les postes détaillés (5 chiffres) d'au moins 1 ‰ du budget du pays ; pour l'UE, publiés dans au moins 25 pays.

## Méthode

- Historique publié depuis janvier 2016 (téléchargement depuis décembre 2014, pour le chaînage). Variation sur 12 mois recalculée à partir des indices ; elle retrouve celle d'Eurostat à 0,05 point près.
- Paniers : indice de Laspeyres chaîné chaque année sur décembre, avec les poids officiels de l'année, comme l'IPCH. Un panier n'est pas calculé dans un pays et une année si moins de 80 % de son poids y est publié ; la chaîne repart de 100 l'année suivante. Test : la méthode retrouve l'agrégat officiel « Boissons alcoolisées » (CP021) à partir de ses postes à 0,06 point près au maximum (France et UE, 95 mois).
- Ce sont des prix de vente au consommateur, pas des marges.

## Refaire les calculs

```bash
python ipch/etape1_eurostat.py      # téléchargement (environ 30 secondes)
python ipch/etape2_paniers.py       # secteurs et paniers
python ipch/etape3_classement.py    # postes qui bougent le plus
python ipch/etape4_graphique.py     # graphique PNG du mois
python ipch/etape5_controles.py     # 7 contrôles bloquants
python ipch/etape6_site.py          # docs/donnees/ipch.json
```

Automatisation : [`.github/workflows/ipch_mensuel.yml`](.github/workflows/ipch_mensuel.yml) regarde chaque jour du 14 au 26 si Eurostat a publié un nouveau mois, et ne publie que dans ce cas.

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `commun/` | Code partagé par tous les indices (charte graphique, polices) |
| `indice1/` | Scripts de l'Indice 1, un par étape, commentés en français |
| `data/indice1/` | Résultats publiés (CSV agrégés) |
| `graphiques/indice1/` | Graphiques PNG mensuels |
| `tendances/`, `data/tendances/` | Tendances sectorielles (Marchés › Financement) : scripts et résultats |
| `ipch/`, `data/ipch/`, `graphiques/ipch/` | Série de diffusion IPCH : scripts, résultats, graphiques |
| `contexte/`, `data/contexte/` | Séries externes affichées en contexte : scripts et résultats |
| `docs/` | Site public (GitHub Pages) |
| `outils/` | Scripts ponctuels (fond de carte) et test du site (`test_site.py`) |
| `.github/workflows/` | Calendriers d'exécution automatique |

## Principes

- Sources officielles ou ouvertes, sous licence compatible.
- Code public et résultats reproductibles : chaque chiffre renvoie à sa source.
- **Pas d'insinuation** : on publie des taux, jamais de lien suggéré entre un secteur et une activité illégale.

## Licence

Code sous licence MIT. Polices Inter et IBM Plex Mono sous licence SIL Open Font License (voir `commun/polices/`). Les données sources restent sous leur licence d'origine ; les résultats publiés ici citent leurs sources.
