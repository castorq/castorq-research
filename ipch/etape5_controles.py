"""
Série de diffusion IPCH — étape 5 : contrôles (alarme)
======================================================

Si un contrôle échoue, le script s'arrête avec une erreur : GitHub Actions
ne publie rien et t'envoie un e-mail. Résultats dans data/ipch/controles.json.

Contrôles :
  1. le mois publié n'est pas plus ancien que celui déjà en ligne ;
  2. l'inflation d'ensemble est publiée pour au moins 28 des 30 pays ;
  3. nos variations sur 12 mois, recalculées depuis les indices, égalent
     celles d'Eurostat (écart ≤ 0,15 point : arrondis) ;
  4. la méthode des paniers retrouve un agrégat officiel : on recalcule
     « Boissons alcoolisées » (CP021) à partir de ses 5 postes détaillés,
     en France et dans l'UE (écart ≤ 0,3 point) ;
  5. chaque panier couvre au moins 80 % de son poids en France ;
  6. les poids détaillés de la France totalisent environ 1 000 ‰.

Lancement : python ipch/etape5_controles.py
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import referentiel as R  # noqa: E402
from etape1_eurostat import en_tableau, telecharger  # noqa: E402
from etape2_paniers import indice_panier, variation_12m  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data" / "ipch"
SITE = RACINE / "docs" / "donnees" / "ipch.json"
POSTES_CP021 = ["CP02110", "CP02121", "CP02122", "CP02130", "CP02190"]


def main():
    resultats = []

    def controle(nom, ok, detail):
        resultats.append({"controle": nom, "ok": bool(ok), "detail": detail})
        print(f"[{'OK ' if ok else 'ÉCHEC'}] {nom} — {detail}")

    indices = pd.read_csv(DONNEES / "indices_postes_suivis.csv", dtype={"mois": str})
    var = pd.read_csv(DONNEES / "variations_tous_postes.csv", dtype={"mois": str})
    poids = pd.read_csv(DONNEES / "ponderations.csv")
    couverture = pd.read_csv(DONNEES / "paniers_couverture.csv")
    dernier = (DONNEES / "dernier_mois.txt").read_text().strip()

    # 1. Mois
    deja = json.loads(SITE.read_text())["mois"] if SITE.exists() else "0000-00"
    controle("Mois publié", dernier >= deja, f"Eurostat {dernier}, en ligne {deja}")

    # 2. Inflation d'ensemble publiée
    tot = var[(var.poste == R.TOTAL) & var.zone.isin(R.PAYS)].dropna(subset=["variation_12m"])
    controle("Inflation d'ensemble publiée", tot.zone.nunique() >= 28,
             f"{tot.zone.nunique()} pays sur {len(R.PAYS)}")

    # 3. Nos variations = celles d'Eurostat
    ecarts = []
    for zone in R.ZONES:
        g = indices[(indices.zone == zone) & (indices.poste == R.TOTAL)]
        if g.empty:
            continue
        notre = variation_12m(g.set_index("mois")["indice"]).get(dernier)
        officiel = var[(var.zone == zone) & (var.poste == R.TOTAL)]["variation_12m"]
        if notre is not None and not officiel.empty and pd.notna(officiel.iloc[0]):
            ecarts.append(abs(notre - officiel.iloc[0]))
    controle("Variations recalculées = Eurostat", ecarts and max(ecarts) <= 0.15,
             f"écart maximal {max(ecarts):.3f} point sur {len(ecarts)} zones")

    # 4. La méthode des paniers retrouve l'agrégat officiel CP021
    d = telecharger("prc_hicp_minr", [("unit", "I25"), ("sinceTimePeriod", R.DEBUT),
                                      ("geo", "FR"), ("geo", R.UE)]
                    + [("coicop18", c) for c in POSTES_CP021 + ["CP021"]])
    t = en_tableau(d).rename(columns={"coicop18": "poste", "geo": "zone", "time": "mois",
                                      "valeur": "indice"})
    t_off = en_tableau(telecharger("prc_hicp_minr", [("unit", "RCH_A"), ("coicop18", "CP021"),
                                                     ("geo", "FR"), ("geo", R.UE),
                                                     ("sinceTimePeriod", "2019-01")]))
    for zone in ["FR", R.UE]:
        serie, _ = indice_panier(t, poids, zone, POSTES_CP021)
        nous = variation_12m(serie).dropna()
        off = t_off[t_off.geo == zone].set_index("time")["valeur"]
        commun = [m for m in off.index if m in nous.index]
        ecart = (nous[commun] - off[commun]).abs()
        controle(f"Méthode des paniers (CP021, {zone})", ecart.max() <= 0.3,
                 f"écart moyen {ecart.mean():.2f} pt, maximal {ecart.max():.2f} pt "
                 f"sur {len(commun)} mois")

    # 5. Couverture des paniers en France
    annee = int(dernier[:4])
    c = couverture[(couverture.zone == "FR") & (couverture.annee == annee)]
    faibles = c[c.couverture_poids < R.COUVERTURE_MIN_PANIER]
    controle("Couverture des paniers (France)", len(c) == len(R.PANIERS) and faibles.empty,
             ", ".join(f"{r.panier} {r.couverture_poids:.0%}" for _, r in c.iterrows()))

    # 6. Poids
    w = poids[(poids.zone == "FR") & (poids.annee == annee)
              & poids.poste.str.fullmatch(r"CP\d{5}")]["poids_pour_mille"].sum()
    controle("Poids détaillés de la France", 950 <= w <= 1050, f"{w:.1f} ‰")

    (DONNEES / "controles.json").write_text(
        json.dumps({"mois": dernier, "controles": resultats}, ensure_ascii=False, indent=2))
    if not all(r["ok"] for r in resultats):
        raise SystemExit("Au moins un contrôle a échoué : rien n'est publié.")
    print("Tous les contrôles sont passés.")


if __name__ == "__main__":
    main()
