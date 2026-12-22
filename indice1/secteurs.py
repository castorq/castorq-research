"""
Indice 1 — Définition des secteurs suivis (liste V1.6 du 20 décembre 2026)
===========================================================================

C'est le SEUL endroit où les secteurs sont définis. Tous les scripts
lisent ce fichier.

Pour chaque secteur on donne :
  - les codes NAF 2025 (utilisés pour toutes les entreprises actives) ;
  - les codes NAF rév. 2 équivalents (utilisés uniquement pour les entreprises
    qui n'ont pas de code NAF 2025 : les entreprises CESSÉES, qui ne sont
    jamais reclassées par l'Insee). Sans ces codes, une cohorte ne
    contiendrait que les survivantes et la survie afficherait 100 %.

« Fidélité » = part des entreprises actives de l'ancien code qui tombent
bien dans le secteur en NAF 2025 (mesuré sur le stock Sirene du 01/12/2026,
où les actives ont les deux codes). Elle indique la qualité du classement
des entreprises cessées.

Codes NAF 2025 : table officielle Insee « Correspondances NAF rév. 2 → NAF 2025 ».
"""

SECTEURS = [
    # secteur, sous-secteur, codes NAF 2025, codes NAF rév. 2 (pour les cessées),
    # éventuellement catégories juridiques exclues.
    # Liste V1.5 (20 décembre 2026) : coiffure, instituts de beauté, tabac-presse,
    # auto-écoles et construction retirés (ils restent dans les 22 grands secteurs).
    # Codes rév. 2 retenus seulement si au moins 80 % de leurs entreprises actives
    # tombent dans le sous-secteur en NAF 2025 (mesuré sur Sirene du 01/12/2026).
    # Famille « hébergement et restauration » (divisions 55 et 56 de la NAF 2025).
    # La restauration rapide = fixe + mobile, recalculée dans etape4_taux.py (GROUPES).
    {
        "secteur": "hebergement_restauration",
        "sous_secteur": "hotels",
        "naf25": ["55.10Y"],
        "rev2": ["55.10Z"],
    },
    {
        "secteur": "hebergement_restauration",
        "sous_secteur": "autres_hebergements",   # locations de courte durée, campings…
        "naf25": ["55.20Y", "55.30Y", "55.40Y", "55.90Y"],
        "rev2": ["55.20Z", "55.30Z", "55.90Z"],
    },
    {
        "secteur": "hebergement_restauration",
        "sous_secteur": "restauration_traditionnelle",   # dont cafétérias
        "naf25": ["56.11G", "56.11H"],
        "rev2": ["56.10A", "56.10B"],
    },
    {
        "secteur": "hebergement_restauration",
        "sous_secteur": "restauration_rapide_fixe",
        "naf25": ["56.11J"],
        "rev2": ["56.10C"],  # fidélité 95 % (le reste : surtout restauration mobile)
    },
    {
        "secteur": "hebergement_restauration",
        "sous_secteur": "restauration_mobile",   # camions, étals, vendeurs ambulants
        "naf25": ["56.12Y"],
        "rev2": [],  # n'existait pas en NAF rév. 2 : pas d'historique des cessées avant 2027
    },
    {
        "secteur": "hebergement_restauration",
        "sous_secteur": "traiteurs_restauration_collective",
        "naf25": ["56.21Y", "56.22Y", "56.40Y"],
        "rev2": ["56.21Z", "56.29A", "56.29B"],
    },
    {
        "secteur": "hebergement_restauration",
        "sous_secteur": "debits_de_boissons",   # bars, cafés
        "naf25": ["56.30Y"],
        "rev2": ["56.30Z"],
    },
    {
        "secteur": "boulangerie_patisserie",
        "sous_secteur": "boulangerie_patisserie",
        "naf25": ["10.71H", "10.71J"],
        "rev2": ["10.71C", "10.71D"],  # fidélité 100 %
    },
    # ---- Films, télévision et musique (divisions 59 et 60.1-60.2) ----
    {
        "secteur": "films_tv_musique",
        "sous_secteur": "production_audiovisuelle",
        "naf25": ["59.11G"],
        "rev2": ["59.11A"],
    },
    {
        "secteur": "films_tv_musique",
        "sous_secteur": "films_publicitaires_institutionnels",
        "naf25": ["59.11H"],
        "rev2": ["59.11B"],
    },
    {
        "secteur": "films_tv_musique",
        "sous_secteur": "production_cinema",
        "naf25": ["59.11J"],
        "rev2": ["59.11C"],
    },
    {
        # nouveau code NAF 2025 : pas d'historique des cessées
        "secteur": "films_tv_musique",
        "sous_secteur": "animation",
        "naf25": ["59.11K"],
        "rev2": [],
    },
    {
        "secteur": "films_tv_musique",
        "sous_secteur": "post_production",
        "naf25": ["59.12Y"],
        "rev2": ["59.12Z"],
    },
    {
        "secteur": "films_tv_musique",
        "sous_secteur": "distribution_films",
        "naf25": ["59.13Y"],
        "rev2": ["59.13A", "59.13B"],
    },
    {
        "secteur": "films_tv_musique",
        "sous_secteur": "salles_cinema",
        "naf25": ["59.14Y"],
        "rev2": ["59.14Z"],
    },
    {
        # enregistrement sonore et édition musicale
        "secteur": "films_tv_musique",
        "sous_secteur": "musique",
        "naf25": ["59.20Y"],
        "rev2": ["59.20Z"],
    },
    {
        "secteur": "films_tv_musique",
        "sous_secteur": "radio",
        "naf25": ["60.10Y"],
        "rev2": ["60.10Z"],
    },
    {
        # rév. 2 60.20A/B répartis autrement : pas d'historique fiable des cessées
        "secteur": "films_tv_musique",
        "sous_secteur": "television",
        "naf25": ["60.20G"],
        "rev2": [],
    },
    {
        # nouveau code NAF 2025
        "secteur": "films_tv_musique",
        "sous_secteur": "video_a_la_demande",
        "naf25": ["60.20H"],
        "rev2": [],
    },
    # ---- Édition (hors logiciels) ----
    {
        "secteur": "edition",
        "sous_secteur": "livres",
        "naf25": ["58.11Y"],
        "rev2": ["58.11Z"],
    },
    {
        # en rév. 2, 58.13Z = édition de journaux
        "secteur": "edition",
        "sous_secteur": "journaux",
        "naf25": ["58.12Y"],
        "rev2": ["58.13Z"],
    },
    {
        "secteur": "edition",
        "sous_secteur": "revues_periodiques",
        "naf25": ["58.13Y"],
        "rev2": ["58.14Z"],
    },
    {
        "secteur": "edition",
        "sous_secteur": "autres_editions",
        "naf25": ["58.19Y"],
        "rev2": ["58.12Z", "58.19Z"],
    },
    {
        "secteur": "edition",
        "sous_secteur": "jeux_video",
        "naf25": ["58.21Y"],
        "rev2": ["58.21Z"],
    },
    # ---- Publicité et médias en ligne ----
    {
        "secteur": "publicite_medias_en_ligne",
        "sous_secteur": "agences_publicite",
        "naf25": ["73.11Y"],
        "rev2": ["73.11Z"],
    },
    {
        "secteur": "publicite_medias_en_ligne",
        "sous_secteur": "regies_publicitaires",
        "naf25": ["73.12Y"],
        "rev2": ["73.12Z"],
    },
    {
        "secteur": "publicite_medias_en_ligne",
        "sous_secteur": "agences_presse",
        "naf25": ["60.31Y"],
        "rev2": ["63.91Z"],
    },
    {
        "secteur": "publicite_medias_en_ligne",
        "sous_secteur": "portails_et_contenus_en_ligne",
        "naf25": ["60.39Y", "63.91Y", "63.92Y"],
        "rev2": ["63.12Z", "63.99Z"],
    },
    # ---- Télécoms et informatique ----
    {
        "secteur": "telecoms_informatique",
        "sous_secteur": "telecoms",
        "naf25": ["61.10Y", "61.20Y", "61.90Y"],
        "rev2": ["61.10Z", "61.20Z", "61.30Z", "61.90Z"],
    },
    {
        "secteur": "telecoms_informatique",
        "sous_secteur": "edition_logiciels",
        "naf25": ["58.29Y"],
        "rev2": ["58.29A", "58.29B", "58.29C"],
    },
    {
        "secteur": "telecoms_informatique",
        "sous_secteur": "programmation",
        "naf25": ["62.10Y"],
        "rev2": ["62.01Z"],
    },
    {
        "secteur": "telecoms_informatique",
        "sous_secteur": "conseil_informatique",
        "naf25": ["62.20G"],
        "rev2": ["62.02A"],
    },
    {
        "secteur": "telecoms_informatique",
        "sous_secteur": "infogerance_autres_services",
        "naf25": ["62.20H", "62.90Y"],
        "rev2": ["62.02B", "62.03Z", "62.09Z"],
    },
    {
        # infrastructure informatique, traitement de données, hébergement
        "secteur": "telecoms_informatique",
        "sous_secteur": "data_centers_hebergement",
        "naf25": ["63.10Y"],
        "rev2": ["63.11Z"],
    },
    # ---- Location de matériel (division 77) ----
    # Les SNC (catégorie juridique 5202) sont exclues de toute la famille : en voitures et
    # « autres équipements », ce sont surtout des sociétés de portage créées en série
    # (noms répétés, numérotés), sans flotte exploitée. Mesuré sur Sirene du 01/12/2026 :
    # 47 % des sociétés de 77.11Y et 82 % de 77.39Y.
    {
        "secteur": "location_materiel",
        "sous_secteur": "voitures",
        "naf25": ["77.11Y", "77.51Y"],
        "rev2": ["77.11A", "77.11B"],
        "exclure_categories": ["5202"],
    },
    {
        # rév. 2 77.12Z partagé avec les voitures : pas d'historique des cessées
        "secteur": "location_materiel",
        "sous_secteur": "camions",
        "naf25": ["77.12Y"],
        "rev2": [],
        "exclure_categories": ["5202"],
    },
    {
        "secteur": "location_materiel",
        "sous_secteur": "materiel_agricole",
        "naf25": ["77.31Y"],
        "rev2": ["77.31Z"],
        "exclure_categories": ["5202"],
    },
    {
        "secteur": "location_materiel",
        "sous_secteur": "engins_btp",
        "naf25": ["77.32Y"],
        "rev2": ["77.32Z"],
        "exclure_categories": ["5202"],
    },
    {
        "secteur": "location_materiel",
        "sous_secteur": "bureautique_informatique",
        "naf25": ["77.33Y"],
        "rev2": ["77.33Z"],
        "exclure_categories": ["5202"],
    },
    {
        "secteur": "location_materiel",
        "sous_secteur": "bateaux",
        "naf25": ["77.34Y"],
        "rev2": ["77.34Z"],
        "exclure_categories": ["5202"],
    },
    {
        "secteur": "location_materiel",
        "sous_secteur": "avions",
        "naf25": ["77.35Y"],
        "rev2": ["77.35Z"],
        "exclure_categories": ["5202"],
    },
    {
        # rév. 2 77.39Z : fidélité 61 % seulement, non utilisé
        "secteur": "location_materiel",
        "sous_secteur": "autres_equipements",
        "naf25": ["77.39Y", "77.52Y"],
        "rev2": [],
        "exclure_categories": ["5202"],
    },
    {
        # franchise, licences de marques et autre propriété intellectuelle
        "secteur": "location_materiel",
        "sous_secteur": "licences_marques_pi",
        "naf25": ["77.40G", "77.40H"],
        "rev2": ["77.40Z"],
    },
    # ---- Énergie et infrastructures ----
    {
        # renouvelable et non renouvelable réunis : les noms des sociétés classées « non renouvelable » (35.11Y) sont surtout solaires et éoliens ; la séparation n'est pas fiable
        "secteur": "energie_infrastructures",
        "sous_secteur": "production_electricite",
        "naf25": ["35.11Y", "35.12Y"],
        "rev2": ["35.11Z"],
    },
    {
        "secteur": "energie_infrastructures",
        "sous_secteur": "reseaux_stockage_recharge",
        "naf25": ["35.13Y", "35.14Y", "35.15G", "35.15H", "35.16Y"],
        "rev2": ["35.12Z", "35.13Z"],
    },
    {
        # rév. 2 42.11Z réparti : pas d'historique fiable des cessées
        "secteur": "energie_infrastructures",
        "sous_secteur": "routes_autoroutes",
        "naf25": ["42.11Y"],
        "rev2": [],
    },
    {
        "secteur": "energie_infrastructures",
        "sous_secteur": "voies_ferrees",
        "naf25": ["42.12Y"],
        "rev2": ["42.12Z"],
    },
    {
        "secteur": "energie_infrastructures",
        "sous_secteur": "ponts_tunnels",
        "naf25": ["42.13G", "42.13H"],
        "rev2": ["42.13A", "42.13B"],
    },
    {
        "secteur": "energie_infrastructures",
        "sous_secteur": "reseaux_fluides_electricite_telecom",
        "naf25": ["42.21Y", "42.22Y"],
        "rev2": ["42.21Z", "42.22Z"],
    },
    {
        "secteur": "energie_infrastructures",
        "sous_secteur": "autres_genie_civil",
        "naf25": ["42.91Y", "42.99Y"],
        "rev2": ["42.91Z", "42.99Z"],
    },
    {
        # dont concessions autoroutières, ports, aéroports
        "secteur": "energie_infrastructures",
        "sous_secteur": "services_aux_transports",
        "naf25": ["52.21Y", "52.22Y", "52.23Y"],
        "rev2": ["52.21Z", "52.22Z", "52.23Z"],
    },
    # ---- Naval, nautisme et aéronautique ----
    {
        "secteur": "naval_aeronautique",
        "sous_secteur": "construction_navale",
        "naf25": ["30.11Y", "30.13Y"],
        "rev2": ["30.11Z"],
    },
    {
        "secteur": "naval_aeronautique",
        "sous_secteur": "bateaux_plaisance",
        "naf25": ["30.12Y"],
        "rev2": ["30.12Z"],
    },
    {
        "secteur": "naval_aeronautique",
        "sous_secteur": "reparation_bateaux",
        "naf25": ["33.15Y"],
        "rev2": ["33.15Z"],
    },
    {
        "secteur": "naval_aeronautique",
        "sous_secteur": "transport_maritime_fluvial",
        "naf25": ["50.10Y", "50.20Y", "50.30Y", "50.40Y"],
        "rev2": ["50.10Z", "50.20Z", "50.30Z", "50.40Z"],
    },
    {
        "secteur": "naval_aeronautique",
        "sous_secteur": "construction_aeronautique",
        "naf25": ["30.31Y", "30.32Y"],
        "rev2": ["30.30Z"],
    },
    {
        "secteur": "naval_aeronautique",
        "sous_secteur": "reparation_aeronefs",
        "naf25": ["33.16Y"],
        "rev2": ["33.16Z"],
    },
    {
        "secteur": "naval_aeronautique",
        "sous_secteur": "transport_aerien",
        "naf25": ["51.10Y", "51.21Y", "51.22Y"],
        "rev2": ["51.10Z", "51.21Z", "51.22Z"],
    },
    # ---- Tourisme et loisirs (ajouté en V1.6, 20 décembre 2026) ----
    # Fidélité mesurée sur le stock Sirene du 01/12/2026 (sociétés commerciales
    # actives, qui ont les deux codes) : 91 à 100 % selon les codes.
    # L'hébergement touristique (hôtels, campings) reste dans hébergement-restauration ;
    # musées et patrimoine (91) et création artistique (90.03) non suivis (trop peu de défaillances).
    {
        "secteur": "tourisme_loisirs",
        "sous_secteur": "agences_voyage",   # agences de voyage, voyagistes, réservation
        "naf25": ["79.11Y", "79.12Y", "79.90Y"],
        "rev2": ["79.11Z", "79.12Z", "79.90Z"],   # fidélité 99 %, 97 %, 91 %
    },
    {
        "secteur": "tourisme_loisirs",
        "sous_secteur": "sport_fitness",   # installations sportives, clubs, salles de remise en forme
        "naf25": ["93.11Y", "93.12Y", "93.13Y", "93.19Y"],
        "rev2": ["93.11Z", "93.12Z", "93.13Z", "93.19Z"],   # fidélité 95 à 99 %
    },
    {
        "secteur": "tourisme_loisirs",
        "sous_secteur": "parcs_loisirs",   # parcs d'attractions, escape games, bowlings, discothèques…
        "naf25": ["93.21Y", "93.29Y"],
        "rev2": ["93.21Z", "93.29Z"],   # fidélité 100 %, 97 %
    },
    {
        "secteur": "tourisme_loisirs",
        "sous_secteur": "spectacle_vivant",   # production de spectacles, salles, techniques du spectacle
        "naf25": ["90.20Y", "90.31G", "90.31H", "90.39G", "90.39H"],
        "rev2": ["90.01Z", "90.02Z", "90.04Z"],   # fidélité 98 %, 97 %, 96 %
    },
    # ---- Biens d'équipement (industrie à stocks) ----
    {
        # fidélité 93 à 100 % code par code
        "secteur": "biens_equipement",
        "sous_secteur": "machines",
        "naf25": ["28*"],
        "rev2": ["28*"],
    },
    {
        "secteur": "biens_equipement",
        "sous_secteur": "automobile",
        "naf25": ["29*"],
        "rev2": ["29*"],
    },
    {
        # Série complémentaire : créations de holdings (ex-64.20Z)
        "secteur": "holdings",
        "sous_secteur": "holdings",
        "naf25": ["64.21Y"],
        "rev2": ["64.20Z"],  # fidélité 98 %
    },
]


