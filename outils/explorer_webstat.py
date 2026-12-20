"""
Exploration de l'API Webstat (Banque de France) pour l'onglet « Tendances » de l'indice 1
=========================================================================================

Script d'exploration (lancé par GitHub Actions, seul endroit où la clé
WEBSTAT_CLE est disponible). Il ne télécharge aucune donnée individuelle :
il liste les jeux de données et les séries « crédits aux entreprises par
secteur », avec leur titre, pour choisir les bonnes séries.

Sortie : data/tendances/exploration_webstat.json
"""

import json
import os
from pathlib import Path

import requests

BASE = "https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets"
SORTIE = Path(__file__).resolve().parents[1] / "data" / "tendances" / "exploration_webstat.json"


def get(url, **params):
    r = requests.get(url, params=params, timeout=90,
                     headers={"Authorization": f"Apikey {os.environ['WEBSTAT_CLE']}"})
    return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:500])


def main():
    out = {}
    code, cat = get(BASE, limit=100)
    out["catalogue_code"] = code
    out["catalogue"] = [{"id": d.get("dataset_id"), "titre": (d.get("metas", {}).get("default", {}) or {}).get("title"),
                         "licence": (d.get("metas", {}).get("default", {}) or {}).get("license"),
                         "champs": [f.get("name") for f in d.get("fields", [])]}
                        for d in (cat.get("results", []) if isinstance(cat, dict) else [])]
    # Recherche plein texte dans les jeux de métadonnées de séries
    for jeu in [d["id"] for d in out["catalogue"]]:
        if jeu in ("observations",):
            continue
        for q in ["crédits mobilisés secteur", "crédits aux entreprises secteur d'activité", "encours de crédit hébergement restauration"]:
            code, res = get(f"{BASE}/{jeu}/records", q=q, limit=60)
            if code == 200 and isinstance(res, dict) and res.get("results"):
                out.setdefault("recherches", {}).setdefault(jeu, {})[q] = res["results"]
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    print(json.dumps({k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in out.items()}))


if __name__ == "__main__":
    main()
