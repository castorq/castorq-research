"""
Indice 1 — Étape 7 : contrôles automatiques (l'« alarme »)
==========================================================

Lancé chaque mois APRÈS les calculs et AVANT la publication. Si un contrôle
bloquant échoue, le script s'arrête en erreur : GitHub Actions ne publie
rien et envoie une alerte par e-mail au propriétaire du dépôt.

Pourquoi : une source peut changer son format sans prévenir (c'est arrivé en
2025 avec les tribunaux judiciaires au BODACC). Sans alarme, la série se
dégrade en silence et on publie une tendance fausse.

Contrôles BLOQUANTS
  1. Volume : le cumul 12 mois des ouvertures ne doit pas bouger de plus de
     5 % d'un mois sur l'autre (les vraies évolutions sont bien plus lentes).
  1 bis. Mois isolé : le dernier mois ne doit pas s'écarter de plus de 40 %
     du même mois de l'année précédente (même saisonnalité, août compris).
  2. Tribunal disparu : aucun tribunal habituellement actif (au moins 20
     ouvertures par mois en moyenne sur les 6 mois précédents) ne doit tomber
     à zéro le dernier mois.
  3. SIREN : au plus 10 % d'ouvertures sans SIREN le dernier mois.
  4. Sirene : le stock d'entreprises actives ne doit pas bouger de plus de
     5 % d'un mois sur l'autre.
  5. Banque de France : le rapport CastorQ / Banque de France (redressements
     + liquidations, cumul 12 mois) doit rester entre 93 % et 99 %.
     Si la page de la Banque de France est inaccessible, ce contrôle est
     signalé mais ne bloque pas.

Sortie : data/indice1/controles.json (publié : chacun peut voir les contrôles)
Lancement : python indice1/etape7_controles.py
"""

import json
import os
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import requests

RACINE = Path(__file__).resolve().parent.parent
DONNEES = RACINE / "data" / "indice1"
FICHIER_DETAIL = RACINE / "cache" / "bodacc_ouvertures.csv"

SEUIL_VARIATION_12M = 0.05
SEUIL_MOIS_ISOLE = 0.40
SEUIL_TRIBUNAL = 20
SEUIL_SANS_SIREN = 0.10
SEUIL_VARIATION_STOCK = 0.05
FOURCHETTE_BDF = (0.93, 0.99)

URLS_BDF = [
    "https://www.banque-france.fr/fr/statistiques/entreprises/defaillances-dentreprises-{mois}",
    "https://www.banque-france.fr/fr/publications-et-statistiques/statistiques/"
    "defaillances-dentreprises-{mois}",
]
# Ex. « s'élève à 71 153 défaillances en cumul sur douze mois »
#     « est de 68 961 en cumul sur les douze derniers mois »
MOTIF_BDF = re.compile(
    r"(\d{1,3}(?:[\s\u00a0\u202f]\d{3})+)\s+(?:défaillances\s+)?en cumul sur (?:les\s+)?douze")


def resultat(nom, ok, valeur, detail, bloquant=True):
    return {"controle": nom, "ok": bool(ok), "bloquant": bloquant,
            "valeur": valeur, "detail": detail}


def dernier_mois_definitif():
    """M−2 par rapport au mois en cours (M−1 est provisoire)."""
    return (pd.Timestamp(date.today().replace(day=1)) - pd.DateOffset(months=2)).strftime("%Y-%m")


def controle_volume(mensuel, mois):
    serie = mensuel.groupby("mois")["nb_ouvertures"].sum().sort_index()
    cumul = serie.rolling(12).sum()
    variation = cumul[mois] / cumul.shift(1)[mois] - 1
    return resultat("1. Volume (cumul 12 mois)", abs(variation) <= SEUIL_VARIATION_12M,
                    round(float(variation), 4),
                    f"cumul 12 mois à fin {mois} : {int(cumul[mois])}, "
                    f"variation sur un mois {variation:+.1%} (limite ±{SEUIL_VARIATION_12M:.0%})")


def controle_mois_isole(mensuel, mois):
    serie = mensuel.groupby("mois")["nb_ouvertures"].sum()
    an_passe = str(pd.Period(mois, "M") - 12)
    ecart = serie[mois] / serie[an_passe] - 1
    return resultat("1 bis. Mois isolé (vs un an avant)", abs(ecart) <= SEUIL_MOIS_ISOLE,
                    round(float(ecart), 4),
                    f"{int(serie[mois])} ouvertures en {mois} contre {int(serie[an_passe])} "
                    f"en {an_passe}, écart {ecart:+.1%} (limite ±{SEUIL_MOIS_ISOLE:.0%})")


