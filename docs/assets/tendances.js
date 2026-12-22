// Page Marchés › Financement : tendances sectorielles (données donnees/tendances.json)
// Un constat, pas une prévision : l'état dit ce qui se passe, pas ce qui va se passer.
"use strict";
(function () {
  // Adresse des données, calculée à partir de celle de ce script : la page peut changer de dossier
  const DONNEES = new URL("../donnees/tendances.json", document.currentScript.src);
  const MOIS = ["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"];
  const MOIS_COURT = ["janv.","févr.","mars","avr.","mai","juin","juil.","août","sept.","oct.","nov.","déc."];
  const COULEURS = { expansion_financee: "#0052CC", expansion_peu_financee: "#FF8B00", expansion: "#7aa7e6",
                     stable: "#dfe3ea", tension: "#5e6c84" };
  const PERIODES = [["6m", 6], ["1a", 12], ["2a", 24], ["5a", 60], ["10a", 120]];
  let T = null, periode = 24;   // 2 ans par défaut : le rebond mécanique de 2021 écrase l'échelle sur 5 ans
  const $ = id => document.getElementById(id);
  const nb = x => { if (x === null || x === undefined) return "n.d."; if (Math.abs(x) < 0.05) x = 0;
    return (x > 0 ? "+" : "") + x.toLocaleString("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }); };
  const pct = x => x === null || x === undefined ? '<span class="nd">n.d.</span>' : nb(x) + " %";
  const moisTexte = m => { const [a, n] = m.split("-"); return `${MOIS[+n - 1]} ${a}`; };
  const moisCourt = m => { const [a, n] = m.split("-"); return `${MOIS_COURT[+n - 1]} ${a}`; };
  const legendeEtats = () => '<div class="legende-etats">' + Object.keys(COULEURS)
    .filter(e => e !== "expansion" || T.secteurs.some(x => x.hist.etat.includes("expansion")))
    .map(e => pastille(e)).join("") + "</div>";
  const conc = x => x === null || x === undefined ? '<span class="nd">n.d.</span>' : "×" + x.toFixed(1).replace(".", ",");
  const etiquettes = l => (l || []).map(c => `<span class="constat">${T.constats[c]}</span>`).join(" ");
  const pastille = e => e ? `<span class="pastille-etat" style="--c:${COULEURS[e]}">${T.etats[e]}</span>` : '<span class="nd">n.d.</span>';

  // Graphique : choix de période, valeurs au survol
  function graphe(conteneur, series, hauteur = 300) {
    conteneur.innerHTML = `<div class="periodes">${PERIODES.map(([l, n]) =>
      `<button type="button" data-n="${n}" aria-pressed="${n === periode}">${l}</button>`).join("")}</div>
      <div class="graphe-t"></div><div class="legende-mini">${series.map(s =>
      `<i class="${s.tirets ? "tirets" : ""}" style="border-color:${s.couleur}"></i>${s.nom}`).join("")}</div>
      <div class="legende-bande"><span>Bande sous le graphique : état du secteur chaque mois</span>${legendeEtats()}</div>`;
    const zoneG = conteneur.querySelector(".graphe-t");
    const dessiner = n => {
      const total = T.mois_liste.length, debut = Math.max(0, total - n);
      const mois = T.mois_liste.slice(debut), S = series.map(s => ({ ...s, v: s.valeurs.slice(debut) }));
      const etats = T._etats.slice(debut);
      const largeur = Math.max(320, zoneG.clientWidth || 640), g = 44, d = 10, h0 = 12, bas = 40;
      const tous = S.flatMap(s => s.v).filter(v => v !== null);
      let min = Math.min(0, ...tous), max = Math.max(0, ...tous);
      const marge = Math.max(0.5, (max - min) * 0.08); min -= marge; max += marge;
      const x = i => g + i * (largeur - g - d) / Math.max(1, mois.length - 1);
      const y = v => h0 + (hauteur - h0 - bas) * (1 - (v - min) / (max - min));
      let svg = `<svg viewBox="0 0 ${largeur} ${hauteur}" width="100%" height="${hauteur}">`;
      const pas = [1, 2, 5, 10, 20, 50].find(p => (max - min) / p <= 7) || 100;
      for (let v = Math.ceil(min / pas) * pas; v <= max; v += pas)
        svg += `<line x1="${g}" x2="${largeur - d}" y1="${y(v)}" y2="${y(v)}" stroke="${v === 0 ? "#cfd6df" : "#eef1f5"}"/>` +
               `<text x="${g - 6}" y="${y(v) + 4}" text-anchor="end">${v} %</text>`;
      // bande des états sous le graphique
      const lb = (largeur - g - d) / Math.max(1, mois.length - 1);
      etats.forEach((e, i) => { if (e) svg += `<rect x="${x(i) - lb / 2}" y="${hauteur - bas + 6}" width="${lb + 0.5}" height="8" fill="${COULEURS[e]}"/>`; });
      const pasX = mois.length <= 13 ? 2 : mois.length <= 25 ? 6 : 12;
      mois.forEach((m, i) => { const ok = mois.length <= 25 ? (mois.length - 1 - i) % pasX === 0 : m.endsWith("-01");
        if (ok) svg += `<text x="${x(i)}" y="${hauteur - 4}" text-anchor="${i === mois.length - 1 ? "end" : i === 0 ? "start" : "middle"}">${mois.length <= 25 ? moisCourt(m) : m.slice(0, 4)}</text>`; });
      S.forEach(s => { let p = "", stylo = false;
        s.v.forEach((v, i) => { if (v === null) { stylo = false; return; } p += (stylo ? "L" : "M") + x(i).toFixed(1) + "," + y(v).toFixed(1); stylo = true; });
        svg += `<path d="${p}" fill="none" stroke="${s.couleur}" stroke-width="${s.tirets ? 1.6 : 2.2}" ${s.tirets ? 'stroke-dasharray="5 4"' : ""}/>`; });
      svg += `<line class="curseur" y1="${h0}" y2="${hauteur - bas}" stroke="#5e6c84" visibility="hidden"/>`;
      S.forEach((s, k) => svg += `<circle class="point" data-k="${k}" r="4" fill="${s.couleur}" stroke="#fff" stroke-width="1.5" visibility="hidden"/>`);
      svg += `<rect x="${g}" y="0" width="${largeur - g - d}" height="${hauteur}" fill="transparent"/></svg><div class="info-graphe" hidden></div>`;
      zoneG.innerHTML = svg;
      const el = zoneG.querySelector("svg"), info = zoneG.querySelector(".info-graphe"), cur = el.querySelector(".curseur");
      const montrer = evt => {
        const r = el.getBoundingClientRect(), px = (evt.touches ? evt.touches[0].clientX : evt.clientX) - r.left;
        const ech = largeur / r.width, i = Math.round((px * ech - g) / ((largeur - g - d) / Math.max(1, mois.length - 1)));
        if (i < 0 || i >= mois.length) return;
        cur.setAttribute("x1", x(i)); cur.setAttribute("x2", x(i)); cur.setAttribute("visibility", "visible");
        el.querySelectorAll(".point").forEach(c => { const v = S[c.dataset.k].v[i];
          if (v === null) c.setAttribute("visibility", "hidden");
          else { c.setAttribute("cx", x(i)); c.setAttribute("cy", y(v)); c.setAttribute("visibility", "visible"); } });
        info.innerHTML = `<b>${moisTexte(mois[i])}</b>` + S.map(s => `<span><i style="background:${s.couleur}"></i>${s.nom} : ${pct(s.v[i])}</span>`).join("") +
          `<span>État : ${etats[i] ? T.etats[etats[i]] : "n.d."}</span>`;
        info.hidden = false;
        const xp = x(i) / ech, w = info.offsetWidth;
        info.style.left = (xp + 14 + w > r.width ? xp - w - 14 : xp + 14) + "px"; info.style.top = "6px";
      };
      el.addEventListener("mousemove", montrer); el.addEventListener("touchstart", montrer, { passive: true });
      el.addEventListener("touchmove", montrer, { passive: true });
      el.addEventListener("mouseleave", () => { info.hidden = true; cur.setAttribute("visibility", "hidden");
        el.querySelectorAll(".point").forEach(c => c.setAttribute("visibility", "hidden")); });
    };
    conteneur.querySelectorAll(".periodes button").forEach(b => b.addEventListener("click", () => {
      periode = +b.dataset.n;
      conteneur.querySelectorAll(".periodes button").forEach(x => x.setAttribute("aria-pressed", x === b));
      dessiner(periode);
    }));
    dessiner(periode);
  }

  function mini(v) {
    const s = v.slice(-24), ok = s.filter(x => x !== null);
    if (!ok.length) return "";
    let min = Math.min(0, ...ok), max = Math.max(0, ...ok); if (max - min < 1) max = min + 1;
    const x = i => 1 + i * 88 / (s.length - 1), y = val => 2 + 22 * (1 - (val - min) / (max - min));
    let d = "", p = false;
    s.forEach((val, i) => { if (val === null) { p = false; return; } d += (p ? "L" : "M") + x(i).toFixed(1) + "," + y(val).toFixed(1); p = true; });
    return `<svg viewBox="0 0 90 26" width="90" height="26" aria-hidden="true"><line x1="1" x2="89" y1="${y(0)}" y2="${y(0)}" stroke="#cfd6df"/><path d="${d}" fill="none" stroke="#0052CC" stroke-width="1.6"/></svg>`;
  }

  function zoom(s) {
    $("tend-zoom-titre").textContent = s.libelle;
    $("tend-zoom-quoi").textContent = `Variations sur 12 mois, en %, moyenne des 3 derniers mois. Crédit : section « ${s.credit_libelle} » de la Banque de France. La bande colorée sous le graphique montre l'état de chaque mois.`;
    T._etats = s.hist.etat;
    const series = [
      { nom: "Activité réelle", couleur: "#0052CC", valeurs: s.hist.activite_reelle },
      { nom: `Crédit bancaire (${s.credit_libelle.toLowerCase()})`, couleur: "#FF8B00", valeurs: s.hist.credit },
      { nom: "Chiffre d'affaires", couleur: "#8a94a3", valeurs: s.hist.chiffre_affaires, tirets: true },
    ];
    $("tend-zoom").showModal();
    graphe($("tend-zoom-graphe"), series);
  }

  function afficher() {
    $("tend-meta").textContent = `Dernier mois connu : ${moisTexte(T.mois)} (chiffre d'affaires de l'Insee)` +
      (T.credit_dernier_mois ? ` · crédit bancaire : ${moisTexte(T.credit_dernier_mois)}` : " · crédit bancaire non disponible");
    $("tend-legende").innerHTML = Object.keys(COULEURS).filter(e => e !== "expansion" || T.secteurs.some(s => s.dernier.etat === "expansion"))
      .map(e => pastille(e)).join(" ");
    let h = `<thead><tr><th>Secteur</th><th>État</th><th class="n">Chiffre<br>d'affaires</th><th class="n">Prix</th>
      <th class="n">Activité<br>réelle</th><th class="n">Crédit<br>bancaire*</th><th class="n">Défaillances<br>12 mois</th><th class="n">Créations<br>12 mois</th><th class="n">Emplois /<br>nombre</th>
      <th class="masque-mobile">Historique<br><span class="aide-col">activité réelle, 2 ans</span></th></tr></thead><tbody>`;
    T.secteurs.forEach((s, k) => { const d = s.dernier;
      h += `<tr class="ligne-tend" data-k="${k}" title="Agrandir"><td>${s.libelle}${d.constats.length ? "<br>" + etiquettes(d.constats) : ""}</td><td>${pastille(d.etat)}</td>
        <td class="n">${pct(d.chiffre_affaires)}</td><td class="n">${pct(d.prix)}</td><td class="n"><b>${pct(d.activite_reelle)}</b></td>
        <td class="n">${pct(d.credit)}</td><td class="n">${pct(d.defaillances_var)}</td><td class="n">${pct(d.creations_var)}</td><td class="n">${d.concentration != null && d.concentration >= T.regles_constats.concentration ? "<b>" + conc(d.concentration) + "</b>" : conc(d.concentration)}</td>
        <td class="masque-mobile"><button type="button" class="voir-historique" aria-label="Voir l'historique : ${s.libelle}">${mini(s.hist.activite_reelle)}<span>Voir ›</span></button></td></tr>`; });
    $("tend-table").innerHTML = h + "</tbody>";
    // Constats du mois, regroupés
    $("tend-constats").innerHTML = Object.keys(T.constats).map(c => {
      const qui = T.secteurs.filter(s => s.dernier.constats.includes(c)).map(s => s.libelle);
      return `<div class="fait"><h3>${T.constats[c]}</h3><p>${qui.length ? qui.join(", ") : "Aucun secteur ce mois-ci."}</p></div>`;
    }).join("");
    document.querySelectorAll("tr.ligne-tend").forEach(tr => tr.addEventListener("click", () => zoom(T.secteurs[+tr.dataset.k])));

    // Historique des états : 36 derniers mois
    const n = 36, debut = T.mois_liste.length - n, mois = T.mois_liste.slice(debut);
    let g = `<div class="mosaique-defile"><div class="mosaique" style="--nb-mois:${n}"><div class="mos-coin"></div>` +
      mois.map((m, i) => `<div class="mos-mois${i === n - 1 ? " dernier" : ""}">${(i % 6 === 0 || i === n - 1) ? moisCourt(m) : ""}</div>`).join("");
    T.secteurs.forEach((s, k) => { g += `<button type="button" class="mos-nom" data-k="${k}" title="Voir l'historique">${s.libelle} ›</button>` + s.hist.etat.slice(debut).map((e, i) =>
      `<div class="mos-case" data-k="${k}" data-i="${debut + i}" style="background:${e ? COULEURS[e] : "#fff"}"></div>`).join(""); });
    $("tend-mosaique").innerHTML = g + "</div></div>" + '<div class="info-mosaique" hidden></div>';
    document.querySelectorAll(".mos-nom").forEach(b => b.addEventListener("click", () => zoom(T.secteurs[+b.dataset.k])));
    // Sur téléphone la mosaïque défile : on part des mois les plus récents
    const defile = document.querySelector(".mosaique-defile"); defile.scrollLeft = defile.scrollWidth;
    // Bulle au survol : toutes les données du secteur pour ce mois
    const bulle = document.querySelector(".info-mosaique");
    const ligne = (nom, v, gras) => `<span>${nom}<b class="${gras ? "fort" : ""}">${pct(v)}</b></span>`;
    document.querySelectorAll(".mos-case").forEach(c => {
      const montrer = evt => {
        const s = T.secteurs[+c.dataset.k], i = +c.dataset.i, h = s.hist, e = h.etat[i];
        document.querySelectorAll(".mos-case.active").forEach(x => x.classList.remove("active"));
        c.classList.add("active");
        bulle.innerHTML = `<strong>${s.libelle}</strong><em>${moisTexte(T.mois_liste[i])}</em>` +
          `<div class="bulle-etat">${pastille(e)}</div>` +
          ligne("Chiffre d'affaires", h.chiffre_affaires[i]) + ligne("Prix", h.prix[i]) +
          ligne("Activité réelle", h.activite_reelle[i], true) +
          ligne(`Crédit bancaire (${s.credit_libelle.toLowerCase()})`, h.credit[i]) +
          ligne("Défaillances 12 mois", h.defaillances_var[i]) + ligne("Créations 12 mois", h.creations_var[i]) +
          ligne("Salariés des entreprises défaillantes (12 mois)", h.emplois_var[i]) +
          `<small>Très volatil : une seule grande défaillance suffit à le faire bondir. Ce n'est pas l'emploi du secteur.</small>` +
          `<span>Emplois / nombre<b>${conc(h.concentration[i])}</b></span>` +
          (h.constats[i].length ? `<div>${etiquettes(h.constats[i])}</div>` : "") +
          `<small>Variations sur 12 mois · cliquez pour l'historique</small>`;
        bulle.hidden = false;
        const r = c.getBoundingClientRect(), w = bulle.offsetWidth, hb = bulle.offsetHeight;
        let gauche = r.right + 10; if (gauche + w > window.innerWidth - 8) gauche = r.left - w - 10;
        let haut = r.top - 10; if (haut + hb > window.innerHeight - 8) haut = window.innerHeight - hb - 8;
        bulle.style.left = Math.max(8, gauche) + "px"; bulle.style.top = Math.max(8, haut) + "px";
      };
      c.addEventListener("mouseenter", montrer);
      c.addEventListener("touchstart", montrer, { passive: true });
      c.addEventListener("click", () => zoom(T.secteurs[+c.dataset.k]));
    });
    $("tend-mosaique").addEventListener("mouseleave", () => { bulle.hidden = true;
      document.querySelectorAll(".mos-case.active").forEach(x => x.classList.remove("active")); });
    window.addEventListener("scroll", () => { bulle.hidden = true; }, { passive: true });
  }

  window.chargerTendances = function () {
    if (T) return;
    fetch(DONNEES).then(r => r.json()).then(d => {
      T = d; afficher();
      $("tend-zoom").addEventListener("click", e => { if (e.target === $("tend-zoom")) $("tend-zoom").close(); });
    }).catch(() => { $("tend-meta").textContent = "Les données n'ont pas pu être chargées."; });
  };
})();
