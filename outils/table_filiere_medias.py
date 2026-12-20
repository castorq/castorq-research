"""
Indice 1 — Table de passage NAF rév. 2 → NAF 2025 de la filière médias
=====================================================================

Fabrique indice1/referentiels/filiere_medias_naf.csv : une ligne par couple
(code NAF 2025, code NAF rév. 2) de la filière, avec deux mesures prises sur le
stock Sirene des entreprises actives qui ont les deux codes :

- fidelite_pct   : part des entreprises du code rév. 2 qui tombent dans le code
                   NAF 2025 (sert à classer les entreprises CESSÉES, qui n'ont
                   que le code rév. 2) ;
- couverture_pct : part des entreprises du code NAF 2025 qui viennent de ce code
                   rév. 2 ;
- fidelite_filiere_pct : part des entreprises du code rév. 2 qui tombent quelque
                   part dans la filière (c'est celle qui compte pour le total de la
                   filière : un passage de la production TV à l'animation reste
                   dans la filière).

Le script ne tourne pas chaque mois : on le relance seulement si l'Insee corrige
la nomenclature. Le contrôle de l'étape 7 vérifie que la table et secteurs.py
disent la même chose.

Entrées : cache/sirene_unites_legales.parquet (étape 3)
          fichier Insee des intitulés NAF 2025 (téléchargé, non versionné)
          fichier Insee des intitulés NAF rév. 2 (téléchargé, non versionné)
Usage   : python outils/table_filiere_medias.py <intitules_naf2025.xlsx> <naf2008_liste_n5.xls>
"""

import sys
from pathlib import Path

import duckdb
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "indice1"))
import secteurs  # noqa: E402

SORTIE = RACINE / "indice1" / "referentiels" / "filiere_medias_naf.csv"
SIRENE = RACINE / "cache" / "sirene_unites_legales.parquet"


def libelles(fichier, colonne):
    t = pd.read_excel(fichier, header=None)
    return {str(r[0]).strip(): str(r[colonne]).strip() for _, r in t.iterrows()}


def main():
    lib25 = libelles(sys.argv[1], 1)      # intitulé complet NAF 2025
    lib08 = libelles(sys.argv[2], 1)      # intitulé NAF rév. 2

    # Composantes de la filière, prises dans la définition des secteurs (une seule source)
    membres = secteurs.FILIERES["filiere_medias"]
    lignes = []
    con = duckdb.connect()
    for s in secteurs.SECTEURS:
        if s["sous_secteur"] not in membres:
            continue
        for c25 in s["naf25"]:
            # tous les codes rév. 2 que Sirene associe à ce code NAF 2025
            r = con.execute(f"""
                SELECT code_rev2, count(*) AS n FROM '{SIRENE}'
                WHERE code_naf25 = '{c25}' AND code_rev2 IS NOT NULL GROUP BY 1 ORDER BY 2 DESC
            """).fetchall()
            total25 = sum(n for _, n in r)
            for c08, n in r:
                part = 100 * n / total25
                if part < 1:          # correspondances marginales (erreurs de codage) : ignorées
                    continue
                tot08 = con.execute(f"""SELECT count(*) FROM '{SIRENE}'
                    WHERE code_rev2 = '{c08}' AND code_naf25 IS NOT NULL""").fetchone()[0]
                lignes.append({
                    "composante": s["sous_secteur"],
                    "code_naf2025": c25,
                    "libelle_naf2025": lib25.get(c25, ""),
                    "code_naf_rev2": c08,
                    "libelle_naf_rev2": lib08.get(c08, ""),
                    "fidelite_pct": round(100 * n / tot08, 1),
                    "couverture_pct": round(part, 1),
                    "retenu_pour_les_cessees": c08 in s["rev2"],
                })
    t = pd.DataFrame(lignes)
    codes25 = sorted({c for s in secteurs.SECTEURS if s["sous_secteur"] in membres for c in s["naf25"]})
    liste25 = ", ".join(f"'{c}'" for c in codes25)
    fid = {}
    for c08 in t["code_naf_rev2"].unique():
        tot, dedans = con.execute(f"""SELECT count(*), sum(CASE WHEN code_naf25 IN ({liste25}) THEN 1 ELSE 0 END)
            FROM '{SIRENE}' WHERE code_rev2 = '{c08}' AND code_naf25 IS NOT NULL""").fetchone()
        fid[c08] = round(100 * dedans / tot, 1)
    t["fidelite_filiere_pct"] = t["code_naf_rev2"].map(fid)
    t.to_csv(SORTIE, index=False)
    print(t.to_string(index=False))
    print(f"\nÉcrit : {SORTIE.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
