"use strict";
// ---------------------------------------------------------------------------
// En-tête commun du site (identité V3, janvier 2027).
// Remplace le menu simple (.nav) de chaque page par l'en-tête complet :
// logotype, menus déroulants Europe et Frontier, bascule FR · EN.
// « Recherche » s'ajoutera au menu avec la première note (règle du dépôt).
// Les taux affichés à côté des secteurs sont lus dans donnees/indice1.json.
// À charger en premier script de la page, après le contenu.
// ---------------------------------------------------------------------------
const CQ_ENTETE = (() => {
  const RACINE = new URL("../", document.currentScript.src);   // dossier docs/
  const lien = chemin => new URL(chemin, RACINE).href;
  const chemin = location.pathname.replace(new URL(RACINE).pathname, "");

  // Langue : EN, tr() et changerLangue() viennent de langue.js (chargé avant ce script)
  const T = tr;

  // Verticales ABF (lecture CastorQ des secteurs suivis, janvier 2027).
  // Chaque verticale regroupe les secteurs emprunteurs dont l'état pèse sur ce type de garantie.
  // Le taux affiché est celui des sociétés de ces secteurs (défaillances / sociétés sur 12 mois,
  // publié seulement à partir de 20 défaillances) : ce n'est pas la performance d'un portefeuille ABF.
  // composants : [secteur suivi, sous-secteurs retenus (null = tout le secteur)] ; sections : grands secteurs NAF 2025.
  const VERTICALES = [
    { id: "equipement", fr: "Équipements et flottes", en: "Equipment & fleets", lien: "indice1/?secteur=location_materiel#secteurs",
      gar: ["Véhicules, engins, machines loués ou financés", "Vehicles, plant and machinery on lease or loan"],
      composants: [["location_materiel", ["voitures", "camions", "materiel_agricole", "engins_btp", "bureautique_informatique", "autres_equipements"]], ["biens_equipement", null]] },
    { id: "aviation", fr: "Aviation et maritime", en: "Aviation & marine", lien: "indice1/?secteur=naval_aeronautique#secteurs",
      gar: ["Avions, navires et leurs loueurs", "Aircraft, vessels and their lessors"],
      composants: [["naval_aeronautique", null], ["location_materiel", ["avions", "bateaux"]]] },
    { id: "medias", fr: "Médias, PI et redevances", en: "Media, IP & royalties", lien: "indice1/?secteur=films_tv_musique#secteurs",
      gar: ["Catalogues, droits audiovisuels, marques et licences", "Catalogues, media rights, trademarks and licences"],
      composants: [["films_tv_musique", null], ["edition", null], ["publicite_medias_en_ligne", null], ["location_materiel", ["licences_marques_pi"]]] },
    { id: "numerique", fr: "Infrastructures numériques", en: "Digital infrastructure", lien: "indice1/?secteur=telecoms_informatique#secteurs",
      gar: ["Réseaux télécoms et centres de données", "Telecom networks and data centres"],
      composants: [["telecoms_informatique", ["telecoms", "data_centers_hebergement"]]] },
    { id: "energie", fr: "Énergie et infrastructures", en: "Energy & infrastructure", lien: "indice1/?secteur=energie_infrastructures#secteurs",
      gar: ["Centrales, réseaux, ouvrages de génie civil", "Power plants, grids, civil works"],
      composants: [["energie_infrastructures", null]] },
    { id: "fonds", fr: "Fonds de commerce et PME", en: "Goodwill & SME lending", lien: "actifs/fonds-de-commerce/",
      gar: ["Fonds de commerce : restaurants, hôtels, boulangeries, salles de sport", "Goodwill: restaurants, hotels, bakeries, gyms"],
      composants: [["hebergement_restauration", null], ["boulangerie_patisserie", null], ["tourisme_loisirs", ["agences_voyage", "sport_fitness", "parcs_loisirs"]]] },
    { id: "creances", fr: "Créances commerciales", en: "Trade receivables", lien: "indice1/#secteurs", grand: true,
      gar: ["Factures des entreprises de services, de transport et de l'intérim", "Invoices of business services, transport and staffing firms"],
      sections: ["N", "O", "H"] },
    { id: "immobilier", fr: "Immobilier", en: "Real estate", lien: "indice1/#secteurs", grand: true,
      gar: ["Immeubles et sociétés qui les détiennent", "Buildings and the companies that own them"],
      sections: ["M"] },
    { id: "conso", fr: "Crédit à la consommation", en: "Consumer credit", lien: null,
      gar: ["Prêts aux ménages : hors du champ des registres d'entreprises", "Household loans: outside company registers"] },
  ];
  // Taux des sociétés commerciales sur 12 mois, par verticale : somme des défaillances / somme des sociétés
  function tauxVerticales(d) {
    const sec = d.secteurs, gs = Object.fromEntries(d.grands_secteurs.map(g => [g.code, g.societes]));
    return VERTICALES.map(v => {
      let lignes = [];
      if (v.composants) for (const [s, sous] of v.composants)
        lignes.push(...sec.filter(x => x.secteur === s && (sous ? sous.includes(x.sous_secteur) : x.sous_secteur === "total")).map(x => x.societes));
      if (v.sections) lignes = v.sections.map(c => gs[c]).filter(Boolean);
      const def = lignes.reduce((a, x) => a + (x ? x.defaillances_12m : 0), 0), nb = lignes.reduce((a, x) => a + (x ? x.entreprises : 0), 0);
      return { ...v, nom: T(v.fr, v.en), taux: nb && def >= 20 ? 100 * def / nb : null, defaillances: def, societes: nb };
    });
  }
  const pct = x => x == null ? "" : pc(x);

  const entree = (titre, detail, href, etat) => href
    ? `<a class="ml" href="${lien(href)}"><b>${titre}${etat || ""}</b><span>${detail}</span></a>`
    : `<div class="ml bientot"><b>${titre}${etat || ""}</b><span>${detail}</span></div>`;
  const etiquette = (texte, couleur) => `<span class="tag" style="color:${couleur}">${texte}</span>`;

  function menuEurope(verticales) {
    const monitors = [
      entree("Credit Monitor", T("Défaillances, survie et suites, par secteur et territoire", "Defaults, survival and outcomes by sector and area"), "indice1/"),
      entree("Collateral &amp; Recovery", T("Ce que valent les garanties après un défaut", "What collateral is worth after default"), "actifs/"),
      entree("Financing Conditions", T("Activité, crédit et tensions, secteur par secteur", "Activity, credit and stress, sector by sector"), "marches/financement/"),
      entree("Price Observatory", T("Prix détaillés à la consommation, 30 pays", "Detailed consumer prices, 30 countries"), "ipch/"),
      entree(T("Marchés, tableau de bord", "Markets dashboard"), T("Défaillances, financement, prix, taux et crédit", "Defaults, financing, prices, rates and credit"), "marches/"),
      entree("Tax Anticipation Signals", T("Holdings, transferts et immobilier haut de gamme", "Holdings, transfers and prime property"), null, etiquette(T("Avril 2027", "April 2027"), "var(--texte-2)")),
    ].join("");
    const verts = verticales.map(v => v.lien
      ? `<a class="vert" href="${lien(v.lien)}"><span>${v.nom}${v.grand ? ` <em>${T("grands secteurs", "broad sectors")}</em>` : ""}</span><span class="mono">${pct(v.taux)}</span><small>${T(...v.gar)}</small></a>`
      : `<div class="vert bientot"><span>${v.nom}</span><span class="mono">${T("non mesuré", "not measured")}</span><small>${T(...v.gar)}</small></div>`).join("");
    return `<div class="mega"><div class="mega-in" style="grid-template-columns:290px 1fr 230px">
      <div><p class="kick">${T("Parties", "Sections")}</p>${monitors}</div>
      <div><p class="kick">${T("Verticales ABF · France · défaillances des sociétés sur 12 mois", "ABF verticals · France · company defaults over 12 months")}</p><div class="verts">${verts}</div></div>
      <div><p class="kick">${T("Pays", "Countries")}</p>
        ${entree("France", T("Couverture complète · mensuel depuis 2015", "Full coverage · monthly since 2015"), "europe/?pays=FR", etiquette(T("En ligne", "Live"), "var(--accent)"))}
        ${entree(T("Royaume-Uni", "United Kingdom"), T("Labo T2 2027, publication S2 2027 si le test est concluant", "Lab Q2 2027, publication H2 2027 if the test holds"), "europe/?pays=UK", etiquette(T("2027", "2027"), "var(--texte-2)"))}
        ${entree(T("29 autres pays", "29 other countries"), T("Prix à la consommation seulement", "Consumer prices only"), "europe/")}
        <p class="source">${T("Chaque verticale regroupe les secteurs emprunteurs dont l'état pèse sur ce type de garantie. Le taux est celui des sociétés de ces secteurs, pas la performance d'un portefeuille ABF.",
          "Each vertical groups the borrower sectors whose health bears on that type of collateral. The rate is that of companies in those sectors, not the performance of an ABF portfolio.")}</p></div>
    </div></div>`;
  }

  // Produits Frontier : une page chacun (docs/frontier/<dossier>/)
  const PRODUITS_FRONTIER = [
    { nom: "Water Stress Index", dossier: "eau", d: ["Réservoirs : niveau officiel, satellite, pluie, heures de distribution", "Reservoirs: official level, satellite, rainfall, supply hours"] },
    { nom: "Power Cut Tracker", dossier: "coupures", d: ["Avis de coupure de courant, par localité et par mois", "Power cut notices, by locality and month"] },
    { nom: "Build Tracker", dossier: "chantiers", d: ["Grands chantiers : date annoncée et avancement vu du ciel", "Large sites: announced date and progress seen from space"] },
    { nom: "Area Exposure", dossier: "zones", d: ["Eau, coupures et chambres d'hôtel, zone par zone", "Water, power cuts and hotel rooms, area by area"] },
  ];
  function menuFrontier() {
    const V1 = etiquette("V1", "var(--frontier)"), PLAN = etiquette(T("Prévu", "Planned"), "var(--texte-2)");
    const produits = [
      ...PRODUITS_FRONTIER.map(p => entree(p.nom, T(...p.d), `frontier/${p.dossier}/`, V1)),
      entree("Land Shift", T("Terres agricoles converties en routes, logements, solaire", "Farmland turned into roads, housing, solar"), null, PLAN),
      entree("Fleet Renewal Radar", T("Bus, camions et groupes électrogènes à renouveler", "Buses, trucks and generators due for renewal"), null, PLAN),
      entree("Coastline Risk", T("Évolution des plages devant les hôtels", "Beach change in front of hotels"), null, PLAN),
      entree("Island Pulse", T("Ports, lumières nocturnes, ouvertures", "Ports, night lights, openings"), null, PLAN),
    ].join("");
    return `<div class="mega"><div class="mega-in" style="grid-template-columns:1fr 240px 300px">
      <div><p class="kick">${T("Produits de données", "Data products")}</p><div style="display:grid;grid-template-columns:1fr 1fr;gap:0 26px">${produits}</div></div>
      <div><p class="kick">${T("Géographie", "Geography")}</p>
        ${entree(T("Maurice", "Mauritius"), T("En ligne · première île couverte", "Live · first island covered"), "frontier/", etiquette(T("En ligne", "Live"), "var(--frontier)"))}
        ${entree("La Réunion", T("Candidat · données françaises", "Candidate · French open data"), null)}
        ${entree("Kenya", T("Candidat · registre des sûretés en ligne", "Candidate · online collateral registry"), null)}</div>
      <div class="encadre"><p class="kick">${T("Pourquoi Frontier", "Why Frontier")}</p>${T(
        "En Europe, les registres enregistrent déjà l'essentiel. Dans l'océan Indien et en Afrique, ces traces sont rares, et prêteurs comme investisseurs paient l'incertitude. Frontier construit les mesures manquantes à partir d'images satellite, de sources publiques et du terrain, et confronte chacune aux chiffres officiels.",
        "Europe measures what its registers already record. Across the Indian Ocean and Africa, those records are thin, so lenders and investors price uncertainty. Frontier builds the missing measures from satellite, public and field data, and tests each one against official figures.")}</div>
    </div></div>`;
  }

  const rubrique = chemin === "" || chemin === "index.html" ? "accueil"
    : /^(europe|indice1|marches|ipch|actifs)\//.test(chemin) ? "europe"
    : chemin.startsWith("frontier/") ? "frontier"
    : chemin.startsWith("donnees-methode/") ? "donnees" : "";

  function construire(verticales) {
    const actuel = r => (rubrique === r ? " actuel" : "");
    // Europe et Frontier : le nom mène à la page d'entrée de la rubrique ; le menu s'ouvre au survol,
    // ou avec le petit bouton à côté (écran tactile, clavier)
    const titre = (nom, dossier) => `<a class="titre" href="${lien(dossier)}"${chemin === dossier || chemin === dossier + "index.html" ? ' aria-current="page"' : ""}>${nom}</a>`
      + `<button type="button" class="deplier" aria-expanded="false" aria-label="${T(`Ouvrir le menu ${nom}`, `Open the ${nom} menu`)}"></button>`;
    const h = document.createElement("header");
    h.className = "hdr";
    h.innerHTML = `<div class="hdr-in">
      <a class="logo" href="${lien("")}" aria-label="CastorQ Research, ${T("accueil", "home")}">
        <svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true"><rect x="3" y="3" width="22" height="22" fill="none" stroke="#121619" stroke-width="4"/><path d="M17 17 L29 29" stroke="#0f62fe" stroke-width="4.5"/></svg>
        <b>CastorQ</b><i></i><span>Research</span></a>
      <button class="burger" type="button" aria-expanded="false">${T("Menu", "Menu")}</button>
      <nav aria-label="${T("Rubriques du site", "Site sections")}">
        <div class="it${actuel("accueil")}"><a href="${lien("")}"${rubrique === "accueil" ? ' aria-current="page"' : ""}>${T("Accueil", "Overview")}</a></div>
        <div class="it${actuel("europe")}">${titre("Europe", "europe/")}${menuEurope(verticales)}</div>
        <div class="it${actuel("frontier")}">${titre("Frontier", "frontier/")}${menuFrontier()}</div>
        <div class="it${actuel("donnees")}"><a href="${lien("donnees-methode/")}"${rubrique === "donnees" ? ' aria-current="page"' : ""}>${T("Données et méthode", "Data &amp; Methodology")}</a></div>
      </nav>
      <div class="outils"><button class="langue" type="button" title="${T("English version", "Version française")}" lang="${EN ? "fr" : "en"}">${EN ? "FR · <b>EN</b>" : "<b>FR</b> · EN"}</button></div>
    </div>`;
    // Menus : survol sur ordinateur, clic et clavier partout
    h.querySelectorAll(".it > .deplier").forEach(b => b.addEventListener("click", () => {
      const it = b.parentElement, ouvrir = !it.classList.contains("ouvert");
      h.querySelectorAll(".it.ouvert").forEach(x => { x.classList.remove("ouvert"); x.querySelector(".deplier").setAttribute("aria-expanded", "false"); });
      if (ouvrir) { it.classList.add("ouvert"); b.setAttribute("aria-expanded", "true"); }
    }));
    h.querySelector(".burger").addEventListener("click", e => {
      const ouvert = h.classList.toggle("menu-ouvert"); e.currentTarget.setAttribute("aria-expanded", String(ouvert));
    });
    h.querySelector(".langue").addEventListener("click", () => changerLangue(EN ? "fr" : "en"));
    return h;
  }

  // Bande « couverture » sous l'en-tête des pages Europe (sauf la page Europe, qui a sa carte) :
  // on voit tout de suite que seule la France est couverte en entier.
  function bandePays() {
    if (rubrique !== "europe" || chemin.startsWith("europe/")) return;
    const prix = chemin.startsWith("ipch/"), b = document.createElement("div");
    b.className = "bande-pays";
    b.innerHTML = `<div class="bande-in"><span class="kick">${T("Couverture", "Coverage")}</span>
      ${prix ? `<span class="pays-on">${T("30 pays européens", "30 European countries")}</span>`
             : `<span class="pays-on">France</span><span class="pays-off">${T("Royaume-Uni · 2027", "United Kingdom · 2027")}</span>`}
      <a href="${lien("europe/")}">${T("Carte des pays couverts", "Map of countries covered")} →</a></div>`;
    document.body.insertBefore(b, document.querySelector(".page"));
  }

  let actuelEntete = null;
  function remplacer(verticales) {
    const h = construire(verticales);
    const ancien = actuelEntete || document.querySelector(".nav");
    if (ancien && ancien.closest(".page")) { document.body.insertBefore(h, document.body.firstChild); ancien.remove(); }
    else if (ancien) ancien.replaceWith(h);
    else document.body.insertBefore(h, document.body.firstChild);
    actuelEntete = h;
  }
  document.addEventListener("click", e => {
    if (actuelEntete && !actuelEntete.contains(e.target)) actuelEntete.querySelectorAll(".it.ouvert").forEach(x => x.classList.remove("ouvert"));
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && actuelEntete) actuelEntete.querySelectorAll(".it.ouvert").forEach(x => x.classList.remove("ouvert"));
  });

  remplacer(VERTICALES.map(v => ({ ...v, nom: T(v.fr, v.en), taux: null })));
  fetch(lien("donnees/indice1.json")).then(r => r.json()).then(d => remplacer(tauxVerticales(d))).catch(() => {});
  bandePays();

  traduirePage();
  return { VERTICALES, tauxVerticales, PRODUITS_FRONTIER };
})();
