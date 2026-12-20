"""
Série de diffusion IPCH — étape 1 : téléchargement Eurostat
===========================================================

Source : API publique de diffusion d'Eurostat (sans clé), données en libre
réutilisation avec mention de la source (« Source : Eurostat »).

Trois téléchargements :
  A. l'historique mensuel (indice 2025 = 100) des postes suivis, depuis
     décembre 2014, pour les 30 pays et l'UE ;
  B. la variation sur 12 mois de TOUS les postes, pour le dernier mois
     publié (sert au classement des postes qui bougent le plus) ;
  C. les pondérations officielles par poste et par pays (en pour mille).

Sorties (données agrégées publiques, versionnées) dans data/ipch/ :
  indices_postes_suivis.csv, variations_tous_postes.csv, ponderations.csv,
  libelles.csv, et dernier_mois.txt.

Lancement : python ipch/etape1_eurostat.py
"""

import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
SORTIE = Path(__file__).resolve().parents[1] / "data" / "ipch"


def telecharger(jeu: str, parametres: list[tuple[str, str]], langue: str = "en") -> dict:
    """Appelle l'API Eurostat (format JSON-stat), avec 4 essais en cas d'échec."""
    parametres = [("format", "JSON"), ("lang", langue)] + parametres
    for essai in range(4):
        try:
            r = requests.get(API + jeu, params=parametres, timeout=180)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as erreur:
            print(f"  essai {essai + 1} échoué : {erreur}")
            time.sleep(10 * (essai + 1))
    raise SystemExit(f"Eurostat ne répond pas pour {jeu} : arrêt sans rien publier.")


def en_tableau(d: dict) -> pd.DataFrame:
    """Transforme la réponse JSON-stat en tableau : une ligne par valeur."""
    dims = d["id"]
    tailles = d["size"]
    # pour chaque dimension, la liste des codes rangés selon leur position
    codes = []
    for dim in dims:
        index = d["dimension"][dim]["category"]["index"]
        codes.append(sorted(index, key=index.get))
    lignes = []
    for position, valeur in d["value"].items():
        position = int(position)
        ligne = {}
        for dim, taille, liste in zip(reversed(dims), reversed(tailles), reversed(codes)):
            ligne[dim] = liste[position % taille]
            position //= taille
        ligne["valeur"] = valeur
        lignes.append(ligne)
    return pd.DataFrame(lignes)


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    zones = [("geo", z) for z in R.ZONES]

    # A. Historique des postes suivis (par paquets de 8 postes)
    print("A. Historique des postes suivis…")
    morceaux = []
    codes = R.codes_suivis()
    for i in range(0, len(codes), 8):
        paquet = [("coicop18", c) for c in codes[i:i + 8]]
        d = telecharger("prc_hicp_minr", [("unit", "I25"), ("sinceTimePeriod", R.DEBUT)]
                        + paquet + zones)
        morceaux.append(en_tableau(d))
        print(f"  postes {i + 1}-{min(i + 8, len(codes))} sur {len(codes)} : ok")
    indices = pd.concat(morceaux)
    indices = indices.rename(columns={"coicop18": "poste", "geo": "zone", "time": "mois",
                                      "valeur": "indice"})[["zone", "poste", "mois", "indice"]]
    indices = indices.sort_values(["zone", "poste", "mois"])
    indices.to_csv(SORTIE / "indices_postes_suivis.csv", index=False)
    dernier = indices["mois"].max()
    print(f"  {len(indices):,} valeurs, dernier mois publié : {dernier}")

    # B. Variation sur 12 mois de tous les postes, dernier mois (et libellés)
    print("B. Variation sur 12 mois de tous les postes…")
    d = telecharger("prc_hicp_minr", [("unit", "RCH_A"), ("time", dernier)] + zones)
    variations = en_tableau(d).rename(columns={"coicop18": "poste", "geo": "zone",
                                               "time": "mois", "valeur": "variation_12m"})
    variations = variations[["zone", "poste", "mois", "variation_12m"]]
    variations.to_csv(SORTIE / "variations_tous_postes.csv", index=False)
    # libellés officiels en anglais et en français (sans la mention (ND), (S)…)
    en = d["dimension"]["coicop18"]["category"]["label"]
    fr = telecharger("prc_hicp_minr", [("unit", "RCH_A"), ("time", dernier), ("geo", "FR")],
                     langue="fr")["dimension"]["coicop18"]["category"]["label"]
    nettoyer = lambda t: re.sub(r"\s*\((ND|SD|D|S)\)$", "", t)  # noqa: E731
    pd.DataFrame({"poste": list(en),
                  "libelle_en": [nettoyer(en[c]) for c in en],
                  "libelle_fr": [nettoyer(fr.get(c, en[c])) for c in en]}) \
        .to_csv(SORTIE / "libelles.csv", index=False)
    print(f"  {len(variations):,} valeurs")

    # C. Pondérations (pour mille), depuis la première année téléchargée
    print("C. Pondérations…")
    d = telecharger("prc_hicp_iw", [("sinceTimePeriod", R.DEBUT[:4])] + zones)
    poids = en_tableau(d).rename(columns={"coicop18": "poste", "geo": "zone",
                                          "time": "annee", "valeur": "poids_pour_mille"})
    poids = poids[["zone", "poste", "annee", "poids_pour_mille"]]
    poids.to_csv(SORTIE / "ponderations.csv", index=False)
    print(f"  {len(poids):,} valeurs, années {poids['annee'].min()}-{poids['annee'].max()}")

    (SORTIE / "dernier_mois.txt").write_text(dernier + "\n")
    print(f"Terminé. Dernier mois Eurostat : {dernier}")


if __name__ == "__main__":
    main()