# ---------------------------------------------------------------------------
# Filières : regroupements transversaux de sous-secteurs, calculés EN PLUS des
# familles (une entreprise reste dans sa famille ; la filière ne s'additionne
# donc jamais aux familles).
# Filière médias (décision du 20 décembre 2026, V1.7) : toute la division 59.1
# (production, post-production, distribution et projection de films et de
# programmes), enregistrement sonore et édition musicale (59.20), édition de
# jeux vidéo (58.21). Radio et chaînes de télévision (division 60) exclues :
# ce sont des diffuseurs. Table de passage NAF rév. 2 → NAF 2025 :
# referentiels/filiere_medias_naf.csv (outils/table_filiere_medias.py).
# ---------------------------------------------------------------------------
FILIERES = {
    "filiere_medias": [
        "production_audiovisuelle", "films_publicitaires_institutionnels",
        "production_cinema", "animation", "post_production", "distribution_films",
        "salles_cinema", "musique", "jeux_video",
    ],
}


# ---------------------------------------------------------------------------
# Types de fonds de commerce (22 décembre 2026) : utilisés UNIQUEMENT pour la page
# Actifs et garanties › Fonds de commerce (étapes 4d, 4e et 4h). Ce ne sont pas
# des secteurs suivis : aucun taux de défaillance n'est calculé à ce niveau.
# Codes rév. 2 retenus : au moins 90 % de leurs sociétés actives tombent dans le
# type en NAF 2025 (mesuré sur Sirene du 01/12/2026). Tabac et presse sont réunis
# car la NAF 2025 en regroupe une partie dans un même code (47.92H).
# Clé : (nom affiché, codes NAF 2025, codes NAF rév. 2).
# ---------------------------------------------------------------------------
TYPES_FONDS = {
    "restaurant": ("Restaurant", ["56.11G", "56.11H"], ["56.10A", "56.10B"]),
    "restauration_rapide": ("Restauration rapide", ["56.11J"], ["56.10C"]),
    "bar_cafe": ("Bar, café", ["56.30Y"], ["56.30Z"]),
    "hotel": ("Hôtel", ["55.10Y"], ["55.10Z"]),
    "boulangerie": ("Boulangerie, pâtisserie", ["10.71H", "10.71J"], ["10.71C", "10.71D"]),
    "boucherie": ("Boucherie, charcuterie", ["10.13H", "47.22Y"], ["10.13B", "47.22Z"]),
    "epicerie": ("Épicerie, supérette", ["47.11G", "47.11H"], ["47.11A", "47.11B", "47.11C"]),
    "tabac_presse": ("Tabac, presse", ["47.26Y", "47.62Y", "47.92H"], ["47.26Z", "47.62Z"]),
    "pharmacie": ("Pharmacie", ["47.73Y"], ["47.73Z"]),
    "habillement": ("Habillement, chaussures", ["47.71Y", "47.72G"], ["47.71Z", "47.72A"]),
    "fleuriste": ("Fleuriste, animalerie", ["47.76Y"], ["47.76Z"]),
    "optique": ("Optique", ["47.74G"], ["47.78A"]),
    "bijouterie": ("Bijouterie, horlogerie", ["47.77Y"], ["47.77Z"]),
    "coiffure": ("Salon de coiffure", ["96.21G", "96.21H"], ["96.02A"]),
    "institut_beaute": ("Institut de beauté", ["96.22Y"], ["96.02B"]),
    "pressing_laverie": ("Pressing, laverie", ["96.10H"], ["96.01B"]),
    "garage": ("Garage automobile", ["95.31G", "95.31H"], ["45.20A", "45.20B"]),
    "auto_ecole": ("Auto-école", ["85.53Y"], ["85.53Z"]),
    "agence_immobiliere": ("Agence immobilière", ["68.31Y"], ["68.31Z"]),
}


