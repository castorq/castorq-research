"use strict";
// ---------------------------------------------------------------------------
// Fonctions communes aux pages du site : dates, nombres, infobulle, barres.
// La page doit contenir <div class="bulle" id="bulle"> avant ce script.
// ---------------------------------------------------------------------------
// Noms de mois et format des nombres selon la langue (EN et LOC viennent de langue.js)
const MOIS = EN ? ["January","February","March","April","May","June","July","August","September","October","November","December"]
  : ["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"];
const moisFr = m => { const [a, n] = m.split("-"); return `${MOIS[+n - 1]} ${a}`; };
const ABR = EN ? ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
  : ["janv.","févr.","mars","avr.","mai","juin","juil.","août","sept.","oct.","nov.","déc."];
const moisCourt = m => { const [a, n] = m.split("-"); return `${ABR[+n - 1]} ${a.slice(2)}`; };
const nf = (x, d = 2) => x == null ? "–" : x.toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d });
const ent = x => x == null ? "–" : x.toLocaleString(LOC);
const SVG = "http://www.w3.org/2000/svg";
function el(nom, attrs = {}, parent) {
  const e = document.createElementNS(SVG, nom);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.appendChild(e);
  return e;
}

// Infobulle
const bulle = document.getElementById("bulle");
function montrer(html, ev) {
  bulle.innerHTML = html; bulle.style.opacity = 1;
  const x = Math.min(ev.clientX + 14, window.innerWidth - bulle.offsetWidth - 10);
  const y = Math.min(ev.clientY + 14, window.innerHeight - bulle.offsetHeight - 10);
  bulle.style.left = x + "px"; bulle.style.top = y + "px";
}
function cacher() { bulle.style.opacity = 0; }

// Graduations rondes : un pas de 1, 2 ou 5 × 10^n, 4 à 6 graduations
function graduations(maxBrut) {
  const brut = maxBrut / 4, p = Math.pow(10, Math.floor(Math.log10(brut)));
  const pasAxe = [1, 2, 2.5, 5, 10].map(m => m * p).find(x => x >= brut);
  const max = Math.ceil(maxBrut / pasAxe - 1e-9) * pasAxe;
  const liste = []; for (let v = 0; v <= max + 1e-9; v += pasAxe) liste.push(+v.toFixed(10));
  return { max, liste, decimales: Math.max(0, -Math.floor(Math.log10(pasAxe) + 1e-9)) };
}

// ---------------------------------------------------------------------------
// Barres horizontales (grands secteurs et zoom)
// ---------------------------------------------------------------------------
function barres(zone, lignes, { valeur, etiquette, bulleHtml, reference, clic, actif }) {
  zone.innerHTML = "";
  const L = 900, pas = 30, haut = 44, g = 300, d = 80, H = haut + lignes.length * pas + 10;
  const svg = el("svg", { viewBox: `0 0 ${L} ${H}`, role: "img" }, zone);
  const axe = graduations(Math.max(reference ? reference.valeur : 0, ...lignes.map(valeur)) * 1.04);
  const max = axe.max, X = v => g + (L - g - d) * v / max;
  for (const v of axe.liste) {
    el("line", { x1: X(v), x2: X(v), y1: haut - 6, y2: H - 6, stroke: "#eef1f5" }, svg);
    el("text", { x: X(v), y: haut - 12, "text-anchor": "middle" }, svg).textContent = etiquette(v, axe.decimales);
  }
  lignes.forEach((s, i) => {
    const y = haut + i * pas, detail = s.niveau === "detail", v = valeur(s);
    const groupe = el("g", { ...(s.ouvrable ? { class: "ouvrable" } : {}), ...(actif && !actif(s) ? { opacity: 0.35 } : {}) }, svg);
    el("text", { x: g - 10, y: y + pas / 2 + 4, "text-anchor": "end", class: "lib" + (detail ? " detail" : "") }, groupe)
      .textContent = (s.ouvrable ? (s.ouvert ? "▾ " : "▸ ") : "") + s.nom;
    el("rect", { x: g, y: y + (detail ? 9 : 6), width: Math.max(2, X(v) - g), height: detail ? pas - 18 : pas - 12, rx: 3,
      fill: detail ? "var(--accent-clair)" : "var(--accent)" }, groupe);
    el("text", { x: X(v) + 6, y: y + pas / 2 + 4, class: "val" }, groupe).textContent = etiquette(v);
    const cible = el("rect", { x: 0, y, width: L, height: pas, fill: "transparent" }, groupe);
    cible.addEventListener("mousemove", ev => montrer(bulleHtml(s), ev));
    cible.addEventListener("mouseleave", cacher);
    if (s.ouvrable) cible.addEventListener("click", () => { cacher(); clic(s); });
  });
  if (reference) {
    el("line", { x1: X(reference.valeur), x2: X(reference.valeur), y1: haut - 6, y2: H - 6,
      stroke: "var(--reference)", "stroke-width": 1.5, "stroke-dasharray": "5 4" }, svg);
    el("text", { x: X(reference.valeur) + 4, y: haut - 26, class: "val" }, svg).textContent = reference.texte;
  }
}

