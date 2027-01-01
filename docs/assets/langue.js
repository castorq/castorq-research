"use strict";
// ---------------------------------------------------------------------------
// Langue du site : français par défaut, anglais sur demande.
// À charger en PREMIER script de chaque page, puis dico_en.js, puis entete.js.
//
// - Choix : bouton FR · EN de l'en-tête, ou ?lang=en dans l'adresse (lien partageable).
//   Le choix est gardé dans le navigateur s'il le permet ; changer de langue recharge la page.
// - Textes fixes : l'anglais est écrit dans la page, attribut data-en (contenu HTML),
//   data-en-title, data-en-alt, data-en-aria-label, data-en-placeholder, data-en-content.
// - Textes écrits par les scripts : tr("français", "english").
// - Nombres : nf, ent (commun.js) suivent la langue ; pc(x, d) écrit un pourcentage
//   (« 1,65 % » en français, « 1.65% » en anglais).
// - Libellés venus des données (secteurs, contrôles, sources…) : lbl(texte) cherche
//   l'anglais dans le dictionnaire ci-dessous ; un libellé absent reste en français et le
//   test du site (outils/test_site.py) le signale.
// ---------------------------------------------------------------------------
const EN = (() => {
  const demande = new URLSearchParams(location.search).get("lang");
  let l = null;
  if (demande === "en" || demande === "fr") { l = demande; try { localStorage.setItem("cq-langue", l); } catch { /* indisponible */ } }
  if (!l) { try { l = localStorage.getItem("cq-langue"); } catch { /* indisponible */ } }
  return l === "en";
})();
const LOC = EN ? "en-GB" : "fr-FR";
const tr = (fr, en) => (EN ? en : fr);
const PCT = EN ? "%" : " %";          // à coller après un nombre déjà formaté
function pc(x, d = 2, signe = false) {
  if (x == null || Number.isNaN(x)) return "n.d.";
  const t = x.toLocaleString(LOC, { minimumFractionDigits: d, maximumFractionDigits: d });
  return (signe && x > 0 ? "+" : "") + (EN ? t + "%" : t + " %");
}
function changerLangue(l) {
  try { localStorage.setItem("cq-langue", l); } catch { /* indisponible */ }
  const u = new URL(location.href);
  if (u.searchParams.has("lang") || l === "en") u.searchParams.set("lang", l);
  if (l === "fr") u.searchParams.delete("lang");
  location.href = u.href;
}

// Applique l'anglais aux textes fixes de la page
function traduirePage() {
  document.documentElement.lang = EN ? "en" : "fr";
  if (!EN) return;
  document.querySelectorAll("[data-en]").forEach(e => {
    if (e.tagName === "META") e.setAttribute("content", e.dataset.en); else e.innerHTML = e.dataset.en;
  });
  for (const a of ["title", "alt", "aria-label", "placeholder"]) {
    const cle = "en" + a.replace(/(^|-)(\w)/g, (m, s, c) => c.toUpperCase());
    document.querySelectorAll(`[data-en-${a}]`).forEach(e => e.setAttribute(a, e.dataset[cle]));
  }
}

// ---------------------------------------------------------------------------
// Dictionnaire des libellés venus des données (français → anglais)
// ---------------------------------------------------------------------------
const DICO = {};
function lbl(x) {
  if (!EN || x == null) return x;
  const t = String(x);
  if (DICO[t] !== undefined) return DICO[t];
  const s = t.replace(/\s+/g, " ").trim();
  if (DICO[s] !== undefined) return DICO[s];
  // « dont … » : sous-secteur
  if (s.startsWith("dont ") && DICO[s.slice(5)] !== undefined) return "of which " + DICO[s.slice(5)];
  for (const [motif, f] of MOTIFS) { const m = s.match(motif); if (m) return f(m); }
  // Libellé qui a l'air français et n'a pas de traduction : relevé par outils/test_site.py
  if (/[àâçéèêëîïôûùüœ]/i.test(s) || /\b(le|la|les|des|du|et|une|sur|pour|avec|dans|entreprises|secteur)\b/i.test(s)) MANQUANTS.add(s);
  return t;
}
const MANQUANTS = new Set();
// Phrases générées avec des nombres (contrôles, etc.) : motif → traduction
const MOTIFS = [];
function ajouterDico(o) { Object.assign(DICO, o); }

// En anglais, les liens internes gardent la langue même si le navigateur n'a pas gardé le choix
document.addEventListener("click", e => {
  const a = e.target.closest && e.target.closest("a[href]");
  if (!EN || !a || a.origin !== location.origin || a.hasAttribute("download")) return;
  const u = new URL(a.href);
  if (!u.searchParams.has("lang") && !(u.pathname === location.pathname && u.hash)) { u.searchParams.set("lang", "en"); a.href = u.href; }
});
