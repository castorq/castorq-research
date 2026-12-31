"""
Séries de contexte — référentiel
================================

Séries publiées par d'autres organismes et affichées à côté d'une série CastorQ
qu'elles éclairent, jamais seules. CastorQ ne les modifie pas.

Pour ajouter une série : 1. sa source doit avoir une ligne dans
sources_licences.csv qui permet la rediffusion ; 2. ajouter une entrée ici ;
3. l'afficher dans un bloc `.bloc-externe` à côté d'une série CastorQ.

Une série sous ODbL (Urssaf) porte "fichier": "urssaf" : ses valeurs sont
écrites dans des fichiers à part (data/contexte/urssaf_procedures.csv,
docs/donnees/contexte_urssaf.json), jamais mêlées aux autres séries.
"""

DEBUT = "2015-01"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
BCE = "https://data-api.ecb.europa.eu/service/data/"

# bornes : valeurs plausibles ; retard : âge maximal accepté du dernier point, en mois
SERIES = {
    "euribor_3m": {
        "nom": "Euribor 3 mois", "unite": "%", "organisme": "Eurostat", "frequence": "M",
        "jeu": "irt_st_m", "filtres": {"int_rt": "IRT_M3", "geo": "EA"},
        "page": "https://ec.europa.eu/eurostat/databrowser/view/irt_st_m/default/table",
        "bornes": (-2, 15), "retard": 4},
    "etat_10ans_fr": {
        "nom": "Emprunt d'État français à 10 ans", "unite": "%", "organisme": "Eurostat", "frequence": "M",
        "jeu": "irt_lt_mcby_m", "filtres": {"int_rt": "MCBY", "geo": "FR"},
        "page": "https://ec.europa.eu/eurostat/databrowser/view/irt_lt_mcby_m/default/table",
        "bornes": (-2, 15), "retard": 4},
    "cout_credit_fr": {
        "nom": "Coût du crédit bancaire aux entreprises en France", "unite": "%", "organisme": "BCE", "frequence": "M",
        "jeu": "MIR", "cle": "M.FR.B.A2I.AM.R.A.2240.EUR.N",
        "page": "https://data.ecb.europa.eu/data/datasets/MIR/MIR.M.FR.B.A2I.AM.R.A.2240.EUR.N",
        "bornes": (0, 15), "retard": 5},
    "faillites_fr": {
        "nom": "France", "unite": "indice", "organisme": "Eurostat", "frequence": "T",
        "jeu": "sts_rb_q", "filtres": {"indic_bt": "BKRT", "nace_r2": "B-S_X_O_S94", "s_adj": "SCA", "unit": "I21", "geo": "FR"},
        "page": "https://ec.europa.eu/eurostat/databrowser/view/sts_rb_q/default/table",
        "bornes": (5, 600), "retard": 9},
    "faillites_ue": {
        "nom": "Union européenne", "unite": "indice", "organisme": "Eurostat", "frequence": "T",
        "jeu": "sts_rb_q", "filtres": {"indic_bt": "BKRT", "nace_r2": "B-S_X_O_S94", "s_adj": "SCA", "unit": "I21", "geo": "EU27_2020"},
        "page": "https://ec.europa.eu/eurostat/databrowser/view/sts_rb_q/default/table",
        "bornes": (5, 600), "retard": 9},
    "contrainte_industrie_fr": {
        "nom": "Industrie", "unite": "%", "organisme": "Eurostat", "frequence": "T",
        "jeu": "ei_bsin_q_r2", "filtres": {"indic": "BS-FLP6-PC", "s_adj": "SA", "geo": "FR"},
        "page": "https://ec.europa.eu/eurostat/databrowser/view/ei_bsin_q_r2/default/table",
        "bornes": (0, 100), "retard": 7},
    "contrainte_services_fr": {
        "nom": "Services", "unite": "%", "organisme": "Eurostat", "frequence": "T",
        "jeu": "ei_bsse_q_r2", "filtres": {"indic": "BS-FLB5-PC", "s_adj": "SA", "geo": "FR"},
        "page": "https://ec.europa.eu/eurostat/databrowser/view/ei_bsse_q_r2/default/table",
        "bornes": (0, 100), "retard": 7},
    # Enquête sur la distribution du crédit bancaire (BLS), France : solde net des banques
    # qui durcissent leurs critères d'octroi aux entreprises (positif = plus strict).
    # Trimestre de la série = trimestre de publication de l'enquête.
    "criteres_credit_fr": {
        "nom": "Critères d'octroi aux entreprises (solde net)", "unite": "%", "organisme": "BCE", "frequence": "T",
        "jeu": "BLS", "cle": "Q.FR.ALL.O.E.Z.B3.ST.S.FNET",
        "page": "https://data.ecb.europa.eu/data/datasets/BLS/BLS.Q.FR.ALL.O.E.Z.B3.ST.S.FNET",
        "bornes": (-100, 100), "retard": 6},
    # Urssaf, procédures collectives (entreprises employeuses), données brutes, ODbL
    "urssaf_liquidations": {
        "nom": "Liquidations judiciaires", "unite": "", "organisme": "Urssaf", "frequence": "T", "fichier": "urssaf",
        "jeu": "procedures-collectives-france-entiere", "procedure": "liquidation", "nature": "brut",
        "page": "https://www.data.gouv.fr/datasets/5eaa8ff3037baa9ac6eb753a",
        "bornes": (0, 40000), "retard": 7},
    "urssaf_redressements": {
        "nom": "Redressements judiciaires", "unite": "", "organisme": "Urssaf", "frequence": "T", "fichier": "urssaf",
        "jeu": "procedures-collectives-france-entiere", "procedure": "redressement", "nature": "brut",
        "page": "https://www.data.gouv.fr/datasets/5eaa8ff3037baa9ac6eb753a",
        "bornes": (0, 20000), "retard": 7},
    "urssaf_sauvegardes": {
        "nom": "Sauvegardes", "unite": "", "organisme": "Urssaf", "frequence": "T", "fichier": "urssaf",
        "jeu": "procedures-collectives-france-entiere", "procedure": "sauvegarde", "nature": "brut",
        "page": "https://www.data.gouv.fr/datasets/5eaa8ff3037baa9ac6eb753a",
        "bornes": (0, 5000), "retard": 7},
}
