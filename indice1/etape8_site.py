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

from secteurs import TYPES_FONDS

RACINE = Path(__file__).resolve().parent.parent
DONNEES = RACINE / "data" / "indice1"
SORTIE = RACINE / "docs" / "donnees" / "indice1.json"

PERIMETRES = {"toutes_entreprises": "toutes", "societes_commerciales": "societes"}
SEUIL_ANNEE_TYPE = 100   # liquidations par an sous lesquelles un type de fonds n'est pas affiché (même seuil que les types)

# Ordre d'affichage : (secteur, sous-secteur, nom affiché). « total » = le secteur entier.
SECTEURS_AFFICHES = [
    ("hebergement_restauration", "total", "Hébergement et restauration"),
    ("hebergement_restauration", "hotels", "dont hôtels"),
    ("hebergement_restauration", "autres_hebergements", "dont autres hébergements"),
    ("hebergement_restauration", "restauration_traditionnelle", "dont restauration traditionnelle"),
    ("hebergement_restauration", "restauration_rapide", "dont restauration rapide"),
    ("hebergement_restauration", "restauration_mobile", "dont restauration mobile (camions, étals)"),
    ("hebergement_restauration", "traiteurs_restauration_collective", "dont traiteurs et restauration collective"),
    ("hebergement_restauration", "debits_de_boissons", "dont bars et débits de boissons"),
    ("boulangerie_patisserie", "total", "Boulangerie-pâtisserie"),
    ("films_tv_musique", "total", "Films, télévision et musique"),
    ("films_tv_musique", "production_audiovisuelle", "dont production audiovisuelle"),
    ("films_tv_musique", "films_publicitaires_institutionnels", "dont films publicitaires"),
    ("films_tv_musique", "production_cinema", "dont production de films pour le cinéma"),
    ("films_tv_musique", "animation", "dont animation"),
    ("films_tv_musique", "post_production", "dont post-production"),
    ("films_tv_musique", "distribution_films", "dont distribution de films"),
    ("films_tv_musique", "salles_cinema", "dont salles de cinéma"),
    ("films_tv_musique", "musique", "dont musique (enregistrement, édition)"),
    ("films_tv_musique", "radio", "dont radio"),
    ("films_tv_musique", "television", "dont chaînes de télévision"),
    ("films_tv_musique", "video_a_la_demande", "dont vidéo à la demande"),
    ("edition", "total", "Édition (livres, presse, jeux vidéo)"),
    ("edition", "livres", "dont livres"),
    ("edition", "journaux", "dont journaux"),
    ("edition", "revues_periodiques", "dont revues et périodiques"),
    ("edition", "autres_editions", "dont autres éditions"),
    ("edition", "jeux_video", "dont jeux vidéo"),
    ("publicite_medias_en_ligne", "total", "Publicité et médias en ligne"),
    ("publicite_medias_en_ligne", "agences_publicite", "dont agences de publicité"),
    ("publicite_medias_en_ligne", "regies_publicitaires", "dont régies publicitaires"),
    ("publicite_medias_en_ligne", "agences_presse", "dont agences de presse"),
    ("publicite_medias_en_ligne", "portails_et_contenus_en_ligne", "dont portails et contenus en ligne"),
    ("telecoms_informatique", "total", "Télécoms et informatique"),
    ("telecoms_informatique", "telecoms", "dont télécoms"),
    ("telecoms_informatique", "edition_logiciels", "dont édition de logiciels"),
    ("telecoms_informatique", "programmation", "dont programmation"),
    ("telecoms_informatique", "conseil_informatique", "dont conseil informatique"),
    ("telecoms_informatique", "infogerance_autres_services", "dont infogérance et autres services"),
    ("telecoms_informatique", "data_centers_hebergement", "dont data centers et hébergement"),
    ("location_materiel", "total", "Location de matériel"),
    ("location_materiel", "voitures", "dont voitures"),
    ("location_materiel", "camions", "dont camions"),
    ("location_materiel", "materiel_agricole", "dont matériel agricole"),
    ("location_materiel", "engins_btp", "dont engins de chantier"),
    ("location_materiel", "bureautique_informatique", "dont bureautique et informatique"),
    ("location_materiel", "bateaux", "dont bateaux"),
    ("location_materiel", "avions", "dont avions"),
    ("location_materiel", "autres_equipements", "dont autres équipements"),
    ("location_materiel", "licences_marques_pi", "dont licences et propriété intellectuelle"),
    ("energie_infrastructures", "total", "Énergie et infrastructures"),
    ("energie_infrastructures", "production_electricite", "dont production d'électricité"),
    ("energie_infrastructures", "reseaux_stockage_recharge", "dont réseaux, stockage et bornes de recharge"),
    ("energie_infrastructures", "routes_autoroutes", "dont construction de routes et autoroutes"),
    ("energie_infrastructures", "voies_ferrees", "dont voies ferrées"),
    ("energie_infrastructures", "ponts_tunnels", "dont ponts et tunnels"),
    ("energie_infrastructures", "reseaux_fluides_electricite_telecom", "dont réseaux (eau, gaz, électricité, télécoms)"),
    ("energie_infrastructures", "autres_genie_civil", "dont autres ouvrages de génie civil"),
    ("energie_infrastructures", "services_aux_transports", "dont autoroutes, ports, aéroports"),
    ("naval_aeronautique", "total", "Naval, nautisme et aéronautique"),
    ("naval_aeronautique", "construction_navale", "dont construction navale"),
    ("naval_aeronautique", "bateaux_plaisance", "dont bateaux de plaisance"),
    ("naval_aeronautique", "reparation_bateaux", "dont réparation de bateaux"),
    ("naval_aeronautique", "transport_maritime_fluvial", "dont transport maritime et fluvial"),
    ("naval_aeronautique", "construction_aeronautique", "dont construction aéronautique"),
    ("naval_aeronautique", "reparation_aeronefs", "dont réparation d'aéronefs"),
    ("naval_aeronautique", "transport_aerien", "dont transport aérien"),
    ("tourisme_loisirs", "total", "Tourisme et loisirs"),
    ("tourisme_loisirs", "agences_voyage", "dont agences de voyage et voyagistes"),
    ("tourisme_loisirs", "sport_fitness", "dont sport et salles de remise en forme"),
    ("tourisme_loisirs", "parcs_loisirs", "dont parcs et loisirs (escape games, bowlings…)"),
    ("tourisme_loisirs", "spectacle_vivant", "dont spectacle vivant"),
    ("biens_equipement", "total", "Biens d'équipement"),
    ("biens_equipement", "machines", "dont machines"),
    ("biens_equipement", "automobile", "dont automobile"),
]

