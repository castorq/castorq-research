"""
Tendances sectorielles (Marchés › Financement) — étape 1 : téléchargement des sources
=========================================================================

  1. Insee : indices de chiffre d'affaires (séries brutes, base 2021, marché
     total) — API publique BDM, sans clé.
     Même API : indices de production dans les services, prix de production de
     l'industrie et coûts de production du génie civil, pour l'activité réelle.
  2. Eurostat : IPCH France des postes du référentiel et inflation d'ensemble.
  3. Banque de France : encours de crédits mobilisés et mobilisables par
     section (API Webstat, clé WEBSTAT_CLE dans les Secrets GitHub). Sans clé
     (sur un ordinateur), le fichier déjà enregistré est conservé.

Sorties (données publiques agrégées) dans data/tendances/ :
  ica.csv, correction_prix.csv, ipch.csv, credit.csv

Lancement : python tendances/etape1_sources.py
"""

import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402

SORTIE = Path(__file__).resolve().parents[1] / "data" / "tendances"
INSEE = "https://api.insee.fr/series/BDM/V1/data/{jeu}?startPeriod=2013-01"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr"
WEBSTAT = "https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/observations/exports/json"


def get(url, **kw):
    for essai in range(4):
        try:
            r = requests.get(url, timeout=300, **kw)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            print(f"  essai {essai + 1} échoué : {e}")
            time.sleep(10 * (essai + 1))
    raise SystemExit(f"Source injoignable : {url.split('?')[0]} — rien n'est publié.")


def insee():
    lignes = []
    for jeu in sorted({v[1] for v in R.SECTEURS.values()}):
        xml = get(INSEE.format(jeu=jeu)).text
        series = {}
        for attributs, corps in re.findall(r"<Series ([^>]*)>(.*?)</Series>", xml, re.S):
            a = dict(re.findall(r'(\w+)="([^"]*)"', attributs))
            if a.get("CORRECTION") == "BRUT" and a.get("MARCHE", "TOT") == "TOT":
                series[a["NAF2"]] = re.findall(r'TIME_PERIOD="([^"]+)"[^>]*OBS_VALUE="([^"]+)"', corps)
        for secteur, (_, j, code, *_r) in R.SECTEURS.items():
            if j == jeu:
                if code not in series:
                    raise SystemExit(f"Indice Insee introuvable : {jeu} {code}")
                lignes += [{"secteur": secteur, "mois": m, "ica": float(v)} for m, v in series[code]]
        print(f"  Insee {jeu} : ok")
    return pd.DataFrame(lignes).sort_values(["secteur", "mois"])


def correction_prix():
    """Séries de l'Insee qui corrigent le chiffre d'affaires des prix (référentiel ACTIVITE_REELLE)."""
    lignes = []
    for jeu in sorted({v[1] for v in R.ACTIVITE_REELLE.values() if v[1]}):
        xml = get(INSEE.format(jeu=jeu)).text
        voulus = {v[2]: (s, v[0]) for s, v in R.ACTIVITE_REELLE.items() if v[1] == jeu}
        vus = set()
        for attributs, corps in re.findall(r"<Series ([^>]*)>(.*?)</Series>", xml, re.S):
            a = dict(re.findall(r'(\w+)="([^"]*)"', attributs))
            if a.get("CORRECTION") != "BRUT" or a.get("FREQ") != "M":
                continue
            code = next((c for c in (a.get("IDBANK"), a.get("NAF2")) if c in voulus), None)
            if code is None:
                continue
            if code in vus:
                raise SystemExit(f"Deux séries Insee pour {jeu} {code} : à vérifier.")
            vus.add(code)
            secteur, nature = voulus[code]
            lignes += [{"secteur": secteur, "type": nature, "mois": m, "indice": float(v)} for m, v in
                       re.findall(r'TIME_PERIOD="([^"]+)"[^>]*OBS_VALUE="([^"]+)"', corps)]
        if set(voulus) - vus:
            raise SystemExit(f"Série Insee introuvable : {jeu} {sorted(set(voulus) - vus)}")
        print(f"  Insee {jeu} : ok")
    return pd.DataFrame(lignes).sort_values(["secteur", "mois"])


def eurostat():
    postes = sorted({v[3] for v in R.SECTEURS.values() if v[3]} | {"TOTAL"})
    d = get(EUROSTAT, params=[("format", "JSON"), ("lang", "en"), ("unit", "I25"),
                               ("geo", "FR"), ("sinceTimePeriod", "2013-01")]
            + [("coicop18", c) for c in postes]).json()
    ix = d["dimension"]["coicop18"]["category"]["index"]
    it = d["dimension"]["time"]["category"]["index"]
    codes, temps = sorted(ix, key=ix.get), sorted(it, key=it.get)
    lignes = [{"poste": codes[int(p) // len(temps)], "mois": temps[int(p) % len(temps)], "indice": v}
              for p, v in d["value"].items()]
    print("  Eurostat : ok")
    return pd.DataFrame(lignes).sort_values(["poste", "mois"])


def banque_de_france():
    cle = os.environ.get("WEBSTAT_CLE")
    if not cle:
        return None
    lignes = []
    for section in sorted({v[4] for v in R.SECTEURS.values()}):
        serie = R.SERIE_CREDIT.format(section=section)
        r = get(WEBSTAT, params={"where": f'series_key="{serie}"'},
                headers={"Authorization": f"Apikey {cle}"})
        for o in r.json():
            mois = str(o.get("time_period") or o.get("time_period_start") or "")[:7]
            if mois and o.get("obs_value") not in (None, ""):
                lignes.append({"section": section, "mois": mois, "encours_mds": float(o["obs_value"]) / 1000})
        print(f"  Banque de France {section} : {sum(1 for l in lignes if l['section'] == section)} mois")
    return pd.DataFrame(lignes).sort_values(["section", "mois"])


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    insee().to_csv(SORTIE / "ica.csv", index=False)
    correction_prix().to_csv(SORTIE / "correction_prix.csv", index=False)
    eurostat().to_csv(SORTIE / "ipch.csv", index=False)
    credit = banque_de_france()
    if credit is not None:
        credit.to_csv(SORTIE / "credit.csv", index=False)
    elif (SORTIE / "credit.csv").exists():
        print("  Banque de France : pas de clé ici, fichier déjà enregistré conservé")
    else:
        print("  Banque de France : pas de clé ici et aucun fichier : crédit non disponible")


if __name__ == "__main__":
    main()
