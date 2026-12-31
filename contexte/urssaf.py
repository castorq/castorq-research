"""
Séries de contexte — lecture du fichier de l'Urssaf
===================================================

Jeu « Procédures collectives, France entière » de l'Urssaf (open.urssaf.fr,
référencé sur data.gouv.fr) : redressements, liquidations et sauvegardes par
trimestre depuis 2004, bruts et corrigés des variations saisonnières (CVS).
Champ : entreprises EMPLOYEUSES du régime général, comptées par entreprise.

Licence ODbL : les valeurs restent dans des fichiers à part
(data/contexte/urssaf_procedures.csv, docs/donnees/contexte_urssaf.json), jamais
mêlées aux autres séries (règle ODbL : une base dérivée publiée reste sous ODbL).

Colonnes relevées le 31/12/2026 : nature_de_procedure, annee, trimestre,
dernier_jour_du_trimestre, nombre_de_procedures_brut, nombre_de_procedures_cvs
(une ligne par procédure et par trimestre). Le script reconnaît aussi les
colonnes par leur nom si l'Urssaf change la présentation. Test :
contexte/test_urssaf.py (toute erreur de lecture découverte devient un cas).

Utilisé par contexte/etape1_sources.py (fonction telecharger).
"""

import re

import pandas as pd
import requests

URL = ("https://open.urssaf.fr/api/explore/v2.1/catalog/datasets/"
       "procedures-collectives-france-entiere/exports/json")
PROCEDURES = ["liquidation", "redressement", "sauvegarde"]


def sans_accent(texte):
    texte = str(texte).lower()
    for a, b in [("é", "e"), ("è", "e"), ("ê", "e"), ("à", "a"), ("ç", "c"), ("ô", "o")]:
        texte = texte.replace(a, b)
    return texte


def en_trimestre(valeur):
    """'2024-T1', '2024T1', '2024-Q1', '2024-03-31', '2024-01' -> '2024-T1' ; sinon None."""
    v = str(valeur)
    m = re.match(r"^(\d{4})\D{0,2}[TQ]([1-4])", v, re.I)
    if m:
        return f"{m.group(1)}-T{m.group(2)}"
    m = re.match(r"^(\d{4})-(\d{2})", v)
    if m and 1 <= int(m.group(2)) <= 12:
        return f"{m.group(1)}-T{(int(m.group(2)) - 1) // 3 + 1}"
    return None


def colonne_periode(df):
    for c in df.columns:
        lu = df[c].dropna().astype(str).head(50).map(en_trimestre)
        if len(lu) and lu.notna().mean() > 0.9:
            return c
    return None


def nature(nom):
    return "cvs" if "cvs" in sans_accent(nom) or "corrig" in sans_accent(nom) else "brut"


def procedure(nom):
    n = sans_accent(nom)
    return next((p for p in PROCEDURES if p in n), None)


def lire(df):
    """Renvoie un tableau long (trimestre, procedure, nature, nombre), ou None."""
    periode = colonne_periode(df)
    if periode is None:
        return None
    # Présentation 1 : une colonne numérique par série (ex. « liquidations_judiciaires_cvs »)
    larges = [c for c in df.columns if c != periode and procedure(c)
              and pd.to_numeric(df[c], errors="coerce").notna().mean() > 0.5]
    if larges:
        lignes = []
        for c in larges:
            for p, v in zip(df[periode], pd.to_numeric(df[c], errors="coerce")):
                lignes.append({"trimestre": en_trimestre(p), "procedure": procedure(c),
                               "nature": nature(c), "nombre": v})
        return pd.DataFrame(lignes)
    # Présentation 2 : une colonne texte donne la série, une colonne donne le nombre
    textes = [c for c in df.columns if c != periode
              and pd.to_numeric(df[c], errors="coerce").notna().mean() < 0.5]
    serie = next((c for c in textes if df[c].dropna().map(procedure).notna().mean() > 0.8), None)
    # Colonnes de nombres : de préférence celles qui disent « brut » ou « cvs » ; jamais
    # l'année ni le numéro du trimestre (erreur relevée au premier passage du 31/12/2026)
    nombres = [c for c in df.columns if c not in (periode, serie)
               and re.search(r"brut|cvs|corrig", sans_accent(c))]
    if not nombres:
        nombres = [c for c in df.columns if c not in (periode, serie)
                   and not re.search(r"annee|trimestre|mois|date|jour", sans_accent(c))
                   and pd.to_numeric(df[c], errors="coerce").notna().mean() > 0.9]
    if serie is None or not nombres:
        return None
    # Une éventuelle colonne « brut / CVS » ; sinon la nature est lue dans le nom de série
    colonne_nature = next((c for c in textes if c != serie and
                           df[c].dropna().map(lambda x: nature(x) == "cvs" or "brut" in sans_accent(x)).mean() > 0.8), None)
    if len(nombres) == 1:
        sortie = pd.DataFrame({"trimestre": df[periode].map(en_trimestre),
                               "procedure": df[serie].map(procedure),
                               "nature": (df[colonne_nature] if colonne_nature else df[serie]).map(nature),
                               "nombre": pd.to_numeric(df[nombres[0]], errors="coerce")})
        return sortie
    # Deux colonnes de nombres : brute et CVS
    lignes = []
    for c in nombres:
        lignes.append(pd.DataFrame({"trimestre": df[periode].map(en_trimestre),
                                    "procedure": df[serie].map(procedure),
                                    "nature": nature(c), "nombre": pd.to_numeric(df[c], errors="coerce")}))
    return pd.concat(lignes)


def telecharger():
    """{(procedure, nature): {mois: nombre}} ; un trimestre est daté de son dernier mois."""
    r = requests.get(URL, timeout=120, headers={"User-Agent": "CastorQ-Research (série de contexte)"})
    r.raise_for_status()
    t = lire(pd.DataFrame(r.json()))
    if t is None or t.empty:
        raise ValueError("colonnes non reconnues")
    t = t.dropna(subset=["trimestre", "procedure", "nombre"])
    t = t.groupby(["trimestre", "procedure", "nature"], as_index=False)["nombre"].sum()
    if set(t["procedure"]) != set(PROCEDURES):
        raise ValueError("procédures inattendues")
    # Garde-fou : sur une année, brut et CVS presque égaux (la correction saisonnière
    # déplace les procédures d'un trimestre à l'autre, elle n'en ajoute pas)
    an = sorted(t["trimestre"].unique())[-4:]
    s = t[t["trimestre"].isin(an)].pivot_table(index="procedure", columns="nature", values="nombre", aggfunc="sum")
    if {"brut", "cvs"} <= set(s.columns) and ((s["brut"] / s["cvs"] - 1).abs() > 0.15).any():
        raise ValueError("brut et CVS incohérents sur un an")
    sortie = {}
    for x in t.itertuples():
        annee, q = x.trimestre.split("-T")
        sortie.setdefault((x.procedure, x.nature), {})[f"{annee}-{int(q) * 3:02d}"] = int(round(x.nombre))
    return sortie
