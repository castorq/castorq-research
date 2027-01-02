"use strict";
// ---------------------------------------------------------------------------
// Page Europe : carte des pays couverts, fiche du pays choisi, secteurs suivis.
// Fond de carte : assets/europe.json (Natural Earth 1:50 m, domaine public,
// projection Lambert azimutale équivalente, préparé une fois pour toutes).
// Chiffres lus dans les mêmes fichiers que les pages détaillées.
// Au survol d'un pays, ses parties se déploient autour de lui (« constellation ») ;
// un clic garde le pays sélectionné ; la liste déroulante fait la même chose au clavier.
// ---------------------------------------------------------------------------
(async () => {
const $ = i => document.getElementById(i);
const NS = "http://www.w3.org/2000/svg";
const lireJ = f => fetch(f).then(r => { if (!r.ok) throw new Error(f); return r.json(); });
let FOND, I1, IP, TD;
try {
  [FOND, I1, IP, TD] = await Promise.all([lireJ("../assets/europe.json"), lireJ("../donnees/indice1.json"),
    lireJ("../donnees/ipch.json").catch(() => null), lireJ("../donnees/tendances.json").catch(() => null)]);
} catch { $("eu-fiche").textContent = tr("Les données n'ont pas pu être chargées.", "The data could not be loaded."); return; }

// --- Statut de chaque pays ---------------------------------------------------
const PRIX = IP ? Object.keys(IP.zones).filter(z => z !== IP.ue) : [];
const statut = c => c === "FR" ? "complet" : c === "UK" ? "prepa" : PRIX.includes(c) ? "prix" : "hors";
const NOM = Object.fromEntries(FOND.pays.map(p => [p.code, EN ? p.en : p.fr]));
const STATUTS = {
  complet: [tr("Couverture complète", "Full coverage"), "var(--accent)"],
  prepa: [tr("En préparation", "In preparation"), "var(--accent)"],
  prix: [tr("Prix seulement", "Prices only"), "#5b8fd9"],
  hors: [tr("Non couvert", "Not covered"), "var(--texte-3)"],
};

// --- Chiffres (mêmes règles que les pages détaillées) ------------------------
const ens = x => x.types.find(s => s.nom === "Ensemble");
const fr = I1.france, ap = I1.apres;
const decote = ens(ap.decote).decote, vendu = ens(ap.liquidite.societes.fonds_achete).vendu_24m;
const tension = TD ? TD.secteurs.filter(s => s.dernier.etat === "tension").length : null;
const inflation = c => IP && IP.valeurs[c] && IP.valeurs[c].ensemble && IP.valeurs[c].ensemble.v != null ? IP.valeurs[c].ensemble.v : null;
const hausse = c => { const l = IP && IP.valeurs[c] && IP.valeurs[c].classement.hors_energie; return l && l.hausse && l.hausse[0]; };
const moisIP = IP ? moisFr(IP.mois) : "";

// Parties d'un pays : [nom, href ou null, chiffre, statut "on" | "plan" | "off"]
function parties(c) {
  const s = statut(c);
  if (s === "complet") return [
    [tr("Observatoire des défaillances", "Credit Monitor"), "../indice1/", tr(`${pc(fr.toutes.taux_12m)} des entreprises en défaillance sur 12 mois`, `${pc(fr.toutes.taux_12m)} of businesses failed over 12 months`), "on"],
    [tr("Actifs et garanties", "Collateral & Recovery"), "../actifs/", tr(`−${pc(decote, 0)} de décote, pour les ${pc(vendu, 1)} de fonds vendus en 24 mois`, `−${pc(decote, 0)} discount, on the ${pc(vendu, 1)} of goodwill sold within 24 months`), "on"],
    [tr("Conditions de financement", "Financing Conditions"), "../marches/financement/", tension == null ? "" : tr(`${tension} activités sur ${TD.secteurs.length} en tension`, `${tension} of ${TD.secteurs.length} activities under stress`), "on"],
    [tr("Observatoire des prix", "Price Observatory"), "../ipch/", inflation("FR") == null ? "" : tr(`Inflation : ${pc(inflation("FR"), 1)} sur un an (${moisIP})`, `Inflation: ${pc(inflation("FR"), 1)} over a year (${moisIP})`), "on"],
    [tr("Signaux d'anticipation fiscale", "Tax Anticipation Signals"), null, tr("Méthode figée avant le 5 avril 2027", "Method fixed before 5 April 2027"), "plan"],
  ];
  if (s === "prepa") return [
    [tr("Observatoire des défaillances", "Credit Monitor"), null, tr("En test au T2 2027, publication prévue au S2 2027", "In testing in Q2 2027, publication planned for H2 2027"), "plan"],
    [tr("Actifs et garanties", "Collateral & Recovery"), null, tr("Registre des sûretés de Companies House : en test au T2 2027", "Companies House register of charges: in testing in Q2 2027"), "plan"],
    [tr("Observatoire des prix", "Price Observatory"), null, tr("Non suivi : le Royaume-Uni ne figure plus dans l'IPCH d'Eurostat", "Not tracked: the United Kingdom is no longer in Eurostat's HICP"), "off"],
  ];
  if (s === "prix") {
    const h = hausse(c), v = inflation(c);
    return [
      [tr("Observatoire des prix", "Price Observatory"), `../ipch/?pays=${c}`, [v == null ? "" : tr(`Inflation : ${pc(v, 1)} sur un an (${moisIP})`, `Inflation: ${pc(v, 1)} over a year (${moisIP})`),
        h ? tr(`plus forte hausse : ${h.libelle.toLowerCase()}, ${pc(h.v, 1)}`, `fastest rise: ${(h.libelle_en || h.libelle).toLowerCase()}, ${pc(h.v, 1)}`) : ""].filter(Boolean).join(" · "), "on"],
      [tr("Observatoire des défaillances", "Credit Monitor"), null, tr("Non couvert à ce stade", "Not covered yet"), "off"],
    ];
  }
  return [];
}

// --- Légende -----------------------------------------------------------------
const compte = { complet: 0, prepa: 0, prix: 0 };
FOND.pays.forEach(p => { const s = statut(p.code); if (s in compte) compte[s]++; });
$("eu-legende").innerHTML = [
  ["complet", `<i class="pastille complet"></i>${STATUTS.complet[0]} <b>${compte.complet}</b>`],
  ["prepa", `<i class="pastille prepa"></i>${STATUTS.prepa[0]} <b>${compte.prepa}</b>`],
  ["prix", `<i class="pastille prix"></i>${STATUTS.prix[0]} <b>${compte.prix}</b>`],
  ["hors", `<i class="pastille hors"></i>${STATUTS.hors[0]}`],
].map(([, h]) => `<span>${h}</span>`).join("");

// --- Carte -------------------------------------------------------------------
const svg = $("eu-svg"), W = FOND.largeur, H = FOND.hauteur;
svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
const el = (n, a = {}, parent) => { const e = document.createElementNS(NS, n); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); if (parent) parent.append(e); return e; };
const defs = el("defs", {}, svg);
const motif = el("pattern", { id: "hachures", width: 7, height: 7, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, defs);
el("rect", { width: 7, height: 7, fill: "#e6eefc" }, motif); el("line", { x1: 0, y1: 0, x2: 0, y2: 7, stroke: "#0f62fe", "stroke-width": 2.2 }, motif);
// quadrillage discret (méridiens et parallèles approximatifs) : donne de la profondeur sans bruit
const grille = el("g", { class: "eu-grille-fond" }, svg);
for (let x = 50; x < W; x += 50) el("line", { x1: x, y1: 0, x2: x, y2: H }, grille);
for (let y = 50; y < H; y += 50) el("line", { x1: 0, y1: y, x2: W, y2: y }, grille);

const gPays = el("g", {}, svg), gLiens = el("g", { class: "eu-liens" }, svg), gConst = el("g", { class: "eu-const" }, svg);
const PAYS = {};
FOND.pays.forEach(p => {
  const s = statut(p.code);
  const g = el("path", { d: p.d, class: `pays ${s}`, "data-code": p.code }, gPays);
  if (s !== "hors") { g.setAttribute("tabindex", "0"); g.setAttribute("role", "button"); g.setAttribute("aria-label", `${NOM[p.code]} : ${STATUTS[s][0]}`); }
  PAYS[p.code] = { ...p, s, path: g };
});
// Lien vers le prochain pays (Paris → Londres), toujours visible
const [px, py] = FOND.villes.Paris, [lx, ly] = FOND.villes.Londres;
el("path", { d: `M${px},${py} Q${(px + lx) / 2 - 40},${(py + ly) / 2 - 10} ${lx},${ly}`, class: "arc-suivant" }, gLiens);
const etSuiv = el("text", { x: lx + 16, y: ly - 18, class: "lib-suivant", "text-anchor": "start" }, gLiens);
etSuiv.textContent = tr("Prochain pays · 2027", "Next country · 2027");
// Pulsation sur Paris (France couverte)
el("circle", { cx: px, cy: py, r: 6, class: "pulse" }, gLiens);
el("circle", { cx: px, cy: py, r: 4.5, class: "noyau" }, gLiens);

// Constellation : les parties d'un pays se déploient en éventail, à l'opposé du centre de la carte
function constellation(c) {
  gConst.innerHTML = "";
  const P = PAYS[c]; if (!P || P.s === "hors") return;
  // France : la partie à venir en bas de l'éventail (golfe de Gascogne), où son étiquette a la place de s'afficher
  const L = c === "FR" ? [...parties(c).filter(q => q[3] === "plan"), ...parties(c).filter(q => q[3] !== "plan")] : parties(c);
  const [cx, cy] = c === "FR" ? [px, py] : P.centre;
  // France : éventail vers l'Atlantique (ouest-sud-ouest)
  // ailleurs : au-dessus du pays (en dessous pour le Nord), pour ne pas retomber sur un voisin couvert
  // quelques pays du Sud et de l'Ouest : vers la mer la plus proche
  const MER = { ES: 0.9, PT: 1, IE: 1, IS: 1, IT: 0.5, MT: 0.5, EL: 0.5, HR: 0.75 };
  const ang0 = c === "FR" ? Math.PI * 0.86 : MER[c] != null ? Math.PI * MER[c] : cy > H * 0.35 ? -Math.PI / 2 : Math.PI / 2;
  const pas = c === "FR" ? 0.32 : 0.55, r = c === "FR" ? (innerWidth < 700 ? 120 : 165) : 105;
  L.forEach((q, i) => {
    const a = ang0 + (i - (L.length - 1) / 2) * pas;
    let x = cx + r * Math.cos(a), y = cy + r * Math.sin(a);
    x = Math.max(16, Math.min(W - 16, x)); y = Math.max(18, Math.min(H - 18, y));
    const mx = (cx + x) / 2 + (y - cy) * 0.18, my = (cy + y) / 2 - (x - cx) * 0.18;
    const ligne = el("path", { d: `M${cx},${cy} Q${mx},${my} ${x},${y}`, class: `fil-c ${q[3]}`, style: `animation-delay:${i * 60}ms` }, gConst);
    ligne.style.setProperty("--long", Math.round(Math.hypot(x - cx, y - cy) * 1.2));
    const a_ = q[1] ? el("a", { href: q[1] }, gConst) : el("g", {}, gConst);
    a_.setAttribute("class", `noeud ${q[3]}`); a_.style.animationDelay = `${120 + i * 60}ms`;
    el("circle", { cx: x, cy: y, r: 5.5 }, a_);
    const droite = x >= cx, t = el("text", { x: x + (droite ? 10 : -10), y: y + 4, "text-anchor": droite ? "start" : "end" }, a_);
    t.textContent = q[0] + (q[3] === "plan" ? (c === "FR" ? tr(" · avril 2027", " · April 2027") : " · 2027") : q[3] === "off" ? ` · ${tr("non couvert", "not covered")}` : "");
    // fond blanc sous le texte pour rester lisible au-dessus des frontières
    // fond blanc sous le texte ; si l'étiquette sort du cadre, elle passe de l'autre côté du point
    requestAnimationFrame(() => { try {
      let b = t.getBBox();
      if (b.x < 4) { t.setAttribute("text-anchor", "start"); t.setAttribute("x", x + 10); b = t.getBBox(); }
      if (b.x + b.width > W - 4) { t.setAttribute("text-anchor", "end"); t.setAttribute("x", x - 10); b = t.getBBox(); }
      a_.insertBefore(el("rect", { x: b.x - 4, y: b.y - 2, width: b.width + 8, height: b.height + 4, class: "fond-lib" }), t);
    } catch {} });
  });
  el("circle", { cx, cy, r: 4, class: "centre-c" }, gConst);
}

// --- Fiche du pays -----------------------------------------------------------
function fiche(c) {
  const P = PAYS[c], s = P ? P.s : "hors", [lib, coul] = STATUTS[s];
  const L = parties(c);
  const intro = {
    complet: tr(`Registres publics (BODACC, Sirene) lus chaque mois depuis 2015. Données à fin ${moisFr(I1.mois_definitif)}.`, `Public registers (BODACC, Sirene) read every month since 2015. Data to end ${moisFr(I1.mois_definitif)}.`),
    prepa: tr("Premier pays après la France. Un pays étend une question existante : il ne crée pas de série à part.", "First country after France. A new country extends an existing question: it does not create a separate series."),
    prix: tr("Seuls les prix détaillés à la consommation sont suivis (Eurostat, IPCH).", "Only detailed consumer prices are tracked (Eurostat, HICP)."),
    hors: tr("Pas encore couvert.", "Not covered yet."),
  }[s];
  $("eu-fiche").innerHTML = `<div class="eu-tete"><h3>${NOM[c] || c}</h3><span class="tag" style="color:${coul}">${lib}</span></div>
    <p class="eu-intro">${intro}</p>
    ${L.length ? `<ul class="eu-parties">${L.map(q => `<li class="${q[3]}">${q[1] ? `<a href="${q[1]}">${q[0]}</a>` : `<span>${q[0]}</span>`}${q[2] ? `<small>${q[2]}</small>` : ""}</li>`).join("")}</ul>` : ""}
    ${s === "complet" ? `<p class="eu-plus"><a href="#parties">${tr("Ce que couvre chaque partie", "What each part covers")} ↓</a></p>` : ""}
    ${s === "prix" ? `<p class="eu-plus">${tr("Prochain pays couvert en entier : le Royaume-Uni, en 2027.", "Next country covered in full: the United Kingdom, in 2027.")}</p>` : ""}`;
}

// --- Sélection, survol, clavier, adresse ------------------------------------
let choisi = PAYS[CQ.adresse.lire("pays")] && PAYS[CQ.adresse.lire("pays")].s !== "hors" ? CQ.adresse.lire("pays") : "FR";
function montrer(c, garder) {
  Object.values(PAYS).forEach(p => p.path.classList.toggle("actif", p.code === c));
  constellation(c); fiche(c);
  if (garder) { choisi = c; $("eu-choix").value = c; CQ.adresse.ecrire({ pays: c === "FR" ? null : c }); }
}
const ordre = Object.values(PAYS).filter(p => p.s !== "hors").sort((a, b) =>
  ["complet", "prepa", "prix"].indexOf(a.s) - ["complet", "prepa", "prix"].indexOf(b.s) || NOM[a.code].localeCompare(NOM[b.code], LOC));
$("eu-choix").innerHTML = ordre.map(p => `<option value="${p.code}">${NOM[p.code]} · ${STATUTS[p.s][0].toLowerCase()}</option>`).join("");
$("eu-choix").addEventListener("change", e => montrer(e.target.value, true));

const bulle = $("bulle");
gPays.addEventListener("pointerover", e => {
  const c = e.target.dataset && e.target.dataset.code; if (!c) return;
  const p = PAYS[c];
  if (p.s !== "hors" && e.pointerType === "mouse") montrer(c, false);
  bulle.innerHTML = `<b>${NOM[c]}</b><br>${STATUTS[p.s][0]}`; bulle.style.opacity = 1;
});
gPays.addEventListener("pointermove", e => { bulle.style.left = Math.min(e.clientX + 14, innerWidth - bulle.offsetWidth - 8) + "px"; bulle.style.top = (e.clientY - bulle.offsetHeight - 12) + "px"; });
gPays.addEventListener("pointerout", () => { bulle.style.opacity = 0; });
svg.addEventListener("pointerleave", () => montrer(choisi, false));
gPays.addEventListener("click", e => { const c = e.target.dataset && e.target.dataset.code; if (c && PAYS[c].s !== "hors") montrer(c, true); });
gPays.addEventListener("keydown", e => { const c = e.target.dataset && e.target.dataset.code; if (c && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); montrer(c, true); } });
gPays.addEventListener("focusin", e => { const c = e.target.dataset && e.target.dataset.code; if (c) montrer(c, false); });
montrer(choisi, true);

// --- Secteurs suivis ---------------------------------------------------------
const V = CQ_ENTETE.tauxVerticales(I1), moy = fr.societes.taux_12m;
const maxi = Math.max(...V.map(v => v.taux || 0));
$("verticales-liste").innerHTML = V.map(v => {
  const barre = v.taux == null ? "" : `<span class="jauge"><i style="width:${(100 * v.taux / maxi).toFixed(1)}%"></i><b style="left:${(100 * moy / maxi).toFixed(1)}%" title="${tr("ensemble des sociétés", "all companies")}"></b></span>`;
  const corps = `<span class="v-nom">${v.nom}</span><span class="v-gar">${T_(v.gar)}</span>
    <span class="v-taux">${v.taux == null ? (v.lien ? "–" : tr("Non mesuré", "Not measured")) : pc(v.taux)}</span>${barre}
    <span class="v-pied">${v.grand ? tr(`Grands secteurs NAF · ${ent(v.societes)} sociétés`, `Broad NAF sectors · ${ent(v.societes)} companies`) : tr(`${ent(v.societes)} sociétés`, `${ent(v.societes)} companies`)}</span>`;
  return v.lien ? `<a class="vertic" href="../${v.lien}">${corps}</a>` : `<div class="vertic bientot">${corps}</div>`;
}).join("");
function T_(g) { return tr(g[0], g[1]); }
$("vert-note").innerHTML = tr(`Sociétés commerciales, 12 mois à fin ${moisFr(I1.mois_definitif)}. Le trait vertical marque l'ensemble des sociétés (${pc(moy)}). Un taux n'est affiché qu'à partir de 20 défaillances. Composition de chaque secteur : <a href="../donnees-methode/#secteurs-suivis">Données et méthode</a>.`,
  `Commercial companies, 12 months to end ${moisFr(I1.mois_definitif)}. The vertical mark shows all companies (${pc(moy)}). A rate is shown only from 20 defaults. Composition of each sector: <a href="../donnees-methode/#secteurs-suivis">Data &amp; Methodology</a>.`);
})();
