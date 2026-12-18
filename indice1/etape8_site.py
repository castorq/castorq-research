"""
Indice 1 — Étape 8 : données du site public (GitHub Pages)
=========================================================

Rassemble, dans un seul petit fichier JSON, tout ce que la page web affiche :
le chiffre du mois, la carte des départements, les secteurs, la survie par
génération et le résultat des contrôles. La page (docs/index.html) lit ce
fichier : aucun calcul n'est refait dans le navigateur.

Entrées :  data/indice1/*.csv, data/indice1/controles.json, sources_sirene.json
Sortie  :  docs/donnees/indice1.json

Lancement :  python indice1/etape8_site.py
"""

import json
from datetime import date
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent
DONNEES = RACINE / "data" / "indice1"
SORTIE = RACINE / "docs" / "donnees" / "indice1.json"

PERIMETRES = {"toutes_entreprises": "toutes", "societes_commerciales": "societes"}

# Ordre d'affichage : (secteur, sous-secteur, nom affiché). « total » = le secteur entier.
SECTEURS_AFFICHES = [
    ("hebergement_restauration", "total", "Hébergement et restauration"),
    ("hebergement_restauration", "hotels", "dont hôtels"),
    ("hebergement_restauration", "autres_hebergements", "dont autres hébergements (locations, campings)"),
    ("hebergement_restauration", "restauration_traditionnelle", "dont restauration traditionnelle"),
    ("hebergement_restauration", "restauration_rapide", "dont restauration rapide"),
    ("hebergement_restauration", "restauration_mobile", "dont restauration mobile (camions, étals)"),
    ("hebergement_restauration", "traiteurs_restauration_collective", "dont traiteurs et restauration collective"),
    ("hebergement_restauration", "debits_de_boissons", "dont bars et débits de boissons"),
    ("boulangerie_patisserie", "total", "Boulangerie-pâtisserie"),
    ("instituts_beaute", "total", "Instituts de beauté"),
    ("construction", "total", "Construction"),
    ("coiffure_barbiers", "total", "Coiffure et barbiers"),
    ("coiffure_barbiers", "coiffure_en_salon", "dont en salon"),
    ("coiffure_barbiers", "coiffure_hors_salon", "dont hors salon"),
    ("auto_ecoles", "total", "Auto-écoles"),
    ("tabac_presse", "total", "Tabac-presse"),
    ("tabac_presse", "tabac_presse", "dont buralistes"),
    ("tabac_presse", "presse_papeterie", "dont presse et papeterie"),
]

# Grands secteurs (sections NAF 2025) affichés, avec un nom court lisible.
# Non affichés : P (administration publique), U (ménages employeurs),
# V (organismes extraterritoriaux) — quasiment aucune procédure collective.
GRANDS_SECTEURS = {
    "A": "Agriculture, sylviculture et pêche",
    "B": "Industries extractives",
    "C": "Industrie manufacturière",
    "D": "Énergie (électricité, gaz)",
    "E": "Eau, assainissement, déchets",
    "F": "Construction",
    "G": "Commerce",
    "H": "Transports et entreposage",
    "I": "Hébergement et restauration",
    "J": "Édition et audiovisuel",
    "K": "Télécoms et informatique",
    "L": "Finance et assurance (dont holdings)",
    "M": "Immobilier",
    "N": "Activités spécialisées, scientifiques et techniques",
    "O": "Services administratifs et de soutien",
    "Q": "Enseignement",
    "R": "Santé et action sociale",
    "S": "Arts, sports et loisirs",
    "T": "Autres services (dont coiffure, beauté)",
}

# Couverture incertaine (voir README, « Limites connues »)
DEPARTEMENTS_INCERTAINS = {"976": "Couverture incertaine : probable sous-publication au BODACC"}


def arrondi(x, n=3):
    return None if pd.isna(x) else round(float(x), n)


def entier(x):
    return None if pd.isna(x) else int(x)


def bloc(ligne):
    return {"taux_12m": arrondi(ligne["taux_12m"]),
            "taux_12m_rj_lj": arrondi(ligne["taux_12m_rj_lj"]),
            "defaillances_12m": entier(ligne["nb_ouvertures_12m"]),
            "entreprises": entier(ligne["stock_moyen_12m"])}


