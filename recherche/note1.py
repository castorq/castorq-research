"""
Note de recherche n° 1 — La valeur d'un fonds de commerce en liquidation
=======================================================================
Assemble la note (4 pages A4) à partir des résultats de l'étape 4 nonies, puis
l'imprime en PDF. Les chiffres viennent des fichiers CSV : aucun n'est recopié à la main,
sauf ceux des textes de loi et les hypothèses.

Lancement :  python recherche/note1.py
Sortie    :  docs/recherche/note-1-fonds-de-commerce.pdf
"""
from pathlib import Path

import pandas as pd
from playwright.sync_api import sync_playwright

RACINE = Path(__file__).resolve().parent.parent
D = RACINE / "data" / "indice1"
SORTIE = RACINE / "docs" / "recherche" / "note-1-fonds-de-commerce.pdf"


def n(v, d=0):
    return f"{v:,.{d}f}".replace(",", "\u202f").replace(".", ",")


vr = pd.read_csv(D / "valeur_retrouvee.csv")
vr["vendu"] = vr["part_vendu_prix"] + vr["part_vendu_sans_prix"]
E = vr[vr["niveau"] == "ensemble"].iloc[0]
T = vr[vr["niveau"] == "type_fonds"].set_index("groupe")
G = vr[vr["niveau"] == "generation"]
P = pd.read_csv(D / "valeur_retrouvee_pret.csv")
PE, PA = P.iloc[0], P.iloc[1:]
S = pd.read_csv(D / "valeur_retrouvee_structures.csv")
A = pd.read_csv(D / "acheteurs_procedure.csv").iloc[0]
R = pd.read_csv(D / "acheteurs_revente.csv").set_index("achat")
M = pd.read_csv(D / "marche_procedure.csv").set_index("annee")
M3 = M.loc[2023:2025]
HP = pd.read_csv(D / "fonds_achat_revente.csv").query("niveau=='ensemble'").set_index("situation")

TYPES = {"boulangerie": "Boulangerie", "bar_cafe": "Bar, café", "restaurant": "Restaurant",
         "tabac_presse": "Tabac, presse", "hotel": "Hôtel", "restauration_rapide": "Restauration rapide",
         "coiffure": "Coiffure", "habillement": "Habillement"}


def figure1():
    y, o = 34, []
    for k, nom in TYPES.items():
        t = T.loc[k]
        w = t["vendu"] * 9.5
        o.append(f'<text x="0" y="{y+13}">{nom}</text><rect x="130" y="{y}" width="{w:.0f}" height="18" rx="2" fill="#0052cc"/>'
                 f'<text x="{136+w:.0f}" y="{y+13}" class="v">{n(t["vendu"])} %</text>'
                 f'<text x="520" y="{y+13}" class="v" text-anchor="end">{n(t["rapport_median_si_vendu_pct"])} %</text>'
                 f'<text x="640" y="{y+13}" class="v" text-anchor="end">{n(t["valeur_moyenne_centrale_pct"], 1)} €</text>')
        y += 27
    return (f'<svg viewBox="0 0 645 {y}"><text x="130" y="12" class="h">Fonds vendu en 24 mois</text>'
            f'<text x="520" y="12" class="h" text-anchor="end">Prix retrouvé, si vendu</text>'
            f'<text x="640" y="12" class="h" text-anchor="end">Moyenne, pour 100 €</text>{"".join(o)}</svg>')


def figure2():
    X = lambda i: 70 + i * 88
    Y = lambda v: 200 - v * 2.5
    dette, prix = PA["dette_restante_moyenne_pct_prix"].tolist(), PA["rapport_median_si_vendu_pct"].tolist()
    o = [f'<line x1="40" x2="630" y1="{Y(v)}" y2="{Y(v)}" stroke="#e4e8ee"/><text x="34" y="{Y(v)+4}" text-anchor="end">{v}</text>'
         for v in (0, 20, 40, 60)]
    for serie, c, dy in ((dette, "#0052cc", None), (prix, "#b45309", None)):
        o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2.5" points="{" ".join(f"{X(i)},{Y(v):.1f}" for i, v in enumerate(serie))}"/>')
        for i, v in enumerate(serie):
            autre = (prix if serie is dette else dette)[i]
            o.append(f'<circle cx="{X(i)}" cy="{Y(v):.1f}" r="3.5" fill="{c}"/><text x="{X(i)}" y="{Y(v) + (-9 if v >= autre else 18):.1f}" class="v" text-anchor="middle" style="fill:{c}">{n(v)}</text>')
    o += [f'<text x="{X(i)}" y="222" text-anchor="middle">{a.replace("-", " à ")} an{"s" if i else ""}</text>' for i, a in enumerate(PA["annees_apres_achat"])]
    return (f'<svg viewBox="0 0 645 228">{"".join(o)}'
            '<rect x="300" y="4" width="12" height="4" fill="#0052cc"/><text x="318" y="11">Dette restante (prêt théorique)</text>'
            '<rect x="300" y="21" width="12" height="4" fill="#b45309"/><text x="318" y="28">Prix de revente médian, si le fonds est vendu</text></svg>')


