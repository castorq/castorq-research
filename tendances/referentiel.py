"""
Tendances sectorielles (Marchés › Financement) — référentiel
================================================

Pour chaque secteur suivi par l'indice 1 (liste V1.6, holdings exclus) :
  - l'indice de chiffre d'affaires de l'Insee (séries brutes, base 2021) de la
    division qui pèse le plus dans les défaillances du secteur ;
  - de quoi corriger ce chiffre d'affaires de la hausse des prix DU SECTEUR
    (voir ACTIVITE_REELLE) ;
  - le prix à la consommation (IPCH France) du poste correspondant, pour les
    secteurs qui vendent aux ménages : il sert au prix relatif, et à l'activité
    réelle de la boulangerie seulement ;
  - l'encours de crédit bancaire de la Banque de France pour la section NAF
    du secteur (la Banque de France ne publie pas plus fin).

Les seuils des quatre états sont fixés ici, avant tout calcul (20 décembre 2026).
"""

SECTEURS = {
    # secteur: (libellé, jeu Insee, code ICA, poste IPCH ou None, section BdF, libellé section BdF)
    "hebergement_restauration": ("Hébergement-restauration", "ICA-2021-SERVICES", "56", "CP111", "I", "Hébergement et restauration"),
    "boulangerie_patisserie": ("Boulangerie-pâtisserie", "ICA-2021-IND-CONS", "10-71", "CP01113", "C", "Industrie manufacturière"),
    "films_tv_musique": ("Films, TV, musique", "ICA-2021-SERVICES", "59", "CP09610", "JZ", "Information et communication"),
    "edition": ("Édition", "ICA-2021-SERVICES", "58", "CP097", "JZ", "Information et communication"),
    "publicite_medias_en_ligne": ("Publicité et médias en ligne", "ICA-2021-SERVICES", "73-1", None, "MN", "Soutien aux entreprises"),
    "telecoms_informatique": ("Télécoms et informatique", "ICA-2021-SERVICES", "62", "CP083", "JZ", "Information et communication"),
    "location_materiel": ("Location de matériel", "ICA-2021-SERVICES", "77", "CP07244", "MN", "Soutien aux entreprises"),
    "energie_infrastructures": ("Énergie et infrastructures", "ICA-2021-IND-CONS", "A88-42", None, "FZ", "Construction"),
    "naval_aeronautique": ("Naval et aéronautique", "ICA-2021-IND-CONS", "33-1", None, "C", "Industrie manufacturière"),
    "tourisme_loisirs": ("Tourisme et loisirs", "ICA-2021-SERVICES", "93", "CP0946", "PS", "Enseignement, santé, action sociale et services aux ménages"),
    "biens_equipement": ("Biens d'équipement", "ICA-2021-IND-CONS", "A88-28", None, "C", "Industrie manufacturière"),
}

# Activité réelle : comment le chiffre d'affaires est corrigé des prix.
# Correction du 22 décembre 2026. Avant, on retirait un prix à la consommation,
# parfois sans rapport avec ce que le secteur vend (programmation informatique
# corrigée du prix des forfaits mobiles des ménages).
#   volume : services. Indice de production dans les services de l'Insee, même
#            division : c'est le chiffre d'affaires déjà corrigé par l'Insee des
#            prix de production.
#   prix   : industrie et génie civil. Chiffre d'affaires moins prix de production
#            (ou coût de production pour le génie civil) de la même activité.
#            L'indice de production industrielle est écarté : il vient d'une autre
#            enquête, et contredit parfois le chiffre d'affaires comparé au crédit.
#   ipch   : boulangerie. Le poste « pain et viennoiseries » est le produit vendu.
# (type, jeu Insee, code NAF ou identifiant Insee de la série)
ACTIVITE_REELLE = {
    "hebergement_restauration": ("volume", "IPS-2021-SERVICES", "56"),
    "boulangerie_patisserie": ("ipch", None, None),
    "films_tv_musique": ("volume", "IPS-2021-SERVICES", "59"),
    "edition": ("volume", "IPS-2021-SERVICES", "58"),
    "publicite_medias_en_ligne": ("volume", "IPS-2021-SERVICES", "73-1"),
    "telecoms_informatique": ("volume", "IPS-2021-SERVICES", "62"),
    "location_materiel": ("volume", "IPS-2021-SERVICES", "77"),
    "energie_infrastructures": ("prix", "IC-PROD-CONS-2021", "011800492"),  # coût de production, génie civil (42)
    "naval_aeronautique": ("prix", "IPPI-2021", "010763982"),               # prix de production, réparation (33.1), marché français
    "tourisme_loisirs": ("volume", "IPS-2021-SERVICES", "93"),
    "biens_equipement": ("prix", "IPPI-2021", "010765083"),                 # prix de production, machines (28), tous marchés
}
# L'indice de coût du génie civil paraît un mois après le chiffre d'affaires : la
# dernière hausse annuelle connue est prolongée, de deux mois au plus.
PROLONGATION_PRIX = 2

# Série Banque de France : crédits mobilisés et mobilisables, encours, brut, toutes tailles
SERIE_CREDIT = "DIREN.M.FR.CR.LME.EN.01.N.{section}.TT"

# Seuils des états (variations sur 12 mois, moyenne des 3 derniers mois, en %)
SEUIL_EXPANSION = 2.0        # activité réelle ≥ +2 %
SEUIL_TENSION = -2.0         # activité réelle ≤ −2 %
ECART_FINANCEMENT = 3.0      # crédit en retard de plus de 3 points sur le chiffre d'affaires
ETATS = {
    "expansion_financee": "Expansion financée",
    "expansion_peu_financee": "Expansion peu financée",
    "expansion": "Expansion (crédit non disponible)",
    "tension": "Tension",
    "stable": "Stable",
}

# ---------------------------------------------------------------------------
# Constats automatiques (décision de Martin, 20 décembre 2026, 20 h 42).
# Règles écrites AVANT tout calcul ; sociétés commerciales, cumul 12 mois.
# Ce sont des constats, pas des prévisions.
# ---------------------------------------------------------------------------
# 1. « Défaillances concentrées sur les grandes entreprises » (risque de concentration) :
#    taux en emplois ≥ 1,5 × taux en nombre, avec au moins 20 défaillances.
SEUIL_CONCENTRATION = 1.5
MIN_DEFAILLANCES_CONCENTRATION = 20
# 2. « Contraction du tissu d'entreprises » : défaillances en hausse d'au moins 10 % sur un an
#    ET créations en baisse (variation ≤ 0 %).
SEUIL_HAUSSE_DEFAILLANCES = 10.0
# 3. « Afflux de nouveaux entrants » : créations en hausse d'au moins 10 %
#    sur un an ET au moins 15 points au-dessus de l'activité réelle.
SEUIL_HAUSSE_CREATIONS = 10.0
ECART_CREATIONS_ACTIVITE = 15.0
CONSTATS = {
    "concentration": "Défaillances concentrées sur les grandes entreprises",
    "se_vide": "Contraction du tissu d'entreprises",
    "attire": "Afflux de nouveaux entrants",
}
