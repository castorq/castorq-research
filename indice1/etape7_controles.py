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
     Le chiffre officiel vient de l'API Webstat de la Banque de France (clé
     rangée dans les Secrets GitHub sous le nom WEBSTAT_CLE, jamais dans le
     code). À défaut, on essaie la page web de la Banque de France. Si aucune
     des deux ne répond, ce contrôle est signalé mais ne bloque pas.

  7. Filière médias : la table de passage NAF rév. 2 → NAF 2025
     (referentiels/filiere_medias_naf.csv) et secteurs.py disent la même chose
     (mêmes codes NAF 2025, mêmes codes rév. 2 retenus pour les cessées) ; chaque
     code rév. 2 retenu garde au moins 90 % de fidélité à la filière.

  8. Licences : chaque domaine interrogé par le code du dépôt figure dans
     sources_licences.csv (bloquant) ; une source dont l'usage commercial reste
     « à vérifier » est signalée sans bloquer.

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

# API Webstat : série « défaillances d'entreprises, France, cumul 12 mois,
# toutes tailles, tous secteurs » du jeu de données DIREN (Observatoire des
# entreprises). Si l'identifiant exact ne répond pas, le script cherche la
# série dans le jeu de données et l'indique dans le résultat du contrôle.
URL_WEBSTAT = ("https://webstat.banque-france.fr/api/explore/v2.1/catalog/datasets/"
               "observations/exports/json")
SERIE_WEBSTAT = "DIREN.M.FR.DE.UL.DF.03.N.ZZ.TT"  # confirmée le 18/12/2026

URLS_BDF = [
    "https://www.banque-france.fr/fr/statistiques/entreprises/defaillances-dentreprises-{mois}",
    "https://www.banque-france.fr/fr/publications-et-statistiques/statistiques/"
    "defaillances-dentreprises-{mois}",
]
# Ex. « s'élève à 71 153 défaillances en cumul sur douze mois »
#     « est de 68 961 en cumul sur les douze derniers mois »
MOTIF_BDF = re.compile(
    r"(\d{1,3}(?:[\s\u00a0\u202f]\d{3})+)\s+(?:défaillances\s+)?en cumul sur (?:les\s+)?douze")


def fr(x, decimales=0, pourcent=False):
    """Écrit un nombre à la française : 15 382 041 ; −0,1 % ; 96,1 %."""
    if pourcent:
        x *= 100
    texte = f"{x:,.{decimales}f}".replace(",", "\u202f").replace(".", ",").replace("-", "−")
    return texte + ("\u00a0%" if pourcent else "")


def signe(x, decimales=1):
    return ("+" if x >= 0 else "") + fr(x, decimales, pourcent=True)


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
                    f"cumul 12 mois à fin {mois} : {fr(cumul[mois])}, "
                    f"variation sur un mois {signe(variation)} (limite ±{fr(SEUIL_VARIATION_12M, 0, True)})")


def controle_mois_isole(mensuel, mois):
    serie = mensuel.groupby("mois")["nb_ouvertures"].sum()
    an_passe = str(pd.Period(mois, "M") - 12)
    ecart = serie[mois] / serie[an_passe] - 1
    return resultat("1 bis. Mois isolé (vs un an avant)", abs(ecart) <= SEUIL_MOIS_ISOLE,
                    round(float(ecart), 4),
                    f"{fr(serie[mois])} ouvertures en {mois} contre {fr(serie[an_passe])} "
                    f"en {an_passe}, écart {signe(ecart)} (limite ±{fr(SEUIL_MOIS_ISOLE, 0, True)})")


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
                    f"{fr(part, 1, True)} le mois {mois} (limite {fr(SEUIL_SANS_SIREN, 0, True)})")


def controle_stock():
    stock = pd.read_csv(DONNEES / "sirene_stock_actif.csv").groupby("mois")[
        "nb_actives_debut_mois"].sum().sort_index()
    variation = stock.iloc[-1] / stock.iloc[-2] - 1
    return resultat("4. Stock Sirene", abs(variation) <= SEUIL_VARIATION_STOCK,
                    round(float(variation), 4),
                    f"{fr(stock.iloc[-1])} entreprises actives au {stock.index[-1]}-01, "
                    f"variation {signe(variation)} (limite ±{fr(SEUIL_VARIATION_STOCK, 0, True)})")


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


