"use strict";
// ---------------------------------------------------------------------------
// Composants communs du site : adresse partageable, badge de fraîcheur, bloc
// graphique / tableau / carte, courbes avec repères, séries de contexte.
// Tout est rangé dans l'objet CQ. À charger après commun.js.
// ---------------------------------------------------------------------------
const CQ = (() => {
  const RACINE = new URL("../", document.currentScript.src);          // dossier docs/
  const lire = f => fetch(new URL("donnees/" + f, RACINE)).then(r => { if (!r.ok) throw new Error(f); return r; });
  const texte = x => String(x).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // -------------------------------------------------------------------------
  // 1. Filtres dans l'adresse (?secteur=…&departement=…&periode=…)
  // -------------------------------------------------------------------------
  const adresse = {
    lire: cle => new URLSearchParams(location.search).get(cle),
    ecrire(valeurs) {
      const p = new URLSearchParams(location.search);
      for (const [c, v] of Object.entries(valeurs)) v === null || v === undefined || v === "" ? p.delete(c) : p.set(c, v);
      const q = p.toString();
      history.replaceState(null, "", location.pathname + (q ? "?" + q : "") + location.hash);
    },
  };
  const cleDe = nom => nom.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

  // Bouton « Copier le lien » : tout élément portant data-copier-lien
  function boutonsLien() {
    document.querySelectorAll("[data-copier-lien]").forEach(b => b.addEventListener("click", async () => {
      const initial = b.dataset.libelle || (b.dataset.libelle = b.textContent);
      try { await navigator.clipboard.writeText(location.href); b.textContent = tr("Lien copié", "Link copied"); }
      catch { b.textContent = tr("Copie refusée : utilisez la barre d'adresse", "Copy refused: use the address bar"); }
      setTimeout(() => { b.textContent = initial; }, 2500);
    }));
  }

  // -------------------------------------------------------------------------
  // 2. Fraîcheur : « Données au … · Prochaine publication : … »
  //    décalage = mois entre la dernière donnée et la publication suivante.
  //    Ces jours sont ceux des calendriers .github/workflows (vérifié par outils/test_site.py).
  // -------------------------------------------------------------------------
  const CALENDRIER = {
    indice1: { decalage: 3, de: 3, a: 3 },
    tendances: { decalage: 3, de: 15, a: 28 },
    ipch: { decalage: 2, de: 14, a: 26 },
    contexte: { jours: [8, 22] },
  };
  const jourFr = d => EN ? d.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" })
    : d.toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" }).replace(/^1 /, "1er ");
  function finDeMois(mois) { const [a, m] = mois.split("-").map(Number); return jourFr(new Date(a, m, 0)); }
  function prochaine(serie, mois) {
    const c = CALENDRIER[serie], maintenant = new Date();
    if (c.jours) {
      const dates = [0, 1].flatMap(k => c.jours.map(j => new Date(maintenant.getFullYear(), maintenant.getMonth() + k, j)));
      return { texte: jourFr(dates.find(d => d > maintenant)), retard: false };
    }
    const [a, m] = mois.split("-").map(Number), de = new Date(a, m - 1 + c.decalage, c.de), fin = new Date(a, m - 1 + c.decalage, c.a);
    if (maintenant > new Date(fin.getTime() + 3 * 864e5)) return { texte: tr(`attendue depuis le ${jourFr(fin)}`, `expected since ${jourFr(fin)}`), retard: true };
    return { texte: c.de === c.a ? jourFr(de) : tr(`entre le ${de.getDate()} et le ${jourFr(fin)}`, `between ${de.getDate()} and ${jourFr(fin)}`), retard: false };
  }
  // Une donnée trimestrielle est datée par son trimestre, pas par un jour
  const nomTrimestre = m => EN ? `Q${Math.ceil(+m.slice(5) / 3)} ${m.slice(0, 4)}` : `${Math.ceil(+m.slice(5) / 3)}${m.slice(5) === "03" ? "er" : "e"} trimestre ${m.slice(0, 4)}`;
  const dateDonnees = (mois, trimestriel) => trimestriel ? tr("du ", "for ") + nomTrimestre(mois) : tr("au ", "to ") + finDeMois(mois);
  function badge(serie, mois, trimestriel) {
    const p = prochaine(serie, mois);
    return `<span class="fraicheur${p.retard ? " retard" : ""}"><b>${tr("Données", "Data")} ${dateDonnees(mois, trimestriel)}</b><span>${serie === "contexte" ? tr("Prochaine vérification", "Next check") : tr("Prochaine publication", "Next release")}${tr(" : ", ": ")}${p.texte}</span></span>`;
  }

  // -------------------------------------------------------------------------
  // 3. Chronologie des événements (donnees/evenements.csv, tenu à la main)
  // -------------------------------------------------------------------------
  let evenements = [];
  const chronologie = lire("evenements.csv").then(r => r.text()).then(t => {
    evenements = t.trim().split(/\r?\n/).slice(1).map(l => l.split(";"))
      .filter(c => c.length === 4 && /^\d{4}-\d{2}-\d{2}$/.test(c[0]) && /^https:\/\//.test(c[3]))
      .map(([date, categorie, phrase, lien]) => ({ date, categorie, phrase, lien: lien.trim() }))
      .sort((a, b) => a.date.localeCompare(b.date));
    redessinerCourbes();
    return evenements;
  }).catch(() => []);
  const dateFr = d => { const [a, m, j] = d.split("-").map(Number); return jourFr(new Date(a, m - 1, j)); };
  const htmlEvenement = e => `<span class="ev-date">${dateFr(e.date)}</span> <span class="statut">${texte(lbl(e.categorie))}</span> ${texte(lbl(e.phrase))} <a href="${texte(e.lien)}">${tr("Source officielle", "Official source")}</a>`;

  // -------------------------------------------------------------------------
  // 4. Courbes : période commune à la page, valeurs au survol, repères numérotés
  //    o = { mois, series: [{nom, couleur, valeurs, tirets}], format, trimestriel, zero, fin, bande, hauteur }
  // -------------------------------------------------------------------------
  const PERIODES = EN ? [["3 months", 3], ["6 months", 6], ["1 year", 12], ["2 years", 24], ["5 years", 60], ["10 years", 120]]
    : [["3 mois", 3], ["6 mois", 6], ["1 an", 12], ["2 ans", 24], ["5 ans", 60], ["10 ans", 120]];
  const rang = m => { const [a, n] = m.split("-").map(Number); return a * 12 + n - 1; };
  const moisDe = r => `${Math.floor(r / 12)}-${String(r % 12 + 1).padStart(2, "0")}`;
  const dansAdresse = +adresse.lire("periode");
  let periode = PERIODES.some(p => p[1] === dansAdresse) ? dansAdresse : null;
  const courbes = new Map();
  function redessinerCourbes() {
    for (const [z, f] of courbes) z.isConnected ? f() : courbes.delete(z);
  }
  let largeurVue = window.innerWidth;
  window.addEventListener("resize", () => { if (window.innerWidth !== largeurVue) { largeurVue = window.innerWidth; redessinerCourbes(); } });

  function courbe(zone, o) {
    const format = o.format || (v => pc(v, 1)), defaut = o.periode || 60;
    const nomMois = m => o.trimestriel ? nomTrimestre(m) : moisFr(m);
    zone.innerHTML = `<div class="periodes" role="group" aria-label="${tr("Période", "Period")}">${PERIODES.map(([l, n]) => `<button type="button" data-n="${n}">${l}</button>`).join("")}</div>
      <div class="graphe-t"></div><div class="legende-mini">${o.series.map(s =>
        `<span data-legende="${s.couleur}"><i class="${s.tirets ? "tirets" : ""}" style="border-color:${s.couleur}"></i>${s.nom}</span>`).join("")}</div>
      ${o.sousGraphe || ""}<details class="liste-evenements" hidden><summary></summary><ol></ol></details>`;
    const zoneG = zone.querySelector(".graphe-t");
    zone.querySelectorAll(".periodes button").forEach(b => b.addEventListener("click", () => {
      periode = +b.dataset.n; adresse.ecrire({ periode }); redessinerCourbes();
    }));
    const dessiner = () => {
      if (!zoneG.clientWidth) return;                                  // onglet caché : dessiné à son ouverture
      const n = periode || defaut;
      zone.querySelectorAll(".periodes button").forEach(b => b.setAttribute("aria-pressed", +b.dataset.n === n));
      const fin = rang(o.fin || o.mois[o.mois.length - 1]), debut = Math.max(rang(o.mois[0]), fin - n);
      const points = o.mois.map((m, i) => ({ m, i, r: rang(m) })).filter(p => p.r >= debut && p.r <= fin);
      const L = Math.max(280, zoneG.clientWidth), H = o.hauteur || 280, d = 12, bas = o.bande ? 40 : 26;
      const tous = o.series.flatMap(s => points.map(p => s.valeurs[p.i])).filter(v => v != null);
      zoneG.innerHTML = "";
      if (!tous.length) { zoneG.innerHTML = `<p class="aide">${tr("Aucune donnée sur cette période.", "No data for this period.")}</p>`; return; }
      let min = Math.min(...tous), max = Math.max(...tous);
      if (o.zero !== false) { min = Math.min(0, min); max = Math.max(0, max); }
      const marge = (max - min || 1) * 0.08; max += marge; if (min < 0 || o.zero === false) min -= marge;
      const brut = (max - min) / 5, p10 = 10 ** Math.floor(Math.log10(brut)), pas = [1, 2, 5, 10].map(k => k * p10).find(k => k >= brut);
      const axe = o.axe || format, g = 14 + 7 * Math.max(...[min, max].map(v => axe(Math.round(v / pas) * pas).length));
      // Repères de la période, numérotés ; deux rangées quand ils se suivent de près
      const ev = evenements.filter(e => rang(e.date.slice(0, 7)) >= debut && rang(e.date.slice(0, 7)) <= fin);
      const h0 = ev.length ? 48 : 14;
      const X = r => g + (L - g - d) * (r - debut) / Math.max(1, fin - debut), Y = v => h0 + (H - h0 - bas) * (1 - (v - min) / (max - min));
      const svg = el("svg", { viewBox: `0 0 ${L} ${H}`, width: "100%", height: H, role: "img", "aria-label": o.series.map(s => s.nom).join(", ") }, zoneG);
      for (let v = Math.ceil(min / pas) * pas; v <= max; v += pas) {
        el("line", { x1: g, x2: L - d, y1: Y(v), y2: Y(v), stroke: Math.abs(v) < 1e-9 ? "#cfd6df" : "#eef1f5" }, svg);
        el("text", { x: g - 6, y: Y(v) + 4, "text-anchor": "end" }, svg).textContent = axe(Math.abs(v) < 1e-9 ? 0 : v);
      }
      const duree = fin - debut, pasX = duree <= 6 ? 1 : duree <= 12 ? 3 : duree <= 24 ? 6 : 12 * Math.ceil(duree / 12 / (L < 480 ? 5 : 11));
      for (let r = debut; r <= fin; r++) if (duree <= 24 ? (fin - r) % pasX === 0 : r % 12 === 0 && (Math.floor(fin / 12) * 12 - r) % pasX === 0)
        el("text", { x: X(r), y: H - 6, "text-anchor": r === fin ? "end" : r === debut ? "start" : "middle" }, svg).textContent = duree <= 24 ? moisCourt(moisDe(r)) : Math.floor(r / 12);
      if (o.bande) {
        const lb = (L - g - d) / Math.max(1, duree);
        points.forEach(p => { const e = o.bande.valeurs[p.i]; if (e) el("rect", { x: Math.max(g, X(p.r) - lb / 2), y: H - bas + 6, width: lb + 0.5, height: 8, fill: o.bande.couleurs[e] }, svg); });
      }
      ev.forEach((e, k) => el("line", { x1: X(rang(e.date.slice(0, 7))), x2: X(rang(e.date.slice(0, 7))), y1: 22, y2: H - bas, stroke: "#8a94a3", "stroke-dasharray": "2 3" }, svg));
      o.series.forEach(s => {
        let t = "", stylo = false, seuls = [];
        points.forEach((p, k) => { const v = s.valeurs[p.i];
          if (v == null) { stylo = false; return; }
          t += `${stylo ? "L" : "M"}${X(p.r).toFixed(1)},${Y(v).toFixed(1)}`; stylo = true; if (points.length < 4) seuls.push([X(p.r), Y(v)]); });
        el("path", { d: t, fill: "none", stroke: s.couleur, "stroke-width": s.tirets ? 1.7 : 2.2, "stroke-linejoin": "round", ...(s.tirets ? { "stroke-dasharray": "5 4" } : {}) }, svg);
        seuls.forEach(([cx, cy]) => el("circle", { cx, cy, r: 3, fill: s.couleur }, svg));
      });
      const curseur = el("line", { y1: h0, y2: H - bas, stroke: "#525B66", visibility: "hidden" }, svg);
      const ronds = o.series.map(s => el("circle", { r: 4, fill: s.couleur, stroke: "#fff", "stroke-width": 1.5, visibility: "hidden" }, svg));
      const cible = el("rect", { x: g, y: h0, width: L - g - d, height: H - h0, fill: "transparent" }, svg);
      const suivre = evt => {
        const t = evt.touches ? evt.touches[0] : evt, b = svg.getBoundingClientRect(), r = debut + ((t.clientX - b.left) * L / b.width - g) / (L - g - d) * duree;
        const p = points.reduce((m, q) => Math.abs(q.r - r) < Math.abs(m.r - r) ? q : m);
        curseur.setAttribute("x1", X(p.r)); curseur.setAttribute("x2", X(p.r)); curseur.setAttribute("visibility", "visible");
        ronds.forEach((c, k) => { const v = o.series[k].valeurs[p.i]; c.setAttribute("visibility", v == null ? "hidden" : "visible");
          if (v != null) { c.setAttribute("cx", X(p.r)); c.setAttribute("cy", Y(v)); } });
        montrer(`<b>${nomMois(p.m)}</b><br>` + o.series.map(s => `${s.nom}${tr(" : ", ": ")}${s.valeurs[p.i] == null ? tr("n.d.", "n/a") : format(s.valeurs[p.i])}`).join("<br>")
          + (o.bande && o.bande.valeurs[p.i] ? `<br>${tr("État : ", "State: ")}${lbl(o.bande.noms[o.bande.valeurs[p.i]])}` : ""), t);
      };
      const quitter = () => { cacher(); [curseur, ...ronds].forEach(x => x.setAttribute("visibility", "hidden")); };
      cible.addEventListener("mousemove", suivre); cible.addEventListener("mouseleave", quitter);
      cible.addEventListener("touchstart", suivre, { passive: true }); cible.addEventListener("touchmove", suivre, { passive: true }); cible.addEventListener("touchend", quitter);
      let xAvant = -99, rangee = 0;
      ev.forEach((e, k) => {
        const x = Math.max(g + 9, Math.min(L - d - 9, X(rang(e.date.slice(0, 7))))); rangee = x - xAvant < 20 ? 1 - rangee : 0; xAvant = x;
        const gr = el("g", { class: "repere-ev", style: "cursor:help" }, svg);
        el("circle", { cx: x, cy: 11 + rangee * 20, r: 9, fill: "#fff", stroke: "#5f6b7a" }, gr);
        el("text", { x, y: 15 + rangee * 20, "text-anchor": "middle", "font-size": 11 }, gr).textContent = k + 1;
        const voir = evt => montrer(`<b>${dateFr(e.date)}</b> · ${texte(lbl(e.categorie))}<br>${texte(lbl(e.phrase))}`, evt.touches ? evt.touches[0] : evt);
        gr.addEventListener("mousemove", voir); gr.addEventListener("mouseleave", cacher); gr.addEventListener("touchstart", voir, { passive: true }); gr.addEventListener("touchend", cacher);
      });
      const liste = zone.querySelector(".liste-evenements"); liste.hidden = !ev.length;
      liste.querySelector("summary").textContent = tr(`Événements repérés sur le graphique (${ev.length})`, `Events marked on the chart (${ev.length})`);
      liste.querySelector("ol").innerHTML = ev.map(e => `<li>${htmlEvenement(e)}</li>`).join("");
    };
    courbes.set(zone, dessiner); dessiner();
  }

  // -------------------------------------------------------------------------
  // 5. Carte des départements (fond IGN) : { valeurs: {code: {v, html, note}}, etiquette, actif, choisir, survoler }
  // -------------------------------------------------------------------------
  let fond = null;
  const chargerFond = () => fond || (fond = fetch(new URL("assets/departements.json", RACINE)).then(r => r.json()));
  const TEINTES = ["var(--c1)", "var(--c2)", "var(--c3)", "var(--c4)", "var(--c5)"];
  let numeroMotif = 0;
  function carte(zone, c) {
    chargerFond().then(geo => {
      const motif = "hachures" + (++numeroMotif);
      zone.innerHTML = "";
      const svg = el("svg", { viewBox: `0 0 ${geo.largeur} ${geo.hauteur}`, class: "carte", role: "img", "aria-label": c.titre }, zone);
      const p0 = el("pattern", { id: motif, width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" }, el("defs", {}, svg));
      el("rect", { width: 6, height: 6, fill: "#f5f7fa" }, p0); el("line", { x1: 0, y1: 0, x2: 0, y2: 6, stroke: "#8a94a3", "stroke-width": 2 }, p0);
      for (const e of geo.encarts || []) {
        el("rect", { x: e.x - 4, y: e.y, width: e.largeur + 8, height: e.hauteur, rx: 4, fill: "none", stroke: "#e4e8ee" }, svg);
        el("text", { x: e.x + e.largeur / 2, y: e.y + e.hauteur - 4, "text-anchor": "middle", style: "font-size:9px" }, svg).textContent = e.nom;
      }
      // Cinq classes de même effectif (quintiles) quand il y a assez de départements
      const v = Object.values(c.valeurs).filter(x => x.v != null && !x.note).map(x => x.v).sort((a, b) => a - b);
      const nb = Math.min(5, Math.max(1, Math.floor(v.length / 3))), seuils = [...Array(nb - 1).keys()].map(i => v[Math.floor((i + 1) / nb * (v.length - 1))]);
      const teinte = nb === 1 ? [TEINTES[2]] : [...Array(nb).keys()].map(i => TEINTES[Math.round(i * 4 / (nb - 1))]);
      const classe = x => { let i = 0; while (i < seuils.length && x > seuils[i]) i++; return i; };
      for (const dep of geo.departements) {
        const x = c.valeurs[dep.code], ok = x && x.v != null;
        const p = el("path", { d: dep.d, fill: !ok ? "#eef1f5" : x.note ? `url(#${motif})` : teinte[classe(x.v)] }, svg);
        p.dataset.code = dep.code; if (dep.code === c.actif) p.classList.add("actif");
        p.addEventListener("mousemove", evt => { montrer(`<b>${dep.nom} (${dep.code})</b><br>${ok ? x.html : c.absent || tr("Pas de données", "No data")}`, evt); if (c.survoler) c.survoler(dep.code); });
        p.addEventListener("mouseleave", () => { cacher(); if (c.survoler) c.survoler(null); });
        if (c.choisir) p.addEventListener("click", () => c.choisir(dep.code)); else p.style.cursor = "default";
      }
      const bornes = v.length ? [v[0], ...seuils, v[v.length - 1]] : [];
      zone.insertAdjacentHTML("beforeend", `<div class="legende">${v.length ? teinte.map((t, i) => `<span data-legende="${t}"><i style="background:${t}"></i>${c.etiquette(bornes[i])} – ${c.etiquette(bornes[i + 1])}</span>`).join("") : ""}` +
        (Object.values(c.valeurs).some(x => x.note) ? `<span><i style="background:repeating-linear-gradient(45deg,#8a94a3 0 2px,#f5f7fa 2px 5px)"></i>${tr("couverture incertaine", "uncertain coverage")}</span>` : "") +
        `<span data-legende="#eef1f5"><i style="background:#eef1f5"></i>${c.absent || tr("pas de données", "no data")}</span></div>`);
    }).catch(() => { zone.innerHTML = `<p class="aide">${tr("Le fond de carte n'a pas pu être chargé.", "The base map could not be loaded.")}</p>`; });
  }

  // -------------------------------------------------------------------------
  // 6. Bloc à trois vues, avec source et téléchargements
  //    o = { titre, serie, mois, source, liens, vue, graphique: zone => …, carte, colonnes: [{t, v, d, u}], lignes }
  // -------------------------------------------------------------------------
  const blocs = new WeakMap();
  function bloc(zone, o) {
    let b = blocs.get(zone);
    if (!b) {
      b = { vue: o.vue || "graphique", tri: null, sens: 1 }; blocs.set(zone, b);
      zone.classList.remove("graphique"); zone.classList.add("bloc-vues");
      zone.innerHTML = `<div class="bloc-barre"><div class="bascule vues" role="group" aria-label="${tr("Affichage", "View")}"></div>
        <div class="bloc-actions"><button type="button" data-f="csv">CSV</button><button type="button" data-f="png">PNG</button></div></div>
        <div class="bloc-zone"></div><div class="bloc-pied"></div>`;
      zone.querySelector(".vues").addEventListener("click", e => { if (e.target.dataset.vue) { b.vue = e.target.dataset.vue; afficherBloc(zone); } });
      zone.querySelector("[data-f=csv]").addEventListener("click", () => exporterCsv(b.o));
      zone.querySelector("[data-f=png]").addEventListener("click", () => exporterPng(zone, b.o));
    }
    b.o = o; afficherBloc(zone);
  }
  function afficherBloc(zone) {
    const b = blocs.get(zone), o = b.o, vues = [["graphique", tr("Graphique", "Chart")], ["tableau", tr("Tableau", "Table")], ["carte", tr("Carte", "Map")]].filter(([v]) => v === "tableau" || o[v]);
    if (!vues.some(([v]) => v === b.vue)) b.vue = vues[0][0];
    zone.querySelector(".vues").innerHTML = vues.map(([v, t]) => `<button type="button" data-vue="${v}" aria-pressed="${v === b.vue}">${t}</button>`).join("");
    zone.querySelector("[data-f=png]").disabled = b.vue === "tableau";
    zone.querySelector("[data-f=png]").title = b.vue === "tableau" ? tr("Disponible pour le graphique et la carte", "Available for the chart and the map") : "";
    zone.querySelector(".bloc-pied").innerHTML = `${tr("Source : ", "Source: ")}${o.liens || texte(o.source)}${o.mois ? ` · ${tr("données", "data")} ${dateDonnees(o.mois, o.trimestriel)}` : ""}`;
    const z = document.createElement("div"); z.className = b.vue === "tableau" ? "tableau-defile" : "graphique";
    zone.querySelector(".bloc-zone").replaceChildren(z);
    if (b.vue === "carte") carte(z, o.carte); else if (b.vue === "graphique") o.graphique(z); else tableau(z, b);
  }
  // Unité : « 1,6 % » en français, « 1.6% » en anglais
  const UNITES_EN = { " %": "%", " €": " EUR", " jours": " days" };
  const unite = u => (EN && UNITES_EN[u] !== undefined ? UNITES_EN[u] : u || "");
  const affiche = (c, l) => { const v = c.v(l); return v == null ? tr("n.d.", "n/a") : typeof v === "number" ? (c.d === undefined ? String(v) : nf(v, c.d)) + unite(c.u) : texte(v); };
  function tableau(z, b) {
    const { colonnes, lignes, titre } = b.o, tri = b.tri === null ? null : colonnes[b.tri];
    const ordre = tri ? [...lignes].sort((x, y) => { const a = tri.v(x), c = tri.v(y);
      return a == null ? 1 : c == null ? -1 : (typeof a === "number" ? a - c : String(a).localeCompare(String(c), LOC)) * b.sens; }) : lignes;
    const num = c => lignes.some(l => typeof c.v(l) === "number") && c.d !== undefined ? ' class="n"' : "";
    z.innerHTML = `<table><caption class="hors-ecran">${texte(titre)}</caption><thead><tr>${colonnes.map((c, i) =>
      `<th${num(c)}${b.tri === i ? ` aria-sort="${b.sens > 0 ? "ascending" : "descending"}"` : ""}><button type="button" data-i="${i}">${c.t}${b.tri === i ? (b.sens > 0 ? " ▲" : " ▼") : ""}</button></th>`).join("")}</tr></thead><tbody>${
      ordre.map(l => `<tr${l.actif ? ' class="actif"' : ""}>${colonnes.map(c => `<td${num(c)}>${affiche(c, l)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
    z.querySelectorAll("th button").forEach(t => t.addEventListener("click", () => {
      const i = +t.dataset.i; b.sens = b.tri === i ? -b.sens : typeof colonnes[i].v(lignes[0]) === "number" ? -1 : 1; b.tri = i; tableau(z, b);
    }));
  }

  function enregistrer(contenu, nom) {
    const a = document.createElement("a"); a.href = URL.createObjectURL(contenu); a.download = nom;
    document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  }
  const nomFichier = (o, ext) => `castorq_${cleDe(o.titre)}${o.mois ? "_" + o.mois : ""}.${ext}`;
  // CSV lisible par Excel : en français point-virgule et virgule décimale ; en anglais virgule et point décimal.
  // Source en dernière colonne.
  function exporterCsv(o) {
    const sep = EN ? "," : ";";
    const cellule = v => { const t = v == null ? "" : typeof v === "number" ? (EN ? String(v) : String(v).replace(".", ",")) : String(v); return /[;,"\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t; };
    const lignes = [[...o.colonnes.map(c => c.t.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim() + (c.u ? ` (${unite(c.u).trim()})` : "")), "Source"],
      ...o.lignes.map(l => [...o.colonnes.map(c => c.v(l)), o.source])];
    enregistrer(new Blob(["\ufeff" + lignes.map(l => l.map(cellule).join(sep)).join("\r\n")], { type: "text/csv;charset=utf-8" }), nomFichier(o, "csv"));
  }
  // PNG : le dessin affiché, avec son titre, sa légende et sa source
  function exporterPng(zone, o) {
    const svg = zone.querySelector(".bloc-zone svg"); if (!svg) return;
    const copie = svg.cloneNode(true), avant = [svg, ...svg.querySelectorAll("*")], apres = [copie, ...copie.querySelectorAll("*")];
    avant.forEach((e, i) => { const s = getComputedStyle(e);
      apres[i].setAttribute("style", ["fill", "stroke", "stroke-width", "stroke-dasharray", "font-size", "font-weight", "opacity", "visibility"].map(p => `${p}:${s.getPropertyValue(p)}`).join(";") + ";font-family:Helvetica,Arial,sans-serif"); });
    const [, , vl, vh] = svg.getAttribute("viewBox").split(/\s+/).map(Number), L = 1200, m = 50, H = Math.round((L - 2 * m) * vh / vl);
    copie.setAttribute("width", L - 2 * m); copie.setAttribute("height", H); copie.setAttribute("xmlns", SVG);
    const legende = [...zone.querySelectorAll(".bloc-zone [data-legende]")].map(e => [e.dataset.legende, e.textContent.trim()]);
    const image = new Image(), toile = document.createElement("canvas"), t = toile.getContext("2d"), mesure = (txt, police) => { t.font = police; return t.measureText(txt).width; };
    const couper = (txt, police, large) => txt.split(" ").reduce((l, mot) => { const essai = l[l.length - 1] + (l[l.length - 1] ? " " : "") + mot;
      if (mesure(essai, police) > large && l[l.length - 1]) l.push(mot); else l[l.length - 1] = essai; return l; }, [""]);
    const F = "Helvetica,Arial,sans-serif", titres = couper(o.titre, `bold 30px ${F}`, L - 2 * m);
    // Événements numérotés sur le dessin : leur liste accompagne l'image
    const ev = [...zone.querySelectorAll(".bloc-zone .liste-evenements li")].flatMap((l, i) => { const c = l.cloneNode(true); c.querySelector("a").remove(); c.querySelector(".statut").remove();
      return couper(`${i + 1}. ${c.textContent.trim().replace(/\s+/g, " ")}`, `16px ${F}`, L - 2 * m); });
    const pied = couper(`${tr("Source : ", "Source: ")}${o.source}${o.mois ? ` · ${tr("données", "data")} ${dateDonnees(o.mois, o.trimestriel)}` : ""} · CastorQ Research`, `18px ${F}`, L - 2 * m);
    let x = m, rangs = legende.length ? 1 : 0; const places = legende.map(([c, n]) => { const w = 36 + mesure(n, `18px ${F}`) + 24; if (x + w > L - m && x > m) { x = m; rangs++; } const p = [c, n, x, rangs]; x += w; return p; });
    const yDessin = m + titres.length * 38 + 14, yLegende = yDessin + H + 34;
    toile.width = L; toile.height = yLegende + rangs * 28 + (ev.length ? ev.length * 22 + 14 : 0) + pied.length * 26 + m - 10;
    image.onload = () => {
      t.fillStyle = "#fff"; t.fillRect(0, 0, toile.width, toile.height); t.fillStyle = "#1f2933"; t.font = `bold 30px ${F}`;
      titres.forEach((l, i) => t.fillText(l, m, m + 26 + i * 38));
      t.drawImage(image, m, yDessin, L - 2 * m, H); t.font = `18px ${F}`;
      const sonde = document.createElement("i"); document.body.appendChild(sonde);
      places.forEach(([c, n, px, r]) => { sonde.style.color = c; t.fillStyle = getComputedStyle(sonde).color; t.fillRect(px, yLegende + (r - 1) * 28 - 14, 24, 14); t.fillStyle = "#5f6b7a"; t.fillText(n, px + 32, yLegende + (r - 1) * 28); });
      sonde.remove(); t.fillStyle = "#5f6b7a"; const yEv = yLegende + rangs * 28 + 8, yPied = yEv + (ev.length ? ev.length * 22 + 14 : 0) + 4;
      t.font = `16px ${F}`; ev.forEach((l, i) => t.fillText(l, m, yEv + i * 22));
      t.font = `18px ${F}`; pied.forEach((l, i) => t.fillText(l, m, yPied + i * 26));
      toile.toBlob(f => enregistrer(f, nomFichier(o, "png")), "image/png");
    };
    image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(new XMLSerializer().serializeToString(copie));
  }

  // Raccourci : une courbe avec ses trois vues possibles (tableau tiré des séries)
  function blocCourbe(zone, o) {
    const dernier = o.mois.filter((m, i) => o.series.some(s => s.valeurs[i] != null)).pop();
    bloc(zone, { ...o, mois: dernier, graphique: z => courbe(z, o),
      lignes: o.mois.map((m, i) => ({ m, i })).reverse(),
      colonnes: [{ t: o.trimestriel ? tr("Trimestre", "Quarter") : tr("Mois", "Month"), v: l => o.trimestriel ? `${l.m.slice(0, 4)}-${tr("T", "Q")}${+l.m.slice(5) / 3}` : l.m }, ...o.series.map(s => ({ t: s.nom, v: l => s.valeurs[l.i], d: o.decimales === undefined ? 1 : o.decimales, u: o.unite === undefined ? " %" : o.unite }))] });
  }

  // -------------------------------------------------------------------------
  // 7. Séries de contexte : toujours dans un .bloc-externe, à côté d'une série CastorQ
  // -------------------------------------------------------------------------
  const TONS = ["#6b5b45", "#b08a4f", "#8a94a3"];
  let contexte = null;
  // Les séries sous ODbL (Urssaf) sont publiées dans leur propre fichier : réunies ici, à l'affichage seulement
  const chargerContexte = () => contexte || (contexte = Promise.all([lire("contexte.json").then(r => r.json()),
    lire("contexte_urssaf.json").then(r => r.json()).catch(() => ({ series: {} }))])
    .then(([d, u]) => ({ ...d, series: { ...d.series, ...u.series } })));
  function blocContexte(zone, codes, o) {
    return chargerContexte().then(d => {
      const S = codes.filter(c => d.series[c]).map(c => d.series[c]);
      if (!S.length) { zone.closest(".bloc-externe").hidden = true; return; }
      const mois = [...new Set(S.flatMap(s => s.mois))].sort(), dernier = S.map(s => s.mois[s.mois.length - 1]).sort()[0];
      const unique = l => [...new Map(l.map(x => [x[0], x])).values()];
      blocCourbe(zone, { mois, ...o, trimestriel: S.every(s => s.frequence === "T"),
        series: S.map((s, i) => { const v = new Map(s.mois.map((m, k) => [m, s.valeurs[k]])); return { nom: lbl(s.nom), couleur: TONS[i], tirets: i === 1, valeurs: mois.map(m => v.has(m) ? v.get(m) : null) }; }),
        source: unique(S.map(s => [lbl(s.producteur)])).map(x => x[0]).join(" ; "),
        liens: S.map(s => `<a href="${s.page}">${lbl(s.producteur)}, ${s.code}</a>`).filter((x, i, l) => l.indexOf(x) === i).join(", ") +
          tr(" · Licence : ", " · Licence: ") + unique(S.map(s => [s.lien_licence, s.licence])).map(([l, n]) => `<a href="${l}">${lbl(n)}</a>`).join(", ") + tr(" · séries reprises sans modification", " · series reproduced without modification") });
      const b = zone.closest(".bloc-externe").querySelector(".place-badge"); if (b) b.innerHTML = badge("contexte", dernier, S.every(s => s.frequence === "T"));
    }).catch(() => { zone.closest(".bloc-externe").hidden = true; });
  }

  // Onglets de la rubrique Marchés : l'onglet ouvert est amené à l'écran sur téléphone
  document.querySelectorAll(".themes").forEach(t => { const a = t.querySelector('[aria-current="page"]'); if (a) t.scrollLeft = a.offsetLeft - t.offsetLeft - 20; });
  boutonsLien();
  return { adresse, cleDe, badge, prochaine, chronologie, htmlEvenement, courbe, redessinerCourbes, bloc, blocCourbe, blocContexte, chargerContexte, exporterCsv, finDeMois };
})();
