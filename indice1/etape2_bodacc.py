"""
Indice 1 — Étape 2 : jugements d'ouverture de procédures collectives (BODACC)
============================================================================

Ce que fait ce script, dans l'ordre :
  1. Télécharge, mois de publication par mois de publication (depuis 2015), les annonces
     BODACC de la famille « Procédures collectives » qui parlent d'un
     jugement d'ouverture (API OpenDataSoft de la DILA, sans clé).
  2. Ne garde que les vrais jugements d'ouverture : sauvegarde,
     redressement judiciaire (RJ), liquidation judiciaire (LJ).
     Les conversions (RJ -> LJ), résolutions de plan, extensions, clôtures
     ne sont PAS comptées : ce ne sont pas de nouvelles défaillances.
     Les ouvertures publiées sous la nature générique « Autre jugement et
     ordonnance » (tribunaux judiciaires) sont retrouvées en lisant le texte.
  3. Retrouve le SIREN de chaque entreprise (pour la jointure Sirene).
  4. Supprime les doublons (même SIREN, même type, même date de jugement).
  5. Compte les ouvertures par mois de JUGEMENT, département et type,
     et écrit le résultat agrégé dans data/indice1/.

Fichiers produits :
  - cache/bodacc/annonces_AAAA-MM.json   données brutes (jamais publiées)
  - cache/bodacc_ouvertures.csv          une ligne par ouverture, avec SIREN
                                         (individuel : jamais publié, sert à l'étape 4)
  - data/indice1/bodacc_ouvertures_mensuelles.csv   agrégats publiés

Le département est pour l'instant celui de l'annonce BODACC. À l'étape 4,
il sera remplacé par le département du siège dans Sirene.

Lancement :  python indice1/etape2_bodacc.py
"""

import json
import re
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

# ---------------------------------------------------------------------------
# Paramètres
# ---------------------------------------------------------------------------

# Racine du dépôt (le dossier qui contient indice1/, data/, cache/)
RACINE = Path(__file__).resolve().parent.parent
DOSSIER_CACHE = RACINE / "cache" / "bodacc"
FICHIER_DETAIL = RACINE / "cache" / "bodacc_ouvertures.csv"
FICHIER_SORTIE = RACINE / "data" / "indice1" / "bodacc_ouvertures_mensuelles.csv"

# Point d'accès « export » : contrairement à /records, il n'est pas limité
# à 10 000 résultats, donc un mois entier passe en une seule requête.
URL_EXPORT = (
    "https://bodacc-datadila.opendatasoft.com/api/explore/v2.1/"
    "catalog/datasets/annonces-commerciales/exports/json"
)

# Premier mois de jugements couvert. On remonte à 2015 pour que les courbes
# de survie (étape 5) datent les liquidations de la même façon pour toutes
# les générations d'entreprises. Les taux (étape 4) n'utilisent, eux, que
# les 24 derniers mois.
DEBUT_HISTORIQUE = date(2015, 1, 1)

# Les seules natures de jugement comptées comme une défaillance,
# avec le libellé court utilisé dans les CSV.
NATURES_OUVERTURE = {
    "Jugement d'ouverture d'une procédure de sauvegarde": "sauvegarde",
    "Jugement d'ouverture d'une procédure de sauvegarde accélérée": "sauvegarde",
    "Jugement d'ouverture d'une procédure de redressement judiciaire": "redressement",
    "Jugement d'ouverture de liquidation judiciaire": "liquidation",
}

# ATTENTION — découverte du 18/12/2026 :
# depuis mi-2025, les greffes des tribunaux judiciaires (Alsace-Moselle,
# chambres commerciales, non-commerçants) publient de plus en plus leurs
# ouvertures sous la nature générique « Autre jugement et ordonnance »,
# avec la vraie nature écrite en texte libre (ex. « Ouvre les opérations de
# la liquidation judiciaire - Liquidateur : … »). Depuis décembre 2025, c'est
# 100 % de leurs ouvertures. Sans cette reclassification, on perd environ
# 500 ouvertures par mois et la série baisse alors que la Banque de France
# monte. On lit donc le début du texte (avant le premier « - ») pour les
# retrouver.
NATURE_GENERIQUE = "Autre jugement et ordonnance"

# Textes à écarter : ce ne sont pas de nouvelles ouvertures
MOTIFS_EXCLUS = re.compile(
    r"(conversion|résolution|créances|clôtur|plan de|interdiction|faillite personnelle"
    r"|extension|reprise|modifi|rectif|mettant fin|désignation|remplacement"
    r"|ordonnance du juge|juge[- ]commissaire)"
)
MOTIFS_OUVERTURE = [
    ("liquidation", re.compile(
        r"(ouvr\w*\s+(les opérations de\s+)?(la\s+|une\s+)?(procédure de\s+)?liquidation"
        r"|ouverture\s+(de la\s+|d'une\s+)?(procédure de\s+)?liquidation"
        r"|jugement d.ouverture de liquidation"
        r"|prononc\w* (la |l')?(ouverture de la )?liquidation judiciaire)")),
    ("redressement", re.compile(
        r"(ouvr\w*\s+(une\s+|la\s+)?(procédure de\s+)?redressement"
        r"|ouverture\s+(d'une\s+|de la\s+|du\s+)?(procédure de\s+)?redressement)")),
    ("sauvegarde", re.compile(
        r"ouv\w*\s+(d'une\s+|de la\s+|une\s+)?(procédure de\s+)?sauvegarde")),
]