def serie_webstat():
    """Renvoie (dictionnaire mois -> cumul 12 mois, clé de série utilisée), ou (None, raison)."""
    cle = os.environ.get("WEBSTAT_CLE")
    if not cle:
        return None, "clé WEBSTAT_CLE absente"
    entetes = {"Authorization": f"Apikey {cle}"}

    def interroger(filtre):
        reponse = requests.get(URL_WEBSTAT, params={"where": filtre}, headers=entetes, timeout=60)
        reponse.raise_for_status()
        return reponse.json()

    try:
        lignes = interroger(f'series_key="{SERIE_WEBSTAT}"')
        serie_utilisee = SERIE_WEBSTAT
        if not lignes:
            # Recherche de secours : séries mensuelles France « cumul 12 mois »,
            # toutes tailles (se terminant par .TT), tous secteurs (.ZZ.)
            candidates = interroger('series_key like "DIREN.M.FR.DE.UL.DF.03*"')
            cles = sorted({l.get("series_key") for l in candidates
                           if str(l.get("series_key", "")).endswith(".ZZ.TT")})
            if not cles:
                return None, "série introuvable dans Webstat"
            serie_utilisee = cles[0]
            lignes = [l for l in candidates if l.get("series_key") == serie_utilisee]
    except (requests.RequestException, ValueError) as erreur:
        return None, f"API Webstat en erreur ({type(erreur).__name__})"

    valeurs = {}
    for l in lignes:
        periode = str(l.get("time_period") or l.get("time_period_start") or "")[:7]
        valeur = l.get("obs_value")
        if periode and valeur not in (None, ""):
            valeurs[periode] = float(valeur)
    if not valeurs:
        return None, f"série {serie_utilisee} sans valeur lisible (champs : {sorted(lignes[0])})"
    return valeurs, serie_utilisee


def controle_bdf(mensuel, mois):
    rjlj = (mensuel[mensuel["type"].isin(["redressement", "liquidation"])]
            .groupby("mois")["nb_ouvertures"].sum().sort_index().rolling(12).sum())
    bas, haut = FOURCHETTE_BDF
    nom = "5. Rapport CastorQ / Banque de France"

    # 1er essai : l'API Webstat. La Banque de France publie avec environ
    # 5 semaines de retard : on prend son mois le plus récent, au plus tard
    # notre dernier mois définitif.
    valeurs, info = serie_webstat()
    if valeurs:
        disponibles = [m for m in sorted(valeurs) if m <= mois and m in rjlj.dropna().index]
        if disponibles:
            m = disponibles[-1]
            rapport = rjlj[m] / valeurs[m]
            return resultat(nom, bas <= rapport <= haut, round(float(rapport), 4),
                            f"fin {m} : CastorQ {fr(rjlj[m])} / Banque de France "
                            f"{fr(valeurs[m])} = {fr(rapport, 1, True)} (fourchette {fr(bas, 0, True)}–{fr(haut, 0, True)}) "
                            f"— source : API Webstat, série {info}")
        info = f"aucun mois commun avec la série {info}"

    # 2e essai : la page web de la Banque de France
    for recul in range(0, 4):
        m = str(pd.Period(mois, "M") - recul)
        officiel = chiffre_bdf(m)
        if officiel:
            rapport = rjlj[m] / officiel
            return resultat(nom, bas <= rapport <= haut, round(float(rapport), 4),
                            f"fin {m} : CastorQ {fr(rjlj[m])} / Banque de France {fr(officiel)} "
                            f"= {fr(rapport, 1, True)} (fourchette {fr(bas, 0, True)}–{fr(haut, 0, True)}) "
                            f"— source : page web de la Banque de France")
    # 3e essai : reprendre le dernier contrôle réussi, SEULEMENT si le chiffre
    # CastorQ du même mois n'a pas changé (même calcul, mêmes données).
    # Évite qu'un recalcul fait hors de GitHub (sans la clé) efface un contrôle valide.
    repris = controle_precedent(rjlj)
    if repris:
        return repris
    return resultat(nom, False, None,
                    f"Banque de France inaccessible (API : {info} ; page web : pas de réponse "
                    "lisible) — contrôle non fait, à vérifier à la main", bloquant=False)


def controle_precedent(rjlj):
    """Dernier contrôle 5 réussi, si le chiffre CastorQ de son mois est inchangé ; sinon None."""
    fichier = DONNEES / "controles.json"
    if not fichier.exists():
        return None
    precedent = json.loads(fichier.read_text())
    for c in precedent.get("controles", []):
        if not c["controle"].startswith("5.") or not c["ok"] or c["valeur"] is None:
            continue
        trouve = re.search(r"fin (\d{4}-\d{2}) : CastorQ ([\d\s\u202f\u00a0]+) /", c["detail"])
        if not trouve:
            return None
        m, chiffre = trouve.group(1), int(re.sub(r"\D", "", trouve.group(2)))
        if m in rjlj.dropna().index and int(rjlj[m]) == chiffre:
            detail = c["detail"].split(" — repris")[0]
            date = c.get("date_reprise") or precedent.get("date_controle", "?")
            return {**c, "date_reprise": date,
                    "detail": f"{detail} — repris du contrôle du {date} (Banque de France "
                              f"inaccessible ce jour ; chiffre CastorQ de {m} inchangé)"}
    return None


