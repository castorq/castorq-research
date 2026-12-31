"""
Séries de contexte — étape 2 : contrôles et données du site
===========================================================

Contrôle chaque série : téléchargement réussi, dernier point assez récent,
valeurs plausibles, licence enregistrée pour un usage commercial. Une série qui
échoue garde sa dernière version publiée ; les autres sont mises à jour.

Entrées :  data/contexte/series.csv, telechargement.json, sources_licences.csv
Sorties :  docs/donnees/contexte.json, data/contexte/controles.json
Lancement :  python contexte/etape2_site.py
             python contexte/etape2_site.py --verdict   (dernière étape du
             calendrier : échoue si un contrôle a échoué, GitHub envoie un e-mail)
"""

import csv
import json
import sys
from datetime import date
from pathlib import Path

import referentiel as R

RACINE = Path(__file__).resolve().parents[1]
D = RACINE / "data" / "contexte"
SITE = RACINE / "docs" / "donnees" / "contexte.json"
PRODUCTEUR = {"Eurostat": "Eurostat", "BCE": "Banque centrale européenne"}


def nombre(mois):
    annee, m = mois.split("-")
    return int(annee) * 12 + int(m)


def main():
    if "--verdict" in sys.argv:
        echecs = [c for c in json.loads((D / "controles.json").read_text(encoding="utf-8"))["controles"] if not c["ok"]]
        if echecs:
            raise SystemExit("Contrôle(s) en échec : " + " ; ".join(f"{c['controle']} ({c['detail']})" for c in echecs))
        return
    series = {}
    with open(D / "series.csv", encoding="utf-8", newline="") as f:
        for x in csv.DictReader(f):
            series.setdefault(x["serie"], []).append((x["mois"], float(x["valeur"])))
    with open(RACINE / "sources_licences.csv", encoding="utf-8", newline="") as f:
        licences = {x["producteur"]: x for x in csv.DictReader(f) if "contexte" in x["utilisee_par"].split(";")}
    telecharge = json.loads((D / "telechargement.json").read_text(encoding="utf-8"))
    ancien = json.loads(SITE.read_text(encoding="utf-8")) if SITE.exists() else {"series": {}}
    aujourdhui = date.today().isoformat()
    sortie, controles = {}, []
    for code, s in R.SERIES.items():
        points, licence = series.get(code, []), licences.get(PRODUCTEUR[s["organisme"]])
        retard = nombre(aujourdhui[:7]) - nombre(points[-1][0]) if points else None
        bas, haut = s["bornes"]
        if not telecharge[code]["ok"]:
            probleme = telecharge[code]["detail"]
        elif not licence or licence["usage_commercial"] != "oui":
            probleme = "licence absente ou incompatible avec un usage commercial"
        elif retard > s["retard"]:
            probleme = f"dernier point {points[-1][0]}, trop ancien"
        elif not all(bas <= v <= haut for _, v in points):
            probleme = "valeur hors des bornes plausibles"
        else:
            probleme = None
        controles.append({"controle": f"{s['organisme']} : {s['jeu']}, {s['nom']}", "ok": probleme is None, "bloquant": False,
                          "detail": probleme or f"{len(points)} points, dernier point {points[-1][0]}"})
        if probleme:
            if code in ancien["series"]:
                sortie[code] = ancien["series"][code]
            continue
        nouveau = {"nom": s["nom"], "unite": s["unite"], "frequence": s["frequence"],
                   "producteur": licence["producteur"], "mention": licence["mention_obligatoire"],
                   "licence": licence["licence"], "lien_licence": licence["lien_licence"], "page": s["page"],
                   "code": s["jeu"] + (f".{s['cle']}" if "cle" in s else ""),
                   "mois": [m for m, _ in points], "valeurs": [v for _, v in points]}
        # La date ne change que si les données ont changé
        avant = ancien["series"].get(code, {})
        meme = {k: v for k, v in avant.items() if k != "mis_a_jour"} == nouveau
        sortie[code] = nouveau | {"mis_a_jour": avant["mis_a_jour"] if meme else aujourdhui}
    for c in controles:
        print(f"[{'OK' if c['ok'] else 'ÉCHEC'}] {c['controle']} — {c['detail']}")
    SITE.write_text(json.dumps({"series": sortie, "controles": controles}, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")
    (D / "controles.json").write_text(json.dumps({"controles": controles}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(sortie)} séries sur {len(R.SERIES)} écrites dans {SITE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