# ---------------------------------------------------------------------------
# 1. Téléchargement
# ---------------------------------------------------------------------------

def bornes_periode(aujourdhui: date):
    """Renvoie (premier jour du 1er mois de jugement, premier jour du mois en cours).

    Exemple au 18/12/2026 : jugements du 01/01/2015 au 30/11/2026.
    """
    return DEBUT_HISTORIQUE, aujourdhui.replace(day=1)


def telecharger_mois_publication(annee: int, mois: int, forcer: bool = False) -> list:
    """Télécharge les annonces publiées pendant un mois donné (avec cache local)."""
    fichier = DOSSIER_CACHE / f"annonces_{annee}-{mois:02d}.json"
    debut = date(annee, mois, 1)
    fin = (pd.Timestamp(debut) + pd.DateOffset(months=1)).date()

    # Un mois ancien ne change plus : on réutilise le fichier en cache.
    # Les 3 derniers mois de publication sont toujours retéléchargés : un fichier
    # mis en cache en cours de mois serait sinon incomplet pour toujours.
    recent = fin > (pd.Timestamp(date.today().replace(day=1)) - pd.DateOffset(months=2)).date()
    if fichier.exists() and not recent and not forcer:
        return json.loads(fichier.read_text(encoding="utf-8"))

    # On demande au serveur les annonces qui mentionnent un jugement
    # d'ouverture OU qui ont la nature générique (voir NATURE_GENERIQUE).
    # Le tri exact se fait ensuite dans extraire_ouvertures().
    filtre = (
        'familleavis="collective"'
        f" and dateparution>=date'{debut}' and dateparution<date'{fin}'"
        ' and (search(jugement, "Jugement d\'ouverture")'
        f' or search(jugement, "{NATURE_GENERIQUE}"))'
    )
    champs = "id,dateparution,typeavis,numerodepartement,tribunal,registre,listepersonnes,jugement"

    for essai in range(1, 4):
        try:
            reponse = requests.get(
                URL_EXPORT, params={"where": filtre, "select": champs}, timeout=300
            )
            reponse.raise_for_status()
            annonces = reponse.json()
            break
        except Exception as erreur:  # coupure réseau, serveur saturé…
            print(f"   essai {essai} échoué ({erreur}), nouvel essai dans 10 s")
            time.sleep(10)
    else:
        sys.exit(f"Échec du téléchargement pour {annee}-{mois:02d}")

    DOSSIER_CACHE.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps(annonces, ensure_ascii=False), encoding="utf-8")
    return annonces


# ---------------------------------------------------------------------------
# 2. et 3. Lecture d'une annonce : type de jugement et SIREN
# ---------------------------------------------------------------------------

def lire_json(texte):
    """Les champs jugement et listepersonnes sont du JSON stocké en texte."""
    if not texte:
        return {}
    try:
        return json.loads(texte)
    except (TypeError, ValueError):
        return {}


def trouver_siren(annonce: dict):
    """Cherche le SIREN (9 chiffres) de l'entreprise visée par l'annonce.

    1er choix : le champ « registre » (sociétés et commerçants au RCS).
    2e choix : le numéro dans la liste des personnes (artisans au Répertoire
    des métiers, par exemple). Certaines personnes non immatriculées n'en ont pas.
    """
    if annonce.get("registre"):
        candidat = str(annonce["registre"][0]).replace(" ", "")
    else:
        personnes = lire_json(annonce.get("listepersonnes")).get("personne")
        if isinstance(personnes, list):
            personnes = personnes[0] if personnes else None
        personnes = personnes or {}
        candidat = (
            (personnes.get("numeroImmatriculation") or {}).get("numeroIdentification")
            or (personnes.get("inscriptionRM") or {}).get("numeroIdentificationRM")
            or ""
        ).replace(" ", "")
    return candidat if (len(candidat) == 9 and candidat.isdigit()) else None


MOIS_FR = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5,
           "juin": 6, "juillet": 7, "août": 8, "aout": 8, "septembre": 9,
           "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12}


