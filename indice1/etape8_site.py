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


def nom_groupe(niveau, groupe):
    """Nom affiché d'un secteur suivi ou d'un grand secteur (None si on ne l'affiche pas)."""
    if niveau == "grand_secteur":
        if groupe == "N":                       # nom raccourci pour tenir dans les graphiques
            return "Activités spécialisées et techniques"
        return GRANDS_SECTEURS.get(groupe)
    noms = {sec: nom for sec, sous, nom in SECTEURS_AFFICHES if sous == "total"}
    return noms.get(groupe)


def apres_la_defaillance():
    """Ce que deviennent les entreprises défaillantes (étapes 4 bis, 4 ter et 4 quater)."""
    resultat = {"redressements": {}, "rechute": {}, "liquidations": {}}

    # Redressements : issue 18 mois après l'ouverture, par génération, puis par secteur
    # (générations 2019 à 2022 regroupées, au moins 200 procédures)
    r = pd.read_csv(DONNEES / "rebond_redressements.csv")
    r = r[(r["procedure"] == "redressement") & (r["horizon_mois"] == 18)]
    for perimetre, cle in PERIMETRES.items():
        rp = r[r["perimetre"] == perimetre]
        gens = [{"generation": int(x["generation"]), "nb": int(x["nb_procedures"]),
                 "plan": arrondi(x["part_plan"], 1), "cession": arrondi(x["part_cession"], 1),
                 "liquidation": arrondi(x["part_liquidation"], 1),
                 "en_cours": arrondi(x["part_en_cours"] + x["part_fin_procedure"], 1)}
                for _, x in rp[rp["niveau"] == "ensemble"].sort_values("generation").iterrows()]
        sec = []
        recentes = rp[(rp["niveau"] != "ensemble") & rp["generation"].between(2019, 2022)]
        for (niveau, groupe), g in recentes.groupby(["niveau", "groupe"]):
            nom, n = nom_groupe(niveau, groupe), g["nb_procedures"].sum()
            if nom is None or n < 200:
                continue
            sec.append({"nom": nom, "niveau": niveau, "nb": int(n),
                        **{k: arrondi(100 * g[k].sum() / n, 1) for k in ("plan", "cession", "liquidation")}})
        resultat["redressements"][cle] = {"generations": gens, "secteurs": sec}

    rc = pd.read_csv(DONNEES / "rechute_apres_plan.csv")
    for perimetre, cle in PERIMETRES.items():
        resultat["rechute"][cle] = [{"generation": int(x["generation"]), "nb": int(x["nb_plans"]),
                                     "part": arrondi(x["part_rechute_36m"], 1)}
                                    for _, x in rc[rc["perimetre"] == perimetre]
                                    .sort_values("generation").iterrows()]

    # Liquidations : rythme de clôture par génération ; répartition par secteur
    # (liquidations ouvertes de 2016 à 2019, suivies 36 mois)
    li = pd.read_csv(DONNEES / "issues_liquidations.csv")
    for perimetre, cle in PERIMETRES.items():
        lp = li[li["perimetre"] == perimetre]
        ens = lp[lp["niveau"] == "ensemble"]
        gens = []
        for gen_, g in ens.groupby("generation"):
            g = g.set_index("horizon_mois")
            gens.append({"generation": int(gen_), "nb": int(g["nb_liquidations"].iloc[0]),
                         **{f"clot_{h}m": arrondi(g.loc[h, "part_cloturees"], 1) if h in g.index else None
                            for h in (12, 24, 36)},
                         "repartition_36m": arrondi(g.loc[36, "part_avec_repartition"], 1)
                         if 36 in g.index else None})
        base = lp[(lp["horizon_mois"] == 36) & lp["generation"].between(2016, 2019)]
        sec = []
        for (niveau, groupe), g in base.groupby(["niveau", "groupe"]):
            nom = "Ensemble" if niveau == "ensemble" else nom_groupe(niveau, groupe)
            n = g["nb_liquidations"].sum()
            if nom is None or n < 300:
                continue
            sec.append({"nom": nom, "niveau": niveau, "nb": int(n),
                        "clot_36m": arrondi(100 * g["nb_cloturees"].sum() / n, 1),
                        "repartition_36m": arrondi(100 * g["nb_avec_repartition"].sum() / n, 1)})
        resultat["liquidations"][cle] = {"generations": gens, "secteurs": sec}

    # Décote de cession : un seul périmètre (le vendeur est une entreprise en liquidation)
    d = pd.read_csv(DONNEES / "decote_cession.csv")
    periodes = [{"periode": x["periode"], "nb": int(x["nb_ventes_procedure"]),
                 "decote": arrondi(x["decote_pct"], 1)}
                for _, x in d[d["niveau"] == "ensemble"].iterrows()]
    tout = d[d["periode"] == "2015-2026"]
    sec = []
    for _, x in tout.iterrows():
        nom = "Ensemble" if x["niveau"] == "ensemble" else nom_groupe(x["niveau"], x["groupe"])
        if nom is None or x["nb_ventes_procedure"] < 100:      # moins de 100 ventes : non publié seul
            continue
        sec.append({"nom": nom, "niveau": x["niveau"], "nb": int(x["nb_ventes_procedure"]),
                    "prix_procedure": int(x["prix_median_procedure"]),
                    "prix_hors_procedure": int(x["prix_median_hors_procedure"]),
                    "decote": arrondi(x["decote_pct"], 1),
                    "decote_meme_departement": arrondi(x["decote_meme_departement_pct"], 1)})
    resultat["decote"] = {"periodes": periodes, "secteurs": sec}

    # Liquidité des garanties : le fonds de l'entreprise liquidée trouve-t-il un acheteur ?
    lq = pd.read_csv(DONNEES / "liquidite_garanties.csv", dtype={"generation": str})
    resultat["liquidite"] = {}
    for perimetre, cle in PERIMETRES.items():
        lp = lq[lq["perimetre"] == perimetre]
        gens = [{"generation": int(x["generation"]), "nb": int(x["nb_liquidations"]),
                 "vendu_12m": arrondi(x["part_vendue_12m"], 1), "vendu_24m": arrondi(x["part_vendue_24m"], 1),
                 "delai": None if pd.isna(x["delai_median_jours"]) else int(x["delai_median_jours"])}
                for _, x in lp[(lp["niveau"] == "ensemble") & (lp["generation"] != "toutes")]
                .sort_values("generation").iterrows()]
        sec = []
        for _, x in lp[lp["generation"] == "toutes"].iterrows():
            nom = "Ensemble" if x["niveau"] == "ensemble" else nom_groupe(x["niveau"], x["groupe"])
            if nom is None:
                continue
            sec.append({"nom": nom, "niveau": x["niveau"], "nb": int(x["nb_liquidations"]),
                        "vendu_24m": arrondi(x["part_vendue_24m"], 1),
                        "delai": None if pd.isna(x["delai_median_jours"]) else int(x["delai_median_jours"])})
        resultat["liquidite"][cle] = {"generations": gens, "secteurs": sec}
    return resultat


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

    # 5. Après la défaillance : redressements, rechutes, liquidations, décote de cession
    apres = apres_la_defaillance()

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
        "apres": apres,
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
