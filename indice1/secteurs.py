"""
Indice 1 — Définition des secteurs suivis (liste figée V1, méthode V1.2)
=======================================================================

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
    # secteur, sous-secteur, codes NAF 2025, codes NAF rév. 2 (pour les cessées)
    # Famille « hébergement et restauration » (division 55 et 56 de la NAF 2025).
    # La restauration rapide (sous-indice de la liste figée V1) = fixe + mobile :
    # elle est recalculée comme regroupement dans etape4_taux.py (GROUPES).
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
    {
        "secteur": "coiffure_barbiers",
        "sous_secteur": "coiffure_en_salon",
        "naf25": ["96.21G"],
        "rev2": [],
    },
    {
        "secteur": "coiffure_barbiers",
        "sous_secteur": "coiffure_hors_salon",
        "naf25": ["96.21H"],
        "rev2": [],
    },
    {
        # Les cessées de 96.02A ne peuvent pas être réparties salon / hors salon
        "secteur": "coiffure_barbiers",
        "sous_secteur": "coiffure_non_ventile",
        "naf25": [],
        "rev2": ["96.02A"],  # fidélité 99,7 % pour le total coiffure
    },
    {
        "secteur": "instituts_beaute",
        "sous_secteur": "instituts_beaute",
        "naf25": ["96.22Y"],
        "rev2": ["96.02B"],  # fidélité 100 %
    },
    {
        "secteur": "tabac_presse",
        "sous_secteur": "tabac_presse",
        "naf25": ["47.26Y", "47.92H"],  # 2/3 des buralistes passent en 47.92H (intermédiation)
        "rev2": ["47.26Z"],             # fidélité 100 % sur les deux codes réunis
    },
    {
        "secteur": "tabac_presse",
        "sous_secteur": "presse_papeterie",   # journaux et papeterie en magasin
        "naf25": ["47.62Y"],
        "rev2": ["47.62Z"],  # fidélité 75 % (le reste part en 47.92H)
    },
    {
        "secteur": "auto_ecoles",
        "sous_secteur": "auto_ecoles",
        "naf25": ["85.53Y"],
        "rev2": ["85.53Z"],  # fidélité 100 %
    },
    {
        "secteur": "construction",
        "sous_secteur": "construction",
        "naf25": ["41*", "42*", "43*"],   # « 41* » = tous les codes qui commencent par 41
        "rev2": ["41*", "42*", "43*"],
    },
    {
        # Série complémentaire : créations de holdings (ex-64.20Z)
        "secteur": "holdings",
        "sous_secteur": "holdings",
        "naf25": ["64.21Y"],
        "rev2": ["64.20Z"],  # fidélité 98 %
    },
]


def condition_sql(colonne: str, codes: list) -> str:
    """Transforme une liste de codes en condition SQL (« 41* » = préfixe)."""
    morceaux = []
    for code in codes:
        if code.endswith("*"):
            morceaux.append(f"{colonne} LIKE '{code[:-1]}%'")
        else:
            morceaux.append(f"{colonne} = '{code}'")
    return "(" + " OR ".join(morceaux) + ")" if morceaux else "FALSE"


def case_sql(colonne_naf25: str, colonne_rev2: str, champ: str) -> str:
    """Construit le CASE SQL qui attribue secteur ou sous-secteur à chaque entreprise.

    Le code NAF 2025 est prioritaire ; le code NAF rév. 2 ne sert que s'il
    n'y a pas de code NAF 2025.
    """
    lignes = []
    for s in SECTEURS:
        lignes.append(f"WHEN {condition_sql(colonne_naf25, s['naf25'])} THEN '{s[champ]}'")
    for s in SECTEURS:
        lignes.append(
            f"WHEN {colonne_naf25} IS NULL AND {condition_sql(colonne_rev2, s['rev2'])} "
            f"THEN '{s[champ]}'"
        )
    return "CASE " + " ".join(lignes) + " ELSE NULL END"