# Règle de publication (V1.5) : un secteur ou sous-secteur n'affiche son taux que
# s'il compte au moins 20 défaillances sur 12 mois. En dessous, le taux est trop
# instable (une ou deux procédures le font varier du simple au double).
MIN_DEFAILLANCES = 20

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
    "N": "Activités spécialisées et techniques",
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


def bloc(ligne, seuil=0):
    trop_peu = pd.notna(ligne["nb_ouvertures_12m"]) and ligne["nb_ouvertures_12m"] < seuil
    return {"taux_12m": None if trop_peu else arrondi(ligne["taux_12m"]),
            "taux_12m_rj_lj": None if trop_peu else arrondi(ligne["taux_12m_rj_lj"]),
            "defaillances_12m": entier(ligne["nb_ouvertures_12m"]),
            "entreprises": entier(ligne["stock_moyen_12m"])}


def bloc_emplois(eff, niveau, groupe, perimetre, mois, seuil=0):
    """Taux en emplois (V1.8) d'un groupe, ou None (absent ou moins de `seuil` défaillances)."""
    r = eff[(eff["mois"] == mois) & (eff["niveau"] == niveau) & (eff["groupe"] == groupe)
            & (eff["perimetre"] == perimetre)]
    if r.empty or r.iloc[0]["nb_ouvertures_12m"] < seuil:
        return None
    r = r.iloc[0]
    return {"taux_12m": arrondi(r["taux_emplois_12m"]),
            "emplois_12m": entier(r["emplois_12m"]),           # milieu de tranche
            "emplois_bas_12m": entier(r["emplois_bas_12m"]),   # plancher (bas de tranche)
            "salaries": entier(r["salaries_moyen_12m"])}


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

    # Fonds de commerce (page Actifs et garanties), par type de fonds
    def nom_type(x):
        return "Ensemble" if x["niveau"] == "ensemble" else TYPES_FONDS[x["groupe"]][0]

    # Décote de cession : un seul périmètre (le vendeur est une entreprise en liquidation).
    # Moins de 100 ventes en procédure : décote non publiée seule.
    d = pd.read_csv(DONNEES / "decote_cession.csv")
    d = d[d["niveau"].isin(["ensemble", "type_fonds"])]
    ens = d[d["niveau"] == "ensemble"]
    tout = d[(d["periode"] == "2015-2026") & (d["nb_ventes_procedure"] >= 100)]
    resultat["decote"] = {
        "periodes": [{"periode": x["periode"], "nb": int(x["nb_ventes_procedure"]),
                      "decote": arrondi(x["decote_pct"], 1)} for _, x in ens.iterrows()],
        "types": [{"nom": nom_type(x), "nb": int(x["nb_ventes_procedure"]),
                   "prix_procedure": int(x["prix_median_procedure"]),
                   "prix_hors_procedure": int(x["prix_median_hors_procedure"]),
                   "decote": arrondi(x["decote_pct"], 1),
                   "decote_meme_departement": arrondi(x["decote_meme_departement_pct"], 1)}
                  for _, x in tout.iterrows()]}

    # Valeur hors difficulté : prix médian des ventes hors procédure, période récente
    recent = d[d["periode"] == "2023-2026"]
    resultat["valeur_fonds"] = {
        "periode": "2023-2026",
        "types": [{"nom": nom_type(x), "nb": int(x["nb_ventes_hors_procedure"]),
                   "prix": int(x["prix_median_hors_procedure"])} for _, x in recent.iterrows()]}

    # Liquidité : le fonds de l'entreprise liquidée trouve-t-il un acheteur ?
    # Deux populations : toutes les liquidations, et celles où l'achat d'un fonds est prouvé
    lq = pd.read_csv(DONNEES / "liquidite_garanties.csv", dtype={"generation": str})
    resultat["liquidite"] = {}
    for perimetre, cle in PERIMETRES.items():
        resultat["liquidite"][cle] = {}
        for population in ("toutes", "fonds_achete"):
            lp = lq[(lq["perimetre"] == perimetre) & (lq["population"] == population)
                    & lq["niveau"].isin(["ensemble", "type_fonds"])]

            def ligne(x):
                return {"nb": int(x["nb_liquidations"]), "vendu_12m": arrondi(x["part_vendue_12m"], 1),
                        "vendu_24m": arrondi(x["part_vendue_24m"], 1),
                        "vendu_ou_plan": arrondi(x["part_vendue_ou_plan_24m"], 1),
                        "delai": entier(x["delai_median_jours"])}
            gens = lp[(lp["niveau"] == "ensemble") & (lp["generation"] != "toutes")].sort_values("generation")
            resultat["liquidite"][cle][population] = {
                "generations": [{"generation": int(x["generation"]), **ligne(x)} for _, x in gens.iterrows()],
                "types": [{"nom": nom_type(x), **ligne(x)} for _, x in lp[lp["generation"] == "toutes"].iterrows()],
                "generations_types": {
                    nom_type(g.iloc[0]): [{"generation": int(x["generation"]), **ligne(x)}
                                          for _, x in g.sort_values("generation").iterrows()
                                          if x["nb_liquidations"] >= SEUIL_ANNEE_TYPE]
                    for _, g in lp[(lp["niveau"] == "type_fonds") & (lp["generation"] != "toutes")].groupby("groupe")}}

    # Prix de revente d'un même fonds, en part de son prix d'achat
    ar = pd.read_csv(DONNEES / "fonds_achat_revente.csv")
    resultat["achat_revente"] = {
        situation: [{"nom": nom_type(x), "nb": int(x["nb_paires"]), "achat": int(x["prix_median_achat"]),
                     "vente": int(x["prix_median_vente"]), "q1": arrondi(x["rapport_q1_pct"], 0),
                     "mediane": arrondi(x["rapport_median_pct"], 0), "q3": arrondi(x["rapport_q3_pct"], 0),
                     "annees": arrondi(x["duree_mediane_annees"], 1)} for _, x in g.iterrows()]
        for situation, g in ar.groupby("situation")}
    return resultat


