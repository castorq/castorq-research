"""
Série de diffusion IPCH — référentiel (ce que l'on suit)
========================================================

Ce fichier ne télécharge rien : il décrit les postes suivis.
Tous les codes sont ceux de l'ECOICOP version 2 utilisée par Eurostat
depuis les données de janvier 2026 (jeu prc_hicp_minr, dimension coicop18).

Trois rubriques :
  1. SECTEURS : le prix que facturent les secteurs suivis par l'indice 1
     (liste V1.6 du 20 décembre 2026) ;
  2. PANIERS : des paniers thématiques, pondérés avec les poids officiels
     d'Eurostat (poids figés pour l'année, comme l'IPCH lui-même) ;
  3. le classement des postes qui bougent le plus (calculé dans etape3).

Pour ajouter un poste : l'ajouter ici, relancer la chaîne. Rien d'autre.
"""

# Pays publiés : Union européenne + Islande, Norvège, Suisse
PAYS = [
    "BE", "BG", "CZ", "DK", "DE", "EE", "IE", "EL", "ES", "FR", "HR", "IT", "CY",
    "LV", "LT", "LU", "HU", "MT", "NL", "AT", "PL", "PT", "RO", "SI", "SK", "FI",
    "SE", "IS", "NO", "CH",
]
UE = "EU27_2020"            # agrégat européen calculé par Eurostat
ZONES = PAYS + [UE]

NOMS_PAYS = {
    "BE": "Belgique", "BG": "Bulgarie", "CZ": "Tchéquie", "DK": "Danemark",
    "DE": "Allemagne", "EE": "Estonie", "IE": "Irlande", "EL": "Grèce",
    "ES": "Espagne", "FR": "France", "HR": "Croatie", "IT": "Italie",
    "CY": "Chypre", "LV": "Lettonie", "LT": "Lituanie", "LU": "Luxembourg",
    "HU": "Hongrie", "MT": "Malte", "NL": "Pays-Bas", "AT": "Autriche",
    "PL": "Pologne", "PT": "Portugal", "RO": "Roumanie", "SI": "Slovénie",
    "SK": "Slovaquie", "FI": "Finlande", "SE": "Suède", "IS": "Islande",
    "NO": "Norvège", "CH": "Suisse", "EU27_2020": "Union européenne",
}

TOTAL = "TOTAL"             # inflation d'ensemble du pays

# 1. Le prix que facturent les secteurs suivis (indice 1, liste V1.5)
#    (secteur de l'indice 1, code ECOICOP v2, libellé)
#    Les spectacles (cinémas, théâtres, concerts, CP09610) restent sous « Films, TV, musique ».
#    Publicité et biens d'équipement n'ont pas d'équivalent dans les prix
#    à la consommation : ils ne figurent pas ici.
SECTEURS = [
    ("Hébergement-restauration", "CP11111", "Restaurants et cafés à service complet"),
    ("Hébergement-restauration", "CP11112", "Restauration rapide et à emporter"),
    ("Hébergement-restauration", "CP11201", "Hôtels"),
    ("Boulangerie-pâtisserie", "CP011131", "Pain"),
    ("Boulangerie-pâtisserie", "CP011139", "Viennoiseries et pâtisseries"),
    ("Films, TV, musique", "CP09610", "Cinémas, théâtres et concerts"),
    ("Films, TV, musique", "CP08392", "Abonnements de streaming vidéo"),
    ("Édition", "CP09719", "Livres (hors scolaires)"),
    ("Édition", "CP09721", "Journaux"),
    ("Édition", "CP09722", "Magazines"),
    ("Télécoms et informatique", "CP08320", "Téléphonie mobile"),
    ("Télécoms et informatique", "CP08330", "Accès à internet"),
    ("Télécoms et informatique", "CP08340", "Offres groupées (box)"),
    ("Location de matériel", "CP07244", "Location de véhicules sans chauffeur"),
    ("Location de matériel", "CP05530", "Location et réparation d'outillage"),
    ("Énergie et infrastructures", "CP04510", "Électricité"),
    ("Énergie et infrastructures", "CP04521", "Gaz de réseau"),
    ("Naval, nautisme, aéronautique", "CP07332", "Transport aérien international"),
    ("Naval, nautisme, aéronautique", "CP07340", "Transport maritime et fluvial"),
    ("Naval, nautisme, aéronautique", "CP09123", "Bateaux et équipements nautiques"),
    ("Tourisme et loisirs", "CP09800", "Forfaits touristiques"),
    ("Tourisme et loisirs", "CP09462", "Services liés à la pratique du sport"),
    ("Tourisme et loisirs", "CP09461", "Services récréatifs et de loisirs"),
]

# 2. Paniers thématiques (V1, figés pour 2027)
#    Obsèques abandonné : Eurostat ne publie aucun indice des services
#    funéraires en ECOICOP v2 (vérifié le 20 décembre 2026).
PANIERS = {
    "reparation": {
        "nom": "Services de réparation",
        "postes": {
            "CP03142": "Retouche et réparation de vêtements",
            "CP03220": "Cordonnerie",
            "CP05120": "Réparation de meubles",
            "CP05330": "Réparation d'électroménager",
            "CP05530": "Réparation et location d'outillage",
            "CP13212": "Réparation de bijoux et d'horlogerie",
        },
    },
    "soins": {
        "nom": "Garde d'enfants et aide aux aînés",
        "postes": {
            "CP13301": "Garde d'enfants",
            "CP13302": "Maisons de retraite",
            "CP13303": "Aide à domicile",
        },
    },
    "animaux": {
        "nom": "Animaux de compagnie",
        "postes": {
            "CP09321": "Achat d'animaux",
            "CP09322": "Alimentation et produits pour animaux",
            "CP09450": "Vétérinaire",
        },
    },
    "apero": {
        "nom": "Apéritif",
        "postes": {
            "CP02121": "Vin",
            "CP02130": "Bière",
            "CP02110": "Spiritueux",
            "CP01145": "Fromage",
            "CP01123": "Charcuterie",
        },
    },
    "reveillon": {
        "nom": "Repas de fêtes",
        "saisonnier": True,     # mis en avant en novembre et décembre seulement
        "postes": {
            "CP011224": "Volaille",
            "CP01131": "Poisson frais",
            "CP01134": "Fruits de mer",
            "CP02121": "Vin",
            "CP01185": "Chocolat",
        },
    },
}

# Règles de calcul
COUVERTURE_MIN_PANIER = 0.80   # part du poids du panier qui doit être publiée
POIDS_MIN_CLASSEMENT = 1.0     # en pour mille du panier national
PAYS_MIN_COMPARAISON = 25      # nombre de pays minimal pour une comparaison européenne
DEBUT = "2014-12"              # premier mois téléchargé (mois de chaînage de 2015)
DEBUT_PUBLICATION = "2016-01"  # premier mois publié (10 ans d'historique sur le site)


def codes_suivis():
    """Tous les codes nécessaires à l'historique complet, sans doublon."""
    codes = {TOTAL}
    codes |= {c for _, c, _ in SECTEURS}
    for panier in PANIERS.values():
        codes |= set(panier["postes"])
    return sorted(codes)
