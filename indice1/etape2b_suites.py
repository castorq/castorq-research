"""
Indice 1 — Étape 2 bis : les suites des procédures collectives (BODACC)
======================================================================

Ce que fait ce script :
  1. Télécharge, depuis 2015, les annonces BODACC des procédures collectives qui
     décrivent ce qui arrive APRÈS l'ouverture : plans, conversions en
     liquidation, résolutions de plan, clôtures, dépôts de répartition.
  2. Classe chaque annonce en un « événement » (liste EVENEMENTS ci-dessous),
     soit par sa nature officielle, soit — pour les tribunaux judiciaires qui
     publient en « Autre jugement et ordonnance » — par le début de son texte.
  3. Écrit une ligne par événement et par entreprise (SIREN), avec sa date.

Ces événements servent aux étapes suivantes : taux de rebond (le redressement
aboutit-il à un plan ?), durée des liquidations, part des liquidations où il
reste de l'argent à répartir.

Fichiers produits :
  - cache/bodacc_suites/annonces_AAAA-MM.json   données brutes (jamais publiées)
  - cache/bodacc_suites.csv                      une ligne par événement (individuel :
                                                 jamais publié)
  - data/indice1/bodacc_suites_mensuelles.csv    agrégat publié : nombre d'événements
                                                 par mois de jugement et par type

Lancement :  python indice1/etape2b_suites.py
"""

import json
import re
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from etape2_bodacc import URL_EXPORT, DEBUT_HISTORIQUE, lire_json, lire_date, trouver_siren  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_CACHE = RACINE / "cache" / "bodacc_suites"
FICHIER_DETAIL = RACINE / "cache" / "bodacc_suites.csv"
FICHIER_SORTIE = RACINE / "data" / "indice1" / "bodacc_suites_mensuelles.csv"

# Événements retenus : nom -> (natures officielles exactes, motif du début de texte)
EVENEMENTS = {
    "plan_redressement": (
        ["Jugement de plan de redressement"],
        r"arr[êe]te (un|le) plan de redressement"),
    "plan_sauvegarde": (
        ["Jugement arrêtant le plan de sauvegarde"],
        r"arr[êe]te (un|le) plan de sauvegarde"),
    "plan_cession": (
        ["Jugement arrêtant un plan de cession"],
        r"arr[êe]te (un|le) plan de cession"),
    "conversion_liquidation": (
        ["Jugement de conversion en liquidation judiciaire",
         "Jugement de conversion en liquidation judiciaire de la procédure de sauvegarde"],
        r"liquidation judiciaire (simplifi[ée]e )?sur conversion"),
    "resolution_plan_liquidation": (
        ["Jugement prononçant la résolution du plan de redressement et la liquidation judiciaire",
         "Jugement prononçant la résolution du plan de sauvegarde et la liquidation judiciaire"],
        r"liquidation judiciaire apr[èe]s r[ée]solution"),
    "cloture_insuffisance_actif": (
        ["Jugement de clôture pour insuffisance d'actif"],
        r"cl[ôo]ture pour insuffisance d.actif"),
    "cloture_extinction_passif": (
        ["Jugement de clôture pour extinction du passif"],
        r"cl[ôo]ture pour extinction du passif"),
    "depot_repartition": (
        ["Dépôt du projet de répartition",
         "Dépôt de l'état des créances et du projet de répartition",
         "Dépôt de l'état de collocation"],
        r"(projet de r[ée]partition|[ée]tat de collocation)"),
    "fin_redressement": (
        ["Jugement mettant fin à la procédure de redressement judiciaire"],
        r"(met fin|mettant fin) [àa] la proc[ée]dure de redressement"),
}
NATURE_GENERIQUE = "Autre jugement et ordonnance"
NATURE_VERS_EVENEMENT = {n: e for e, (natures, _) in EVENEMENTS.items() for n in natures}
MOTIFS = [(e, re.compile(m)) for e, (_, m) in EVENEMENTS.items()]
# Débuts de texte à ne jamais classer (modifications, simples mentions)
EXCLUS = re.compile(r"(modifi|rectif|infirm|r[ée]tract)")

# Filtre côté serveur : seulement les annonces qui peuvent contenir un événement
MOTS_SERVEUR = ["plan de", "conversion", "résolution", "clôture", "répartition",
                "collocation", "mettant fin", NATURE_GENERIQUE]


