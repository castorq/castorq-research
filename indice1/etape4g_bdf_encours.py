"""
Indice 1 — Étape 4 septies : citation de la Banque de France (encours en défaillance)
====================================================================================

La Banque de France publie chaque mois, dans son Stat Info « Les défaillances
d'entreprises », le « poids des défaillances des entreprises non financières en
termes d'encours de crédit » (cumul 12 mois). CastorQ ne le recalcule pas : il le
CITE, avec un lien vers la publication.

La clé Webstat de cette série n'est pas documentée publiquement. Tant que
SERIE_ENCOURS vaut None, le script se contente de lister les séries
« défaillances » (DIREN.M.FR.DE…) avec leur dernière valeur dans
data/indice1/bdf_series_candidates.json, pour qu'on choisisse la bonne en la
comparant au Stat Info ; le site affiche alors le lien seul, jamais un chiffre
deviné.

Clé API : secret GitHub WEBSTAT_CLE (jamais dans le code).
Cite aussi le nombre de défaillances sur 12 mois (SERIE_NOMBRE), dernière valeur.

Sortie : data/indice1/bdf_encours.json (et la liste des candidates)
"""

import json
import os
from datetime import date
from pathlib import Path

import requests

DOSSIER = Path(__file__).resolve().parents[1] / "data" / "indice1"
URL_WEBSTAT = ("https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/"
               "observations/exports/json")
# Choisie le 20/12/2026 parmi les 52 séries « défaillances » de Webstat :
# PC = pourcentage des encours de crédit, 03 = cumul 12 mois, ZZ = tous secteurs,
# TT = toutes tailles (0,53 % à fin octobre 2026). Garde-fou : la valeur n'est
# publiée que si le titre officiel parle bien d'encours ou de crédits mobilisés
# (titre vérifié le 20/12/2026 : « Poids économique des défaillances en termes de
# crédits mobilisés d'entreprises cumulé sur 12 mois - Tous secteurs - Brut »).
SERIE_ENCOURS = "DIREN.M.FR.DE.UL.PC.03.N.ZZ.TT"
# Nombre de défaillances cumulé sur 12 mois, tous secteurs, toutes tailles : même
# série que le contrôle n° 5. Citée sur le site à côté du chiffre CastorQ
# « redressements + liquidations » du même mois (couche de contexte, 31/12/2026).
SERIE_NOMBRE = "DIREN.M.FR.DE.UL.DF.03.N.ZZ.TT"
LIEN_PUBLICATION = "https://www.banque-france.fr/fr/statistiques/entreprises/defaillances-dentreprises"


def interroger(filtre, cle):
    r = requests.get(URL_WEBSTAT, params={"where": filtre},
                     headers={"Authorization": f"Apikey {cle}"}, timeout=120)
    r.raise_for_status()
    return r.json()


URL_JEU = "https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/observations"


def licence_du_jeu(cle):
    """Licence déclarée pour le jeu « observations » (CGU Webstat, art. 2 : une licence par jeu)."""
    try:
        r = requests.get(URL_JEU, headers={"Authorization": f"Apikey {cle}"}, timeout=60)
        r.raise_for_status()
        metas = r.json().get("metas", {}).get("default", {})
        return metas.get("license") or "non indiquée"
    except (requests.RequestException, ValueError) as e:
        return f"non lue ({type(e).__name__})"


def main():
    sortie = {"date": date.today().isoformat(), "lien": LIEN_PUBLICATION,
              "serie": SERIE_ENCOURS, "valeur_pct": None, "mois": None, "etat": ""}
    cle = os.environ.get("WEBSTAT_CLE")
    if not cle:
        sortie["etat"] = "clé WEBSTAT_CLE absente : lien seul"
    else:
        sortie["licence_jeu"] = licence_du_jeu(cle)
        try:
            if SERIE_ENCOURS is None:
                lignes = interroger('series_key like "DIREN.M.FR.DE*"', cle)
                dernieres = {}
                for l in lignes:
                    k = l.get("series_key")
                    p = str(l.get("time_period") or l.get("time_period_start") or "")[:7]
                    if k and p and (k not in dernieres or p > dernieres[k]["mois"]):
                        dernieres[k] = {"mois": p, "valeur": l.get("obs_value")}
                champs = sorted(lignes[0].keys()) if lignes else []
                (DOSSIER / "bdf_series_candidates.json").write_text(json.dumps(
                    {"champs": champs, "series": dict(sorted(dernieres.items()))},
                    ensure_ascii=False, indent=2), encoding="utf-8")
                sortie["etat"] = f"série à choisir parmi {len(dernieres)} candidates : lien seul"
            else:
                lignes = interroger(f'series_key="{SERIE_ENCOURS}"', cle)
                obs = sorted((str(l.get("time_period") or l.get("time_period_start"))[:7],
                              l.get("obs_value")) for l in lignes if l.get("obs_value") not in (None, ""))
                titre = str(lignes[0].get("title_fr") or "") if lignes else ""
                sortie["titre"] = titre
                if obs and ("encours" in titre.lower() or "crédits mobilisés" in titre.lower()):
                    sortie["mois"], sortie["valeur_pct"] = obs[-1][0], round(float(obs[-1][1]), 2)
                    sortie["etat"] = "ok"
                elif obs:
                    sortie["etat"] = "titre inattendu, valeur non publiée : lien seul"
                else:
                    sortie["etat"] = "série vide : lien seul"
                # Nombre de défaillances sur 12 mois : dernière valeur, citée telle quelle
                lignes = interroger(f'series_key="{SERIE_NOMBRE}"', cle)
                obs = sorted((str(l.get("time_period") or l.get("time_period_start"))[:7],
                              l.get("obs_value")) for l in lignes if l.get("obs_value") not in (None, ""))
                if obs:
                    sortie["serie_nombre"] = SERIE_NOMBRE
                    sortie["mois_defaillances"], sortie["defaillances_12m"] = obs[-1][0], int(float(obs[-1][1]))
        except (requests.RequestException, ValueError) as e:
            sortie["etat"] = f"Webstat injoignable ({type(e).__name__}) : lien seul"
    (DOSSIER / "bdf_encours.json").write_text(json.dumps(sortie, ensure_ascii=False, indent=2),
                                              encoding="utf-8")
    print("Banque de France, encours en défaillance :", sortie["etat"])


if __name__ == "__main__":
    main()