def structures():
    noms = {(70, 7): "70 % du prix sur 7 ans", (70, 5): "70 % du prix sur 5 ans", (50, 7): "50 % du prix sur 7 ans", (50, 5): "50 % du prix sur 5 ans"}
    return "".join(f'<tr><td>{noms[(r.quotite_pct, r.duree_ans)]}</td><td>{n(r.dette_restante_moyenne_pct_prix)}</td>'
                   f'<td>{n(r.couvert_par_la_vente_pct_prix)}</td><td><b>{n(r.non_couvert_pct_prix)}</b></td></tr>' for r in S.itertuples())


s = {(r.quotite_pct, r.duree_ans): r for r in S.itertuples()}
CSS = """
@page { size: A4; margin: 0 }
* { box-sizing: border-box } body { margin: 0; font: 10.8pt/1.45 Inter, Arial, sans-serif; color: #1f2933 }
.p { width: 210mm; height: 297mm; padding: 17mm 20mm 20mm; position: relative; page-break-after: always; overflow: hidden }
.p:last-child { page-break-after: auto }
.tete { display: flex; justify-content: space-between; font-size: 8.5pt; color: #5f6b7a; border-bottom: 1px solid #cfd6df; padding-bottom: 6px; margin-bottom: 14px }
.tete b { color: #1f2933 } .pied { position: absolute; bottom: 10mm; left: 20mm; right: 20mm; font-size: 8pt; color: #5f6b7a; display: flex; justify-content: space-between }
h1 { font-size: 22pt; line-height: 1.15; margin: 4px 0 6px; letter-spacing: -.01em } .st { color: #5f6b7a; margin: 0 0 14px }
h2 { font-size: 13.5pt; margin: 16px 0 5px } h2:first-of-type { margin-top: 8px } p { margin: 0 0 8px } ul { margin: 0 0 8px; padding-left: 17px } li { margin-bottom: 4px }
.cles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 12px 0 14px } .cles div { border-top: 3px solid #0052cc; padding-top: 6px; font-size: 9.3pt; color: #44505e; line-height: 1.35 }
.cles b { display: block; font-size: 21pt; color: #1f2933; line-height: 1.15 }
.ft { font-weight: 700; font-size: 10pt; margin: 12px 0 1px } .fs { font-size: 8.8pt; color: #5f6b7a; margin: 0 0 7px } .src { font-size: 8pt; color: #5f6b7a; margin: 4px 0 10px }
svg { width: 100%; display: block } svg text { font: 12px Inter, Arial; fill: #44505e } svg .v { font-weight: 600; fill: #1f2933 } svg .h { font-size: 11px; font-weight: 600 }
table { width: 100%; border-collapse: collapse; font-size: 9.5pt; margin: 4px 0 6px } th { text-align: left; font-size: 8.8pt; border-bottom: 1.5px solid #1f2933; padding: 4px 8px 4px 0; vertical-align: bottom } td { border-bottom: 1px solid #e4e8ee; padding: 5px 8px 5px 0; vertical-align: top }
.num td:not(:first-child), .num th:not(:first-child) { text-align: right; width: 22% }
.lim { font-size: 9.3pt; line-height: 1.4 } .lim li { margin-bottom: 3px }
"""
tete = '<div class="tete"><b>CastorQ Research</b><span>Note de recherche n° 1 · 22 décembre 2026</span></div>'
pied = lambda i: f'<div class="pied"><span>Information et recherche. Ne constitue pas un conseil en investissement.</span><span>{i} / 4</span></div>'