def type_fonds_sql(colonne_naf25: str, colonne_rev2: str) -> str:
    """CASE SQL qui attribue le type de fonds (code NAF 2025 d'abord, rév. 2 à défaut)."""
    lignes = [f"WHEN {condition_sql(colonne_naf25, n)} THEN '{t}'" for t, (_, n, _) in TYPES_FONDS.items()]
    lignes += [f"WHEN {colonne_naf25} IS NULL AND {condition_sql(colonne_rev2, r)} THEN '{t}'"
               for t, (_, _, r) in TYPES_FONDS.items()]
    return "CASE " + " ".join(lignes) + " ELSE 'autres' END"


def condition_sql(colonne: str, codes: list) -> str:
    """Transforme une liste de codes en condition SQL (« 41* » = préfixe)."""
    morceaux = []
    for code in codes:
        if code.endswith("*"):
            morceaux.append(f"{colonne} LIKE '{code[:-1]}%'")
        else:
            morceaux.append(f"{colonne} = '{code}'")
    return "(" + " OR ".join(morceaux) + ")" if morceaux else "FALSE"


def case_sql(colonne_naf25: str, colonne_rev2: str, champ: str,
             colonne_categorie: str = "categorie_juridique") -> str:
    """Construit le CASE SQL qui attribue secteur ou sous-secteur à chaque entreprise.

    Le code NAF 2025 est prioritaire ; le code NAF rév. 2 ne sert que s'il
    n'y a pas de code NAF 2025.
    """
    lignes = []
    def exclusion(s):
        # Catégories juridiques exclues (ex. SNC de portage dans la location de matériel)
        cats = s.get("exclure_categories", [])
        if not cats:
            return ""
        liste = ", ".join(f"'{c}'" for c in cats)
        return f" AND coalesce(CAST({colonne_categorie} AS VARCHAR), '') NOT IN ({liste})"
    for s in SECTEURS:
        lignes.append(f"WHEN {condition_sql(colonne_naf25, s['naf25'])}{exclusion(s)} THEN '{s[champ]}'")
    for s in SECTEURS:
        lignes.append(
            f"WHEN {colonne_naf25} IS NULL AND {condition_sql(colonne_rev2, s['rev2'])}{exclusion(s)} "
            f"THEN '{s[champ]}'"
        )
    return "CASE " + " ".join(lignes) + " ELSE NULL END"
