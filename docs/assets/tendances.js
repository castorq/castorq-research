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
  let T = null;
  const $ = id => document.getElementById(id);
  const nb = x => { if (x === null || x === undefined) return "n.d."; if (Math.abs(x) < 0.05) x = 0;
    return (x > 0 ? "+" : "") + x.toLocaleString("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 1 }); };
  const pct = x => x === null || x === undefined ? '<span class="nd">n.d.</span>' : nb(x) + " %";
  const moisTexte = m => { const [a, n] = m.split("-"); return `${MOIS[+n - 1]} ${a}`; };
  const legendeEtats = () => '<div class="legende-etats">' + Object.keys(COULEURS)
    .filter(e => e !== "expansion" || T.secteurs.some(x => x.hist.etat.includes("expansion")))
    .map(e => pastille(e)).join("") + "</div>";
  const conc = x => x === null || x === undefined ? '<span class="nd">n.d.</span>' : "×" + x.toFixed(1).replace(".", ",");
  const etiquettes = l => (l || []).map(c => `<span class="constat">${T.constats[c]}</span>`).join(" ");
  const pastille = e => e ? `<span class="pastille-etat" style="--c:${COULEURS[e]}">${T.etats[e]}</span>` : '<span class="nd">n.d.</span>';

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
    $("tend-choix").value = s.secteur; CQ.adresse.ecrire({ secteur: s.secteur });
    $("tend-zoom").showModal();
    CQ.blocCourbe($("tend-zoom-graphe"), {
      titre: `${s.libelle} : activité réelle et crédit bancaire, variation sur 12 mois`, mois: T.mois_liste, hauteur: 300,
      periode: 24,   // 2 ans par défaut : le rebond mécanique de 2021 écrase l'échelle sur 5 ans
      source: "CastorQ, d'après Insee, Eurostat et Banque de France", format: v => nb(v) + " %", axe: v => nf(v, 0) + " %",
      bande: { valeurs: s.hist.etat, couleurs: COULEURS, noms: T.etats },
      sousGraphe: `<div class="legende-bande"><span>Bande sous le graphique : état du secteur chaque mois</span>${legendeEtats()}</div>`,
      series: [
        { nom: "Activité réelle", couleur: "#0052CC", valeurs: s.hist.activite_reelle },
        { nom: `Crédit bancaire (${s.credit_libelle.toLowerCase()})`, couleur: "#FF8B00", valeurs: s.hist.credit },
        { nom: "Chiffre d'affaires", couleur: "#8a94a3", valeurs: s.hist.chiffre_affaires, tirets: true }] });
  }

  function afficher() {
    $("tend-meta").innerHTML = CQ.badge("tendances", T.mois) +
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
    $("tend-choix").innerHTML = '<option value="">Ouvrir l\'historique d\'un secteur</option>' + T.secteurs.map(s => `<option value="${s.secteur}">${s.libelle}</option>`).join("");
    $("tend-choix").addEventListener("change", e => { const s = T.secteurs.find(x => x.secteur === e.target.value); if (s) zoom(s); });
    $("tend-csv").addEventListener("click", () => CQ.exporterCsv({ titre: "Tendances sectorielles", mois: T.mois, source: "CastorQ, d'après Insee, Eurostat et Banque de France", lignes: T.secteurs,
      colonnes: [{ t: "Secteur", v: s => s.libelle }, { t: "État", v: s => T.etats[s.dernier.etat] },
        ...[["Chiffre d'affaires", "chiffre_affaires"], ["Prix", "prix"], ["Activité réelle", "activite_reelle"], ["Crédit bancaire", "credit"], ["Défaillances sur 12 mois", "defaillances_var"], ["Créations sur 12 mois", "creations_var"]].map(([t, c]) => ({ t, v: s => s.dernier[c], u: " %" })),
        { t: "Emplois / nombre", v: s => s.dernier.concentration }] }));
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
      const demande = T.secteurs.find(s => s.secteur === CQ.adresse.lire("secteur")); if (demande) zoom(demande);
      $("tend-zoom").addEventListener("close", () => { CQ.adresse.ecrire({ secteur: null }); $("tend-choix").value = ""; });
      $("tend-zoom").addEventListener("click", e => { if (e.target === $("tend-zoom")) $("tend-zoom").close(); });
    }).catch(() => { $("tend-meta").textContent = "Les données n'ont pas pu être chargées."; });
  };
})();