def controle_tribunaux(detail, mois):
    detail = detail.assign(mois=detail["date_jugement"].str[:7])
    fin = pd.Period(mois, "M")
    avant = [str(fin - k) for k in range(1, 7)]
    moyenne = (detail[detail["mois"].isin(avant)].groupby("tribunal").size() / 6)
    actifs = moyenne[moyenne >= SEUIL_TRIBUNAL].index
    dernier = detail[detail["mois"] == mois].groupby("tribunal").size()
    disparus = [t for t in actifs if dernier.get(t, 0) == 0]
    return resultat("2. Tribunaux disparus", not disparus, len(disparus),
                    "aucun" if not disparus else "tombés à zéro : " + ", ".join(disparus))


def controle_siren(detail, mois):
    du_mois = detail[detail["date_jugement"].str[:7] == mois]
    part = du_mois["siren"].isna().mean()
    return resultat("3. Ouvertures sans SIREN", part <= SEUIL_SANS_SIREN, round(float(part), 4),
                    f"{part:.1%} le mois {mois} (limite {SEUIL_SANS_SIREN:.0%})")


def controle_stock():
    stock = pd.read_csv(DONNEES / "sirene_stock_actif.csv").groupby("mois")[
        "nb_actives_debut_mois"].sum().sort_index()
    variation = stock.iloc[-1] / stock.iloc[-2] - 1
    return resultat("4. Stock Sirene", abs(variation) <= SEUIL_VARIATION_STOCK,
                    round(float(variation), 4),
                    f"{int(stock.iloc[-1])} entreprises actives au {stock.index[-1]}-01, "
                    f"variation {variation:+.1%} (limite ±{SEUIL_VARIATION_STOCK:.0%})")


def chiffre_bdf(mois):
    """Cherche le cumul 12 mois publié par la Banque de France pour un mois."""
    for modele in URLS_BDF:
        try:
            page = requests.get(modele.format(mois=mois), timeout=30,
                                headers={"User-Agent": "CastorQ-Research (indice public)"})
            if page.status_code != 200:
                continue
            trouve = MOTIF_BDF.search(page.text)
            if trouve:
                return int(re.sub(r"\D", "", trouve.group(1)))
        except requests.RequestException:
            continue
    return None


def controle_bdf(mensuel, mois):
    rjlj = (mensuel[mensuel["type"].isin(["redressement", "liquidation"])]
            .groupby("mois")["nb_ouvertures"].sum().sort_index().rolling(12).sum())
    # La Banque de France publie avec environ 5 semaines de retard :
    # on prend le mois le plus récent qu'elle a publié.
    for recul in range(0, 4):
        m = str(pd.Period(mois, "M") - recul)
        officiel = chiffre_bdf(m)
        if officiel:
            rapport = rjlj[m] / officiel
            bas, haut = FOURCHETTE_BDF
            return resultat("5. Rapport CastorQ / Banque de France", bas <= rapport <= haut,
                            round(float(rapport), 4),
                            f"fin {m} : CastorQ {int(rjlj[m])} / Banque de France {officiel} "
                            f"= {rapport:.1%} (fourchette {bas:.0%}–{haut:.0%})")
    return resultat("5. Rapport CastorQ / Banque de France", False, None,
                    "page de la Banque de France inaccessible : contrôle non fait, à vérifier "
                    "à la main", bloquant=False)


def main():
    mois = dernier_mois_definitif()
    mensuel = pd.read_csv(DONNEES / "bodacc_ouvertures_mensuelles.csv")
    detail = pd.read_csv(FICHIER_DETAIL, dtype={"siren": str})

    resultats = [
        controle_volume(mensuel, mois),
        controle_mois_isole(mensuel, mois),
        controle_tribunaux(detail, mois),
        controle_siren(detail, mois),
        controle_stock(),
        controle_bdf(mensuel, mois),
    ]
    echecs = [r for r in resultats if r["bloquant"] and not r["ok"]]

    rapport = {"date_controle": date.today().isoformat(), "mois_definitif": mois,
               "publication_autorisee": not echecs, "controles": resultats}
    (DONNEES / "controles.json").write_text(
        json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")

    # Affichage, et résumé lisible sur la page de l'exécution GitHub
    lignes = [f"## Contrôles de l'indice 1 — mois définitif {mois}", ""]
    for r in resultats:
        icone = "✅" if r["ok"] else ("❌" if r["bloquant"] else "⚠️")
        lignes.append(f"- {icone} **{r['controle']}** : {r['detail']}")
    lignes += ["", "**Publication autorisée.**" if not echecs
               else "**PUBLICATION BLOQUÉE** : vérifier les contrôles en échec avant de publier."]
    texte = "\n".join(lignes)
    print(texte)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(texte + "\n")

    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    main()