def controle_provisoire():
    """7. Correction du mois provisoire : taux de complétude utilisé et dispersion historique."""
    nom = "6. Correction du mois provisoire"
    fichier = DONNEES / "correction_provisoire.csv"
    if not fichier.exists():
        return resultat(nom, False, None, "fichier de correction absent", bloquant=False)
    c = pd.read_csv(fichier).iloc[0]          # première ligne = le mois provisoire
    ecart = c["max_reference"] - c["min_reference"]
    ok = 0.5 <= c["taux_completude"] <= 1 and ecart <= 0.40
    return resultat(nom, bool(ok), round(float(c["taux_completude"]), 4),
                    f"{c['mois']} : {fr(c['taux_completude'], 0, True)} des jugements déjà parus "
                    f"au {c['coupure']} (habituel ; extrêmes sur 24 mois {fr(c['min_reference'], 0, True)}"
                    f"–{fr(c['max_reference'], 0, True)}) ; ouvertures du mois divisées par ce taux"
                    + ("" if ok else " — dispersion inhabituelle : estimation fragile"), bloquant=False)


def controle_filiere():
    """7. Cohérence entre la table de passage de la filière médias et secteurs.py."""
    import secteurs
    nom = "7. Filière médias : table de passage"
    fichier = Path(__file__).resolve().parent / "referentiels" / "filiere_medias_naf.csv"
    if not fichier.exists():
        return resultat(nom, False, None, "table de passage absente")
    t = pd.read_csv(fichier)
    membres = secteurs.FILIERES["filiere_medias"]
    attendu25 = {(s["sous_secteur"], c) for s in secteurs.SECTEURS if s["sous_secteur"] in membres
                 for c in s["naf25"]}
    attendu08 = {(s["sous_secteur"], c) for s in secteurs.SECTEURS if s["sous_secteur"] in membres
                 for c in s["rev2"]}
    table25 = set(zip(t["composante"], t["code_naf2025"]))
    retenus = t[t["retenu_pour_les_cessees"]]
    table08 = set(zip(retenus["composante"], retenus["code_naf_rev2"]))
    faibles = retenus.loc[retenus["fidelite_filiere_pct"] < 90, "code_naf_rev2"].tolist()
    ok = attendu25 == table25 and attendu08 == table08 and not faibles
    detail = (f"{len(table25)} codes NAF 2025, {len(table08)} codes rév. 2 retenus, "
              f"fidélité à la filière de {fr(retenus['fidelite_filiere_pct'].min(), 1)} % au minimum")
    if not ok:
        detail = ("table et secteurs.py divergent : relancer outils/table_filiere_medias.py"
                  if attendu25 != table25 or attendu08 != table08
                  else f"fidélité sous 90 % : {', '.join(faibles)}")
    return resultat(nom, ok, len(table25), detail)


def controle_licences():
    """8. Toute source interrogée par le code a une licence étiquetée (sources_licences.csv)."""
    nom = "8. Licences des sources"
    racine = Path(__file__).resolve().parents[1]
    fichier = racine / "sources_licences.csv"
    if not fichier.exists():
        return resultat(nom, False, None, "sources_licences.csv absent")
    t = pd.read_csv(fichier)
    connus = {d.strip() for ds in t["domaines"] for d in str(ds).split(";")}
    trouves = set()
    for f in list(racine.glob("*/*.py")) + list(racine.glob(".github/workflows/*.yml")):
        trouves |= set(re.findall(r"https?://([a-z0-9.-]+\.[a-z]{2,})", f.read_text(encoding="utf-8")))
    inconnus = sorted(trouves - connus)
    a_verifier = t.loc[t["usage_commercial"] != "oui", "source"].tolist()
    if inconnus:
        return resultat(nom, False, len(inconnus),
                        "domaine(s) sans licence étiquetée : " + ", ".join(inconnus))
    detail = f"{len(t)} sources étiquetées, {len(trouves)} domaines interrogés, tous connus"
    if a_verifier:
        detail += " ; usage commercial à vérifier : " + " ; ".join(a_verifier)
    return resultat(nom, True, len(t), detail)


def controle_lecture_prix():
    """9. Les prix de vente des fonds cités dans les annonces sont bien lus.

    Ajouté le 22 décembre 2026 : un changement d'écriture des greffes (point décimal)
    avait fait perdre plus de la moitié des prix depuis 2020 sans aucune alarme."""
    nom = "9. Lecture des prix de vente des fonds"
    fichier = DONNEES / "ventes_lecture_prix.csv"
    if not fichier.exists():
        return resultat(nom, False, None, "ventes_lecture_prix.csv absent")
    t = pd.read_csv(fichier)
    t = t[(t["annee"] >= 2015) & (t["nb_prix_cites"] >= 1000)]   # début janvier : trop peu d'annonces
    pire = t.loc[t["part_lue_pct"].idxmin()]
    return resultat(nom, bool(pire["part_lue_pct"] >= 95), float(pire["part_lue_pct"]),
                    f"au moins {fr(pire['part_lue_pct'], 1)} % des prix cités sont lus chaque année depuis 2015 "
                    f"(minimum en {int(pire['annee'])} ; limite 95 %)")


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
        controle_provisoire(),
        controle_filiere(),
        controle_licences(),
        controle_lecture_prix(),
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
