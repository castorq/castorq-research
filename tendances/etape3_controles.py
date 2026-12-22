"""
Tendances sectorielles (Marchés › Financement) — étape 3 : contrôles (alarme)
=================================================================

Si un contrôle échoue, rien n'est publié (GitHub t'envoie un e-mail).
  1. le mois de l'Insee n'est pas plus ancien que celui déjà en ligne ;
  2. tous les secteurs ont une activité réelle le dernier mois ;
  3. crédit : si le fichier existe, les sections sont présentes, le dernier
     mois de crédit a au plus 4 mois de retard sur l'Insee, et l'encours total
     des sections est plausible (entre 200 et 2 000 milliards d'euros) ;
  4. prix propres au secteur : volumes à jour, prix de production avec au plus deux
     mois de retard, et hausse des prix obtenue plausible (entre −15 et +25 %) ;
  5. les seuils publiés sont ceux du référentiel (pas de seuil modifié en douce).

Sortie : data/tendances/controles.json
"""

import json
import sys
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402

D = RACINE / "data" / "tendances"
SITE = RACINE / "docs" / "donnees" / "tendances.json"


def main():
    res = []

    def controle(nom, ok, detail):
        res.append({"controle": nom, "ok": bool(ok), "detail": detail})
        print(f"[{'OK ' if ok else 'ÉCHEC'}] {nom} — {detail}")

    radar = pd.read_csv(D / "radar.csv")
    dernier = radar.mois.max()
    deja = json.loads(SITE.read_text())["mois"] if SITE.exists() else "0000-00"
    controle("Mois de l'Insee", dernier >= deja, f"Insee {dernier}, en ligne {deja}")

    der = radar[radar.mois == dernier]
    n = der.activite_reelle.notna().sum()
    controle("Activité réelle de tous les secteurs", n == len(R.SECTEURS), f"{n} secteurs sur {len(R.SECTEURS)}")

    if (D / "credit.csv").exists():
        c = pd.read_csv(D / "credit.csv")
        sections = sorted({v[4] for v in R.SECTEURS.values()})
        manquantes = [s for s in sections if s not in set(c.section)]
        retard = (pd.Period(dernier, "M") - pd.Period(c.mois.max(), "M")).n
        total = c[c.mois == c.mois.max()].encours_mds.sum()
        controle("Crédit bancaire (Banque de France)",
                 not manquantes and retard <= 4 and 200 <= total <= 2000,
                 f"dernier mois {c.mois.max()} (retard {retard} mois), "
                 f"encours des {c.section.nunique()} sections {total:,.0f} Md€, sections manquantes : {manquantes or 'aucune'}")
    else:
        controle("Crédit bancaire (Banque de France)", True, "non disponible (clé absente) : signalé, non bloquant")

    c = pd.read_csv(D / "correction_prix.csv").groupby(["secteur", "type"]).mois.max().reset_index()
    c["retard"] = [(pd.Period(dernier, "M") - pd.Period(m, "M")).n for m in c.mois]
    trop = c[c.retard > c.type.map({"volume": 0, "prix": R.PROLONGATION_PRIX})]
    en_retard = c[(c.retard > 0) & ~c.secteur.isin(trop.secteur)].secteur.map(lambda s: R.SECTEURS[s][0]).tolist()
    controle("Prix propres à chaque secteur", trop.empty and der.prix.between(-15, 25).all(),
             f"hausse des prix de {der.prix.min():.1f} à {der.prix.max():.1f} % ; prix prolongé : "
             f"{', '.join(en_retard) or 'aucun'} ; série trop ancienne : {', '.join(trop.secteur) or 'aucune'}")

    controle("Seuils", (R.SEUIL_EXPANSION, R.SEUIL_TENSION, R.ECART_FINANCEMENT) == (2.0, -2.0, 3.0),
             f"expansion ≥ {R.SEUIL_EXPANSION} %, tension ≤ {R.SEUIL_TENSION} %, écart {R.ECART_FINANCEMENT} pts")

    (D / "controles.json").write_text(json.dumps({"mois": dernier, "controles": res},
                                                 ensure_ascii=False, indent=2))
    if not all(r["ok"] for r in res):
        raise SystemExit("Au moins un contrôle a échoué : rien n'est publié.")
    print("Tous les contrôles sont passés.")


if __name__ == "__main__":
    main()