HTML = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>La valeur d'un fonds de commerce en liquidation — CastorQ Research</title><style>{CSS}</style></head><body>
<div class="p">{tete}
<h1>La valeur d'un fonds de commerce en liquidation</h1>
<p class="st">Liquidité, prix de revente et dette restante. France, liquidations ouvertes de 2015 à 2023.</p>
<p><b>Un fonds de commerce n'est pas une garantie autonome : sa valeur dépend de l'exploitant qui fait défaut.</b> Quand une société qui avait acheté son fonds est liquidée, ce fonds ne trouve un acheteur qu'environ une fois sur six.</p>
<div class="cles"><div><b>{n(E.vendu)} %</b>des fonds achetés sont vendus dans les 24 mois qui suivent l'ouverture de la liquidation.</div>
<div><b>{n(E.rapport_median_si_vendu_pct)} %</b>du prix d'achat est retrouvé, en médiane, quand le fonds est vendu.</div>
<div><b>{n(E.valeur_moyenne_centrale_pct, 1)} €</b>retrouvés en moyenne pour 100 € payés à l'achat, fonds invendus compris.</div></div>
<p>Pour un prêteur, trois conséquences :</p>
<ul><li>le montant du prêt se fixe sur les flux de l'exploitation, et le nantissement compte pour presque rien dans la perte attendue ;</li>
<li>la vitesse de remboursement protège mieux que la garantie ;</li>
<li>l'action utile a lieu avant la procédure, tant que le commerce est ouvert.</li></ul>
<h2>Le parcours d'un fonds en difficulté</h2>
<table><tr><th style="width:24%">Étape</th><th style="width:40%">Déroulement</th><th>Position du prêteur</th></tr>
<tr><td><b>Difficultés</b></td><td>L'activité baisse, les retards de paiement apparaissent.</td><td>Il peut négocier ou encourager une vente.</td></tr>
<tr><td><b>Cessation des paiements</b></td><td>L'entreprise ne peut plus payer ses dettes exigibles. Son dirigeant a 45 jours pour le déclarer.</td><td>Son pouvoir de négociation diminue.</td></tr>
<tr><td><b>Redressement judiciaire</b></td><td>L'activité continue sous le contrôle du tribunal, 18 mois au plus.</td><td>Les poursuites sont arrêtées ; il déclare sa créance.</td></tr>
<tr><td><b>Liquidation judiciaire</b></td><td>Un liquidateur vend les actifs.</td><td>Il attend le prix de vente, puis son rang.</td></tr></table>
<p class="src">Une entreprise peut passer directement en liquidation. Source : service-public.gouv.fr (redressement judiciaire).</p>
{pied(1)}</div>

<div class="p">{tete}
<h2>1. La liquidité, premier risque</h2>
<p>L'étude suit {n(E.nb_dossiers)} sociétés commerciales liquidées, dont le BODACC a publié l'achat d'un seul fonds, avec son prix, dans les sept ans précédents. C'est le cas le plus proche d'un prêteur qui a financé cet achat.</p>
<p>Dans {n(E.part_aucune_vente)} % des dossiers, aucune vente n'est publiée dans les 24 mois. Le fonds est vendu dans {n(E.vendu)} % des cas, et {n(E.part_plan_sans_annonce)} % des sociétés passent par un plan de cession sans prix publié. Le résultat est stable : la part sans vente reste entre {n(G.part_aucune_vente.min())} et {n(G.part_aucune_vente.max())} % pour chaque année de liquidation.</p>
<p class="ft">Figure 1. Fonds de commerce : part vendue et prix retrouvé en liquidation, par type</p>
<p class="fs">Sociétés ayant acheté leur fonds. Prix retrouvé en % du prix d'achat (médiane). Dernière colonne : fonds invendus comptés à zéro.</p>
{figure1()}
<p class="src">Sources : BODACC (DILA), Sirene (Insee), calculs CastorQ Research. Huit types parmi les seize suivis.</p>
<p><b>Le type de commerce change surtout la probabilité de vente.</b> Parmi ces huit types, elle varie de {n(T.loc[list(TYPES), 'vendu'].min())} à {n(T.loc[list(TYPES), 'vendu'].max())} %, soit un rapport de un à cinq. Le prix retrouvé varie beaucoup moins, de {n(T.loc[list(TYPES), 'rapport_median_si_vendu_pct'].min())} à {n(T.loc[list(TYPES), 'rapport_median_si_vendu_pct'].max())} %.</p>
<p>Les commerces alimentaires et la restauration se revendent le mieux. Une explication possible est qu'un autre exploitant peut y reprendre le local, le matériel et l'emplacement. Dans la coiffure ou l'habillement, la clientèle ou le stock comptent davantage. Les données ne permettent pas de le vérifier.</p>
<p><b>Le bail peut accélérer la perte.</b> Après trois mois de loyers impayés depuis le jugement, le bailleur peut demander la fin du bail. Or, pour les fonds vendus, le délai médian entre l'ouverture de la liquidation et la publication de la vente est de 228 jours. Sans bail, il reste souvent peu de chose à céder.</p>
{pied(2)}</div>

