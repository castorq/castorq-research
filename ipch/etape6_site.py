"""
Série de diffusion IPCH — étape 6 : données du site public
==========================================================

Rassemble les résultats des étapes 2 et 3 dans un seul fichier léger lu par
la page docs/ipch/index.html : docs/donnees/ipch.json.

Lancement : python ipch/etape6_site.py
"""

import json
import math
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data" / "ipch"
SITE = RACINE / "docs" / "donnees" / "ipch.json"
DEBUT_HISTORIQUE = R.DEBUT_PUBLICATION


def propre(x):
    """Valeur JSON : arrondie à 0,1, ou null si absente."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return round(float(x), 1)


def main():
    dernier = (DONNEES / "dernier_mois.txt").read_text().strip()
    secteurs = pd.read_csv(DONNEES / "secteurs.csv", dtype={"mois": str})
    paniers = pd.read_csv(DONNEES / "paniers_indices.csv", dtype={"mois": str})
    classement = pd.read_csv(DONNEES / "classement.csv", dtype={"mois": str})
    poids = pd.read_csv(DONNEES / "ponderations.csv")
    poids = poids[poids.annee == int(dernier[:4])].set_index(["zone", "poste"])["poids_pour_mille"]
    var = pd.read_csv(DONNEES / "variations_tous_postes.csv", dtype={"mois": str})
    nb_pays = var[var.zone.isin(R.PAYS) & var.variation_12m.notna()] \
        .groupby("poste").zone.nunique()

    mois_liste = [str(m) for m in pd.period_range(DEBUT_HISTORIQUE, dernier, freq="M")]

    def historique(tab: pd.DataFrame, colonne="variation_12m"):
        s = tab.set_index("mois")[colonne]
        return [propre(s.get(m)) for m in mois_liste]

    sortie = {
        "mois": dernier,
        "mis_a_jour": date.today().isoformat(),
        "mois_liste": mois_liste,
        "zones": {z: R.NOMS_PAYS[z] for z in R.ZONES},
        "ue": R.UE,
        "secteurs_def": [{"secteur": s, "poste": c, "libelle": l,
                          "pays": int(nb_pays.get(c, 0))} for s, c, l in R.SECTEURS],
        "paniers_def": {k: {"nom": v["nom"], "postes": v["postes"],
                            "saisonnier": v.get("saisonnier", False)}
                        for k, v in R.PANIERS.items()},
        "valeurs": {},
    }
    for zone in R.ZONES:
        z = {"ensemble": None, "secteurs": {}, "paniers": {}, "classement": {}}
        s_zone = secteurs[secteurs.zone == zone]
        tot = s_zone.drop_duplicates("mois").set_index("mois")["inflation_ensemble"]
        z["ensemble"] = {"v": propre(tot.get(dernier)),
                         "hist": [propre(tot.get(m)) for m in mois_liste]}
        for code, g in s_zone.groupby("poste"):
            der = g[g.mois == dernier]
            z["secteurs"][code] = {
                "v": propre(der.variation_12m.iloc[0]) if len(der) else None,
                "e": propre(der.ecart_points.iloc[0]) if len(der) else None,
                "hist": historique(g)}
        for cle, g in paniers[paniers.zone == zone].groupby("panier"):
            der = g[g.mois == dernier]
            postes = R.PANIERS[cle]["postes"]
            w = {c: float(poids.get((zone, c), 0) or 0) for c in postes}
            somme = sum(w.values())
            z["paniers"][cle] = {
                "v": propre(der.variation_12m.iloc[0]) if len(der) else None,
                "e": propre(der.ecart_points.iloc[0]) if len(der) else None,
                # part de chaque poste dans le panier, en %, pour l'année en cours
                "parts": {c: round(100 * x / somme) for c, x in w.items()} if somme else {},
                "hist": historique(g)}
        for perimetre, g in classement[classement.zone == zone].groupby("perimetre"):
            z["classement"][perimetre] = {
                sens: [{"poste": r.poste, "libelle": r.libelle_fr, "libelle_en": r.libelle_en, "v": propre(r.variation_12m),
                        "e": propre(r.ecart_points), "poids": propre(r.poids_pour_mille),
                        "pays": int(r.pays_publiant)}
                       for _, r in h.sort_values("rang").iterrows()]
                for sens, h in g.groupby("sens")}
        sortie["valeurs"][zone] = z

    # Contrôles du mois (étape 5), affichés dans « Données et méthode »
    sortie["controles"] = json.loads((DONNEES / "controles.json").read_text())["controles"]
    SITE.parent.mkdir(parents=True, exist_ok=True)
    SITE.write_text(json.dumps(sortie, ensure_ascii=False, separators=(",", ":")))
    print(f"Site : {SITE.relative_to(RACINE)} ({SITE.stat().st_size / 1024:.0f} Ko)")


if __name__ == "__main__":
    main()