def telecharger_mois(annee: int, mois: int) -> list:
    """Télécharge un mois de publication (cache ; les 3 derniers mois sont toujours rafraîchis)."""
    fichier = DOSSIER_CACHE / f"annonces_{annee}-{mois:02d}.json"
    debut = date(annee, mois, 1)
    fin = (pd.Timestamp(debut) + pd.DateOffset(months=1)).date()
    recent = fin > (pd.Timestamp(date.today().replace(day=1)) - pd.DateOffset(months=2)).date()
    if fichier.exists() and not recent:
        return json.loads(fichier.read_text(encoding="utf-8"))
    recherche = " or ".join(f'search(jugement, "{m}")' for m in MOTS_SERVEUR)
    filtre = (f'familleavis="collective" and dateparution>=date\'{debut}\' '
              f"and dateparution<date'{fin}' and ({recherche})")
    champs = "id,dateparution,typeavis,numerodepartement,tribunal,registre,listepersonnes,jugement"
    for essai in range(1, 4):
        try:
            r = requests.get(URL_EXPORT, params={"where": filtre, "select": champs}, timeout=300)
            r.raise_for_status()
            annonces = r.json()
            break
        except Exception as erreur:
            print(f"   essai {essai} échoué ({erreur}), nouvel essai dans 10 s")
            time.sleep(10)
    else:
        sys.exit(f"Échec du téléchargement pour {annee}-{mois:02d}")
    DOSSIER_CACHE.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps(annonces, ensure_ascii=False), encoding="utf-8")
    return annonces


def classer(jugement: dict):
    """Renvoie (événement, mode de classement) ou (None, None)."""
    nature = jugement.get("nature")
    if nature in NATURE_VERS_EVENEMENT:
        return NATURE_VERS_EVENEMENT[nature], "nature"
    if nature == NATURE_GENERIQUE:
        debut = (jugement.get("complementJugement") or "").lower().split(" - ")[0][:150]
        if EXCLUS.search(debut):
            return None, None
        for evenement, motif in MOTIFS:
            if motif.search(debut):
                return evenement, "texte"
    return None, None


def main():
    lignes = []
    for periode in pd.period_range(DEBUT_HISTORIQUE, date.today(), freq="M"):
        annonces = telecharger_mois(periode.year, periode.month)
        n = 0
        for a in annonces:
            if a.get("typeavis") != "annonce":
                continue
            jugement = lire_json(a.get("jugement"))
            evenement, mode = classer(jugement)
            if evenement is None:
                continue
            n += 1
            lignes.append({
                "id_annonce": a.get("id"),
                "siren": trouver_siren(a),
                "evenement": evenement,
                # Date du jugement ; pour un dépôt (pas de jugement), date de parution
                "date_evenement": lire_date(jugement.get("date")) or a.get("dateparution"),
                "date_parution": a.get("dateparution"),
                "departement_bodacc": a.get("numerodepartement"),
                "tribunal": a.get("tribunal"),
                "classement": mode,
            })
        print(f"   publié en {periode} : {len(annonces):>6} annonces -> {n:>5} événements")

    detail = pd.DataFrame(lignes)
    detail["date_evenement"] = pd.to_datetime(detail["date_evenement"], errors="coerce")
    avant = len(detail)
    detail = detail.drop_duplicates(subset=["siren", "evenement", "date_evenement"])
    # Dates hors de la période (erreurs de saisie, ex. « 2107 ») : écartées
    detail = detail[(detail["date_evenement"] >= pd.Timestamp(DEBUT_HISTORIQUE))
                    & (detail["date_evenement"] <= pd.Timestamp(date.today()))]
    detail.sort_values(["date_evenement", "siren"]).to_csv(FICHIER_DETAIL, index=False)

    agregat = (detail.assign(mois=detail["date_evenement"].dt.strftime("%Y-%m"))
               .groupby(["mois", "evenement"]).size().reset_index(name="nb"))
    FICHIER_SORTIE.parent.mkdir(parents=True, exist_ok=True)
    agregat.to_csv(FICHIER_SORTIE, index=False)
    print(f"\nÉvénements retenus : {len(detail)} (doublons retirés : {avant - len(detail)}, "
          f"sans SIREN : {detail['siren'].isna().sum()}, "
          f"classés par le texte : {(detail['classement'] == 'texte').sum()})")


if __name__ == "__main__":
    main()