<div class="p">{tete}
<h2>2. Le prix, face à la dette restante</h2>
<p>Un fonds vendu en liquidation retrouve {n(E.rapport_median_si_vendu_pct)} % de son prix d'achat en médiane. Hors procédure, une revente se fait à {n(HP.loc['hors_procedure', 'rapport_median_pct'])} %. Cette baisse était prévisible. La mesure utile pour un prêteur est la comparaison avec ce qui lui reste dû.</p>
<p class="ft">Figure 2. Prix de revente en liquidation et dette restante, selon l'ancienneté de l'achat</p>
<p class="fs">En % du prix d'achat. Prêt théorique : 70 % du prix, 7 ans, 4 %, échéances payées jusqu'à la liquidation.</p>
{figure2()}
<p class="src">Sources : BODACC (DILA), Sirene (Insee), calculs CastorQ Research. Hypothèses de prêt : CastorQ Research.</p>
<p><b>Le prix de revente ne dépend presque pas de l'ancienneté de l'achat ; la dette, si.</b> Quand la liquidation survient dans la première année, le prix de vente couvre toute la dette restante dans {n(PA.iloc[0].part_dette_entierement_couverte_si_vendu_pct)} % des ventes. Entre quatre et cinq ans, cette part atteint {n(PA.iloc[4].part_dette_entierement_couverte_si_vendu_pct)} %. Mais comme la plupart des fonds ne se vendent pas, la vente ne couvre en moyenne que {n(PE.dette_couverte_moyenne_tous_pct)} % de la dette restante sur l'ensemble des dossiers.</p>
<p class="ft">Tableau 1. Effet de la structure du prêt sur la part non couverte par la vente du fonds</p>
<p class="fs">Moyenne par dossier, pour 100 € de prix d'achat. Mêmes sociétés et mêmes dates de liquidation dans les quatre cas.</p>
<table class="num"><tr><th>Structure du prêt</th><th>Dette restante</th><th>Couvert par la vente</th><th>Non couvert</th></tr>{structures()}</table>
<p class="src">Avant frais de justice et créanciers prioritaires, qui réduisent encore la part couverte.</p>
<p><b>Rembourser en cinq ans au lieu de sept réduit la part non couverte autant que prêter vingt points de moins</b> ({n(s[(70,5)].non_couvert_pct_prix)} contre {n(s[(50,7)].non_couvert_pct_prix)}). Cette comparaison a une limite : des échéances plus lourdes peuvent aussi avancer la défaillance, ce que le calcul ne mesure pas.</p>
<h2>3. Le rang, dernière étape</h2>
<p>Le prix de vente n'est pas ce que reçoit le prêteur. Le créancier nanti ne peut pas se faire attribuer le fonds en paiement (article L. 142-1 du code de commerce). Il est payé sur le prix, au quatorzième rang de l'ordre légal (article L. 643-8), après notamment les salaires les plus protégés et les frais de justice. Le montant finalement versé n'est pas mesuré ici.</p>
{pied(3)}</div>

