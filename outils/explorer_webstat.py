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
    # 1. Recherche dans le catalogue (un jeu de données par série)
    for q in ["crédits mobilisés", "encours de crédits mobilisés secteur", "crédits mobilisés hébergement",
              "crédits mobilisés information communication", "crédits aux entreprises par secteur"]:
        code, res = get(BASE, where=f'"{q}"', limit=100, select="dataset_id,metas.default.title,metas.default.license")
        out.setdefault("catalogue", {})[q] = {"code": code, "resultats": res.get("results", res) if isinstance(res, dict) else res}
    # 2. Clés de séries de l'Observatoire des entreprises (DIREN), hors défaillances
    for motif in ["DIREN.M.FR.CR*", "DIREN.M.FR.*.UL.CR*", "DIREN.M.FR.EN*"]:
        code, res = get(f"{BASE}/observations/records", select="series_key,title_fr", group_by="series_key,title_fr",
                        where=f'series_key like "{motif}"', limit=100)
        out.setdefault("series", {})[motif] = {"code": code, "resultats": res.get("results", res) if isinstance(res, dict) else res}
    # 3. Champs du jeu « observations »
    code, res = get(f"{BASE}/observations")
    out["observations_champs"] = [f.get("name") for f in res.get("fields", [])] if isinstance(res, dict) else res
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    print("ok")


if __name__ == "__main__":
    main()