def historique_long(mois_definitif):
    """Jugements d'ouverture publiés au BODACC, cumul 12 mois, depuis décembre 2015."""
    b = pd.read_csv(DONNEES / "bodacc_ouvertures_mensuelles.csv")
    cumul = b[b["mois"] <= mois_definitif].groupby("mois")["nb_ouvertures"].sum().rolling(12).sum().dropna()
    return {"mois": list(cumul.index), "cumul_12m": [int(v) for v in cumul]}


def trimestriel(mois_definitif):
    """Ouvertures par trimestre complet et par procédure, pour les repères officiels.
    Un trimestre est daté de son dernier mois (même convention que les séries de contexte)."""
    b = pd.read_csv(DONNEES / "bodacc_ouvertures_mensuelles.csv")
    b = b[b["mois"] <= mois_definitif]
    m = b.pivot_table(index="mois", columns="type", values="nb_ouvertures", aggfunc="sum").fillna(0)
    m["fin"] = [f"{x[:4]}-{((int(x[5:]) - 1) // 3 + 1) * 3:02d}" for x in m.index]
    q = m.groupby("fin").agg(n=("liquidation", "size"), liquidation=("liquidation", "sum"),
                             redressement=("redressement", "sum"), sauvegarde=("sauvegarde", "sum"))
    q = q[q["n"] == 3]
    return {"mois": list(q.index), **{p: [int(v) for v in q[p]] for p in ("liquidation", "redressement", "sauvegarde")}}