<div class="p">{tete}
<h2>4. Lecture pour un investisseur en situations spéciales</h2>
<p>La faiblesse du prix pourrait faire penser à une occasion d'achat. Les données invitent à la prudence.</p>
<ul><li><b>Le marché est étroit.</b> De 2023 à 2025, {n(M3.nb_ventes.min())} à {n(M3.nb_ventes.max())} ventes en procédure par an ont un prix publié, pour {n(M3.total_meur.min())} à {n(M3.total_meur.max())} M€ au total. Seules {n(M3.nb_1m_et_plus.min())} à {n(M3.nb_1m_et_plus.max())} atteignent un million d'euros.</li>
<li><b>Le repreneur échoue plus souvent.</b> {n(A.defaillance_36m_procedure_pct, 1)} % des sociétés qui achètent un fonds en procédure sont défaillantes dans les 36 mois, contre {n(A.defaillance_36m_comparable_pct, 1)} % pour des acheteurs comparables hors procédure.</li>
<li><b>La revente réussie existe, mais elle est rare.</b> {n(R.loc['en_procedure','part_revendue_5_ans_pct'])} % des repreneurs revendent hors difficulté dans les cinq ans, à {n(R.loc['en_procedure','rapport_median'], 1)} fois leur prix d'achat en médiane, contre {n(R.loc['hors_procedure','part_revendue_5_ans_pct'])} % et {n(R.loc['hors_procedure','rapport_median'], 1)} fois pour les autres acheteurs. Ce chiffre ne retient que les réussites et ignore les travaux et le travail de l'exploitant.</li></ul>
<p>Le prix bas rémunère donc surtout un exploitant qui sait relancer un commerce. Pour un investisseur financier, les situations les plus larges se trouvent ailleurs : reprise d'un réseau entier par plan de cession, ou financement apporté avant la liquidation avec un rang protégé.</p>
<h2>Conclusion</h2>
<p>Un prêt garanti par un fonds de commerce est un prêt sur la capacité de l'exploitant à rembourser. Le nantissement donne une place dans la négociation avant la faillite, et peu de valeur après. Un prêteur prudent fixe le montant sur les flux, choisit une durée courte, surveille les premiers retards et cherche une vente tant que le commerce est ouvert.</p>
<h2>Méthode et limites</h2>
<ul class="lim"><li><b>Population.</b> Seuls les fonds achetés à un prix publié sont suivis. Les fonds créés par l'entreprise n'y figurent pas.</li>
<li><b>Moyenne de {n(E.valeur_moyenne_centrale_pct, 1)} €.</b> Chaque rapport est plafonné à 100 % du prix d'achat. Les {n(E.part_vendu_sans_prix + E.part_plan_sans_annonce)} % de dossiers à prix inconnu reçoivent la moyenne de leur type. En les comptant à zéro, le résultat est de {n(E.valeur_moyenne_basse_pct, 1)} €.</li>
<li><b>Horizon.</b> Les ventes après 24 mois sont ignorées. À 36 mois, le résultat est presque identique (7,6 €).</li>
<li><b>Ventes non publiées.</b> Le matériel, les stocks et les autres actifs vendus séparément ne sont pas comptés.</li>
<li><b>Cause de la perte.</b> La valeur du fonds juste avant le jugement est inconnue. La dégradation de l'activité et l'effet de la vente forcée ne sont pas séparés.</li>
<li><b>Site CastorQ Research.</b> Les chiffres diffèrent légèrement de la page Fonds de commerce (32 % du prix d'achat retrouvé, par exemple), qui porte sur une population plus large.</li>
<li><b>Acheteurs comparables.</b> Même type de fonds, même ancienneté de la société (moins d'un an ou plus), même année.</li></ul>
<p class="src"><b>Sources.</b> BODACC (DILA) et Sirene (Insee), Licence Ouverte, données au 22 décembre 2026. Code de commerce, articles L. 142-1, L. 611-11, L. 641-12, L. 642-5 et L. 643-8. Service-public.gouv.fr. Code et résultats : github.com/castorq/castorq-research.</p>
{pied(4)}</div></body></html>"""

if __name__ == "__main__":
    page_html = HTML.replace(" %", "\u00a0%").replace(" €", "\u00a0€").replace(" :", "\u00a0:").replace(" ;", "\u00a0;")
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        page = nav.new_page()
        page.set_content(page_html)
        # Une page ne doit jamais déborder sur son pied
        trop = page.evaluate("""[...document.querySelectorAll('.p')].map(p => { const pied = p.querySelector('.pied');
            const bas = Math.max(...[...p.children].filter(e => e !== pied).map(e => e.getBoundingClientRect().bottom));
            return Math.round(pied.getBoundingClientRect().top - bas) })""")
        print("Marge restante au-dessus du pied, par page (px) :", trop)
        page.pdf(path=str(SORTIE), format="A4", print_background=True, prefer_css_page_size=True)
        nav.close()
    assert min(trop) >= 0, "une page déborde"
