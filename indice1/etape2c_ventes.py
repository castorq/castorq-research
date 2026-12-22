"""
Indice 1 — Étape 2 ter : ventes de fonds de commerce publiées au BODACC
======================================================================

Ce que fait ce script :
  1. Télécharge, depuis 2008, les annonces BODACC « Ventes et cessions ». Les
     années 2008-2014 servent seulement à savoir qui a acheté un fonds avant
     d'être liquidé (étape 4 quinquies).
  2. Garde celles qui indiquent un prix, et lit ce prix (en euros) dans le texte
     « origine du fonds » (ex. « Achat au prix stipulé de 44000,00 euros »).
  3. Repère le vendeur (SIREN du précédent propriétaire ou exploitant) et
     l'acheteur (SIREN de l'entreprise qui publie l'annonce).
  4. Note si le texte mentionne une vente ordonnée en procédure collective
     (juge-commissaire, liquidateur, plan de cession…).
  5. Distingue les ventes des apports, fusions, donations et partages (montant
     évalué par les parties, pas un prix de marché : exclus des prix) et des
     cessions de droit au bail seul.

CORRECTION DU 22 DÉCEMBRE 2026 : depuis 2019, une partie des greffes écrit les
prix avec un point décimal (« 290000.00 euros »). L'ancienne lecture les ignorait
(environ 150 000 ventes). Le contrôle n° 9 surveille désormais la part des prix lus.

Fichiers produits :
  - cache/bodacc_ventes/annonces_AAAA-MM.json   données brutes (jamais publiées)
  - cache/bodacc_ventes.csv                      une ligne par vente avec prix (jamais publié)
  - cache/bodacc_ventes_toutes.csv               toutes les annonces, vendeur et acheteur (jamais publié)
  - data/indice1/ventes_lecture_prix.csv         par an : annonces qui citent un prix, prix lus

Lancement :  python indice1/etape2c_ventes.py
"""

import json
import re
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from etape2_bodacc import URL_EXPORT, lire_json, lire_date  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_CACHE = RACINE / "cache" / "bodacc_ventes"
FICHIER_DETAIL = RACINE / "cache" / "bodacc_ventes.csv"
FICHIER_TOUTES = RACINE / "cache" / "bodacc_ventes_toutes.csv"
FICHIER_LECTURE = RACINE / "data" / "indice1" / "ventes_lecture_prix.csv"
DEBUT_VENTES = date(2008, 1, 1)   # début des annonces de vente dans le BODACC en ligne

# Un montant suivi de « euros », « EUR » ou « € » : « 44000,00 euros », « 1 200 000 € »,
# « 290000.00 euros » (point décimal), « 40.000,00 EUR » (point des milliers)
MOTIF_PRIX = re.compile(
    r"(\d{1,3}(?:[ .\u00a0\u202f]\d{3})+|\d+)(?:\s?[,.]\s?(\d{1,2}))?\s*(?:euros?|eur\b|€)", re.I)
# Mentions d'une vente faite dans une procédure collective
MOTIF_PROCEDURE = re.compile(
    r"(juge[- ]commissaire|liquidat|mandataire judiciaire|administrateur judiciaire"
    r"|plan de cession|redressement judiciaire|proc[ée]dure collective)", re.I)
# Opérations sans prix de marché, et cessions du seul droit au bail
MOTIF_APPORT = re.compile(r"(apport|fusion|scission|donation|partage)", re.I)
MOTIF_BAIL = re.compile(r"droit au bail", re.I)
MOTIF_SIREN = re.compile(r"\b(\d{3})\s?(\d{3})\s?(\d{3})\b")


def telecharger_mois(annee: int, mois: int) -> list:
    fichier = DOSSIER_CACHE / f"annonces_{annee}-{mois:02d}.json"
    debut = date(annee, mois, 1)
    fin = (pd.Timestamp(debut) + pd.DateOffset(months=1)).date()
    recent = fin > (pd.Timestamp(date.today().replace(day=1)) - pd.DateOffset(months=2)).date()
    if fichier.exists() and not recent:
        return json.loads(fichier.read_text(encoding="utf-8"))
    filtre = f'familleavis="vente" and dateparution>=date\'{debut}\' and dateparution<date\'{fin}\''
    champs = ("id,dateparution,typeavis,numerodepartement,registre,acte,listeetablissements,"
              "listeprecedentproprietaire,listeprecedentexploitant")
    for essai in range(1, 4):
        try:
            r = requests.get(URL_EXPORT, params={"where": filtre, "select": champs}, timeout=300)
            r.raise_for_status()
            annonces = r.json()
            break
        except Exception as erreur:
            print(f"   essai {essai} échoué ({erreur}), nouvel essai dans 10 s")
            time.sleep(10)
    else:
        sys.exit(f"Échec du téléchargement pour {annee}-{mois:02d}")
    DOSSIER_CACHE.mkdir(parents=True, exist_ok=True)
    fichier.write_text(json.dumps(annonces, ensure_ascii=False), encoding="utf-8")
    return annonces