def citation_bdf(bdf):
    """Chiffres de la Banque de France cités tels quels, avec le chiffre CastorQ du même mois."""
    if not bdf:
        return None
    sortie = {k: bdf.get(k) for k in ("lien", "valeur_pct", "mois", "defaillances_12m", "mois_defaillances")}
    m = bdf.get("mois_defaillances")
    if m:
        b = pd.read_csv(DONNEES / "bodacc_ouvertures_mensuelles.csv")
        rjlj = b[b["type"].isin(["redressement", "liquidation"])].groupby("mois")["nb_ouvertures"].sum().rolling(12).sum()
        sortie["castorq_rj_lj_12m"] = int(rjlj[m]) if m in rjlj.dropna().index else None
    return sortie


def main():
    secteurs = pd.read_csv(DONNEES / "taux_secteurs.csv")
    deps = pd.read_csv(DONNEES / "taux_departements.csv", dtype={"departement": str})
    survie = pd.read_csv(DONNEES / "survie_cohortes.csv")
    controles = json.loads((DONNEES / "controles.json").read_text(encoding="utf-8"))
    sirene = json.loads((DONNEES / "sources_sirene.json").read_text(encoding="utf-8"))

    mois = secteurs.loc[secteurs["statut"] == "definitif", "mois"].max()
    mois_an_passe = str(pd.Period(mois, "M") - 12)
    provisoire = secteurs.loc[secteurs["statut"] == "provisoire", "mois"].max()
    # Pondération par les effectifs (V1.8) et citation de la Banque de France
    eff = pd.read_csv(DONNEES / "taux_effectifs.csv")
    conc = pd.read_csv(DONNEES / "concentration_effectifs.csv")
    fichier_bdf = DONNEES / "bdf_encours.json"
    bdf = json.loads(fichier_bdf.read_text(encoding="utf-8")) if fichier_bdf.exists() else {}

    # 1. Chiffre du mois (France entière) et son évolution sur 24 mois
    ensemble = secteurs[(secteurs["secteur"] == "ensemble")]
    france = {}
    for perimetre, cle in PERIMETRES.items():
        e = ensemble[ensemble["perimetre"] == perimetre].set_index("mois")
        c = conc[(conc["mois"] == mois) & (conc["perimetre"] == perimetre)]
        france[cle] = {**bloc(e.loc[mois]),
                       "emplois": bloc_emplois(eff, "ensemble", "ensemble", perimetre, mois),
                       "concentration": None if c.empty else {
                           "grandes_12m": entier(c.iloc[0]["nb_grandes_12m"]),
                           "part_nombre": arrondi(c.iloc[0]["part_nombre_grandes"], 1),
                           "part_emplois": arrondi(c.iloc[0]["part_emplois_grandes"], 1)},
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
            entree[PERIMETRES[r["perimetre"]]] = {
                **bloc(r), "emplois": bloc_emplois(eff, "grand_secteur", code, r["perimetre"], mois,
                                                    MIN_DEFAILLANCES)}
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

    # 1 ter. Secteurs suivis par département (12 mois glissants ; seuls les
    # départements d'au moins 1 000 entreprises du secteur sont publiés).
    # La filière médias reste calculée (données) mais n'est plus affichée.
    familles = {s: nom for s, sous, nom in SECTEURS_AFFICHES if sous == "total"}
    sd = pd.read_csv(DONNEES / "taux_secteurs_departements_12m.csv", dtype={"departement": str})
    sd = sd[(sd["mois"] == mois) & sd["secteur"].isin(familles) & ~sd["masque"]]
    secteurs_deps = {s: {"nom": nom, "departements": {}} for s, nom in familles.items()}
    for _, r in sd.iterrows():
        (secteurs_deps.setdefault(r["secteur"], {"nom": familles[r["secteur"]], "departements": {}})
         ["departements"].setdefault(r["departement"], {}))[PERIMETRES[r["perimetre"]]] = bloc(r)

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
            groupe_eff = secteur if sous == "total" else f"{secteur}/{sous}"
            entree[PERIMETRES[r["perimetre"]]] = {
                **bloc(r, MIN_DEFAILLANCES),
                "emplois": bloc_emplois(eff, "secteur" if sous == "total" else "sous_secteur",
                                        groupe_eff, r["perimetre"], mois, MIN_DEFAILLANCES)}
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
        "historique_long": historique_long(mois),
        "trimestriel": trimestriel(mois),
        "banque_de_france_encours": citation_bdf(bdf),
        "departements": carte,
        "secteurs_departements": secteurs_deps,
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