def main():
    secteurs = pd.read_csv(DONNEES / "taux_secteurs.csv")
    deps = pd.read_csv(DONNEES / "taux_departements.csv", dtype={"departement": str})
    survie = pd.read_csv(DONNEES / "survie_cohortes.csv")
    controles = json.loads((DONNEES / "controles.json").read_text(encoding="utf-8"))
    sirene = json.loads((DONNEES / "sources_sirene.json").read_text(encoding="utf-8"))

    mois = secteurs.loc[secteurs["statut"] == "definitif", "mois"].max()
    mois_an_passe = str(pd.Period(mois, "M") - 12)
    provisoire = secteurs.loc[secteurs["statut"] == "provisoire", "mois"].max()

    # 1. Chiffre du mois (France entière) et son évolution sur 24 mois
    ensemble = secteurs[(secteurs["secteur"] == "ensemble")]
    france = {}
    for perimetre, cle in PERIMETRES.items():
        e = ensemble[ensemble["perimetre"] == perimetre].set_index("mois")
        france[cle] = {**bloc(e.loc[mois]),
                       "taux_12m_an_passe": arrondi(e.loc[mois_an_passe, "taux_12m"])
                       if mois_an_passe in e.index else None,
                       "provisoire": {"mois": provisoire, **bloc(e.loc[provisoire])}
                       if provisoire in e.index else None,
                       "serie": [{"mois": m, "taux_12m": arrondi(r["taux_12m"]),
                                  "provisoire": m == provisoire}
                                 for m, r in e.iterrows()
                                 if m <= provisoire and pd.notna(r["taux_12m"])]}

    # 1 bis. Grands secteurs (France)
    gs = pd.read_csv(DONNEES / "taux_grands_secteurs.csv")
    gs = gs[(gs["mois"] == mois) & gs["grand_secteur"].isin(GRANDS_SECTEURS)]
    grands = []
    for code, nom in GRANDS_SECTEURS.items():
        groupe = gs[gs["grand_secteur"] == code]
        if groupe.empty:
            continue
        entree = {"code": code, "nom": nom}
        for _, r in groupe.iterrows():
            entree[PERIMETRES[r["perimetre"]]] = bloc(r)
        grands.append(entree)

    # Top 3 des grands secteurs par nombre de défaillances, dans chaque département
    gd = pd.read_csv(DONNEES / "taux_grands_secteurs_departements_12m.csv",
                     dtype={"departement": str})
    gd = gd[(gd["mois"] == mois) & gd["grand_secteur"].isin(GRANDS_SECTEURS)]
    top3 = {}
    for (dep, perimetre), groupe in gd.groupby(["departement", "perimetre"]):
        meilleurs = groupe.sort_values("nb_ouvertures_12m", ascending=False).head(3)
        top3.setdefault(dep, {})[PERIMETRES[perimetre]] = [
            {"nom": GRANDS_SECTEURS[r["grand_secteur"]],
             "defaillances_12m": entier(r["nb_ouvertures_12m"]),
             "taux_12m": arrondi(r["taux_12m"])}          # vide si moins de 1 000 entreprises
            for _, r in meilleurs.iterrows() if r["nb_ouvertures_12m"] > 0]

    # 2. Carte des départements
    carte = {}
    for _, r in deps[deps["mois"] == mois].iterrows():
        d = carte.setdefault(r["departement"], {})
        d[PERIMETRES[r["perimetre"]]] = bloc(r)
    for code, d in carte.items():
        d["top3"] = top3.get(code, {})
    for code, note in DEPARTEMENTS_INCERTAINS.items():
        if code in carte:
            carte[code]["note"] = note

    # 3. Secteurs (et sous-secteurs) au dernier mois définitif
    vue = secteurs[secteurs["mois"] == mois]
    liste = []
    for secteur, sous, nom in SECTEURS_AFFICHES:
        groupe = vue[(vue["secteur"] == secteur) & (vue["sous_secteur"] == sous)]
        if groupe.empty:
            continue
        entree = {"secteur": secteur, "sous_secteur": sous, "nom": nom,
                  "niveau": "secteur" if sous == "total" else "detail"}
        for _, r in groupe.iterrows():
            entree[PERIMETRES[r["perimetre"]]] = bloc(r)
        liste.append(entree)

    # 3 bis. Taux par ancienneté (ensemble et secteurs suivis, niveau secteur)
    LIBELLES_AGE = {"1_moins_1_an": "Moins d'1 an", "2_1_2_ans": "1 à 2 ans",
                    "3_2_3_ans": "2 à 3 ans", "4_3_5_ans": "3 à 5 ans",
                    "5_5_10_ans": "5 à 10 ans", "6_10_ans_et_plus": "10 ans et plus"}
    ta = pd.read_csv(DONNEES / "taux_anciennete.csv")
    ta = ta[ta["mois"] == mois]
    noms_age = {"ensemble": "Toutes activités"}
    noms_age.update({sec: nom for sec, sous, nom in SECTEURS_AFFICHES if sous == "total"})
    anciennete = []
    for sec, nom in noms_age.items():
        groupe = ta[ta["secteur"] == sec]
        if groupe.empty:
            continue
        entree = {"secteur": sec, "nom": nom}
        for perimetre, cle in PERIMETRES.items():
            g = groupe[groupe["perimetre"] == perimetre].set_index("anciennete")
            entree[cle] = [{"classe": LIBELLES_AGE[c], **bloc(g.loc[c])}
                           for c in LIBELLES_AGE if c in g.index]
        anciennete.append(entree)

    # 4. Survie par génération (sociétés commerciales et toutes entreprises)
    gen = {}
    s = survie[survie["secteur"] == "ensemble"]
    for _, r in s.iterrows():
        g = gen.setdefault(str(int(r["generation"])), {})
        g[PERIMETRES[r["perimetre"]]] = {
            "creations": int(r["nb_creations"]),
            **{f"{n}m": arrondi(r[f"survie_{n}m"], 2) for n in (12, 24, 36, 60)}}

    resultat = {
        "mise_a_jour": date.today().isoformat(),
        "mois_definitif": mois,
        "mois_provisoire": provisoire,
        "fichier_sirene": sirene["unites_legales"]["date"],
        "france": france,
        "departements": carte,
        "secteurs": liste,
        "grands_secteurs": grands,
        "anciennete": anciennete,
        "survie": gen,
        "controles": {"publication_autorisee": controles["publication_autorisee"],
                      "liste": [{"nom": c["controle"], "ok": c["ok"], "bloquant": c["bloquant"],
                                 "detail": c["detail"]} for c in controles["controles"]]},
    }
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(resultat, ensure_ascii=False, separators=(",", ":")),
                      encoding="utf-8")
    print(f"Données du site écrites : {SORTIE.relative_to(RACINE)} "
          f"({SORTIE.stat().st_size // 1024} Ko, mois définitif {mois})")


if __name__ == "__main__":
    main()
