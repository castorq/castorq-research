"""
Séries de contexte — étape 1 : téléchargement
=============================================

Télécharge les séries de contexte/referentiel.py (API publiques d'Eurostat, de
la BCE et de l'Urssaf, sans clé) telles que publiées, sans aucun calcul.

Une source qui ne répond pas n'arrête pas les autres : la série garde ses
dernières valeurs connues, et l'étape 2 le signale.

Sorties :  data/contexte/series.csv (serie, mois, valeur ; un trimestre est daté
           de son dernier mois), data/contexte/telechargement.json ;
           séries sous ODbL (Urssaf) : data/contexte/urssaf_procedures.csv, à part
Lancement :  python contexte/etape1_sources.py
"""

import csv
import io
import json
from pathlib import Path

import requests

import referentiel as R
import urssaf

D = Path(__file__).resolve().parents[1] / "data" / "contexte"
FICHIER = D / "series.csv"
FICHIERS = {None: FICHIER, "urssaf": D / "urssaf_procedures.csv"}   # ODbL : fichier à part


def en_mois(periode):
    """« 2026-11 » reste tel quel ; « 2026-Q3 » devient « 2026-09 »."""
    if "Q" in periode:
        annee, trimestre = periode.split("-Q")
        return f"{annee}-{int(trimestre) * 3:02d}"
    return periode[:7]


def eurostat(s):
    r = requests.get(R.EUROSTAT + s["jeu"], timeout=90,
                     params={**s["filtres"], "sinceTimePeriod": "2015-Q1" if s["frequence"] == "T" else R.DEBUT})
    r.raise_for_status()
    d = r.json()
    if [n for n, dim in zip(d["size"], d["id"]) if n != 1 and dim != "time"]:
        raise ValueError("le filtre laisse plusieurs séries")
    periodes = {position: p for p, position in d["dimension"]["time"]["category"]["index"].items()}
    return {en_mois(periodes[int(i)]): v for i, v in d["value"].items()}


def bce(s):
    r = requests.get(R.BCE + f"{s['jeu']}/{s['cle']}", timeout=90,
                     params={"format": "csvdata", "startPeriod": "2015-Q1" if s["frequence"] == "T" else R.DEBUT})
    r.raise_for_status()
    return {en_mois(x["TIME_PERIOD"]): float(x["OBS_VALUE"])
            for x in csv.DictReader(io.StringIO(r.text)) if x["OBS_VALUE"]}


_urssaf = {}


def urssaf_serie(s):
    """Un seul téléchargement du fichier de l'Urssaf pour ses trois séries."""
    if "toutes" not in _urssaf:
        _urssaf["toutes"] = urssaf.telecharger()
    valeurs = _urssaf["toutes"].get((s["procedure"], s["nature"]), {})
    return {m: v for m, v in valeurs.items() if m >= R.DEBUT}


def main():
    D.mkdir(parents=True, exist_ok=True)
    connues = {}
    for fichier in FICHIERS.values():
        if fichier.exists():
            with open(fichier, encoding="utf-8", newline="") as f:
                for x in csv.DictReader(f):
                    connues.setdefault(x["serie"], {})[x["mois"]] = float(x["valeur"])
    resultat = {}
    for code, s in R.SERIES.items():
        try:
            valeurs = {"BCE": bce, "Urssaf": urssaf_serie}.get(s["organisme"], eurostat)(s)
            if not valeurs:
                raise ValueError("réponse vide")
            connues[code] = valeurs
            resultat[code] = {"ok": True, "detail": f"{len(valeurs)} points"}
        except (requests.RequestException, ValueError, KeyError) as e:
            resultat[code] = {"ok": False, "detail": f"téléchargement impossible ({type(e).__name__})"}
        print(f"[{'OK' if resultat[code]['ok'] else 'ÉCHEC'}] {code} — {resultat[code]['detail']}")
    for cle, fichier in FICHIERS.items():
        with open(fichier, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["serie", "mois", "valeur"])
            for code, s in R.SERIES.items():
                if s.get("fichier") == cle:
                    w.writerows([code, m, v] for m, v in sorted(connues.get(code, {}).items()))
    (D / "telechargement.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