def lire_prix(texte: str):
    """Renvoie le premier montant en euros du texte, ou None."""
    m = MOTIF_PRIX.search(texte or "")
    if not m:
        return None
    entier = re.sub(r"[ .\u00a0\u202f]", "", m.group(1))
    valeur = float(entier + "." + (m.group(2) or "0"))
    return valeur if 100 <= valeur <= 500_000_000 else None   # bornes de bon sens


def nature_operation(origine: str, categorie: str, descriptif: str) -> str:
    """« vente », « apport » (apport, fusion, donation, partage) ou « bail »."""
    # La catégorie BODACC « Autre achat, apport, attribution » est un fourre-tout : on
    # ne retient la catégorie que si elle COMMENCE par « Apport » ou cite une donation.
    # Les avis de fusion n'ont qu'un texte libre (« descriptif »).
    if not origine and re.search(r"fusion|scission|absor|apport", descriptif, re.I):
        return "apport"
    if (MOTIF_APPORT.search(origine) or categorie.startswith("Apport") or "donation" in categorie):
        return "apport"
    return "bail" if MOTIF_BAIL.search(origine) else "vente"


def premier_siren(texte: str):
    m = MOTIF_SIREN.search(texte or "")
    return "".join(m.groups()) if m else None


def main():
    lignes, toutes = [], []
    for periode in pd.period_range(DEBUT_VENTES, date.today(), freq="M"):
        annonces = telecharger_mois(periode.year, periode.month)
        n = 0
        for a in annonces:
            if a.get("typeavis") != "annonce":
                continue
            etab = lire_json(a.get("listeetablissements")).get("etablissement")
            etab = (etab[0] if isinstance(etab, list) and etab else etab) or {}
            origine = etab.get("origineFonds") or ""
            prix = lire_prix(origine)
            acte = lire_json(a.get("acte"))
            vente = acte.get("vente")
            vente = vente if isinstance(vente, dict) else {}   # parfois un texte libre
            nature = nature_operation(origine, vente.get("categorieVente") or "",
                                      str(acte.get("descriptif") or ""))
            acheteur = premier_siren(" ".join(a.get("registre") or []))
            vendeur = (premier_siren(a.get("listeprecedentproprietaire"))
                       or premier_siren(a.get("listeprecedentexploitant")))
            # Toutes les annonces, avec ou sans prix : elles servent à mesurer la liquidité
            # (étape 4 quinquies) et à comparer prix d'achat et de revente (étape 4 octies)
            toutes.append({"siren_vendeur": vendeur, "siren_acheteur": acheteur, "nature": nature,
                           "date_parution": a.get("dateparution"),
                           "date_vente": lire_date(vente.get("dateEffet")) or a.get("dateparution"),
                           "departement_bodacc": a.get("numerodepartement"),
                           "prix_cite": "prix" in origine.lower(), "prix": prix})
            if prix is None or nature != "vente":
                continue
            texte = " ".join([origine, json.dumps(acte, ensure_ascii=False)])
            n += 1
            lignes.append({
                "id_annonce": a.get("id"),
                "date_vente": lire_date(vente.get("dateEffet")) or a.get("dateparution"),
                "date_parution": a.get("dateparution"),
                "prix": prix,
                "siren_vendeur": vendeur,
                "siren_acheteur": acheteur,
                "categorie": vente.get("categorieVente"),
                "mention_procedure": bool(MOTIF_PROCEDURE.search(texte)),
                "departement_bodacc": a.get("numerodepartement"),
            })
        print(f"   publié en {periode} : {len(annonces):>6} annonces -> {n:>5} ventes avec prix")

    # Une même vente paraît souvent deux fois (« insertion provisoire » de l'achat, puis
    # mise en activité de l'acheteur) : même vendeur, même acheteur, même prix = une vente
    ventes = pd.DataFrame(lignes).sort_values("date_parution", kind="stable")
    identifiees = ventes["siren_vendeur"].notna() & ventes["siren_acheteur"].notna()
    ventes = pd.concat([
        ventes[identifiees].drop_duplicates(subset=["siren_acheteur", "siren_vendeur", "prix"]),
        ventes[~identifiees].drop_duplicates(subset=["siren_acheteur", "siren_vendeur", "prix",
                                                      "date_vente"])])
    ventes.to_csv(FICHIER_DETAIL, index=False)
    toutes = pd.DataFrame(toutes).drop_duplicates()
    toutes.to_csv(FICHIER_TOUTES, index=False)

    # Qualité de lecture des prix, par année de parution (contrôle n° 9)
    cites = toutes[toutes["prix_cite"]]
    lecture = cites.groupby(cites["date_parution"].str[:4])["prix"].agg(nb_prix_cites="size", nb_prix_lus="count")
    lecture["part_lue_pct"] = (100 * lecture["nb_prix_lus"] / lecture["nb_prix_cites"]).round(1)
    lecture.rename_axis("annee").to_csv(FICHIER_LECTURE)
    print(f"\nVentes avec prix : {len(ventes)} ; vendeur identifié : "
          f"{ventes['siren_vendeur'].notna().mean():.0%} ; mention d'une procédure : "
          f"{ventes['mention_procedure'].mean():.1%}")


if __name__ == "__main__":
    main()