def lire_date(texte):
    """Lit une date de jugement. Format standard « 2026-12-09 », ou, dans les
    annonces anciennes (avant fin 2016), en toutes lettres : « 24 octobre 2016 »."""
    if not texte:
        return None
    texte = str(texte).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", texte):
        return texte
    morceaux = re.fullmatch(r"(\d{1,2})(?:er)?\s+([a-zéûô]+)\s+(\d{4})", texte.lower())
    if morceaux and morceaux.group(2) in MOIS_FR:
        jour, mois, annee = int(morceaux.group(1)), MOIS_FR[morceaux.group(2)], int(morceaux.group(3))
        return f"{annee:04d}-{mois:02d}-{jour:02d}"
    return None


def extraire_ouvertures(annonces: list) -> list:
    """Transforme les annonces brutes en lignes « une ouverture »."""
    lignes = []
    for annonce in annonces:
        # On ignore les annulations et les rectificatifs : l'avis initial suffit.
        if annonce.get("typeavis") != "annonce":
            continue
        jugement = lire_json(annonce.get("jugement"))
        type_court, classement = classer_jugement(jugement)
        if type_court is None:
            continue  # pas une ouverture de sauvegarde / RJ / LJ
        lignes.append({
            "id_annonce": annonce.get("id"),
            "siren": trouver_siren(annonce),
            "type": type_court,
            "date_jugement": lire_date(jugement.get("date")),
            "date_parution": annonce.get("dateparution"),
            "departement_bodacc": annonce.get("numerodepartement"),
            "tribunal": annonce.get("tribunal"),
            "classement": classement,  # « nature » (officielle) ou « texte » (relue)
        })
    return lignes


def classer_jugement(jugement: dict):
    """Renvoie (type, mode de classement) ou (None, None) si ce n'est pas une ouverture."""
    nature = jugement.get("nature")
    if nature in NATURES_OUVERTURE:
        return NATURES_OUVERTURE[nature], "nature"
    if nature == NATURE_GENERIQUE:
        # Seul le début du texte décrit la décision ; la suite (liquidateur,
        # déclaration des créances…) contient des mots trompeurs.
        debut = (jugement.get("complementJugement") or "").lower().split(" - ")[0][:120]
        if MOTIFS_EXCLUS.search(debut):
            return None, None
        for type_court, motif in MOTIFS_OUVERTURE:
            if motif.search(debut):
                return type_court, "texte"
    return None, None


# ---------------------------------------------------------------------------
# Programme principal
# ---------------------------------------------------------------------------

def main():
    debut, fin = bornes_periode(date.today())
    print(f"Jugements couverts : du {debut} au {fin - pd.Timedelta(days=1)}")

    # On télécharge depuis le premier mois de jugement jusqu'au mois en cours,
    # car un jugement est publié en moyenne 9 jours plus tard (jusqu'à 17 jours
    # pour 99 % d'entre eux).
    toutes = []
    for mois in pd.period_range(debut, date.today(), freq="M"):
        annonces = telecharger_mois_publication(mois.year, mois.month)
        ouvertures = extraire_ouvertures(annonces)
        print(f"   publié en {mois} : {len(annonces):>6} annonces -> {len(ouvertures):>5} ouvertures")
        toutes.extend(ouvertures)

    detail = pd.DataFrame(toutes)
    detail["date_jugement"] = pd.to_datetime(detail["date_jugement"], errors="coerce")

    # Doublons : une même ouverture publiée deux fois (même SIREN, même type,
    # même date de jugement). Les annonces sans SIREN sont gardées telles quelles.
    avec_siren = detail[detail["siren"].notna()].drop_duplicates(
        subset=["siren", "type", "date_jugement"]
    )
    sans_siren = detail[detail["siren"].isna()]
    nb_doublons = len(detail) - len(avec_siren) - len(sans_siren)
    detail = pd.concat([avec_siren, sans_siren], ignore_index=True)

    # On garde uniquement les jugements rendus pendant les mois complets couverts
    detail = detail[(detail["date_jugement"] >= pd.Timestamp(debut))
                    & (detail["date_jugement"] < pd.Timestamp(fin))].copy()
    detail["mois"] = detail["date_jugement"].dt.strftime("%Y-%m")

    # Sauvegarde du détail (données individuelles -> cache, jamais publié)
    detail.sort_values(["date_jugement", "siren"]).to_csv(FICHIER_DETAIL, index=False)

    # Agrégat publié : nombre d'ouvertures par mois, département et type
    agregat = (detail.groupby(["mois", "departement_bodacc", "type"])
               .size().reset_index(name="nb_ouvertures"))
    FICHIER_SORTIE.parent.mkdir(parents=True, exist_ok=True)
    agregat.to_csv(FICHIER_SORTIE, index=False)

    print()
    print(f"Ouvertures retenues : {len(detail)}  (doublons retirés : {nb_doublons},"
          f" sans SIREN : {detail['siren'].isna().sum()},"
          f" retrouvées par le texte : {(detail['classement'] == 'texte').sum()})")
    print(f"Fichier publié : {FICHIER_SORTIE.relative_to(RACINE)}  ({len(agregat)} lignes)")


if __name__ == "__main__":
    main()
