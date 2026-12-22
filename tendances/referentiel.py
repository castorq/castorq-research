"""
Tendances sectorielles (Marchés › Financement) — référentiel
================================================

Pour chaque secteur suivi par l'indice 1 (liste V1.6, holdings exclus) :
  - l'indice de chiffre d'affaires de l'Insee (séries brutes, base 2021) de la
    division qui pèse le plus dans les défaillances du secteur ;
  - le prix à la consommation (IPCH France) du poste correspondant, pour les
    secteurs qui vendent aux ménages ; sinon l'inflation d'ensemble ;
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
