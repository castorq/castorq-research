"""
Série de diffusion IPCH — étape 3 : les postes qui bougent le plus
==================================================================

Pour le dernier mois publié, dans chaque zone : les 5 plus fortes hausses et
les 5 plus fortes baisses sur 12 mois, parmi les postes détaillés (5 chiffres
de l'ECOICOP v2).

Deux classements : tous postes, et hors énergie (carburants, gaz, électricité,
fioul… dominent sinon le classement dès que l'énergie bouge, ce qui ne dit
rien de neuf).

Deux garde-fous contre le bruit :
  - poids minimal : 1 pour mille du panier du pays (sinon, de tout petits
    postes très volatils occuperaient le classement chaque mois) ;
  - pour l'Union européenne, le poste doit être publié dans au moins
    25 pays.

Sortie : data/ipch/classement.csv

Lancement : python ipch/etape3_classement.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402

DONNEES = Path(__file__).resolve().parents[1] / "data" / "ipch"
NOMBRE = 5
# Postes d'énergie (ECOICOP v2) : énergie du logement et carburants
ENERGIE = ("CP045", "CP0722")


def main():
    var = pd.read_csv(DONNEES / "variations_tous_postes.csv", dtype={"mois": str})
    poids = pd.read_csv(DONNEES / "ponderations.csv")
    libelles = pd.read_csv(DONNEES / "libelles.csv").set_index("poste")
    dernier = (DONNEES / "dernier_mois.txt").read_text().strip()
    annee = int(dernier[:4])

    detail = var[var.poste.str.fullmatch(r"CP\d{5}") & var.variation_12m.notna()]
    p = poids[poids.annee == annee][["zone", "poste", "poids_pour_mille"]]
    detail = detail.merge(p, on=["zone", "poste"], how="left")
    total = var[var.poste == R.TOTAL].set_index("zone")["variation_12m"]
    nb_pays = detail[detail.zone.isin(R.PAYS)].groupby("poste").zone.nunique()

    lignes = []
    for zone in R.ZONES:
        g = detail[(detail.zone == zone) & (detail.poids_pour_mille >= R.POIDS_MIN_CLASSEMENT)]
        if zone == R.UE:
            g = g[g.poste.map(nb_pays).fillna(0) >= R.PAYS_MIN_COMPARAISON]
        if g.empty or zone not in total.index:
            continue
        g = g.sort_values("variation_12m")
        for perimetre in ["tous", "hors_energie"]:
            h = g if perimetre == "tous" else g[~g.poste.str.startswith(ENERGIE)]
            choix = [("hausse", h.tail(NOMBRE).iloc[::-1]), ("baisse", h.head(NOMBRE))]
            for sens, postes in choix:
                for rang, (_, r) in enumerate(postes.iterrows(), start=1):
                    lignes.append({
                        "zone": zone, "mois": dernier, "perimetre": perimetre,
                        "sens": sens, "rang": rang, "poste": r.poste,
                        "libelle_fr": libelles.at[r.poste, "libelle_fr"],
                        "libelle_en": libelles.at[r.poste, "libelle_en"],
                        "variation_12m": r.variation_12m,
                        "poids_pour_mille": r.poids_pour_mille,
                        "inflation_ensemble": total[zone],
                        "ecart_points": round(r.variation_12m - total[zone], 1),
                        "pays_publiant": int(nb_pays.get(r.poste, 0)),
                    })
    out = pd.DataFrame(lignes)
    out.to_csv(DONNEES / "classement.csv", index=False)
    for zone in ["FR", R.UE]:
        print(f"\n{R.NOMS_PAYS[zone]} — {dernier}")
        for _, r in out[(out.zone == zone) & (out.perimetre == "hors_energie")].iterrows():
            print(f"  {r.sens:6} {r.rang}  {r.variation_12m:+6.1f} %  "
                  f"({r.poids_pour_mille:5.1f} ‰)  {r.libelle_fr[:60]}")


if __name__ == "__main__":
    main()
