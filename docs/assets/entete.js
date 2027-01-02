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

  // Dix familles de secteurs (taxonomie CastorQ, table de passage provisoire au niveau des sections NAF)
  const FAMILLES = [
    { nom: "Consumer Discretionary", naf: "GIQST", sous: [["Restaurants et bars", "Restaurants & bars"], ["Hôtels et hébergement", "Hotels & accommodation"], ["Commerce de détail", "Retail trade"], ["Commerce et réparation automobile", "Automotive trade & repair"], ["Loisirs, sport et tourisme", "Leisure, sport & tourism"], ["Services à la personne (coiffure, beauté)", "Personal services (hair, beauty)"], ["Enseignement et formation", "Education & training"]] },
    { nom: "Industrials", naf: "CFHNO", sous: [["Construction et second œuvre", "Construction & building trades"], ["Biens d'équipement et industrie", "Capital goods & manufacturing"], ["Transport et logistique", "Transport & logistics"], ["Services professionnels", "Professional services"], ["Services aux entreprises", "Business support services"], ["Location de matériel", "Equipment rental"], ["Aéronautique et naval", "Aerospace & naval"]] },
    { nom: "Consumer Staples", naf: "A", sous: [["Agriculture et pêche", "Agriculture & fishing"], ["Industrie alimentaire", "Food manufacturing"], ["Boulangerie et métiers de bouche", "Bakeries & food crafts"], ["Commerce alimentaire", "Food retail"]] },
    { nom: "Communication Services", naf: "J", sous: [["Télécoms", "Telecoms"], ["Films, télévision et musique", "Film, TV & music"], ["Édition (livres, presse, jeux)", "Publishing (books, press, games)"], ["Publicité et médias en ligne", "Advertising & online media"]] },
    { nom: "Information Technology", naf: "K", sous: [["Logiciels et services informatiques", "Software & IT services"], ["Matériel et électronique", "Hardware & electronics"]] },
    { nom: "Health Care", naf: "R", sous: [["Cabinets médicaux", "Medical practices"], ["Établissements et action sociale", "Care homes & social care"], ["Pharmacies", "Pharmacies"], ["Dispositifs médicaux", "Medical devices"]] },
    { nom: "Real Estate", naf: "M", sous: [["Promotion immobilière", "Property development"], ["Agences et gestion", "Agencies & property management"], ["Investissement immobilier", "Real estate investment"]] },
    { nom: "Financials", naf: "L", sous: [["Holdings", "Holding companies"], ["Assurance et courtage", "Insurance & brokers"], ["Services financiers", "Financial services"]] },
    { nom: "Materials", naf: "B", sous: [["Industries extractives", "Mining & quarrying"], ["Chimie", "Chemicals"], ["Métaux, bois et papier", "Metals, wood & paper"]] },
    { nom: "Energy & Utilities", naf: "DE", sous: [["Électricité et gaz", "Electricity & gas"], ["Renouvelables", "Renewables"], ["Eau et déchets", "Water & waste"]] },
  ];
  // Taux des sociétés commerciales sur 12 mois, par famille : somme des défaillances / somme des sociétés
  function tauxFamilles(d) {
    const s = Object.fromEntries(d.grands_secteurs.map(g => [g.code, g.societes]));
    return FAMILLES.map(f => {
      const codes = [...f.naf].filter(c => s[c]);
      const def = codes.reduce((a, c) => a + s[c].defaillances_12m, 0), nb = codes.reduce((a, c) => a + s[c].entreprises, 0);
      return { ...f, taux: nb ? 100 * def / nb : null, defaillances: def };
    });
  }
  const pct = x => x == null ? "" : pc(x);

  const entree = (titre, detail, href, etat) => href
    ? `<a class="ml" href="${lien(href)}"><b>${titre}${etat || ""}</b><span>${detail}</span></a>`
    : `<div class="ml bientot"><b>${titre}${etat || ""}</b><span>${detail}</span></div>`;
  const etiquette = (texte, couleur) => `<span class="tag" style="color:${couleur}">${texte}</span>`;

  function menuEurope(familles) {
    const monitors = [
      entree("Credit Monitor", T("Défaillances, survie et suites, par secteur et territoire", "Defaults, survival and outcomes by sector and area"), "indice1/"),
      entree("Collateral &amp; Recovery", T("Fonds de commerce, PI et équipements après défaut", "Goodwill, IP and equipment after default"), "actifs/"),
      entree(T("Marchés, vue d'ensemble", "Markets overview"), T("Défaillances, financement, prix, taux et crédit en un coup d'œil", "Defaults, financing, prices, rates and credit at a glance"), "marches/"),
      entree("Financing Conditions", T("Crédit, taux et tensions sectorielles", "Credit, rates and sector stress"), "marches/financement/"),
      entree("Price Observatory", T("Prix détaillés à la consommation en Europe", "Detailed consumer prices across Europe"), "ipch/"),
      entree("Tax Anticipation Signals", T("Holdings, transferts et immobilier haut de gamme", "Holdings, transfers and prime property"), null, etiquette(T("Avril 2027", "April 2027"), "var(--texte-2)")),
    ].join("");
    const fams = familles.map(f => `<div class="fam"><a href="${lien("indice1/#secteurs")}"><span>${f.nom}</span><span class="mono">${pct(f.taux)}</span></a>
      <div class="sous"><p class="kick">${f.nom} · ${T("sous-secteurs", "sub-sectors")}</p>${f.sous.map(([fr, en]) => `<a href="${lien("indice1/#secteurs")}">${T(fr, en)}</a>`).join("")}
      <a href="${lien("indice1/#secteurs")}" style="color:var(--accent);border:0;font-weight:500">${T("Toutes les données du secteur", "All sector data")} →</a></div></div>`).join("");
    return `<div class="mega"><div class="mega-in" style="grid-template-columns:300px 1fr 230px">
      <div><p class="kick">Monitors</p>${monitors}</div>
      <div><p class="kick">${T("Secteurs · taux de défaillance des sociétés, 12 mois", "Sectors · company default rate, 12 months")}</p><div class="fams"><div>${fams}</div></div></div>
      <div><p class="kick">${T("Pays", "Countries")}</p>
        ${entree("France", T("En ligne · mensuel depuis 2015", "Live · monthly since 2015"), "indice1/")}
        ${entree(T("Royaume-Uni", "United Kingdom"), T("Labo, T2 2027", "Lab, Q2 2027"), null)}
        <p class="source">${T("Dix familles de secteurs utilisées par les fonds et la presse financière, établies à partir de la NAF 2025. Énergie et services aux collectivités sont regroupés : peu de PME françaises dans le pétrole et le gaz.",
          "Ten sector families used by funds and financial media, built from NAF 2025 codes. Energy and utilities are combined: few French SMEs sit in oil and gas.")}</p></div>
    </div></div>`;
  }

  function menuFrontier() {
    const V1 = etiquette("V1", "var(--frontier)"), PLAN = etiquette(T("Prévu", "Planned"), "var(--texte-2)");
    const produits = [
      entree("Water Stress Index", T("Réservoirs : niveau officiel, satellite, pluie, heures de distribution", "Reservoirs: official level, satellite, rainfall, supply hours"), "frontier/#eau", V1),
      entree("Power Cut Tracker", T("Avis de coupure de courant, par localité et par mois", "Power cut notices, by locality and month"), "frontier/#courant", V1),
      entree("Build Tracker", T("Grands chantiers : date annoncée et avancement vu du ciel", "Large sites: announced date and progress seen from space"), "frontier/#chantiers", V1),
      entree("Area Exposure", T("Eau, coupures et chambres d'hôtel, zone par zone", "Water, power cuts and hotel rooms, area by area"), "frontier/#zones", V1),
      entree("Land Shift", T("Terres agricoles converties en routes, logements, solaire", "Farmland turned into roads, housing, solar"), null, PLAN),
      entree("Fleet Renewal Radar", T("Bus, camions et groupes électrogènes à renouveler", "Buses, trucks and generators due for renewal"), null, PLAN),
      entree("Coastline Risk", T("Évolution des plages devant les hôtels", "Beach change in front of hotels"), null, PLAN),
      entree("Island Pulse", T("Ports, lumières nocturnes, ouvertures", "Ports, night lights, openings"), null, PLAN),
    ].join("");
    return `<div class="mega"><div class="mega-in" style="grid-template-columns:1fr 240px 300px">
      <div><p class="kick">${T("Produits de données", "Data products")}</p><div style="display:grid;grid-template-columns:1fr 1fr;gap:0 26px">${produits}</div></div>
      <div><p class="kick">${T("Géographie", "Geography")}</p>
        ${entree(T("Maurice", "Mauritius"), T("En ligne · première île couverte", "Live · first island covered"), "frontier/")}
        ${entree("La Réunion", T("Candidat · données françaises", "Candidate · French open data"), null)}
        ${entree("Kenya", T("Candidat · registre des sûretés en ligne", "Candidate · online collateral registry"), null)}
        <p class="kick" style="margin-top:18px">${T("Carte des besoins", "Market needs map")}</p>
        ${entree(T("Eau · Électricité · Mobilité", "Water · Power · Mobility"), T("Besoins relevés sur le terrain, en préparation", "Needs logged from the field, in preparation"), null)}</div>
      <div class="encadre"><p class="kick">${T("Pourquoi Frontier", "Why Frontier")}</p>${T(
        "En Europe, les registres enregistrent déjà l'essentiel. Dans l'océan Indien et en Afrique, ces traces sont rares, et prêteurs comme investisseurs paient l'incertitude. Frontier construit les mesures manquantes à partir d'images satellite, de sources publiques et du terrain, et confronte chacune aux chiffres officiels.",
        "Europe measures what its registers already record. Across the Indian Ocean and Africa, those records are thin, so lenders and investors price uncertainty. Frontier builds the missing measures from satellite, public and field data, and tests each one against official figures.")}
        <p style="margin:12px 0 0"><a href="${lien("frontier/")}" style="color:var(--frontier);font-weight:500">${T("Voir Frontier", "Go to Frontier")} →</a></p></div>
    </div></div>`;
  }

  const rubrique = chemin === "" || chemin === "index.html" ? "accueil"
    : /^(indice1|marches|ipch|actifs)\//.test(chemin) ? "europe"
    : chemin.startsWith("frontier/") ? "frontier"
    : chemin.startsWith("donnees-methode/") ? "donnees" : "";

  function construire(familles) {
    const actuel = r => (rubrique === r ? " actuel" : "");
    const h = document.createElement("header");
    h.className = "hdr";
    h.innerHTML = `<div class="hdr-in">
      <a class="logo" href="${lien("")}" aria-label="CastorQ Research, ${T("accueil", "home")}">
        <svg width="26" height="26" viewBox="0 0 32 32" aria-hidden="true"><rect x="3" y="3" width="22" height="22" fill="none" stroke="#121619" stroke-width="4"/><path d="M17 17 L29 29" stroke="#0f62fe" stroke-width="4.5"/></svg>
        <b>CastorQ</b><i></i><span>Research</span></a>
      <button class="burger" type="button" aria-expanded="false">${T("Menu", "Menu")}</button>
      <nav aria-label="${T("Rubriques du site", "Site sections")}">
        <div class="it${actuel("accueil")}"><a href="${lien("")}"${rubrique === "accueil" ? ' aria-current="page"' : ""}>${T("Accueil", "Overview")}</a></div>
        <div class="it${actuel("europe")}"><button type="button" aria-expanded="false">Europe</button>${menuEurope(familles)}</div>
        <div class="it${actuel("frontier")}"><button type="button" aria-expanded="false">Frontier</button>${menuFrontier()}</div>
        <div class="it${actuel("donnees")}"><a href="${lien("donnees-methode/")}"${rubrique === "donnees" ? ' aria-current="page"' : ""}>${T("Données et méthode", "Data &amp; Methodology")}</a></div>
      </nav>
      <div class="outils"><button class="langue" type="button" title="${T("English version", "Version française")}" lang="${EN ? "fr" : "en"}">${EN ? "FR · <b>EN</b>" : "<b>FR</b> · EN"}</button></div>
    </div>`;
    // Menus : survol sur ordinateur, clic et clavier partout
    h.querySelectorAll(".it > button").forEach(b => b.addEventListener("click", () => {
      const it = b.parentElement, ouvrir = !it.classList.contains("ouvert");
      h.querySelectorAll(".it.ouvert").forEach(x => { x.classList.remove("ouvert"); x.firstElementChild.setAttribute("aria-expanded", "false"); });
      if (ouvrir) { it.classList.add("ouvert"); b.setAttribute("aria-expanded", "true"); }
    }));
    h.querySelector(".burger").addEventListener("click", e => {
      const ouvert = h.classList.toggle("menu-ouvert"); e.currentTarget.setAttribute("aria-expanded", String(ouvert));
    });
    h.querySelector(".langue").addEventListener("click", () => changerLangue(EN ? "fr" : "en"));
    return h;
  }

  let actuelEntete = null;
  function remplacer(familles) {
    const h = construire(familles);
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

  remplacer(FAMILLES.map(f => ({ ...f, taux: null })));
  fetch(lien("donnees/indice1.json")).then(r => r.json()).then(d => remplacer(tauxFamilles(d))).catch(() => {});

  traduirePage();
  return { FAMILLES, tauxFamilles };
})();
