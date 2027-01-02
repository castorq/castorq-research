"use strict";
// ---------------------------------------------------------------------------
// Page Frontier (Maurice, V1) : dessine la carte, les séries de l'eau, les zones,
// les coupures de courant et les chantiers à partir de ../donnees/frontier.json.
// Textes en français par défaut, anglais par tr() ; dates et nombres suivent la langue.
// Tout est enfermé dans une fonction pour ne pas gêner commun.js et composants.js.
// ---------------------------------------------------------------------------
(async () => {
const $ = i => document.getElementById(i);
// Adresses : le script est dans assets/, les pages dans frontier/ et frontier/<produit>/
const ICI = document.currentScript.src;
const FRONTIER = new URL("../frontier/", ICI).href, DONNEES = new URL("../donnees/frontier.json", ICI).href;
const img = u => new URL(u, FRONTIER).href;             // images : chemins relatifs à frontier/
// Anciennes adresses de la page unique (frontier/#eau…) : vers la page du produit
const ANCIENNES = { eau: "eau/", courant: "coupures/", chantiers: "chantiers/", zones: "zones/", methode: "../donnees-methode/#frontier",
  "mare-aux-vacoas": "eau/#mare-aux-vacoas", midlands: "eau/#midlands", bagatelle: "eau/#bagatelle", "la-ferme": "eau/#la-ferme",
  "cote-dor": "chantiers/#cote-dor", "storsun-1-2": "chantiers/#storsun-1-2", "storsun-3": "chantiers/#storsun-3",
  "petite-riviere": "chantiers/#petite-riviere", "flic-en-flac": "chantiers/#flic-en-flac", "riviere-des-anguilles": "chantiers/#riviere-des-anguilles" };
const racineFrontier = new URL(FRONTIER).pathname;
if ([racineFrontier, racineFrontier + "index.html"].includes(location.pathname) && ANCIENNES[location.hash.slice(1)]) {
  const cible = new URL(ANCIENNES[location.hash.slice(1)], FRONTIER);
  cible.search = location.search;                      // garde ?lang=en
  location.replace(cible.href); return;
}
let D;
try { D = await (await fetch(DONNEES)).json(); }
catch { $("maj").textContent = tr("Les données n'ont pas pu être chargées.", "The data could not be loaded."); return; }

// --- Dates et nombres dans la langue de la page ---
const MO = EN ? ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
              : ["janv.","févr.","mars","avr.","mai","juin","juil.","août","sept.","oct.","nov.","déc."];
const MOL = EN ? MO : ["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"];
const jour = s => { const [a, m, j] = s.split("-"); return EN ? `${+j} ${MO[m - 1]} ${a}` : `${+j} ${MOL[m - 1]} ${a}`; };
const moisL = m => `${MO[m.slice(5) - 1]} ${m.slice(0, 4)}`;
const T = s => Date.parse(s);
const f = n => n.toLocaleString(LOC);
const d1 = x => x.toLocaleString(LOC, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const d2 = x => x.toLocaleString(LOC, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const P = x => `${typeof x === "number" ? (Number.isInteger(x) ? f(x) : d1(x)) : x}${PCT}`;
const zone = n => EN ? n : n.replace(/ and /g, " et ");
const H = EN ? ":" : " h ";                     // 03:00 ou 3 h
const L = (u, t) => `<a href="${u}">${t}</a>`;

$("maj").textContent = tr(`Mis à jour le ${jour(D.maj)}.`, `Updated ${jour(D.maj)}.`);

// --- Chapeaux calculés ---
const tot = D.total.dernier;
if ($("eau-chapeau")) $("eau-chapeau").innerHTML = tr(
  `Le ${jour(tot[0])}, les sept principaux réservoirs étaient <a href="${tot[2]}">remplis à ${P(tot[1])}, contre 64,6 % un an plus tôt</a>. Depuis mai 2026, chaque mois, les réserves nationales sont sous le plus bas niveau enregistré pour ce mois entre 2015 et 2025.`,
  `On ${jour(tot[0])}, the seven main reservoirs were <a href="${tot[2]}">${P(tot[1])} full, against 64.6% a year earlier</a>. Every month since May 2026, national storage has been below the lowest level recorded for that month between 2015 and 2025.`);

// --- Textes par réservoir et chantiers ---
const TXT = {
  "mare-aux-vacoas": tr("Sous sa fourchette 2015-2025 chaque mois depuis mai 2026.", "Below its 2015 to 2025 range every month since May 2026."),
  "midlands": tr("Encore au-dessus de 80 % fin septembre, il a perdu plus de 30 points en trois mois.", "Still above 80% at the end of September, it has lost more than 30 points in three months."),
  "bagatelle": tr("La baisse récente la plus rapide des quatre, et le réservoir où le radar est le plus précis.", "The fastest recent fall of the four, and the reservoir where radar is most precise."),
  "la-ferme": tr("Le plus vide, et le plus proche du seuil de 20 %. Sa surface varie peu : le radar y est le moins précis.", "The emptiest, and the closest to the 20% mark. Its surface changes little, so radar is least precise here.")
};
const SITES = [
{id:"cote-dor",nom:tr("Pôle éducation et santé de Côte d'Or","Côte d'Or Education and Health Hub"),lon:57.5515,lat:-20.2455,
 fiche:tr("Terrain viabilisé · 1,718 milliard de roupies · Landscope (Mauritius), aménageur public","Serviced land · MUR 1.718 billion · Landscope (Mauritius), public developer"),
 an:tr("Fin 2025, puis septembre 2026","End of 2025, then September 2026"),vu:tr("Boucle principale grise ; branche sud encore en terre (13 nov. 2026)","Main loop grey; southern branch still earth (13 Nov 2026)"),
 t:[[tr("oct. 2023","Oct 2023"),"d",L("https://landscopemauritius.com/wp-content/uploads/2023/11/Volume-1.pdf",tr("Dossier d'appel d'offres publié","Tender documents issued"))],
    [tr("déc. 2023","Dec 2023"),"d",L("https://newsmoris.com/2023/12/28/cote-dor-education-and-health-hub-set-to-launch/",tr("Achèvement annoncé pour fin 2025","Completion announced for the end of 2025"))],
    [tr("sept. 2024","Sep 2024"),"d",L("https://landscopemauritius.com/education-and-health-hub-cote-dor-smart-city/",tr("Début des travaux ; achèvement désormais en septembre 2026","Start of works; completion now September 2026"))],
    [tr("9 oct. 2024","9 Oct 2024"),"s",tr("Routes en terre visibles. Sol sans végétation : 30 ha, contre 8 à 9 ha en juillet","Earth roads visible. Ground without vegetation: 30 ha, against 8 to 9 ha in July")],
    [tr("21 juil. 2026","21 Jul 2026"),"s",tr("Boucle principale d'environ 700 × 450 m, grise au lieu de couleur terre. Nouvelle branche sud","Main loop, about 700 × 450 m, grey instead of earth-coloured. New southern branch")],
    [tr("13 nov. 2026","13 Nov 2026"),"s",tr("Branche sud encore en terre. Sol sans végétation : 35 ha","Southern branch still earth. Ground without vegetation: 35 ha")]],
 d:tr("La boucle principale a probablement été revêtue. Le site correspond à l'emplacement du pôle, face au complexe sportif.","The main loop has probably been surfaced. The site matches the location of the hub facing the sports complex."),
 s:tr("Que la branche sud relève du même contrat. Ce n'est peut-être pas le cas.","The southern branch belongs to the same contract. It may not.")},
{id:"storsun-1-2",nom:tr("Stor'Sun 1 et 2, Trou d'Eau Douce","Stor'Sun 1 and 2, Trou d'Eau Douce"),lon:57.767,lat:-20.234,
 fiche:tr("Solaire avec batteries · 40 MWac pour les deux centrales · Qair · contrat d'achat d'électricité sur 25 ans · dette SBM Bank","Solar with batteries · 40 MWac for the two plants · Qair · 25-year power purchase agreement · debt from SBM Bank"),
 an:tr("2024, puis après le financement","2024, then after financing"),vu:tr("Blocs sombres sur 55 à 60 ha (3 nov. 2026)","Dark blocks over 55 to 60 ha (3 Nov 2026)"),
 t:[["2022","d",L("https://www.srm-consulting.com/wp-content/uploads/2026/06/SRM-Company-Profile-and-Track-Record-April-2026.pdf",tr("Études d'impact environnemental : 30 MW et 10 MW","Environmental impact assessments: 30 MW and 10 MW"))],
    [tr("mars 2023","Mar 2023"),"d",L("https://solarquarter.com/2023/03/13/qair-signs-agreements-for-60-mwac-solar-photovoltaic-energy-facilities-and-battery-storage-systems-in-mauritius/",tr("Contrats d'achat d'électricité ; mise en service prévue en 2024","Power purchase agreements; commissioning by 2024"))],
    [tr("juin 2025","Jun 2025"),"d",L("https://edbmauritius.org/newsroom/qair-launches-rs-6-7-billion-solar-projects-in-mauritius",tr("Travaux en cours","Works under way"))],
    [tr("févr. 2026","Feb 2026"),"d",L("https://solarquarter.com/2026/02/20/qair-secures-150-million-financing-for-60-mw-solar-plus-storage-storsun-project-in-mauritius/",tr("Financement de 150 millions de dollars annoncé pour les quatre centrales","USD 150 million financing announced for the four plants"))],
    [tr("26 févr. 2026","26 Feb 2026"),"s",tr("Sol dégagé là où se trouvaient des champs en juillet 2025","Cleared ground where fields stood in July 2025")],
    [tr("3 nov. 2026","3 Nov 2026"),"s",tr("Blocs rectangulaires sombres, environ 55 à 60 ha en deux groupes","Dark rectangular blocks, roughly 55 to 60 ha in two groups")],
    [tr("10 déc. 2026","10 Dec 2026"),"d",L("https://now.solar/2026/12/19/qair-begins-battery-backed-solar-power-supply-in-mauritius-solarbytes/",tr("Stor'Sun 2 livre ses premiers kilowattheures","Stor'Sun 2 supplies its first electricity"))]],
 d:tr("Les blocs sombres sont très probablement des panneaux solaires, vu leur forme, leur quadrillage de pistes et leur emplacement.","The dark blocks are very likely solar panels, given their shape, grid of tracks and location."),
 s:tr("Quel groupe est Stor'Sun 1 et lequel est Stor'Sun 2. Une image ne dit pas si une centrale produit.","Which group is Stor'Sun 1 and which is Stor'Sun 2. An image cannot tell whether a plant is producing.")},
{id:"storsun-3",nom:"Stor'Sun 3, Balaclava",lon:57.5283,lat:-20.1033,
 fiche:tr("Solaire avec batteries · 10 MWac, 16,7 MWc · Qair · dette MCB","Solar with batteries · 10 MWac, 16.7 MWp · Qair · debt from MCB"),
 an:tr("2024, puis second semestre 2026","2024, then second half of 2026"),vu:tr("Premières rangées sombres, partie nord (28 nov. 2026)","First dark rows, northern part (28 Nov 2026)"),
 t:[["2022","d",L("https://www.srm-consulting.com/wp-content/uploads/2026/06/SRM-Company-Profile-and-Track-Record-April-2026.pdf",tr("Étude d'impact environnemental, site indiqué : Arsenal (Massilla)","Environmental impact assessment, site given as Arsenal (Massilla)"))],
    [tr("19 sept. 2025","19 Sep 2025"),"s",tr("Une parcelle d'environ 30 ha, verte en juillet, est mise à nu","A plot of about 30 ha, green in July, is bare")],
    [tr("févr. 2026","Feb 2026"),"d",L("https://mcbgroup.com/docs/default-source/press-release-doc/press-release---qair-mcb.pdf?sfvrsn=43fb260e_1",tr("Financement signé ; travaux depuis fin 2025, mise en service au second semestre 2026","Financing signed; works since the end of 2025, commissioning in the second half of 2026"))],
    [tr("7 mai 2026","7 May 2026"),"s",tr("La végétation a repris sur la plus grande partie de la parcelle ; deux taches de terre fraîche","Vegetation back on most of the plot; two fresh earth patches")],
    [tr("21 juil. 2026","21 Jul 2026"),"s",tr("Parcelle de nouveau à nu, découpée par un quadrillage régulier de pistes","Plot bare again, divided by a regular grid of tracks")],
    [tr("28 nov. 2026","28 Nov 2026"),"s",tr("Rangées sombres parallèles au nord ; environ la moitié sud encore sans rangées","Dark parallel rows in the northern part, roughly the southern half still without rows")]],
 d:tr("La parcelle, voisine d'une piste ovale, est probablement Stor'Sun 3 : taille, calendrier et district concordent. Les rangées ressemblent aux premiers panneaux.","The plot, next to an oval track, is probably Stor'Sun 3: size, timing and district match. The rows look like the first panels."),
 s:tr("L'emplacement exact. L'étude nomme le secteur, pas la parcelle : un contrôle sur le terrain est nécessaire.","The exact location. The assessment names the area, not the plot, so a ground check is needed.")},
{id:"petite-riviere",nom:tr("Centrale solaire, Petite Rivière","Solar plant, Petite Rivière"),lon:57.43,lat:-20.198,
 fiche:tr("Solaire · environ 12,6 ha · exploitant non confirmé","Solar · about 12.6 ha · operator not confirmed"),
 an:tr("Pas encore attribuable","Not attributable yet"),vu:tr("Panneaux en place sur toute la parcelle (28 nov. 2026)","Panels in place, whole plot (28 Nov 2026)"),
 t:[[tr("mars 2023","Mar 2023"),"d",L("https://solarquarter.com/2023/03/13/qair-signs-agreements-for-60-mwac-solar-photovoltaic-energy-facilities-and-battery-storage-systems-in-mauritius/",tr("Stor'Sun 4 prévu à Petite Rivière","Stor'Sun 4 planned in Petite Rivière"))],
    [tr("sept. 2024","Sep 2024"),"d",L("https://defimedia.info/energies-renouvelables-feu-vert-des-autorites-pour-trois-fermes-solaires",tr("Projet de 16 MW de Tianli Spinning autorisé à Petite Rivière","Tianli Spinning's 16 MW project approved in Petite Rivière"))+tr(", sur environ 24 ha",", on about 24 ha")],
    [tr("15 août 2025","15 Aug 2025"),"s",tr("Parcelle dégagée ; c'était une prairie en juin","Plot cleared; it was grassland in June")],
    [tr("28 nov. 2025","28 Nov 2025"),"s",tr("Les panneaux couvrent toute la parcelle, environ 12,6 ha","Panels cover the whole plot, about 12.6 ha")],
    [tr("26 févr. 2026","26 Feb 2026"),"s",tr("L'herbe a poussé entre les rangées ; disposition inchangée","Grass has grown between the rows; layout unchanged")]],
 d:tr("Les panneaux ont été posés en trois mois et demi environ, entre le 15 août et le 28 novembre 2025.","Panels were installed in about three and a half months, between 15 August and 28 November 2025."),
 s:tr("De quel projet il s'agit. Deux sont prévus dans le secteur, et aucun n'a été rattaché à la parcelle.","Which project this is. Two are planned in the area, and neither has been matched to the plot.")},
{id:"flic-en-flac",nom:tr("Contournement de Flic-en-Flac","Flic-en-Flac Bypass"),lon:57.38,lat:-20.287,
 fiche:tr("Route · 1,1 milliard de roupies pour la phase Pierrefonds-Flic-en-Flac, annoncé en 2024 · Road Development Authority","Road · MUR 1.1 billion for the Pierrefonds to Flic-en-Flac phase, as announced in 2024 · Road Development Authority"),
 an:tr("Juin 2025, juin 2026, puis fin 2026","June 2025, June 2026, then end of 2026"),vu:tr("1 km est sombre ; les 700 m ouest surtout en terre (8 nov. 2026)","Eastern 1 km dark; western 700 m mostly earth (8 Nov 2026)"),
 t:[[tr("mai 2024","May 2024"),"d",L("https://www.mbcradio.tv/article/vid%C3%A9o-phase-3-projet-la-vigie-la-brasserie-beaux-songes-flic-en-flac-link-road-visite-des",tr("Achèvement annoncé pour juin 2025","Completion announced by June 2025"))],
    [tr("18 déc. 2025","18 Dec 2025"),"d",L("https://rda.govmu.org/rda/?p=10280",tr("Ouverture du tronçon Pierrefonds-Cascavelle","Pierrefonds to Cascavelle section opened"))+" ; "+L("https://motors.mega.mu/news/infrastructures-inauguration-de-la-route-de-liaison-pierrefonds-cascavelle-20251223.html",tr("le reste attendu en juin 2026","the rest expected in June 2026"))],
    [tr("7 mai 2026","7 May 2026"),"s",tr("Bande de terre d'environ 1,7 km en lisière de forêt, absente en septembre 2025","Earth strip of about 1.7 km along the forest edge, absent in September 2025")],
    [tr("juil. 2026","Jul 2026"),"d",L("https://www.lemauricien.com/actualites/societe/flic-en-flac-prolongement-du-bypass-le-projet-dans-sa-phase-finale-malgre-la-polemique/712729/",tr("Achèvement annoncé avant la fin de l'année","Completion announced before the end of the year"))+" ; "+L("https://www.wazaa.mu/flic-en-flac-le-contournement-coupe-100-arbres-historiques-malgre-le-tolle-du-public/",tr("prolongement chiffré à 160 millions de roupies","extension costed at MUR 160 million"))],
    [tr("21 juil. 2026","21 Jul 2026"),"s",tr("La partie est devient sombre ; un rond-point se dessine","Eastern part turns dark; a roundabout takes shape")],
    [tr("8 nov. 2026","8 Nov 2026"),"s",tr("1 km est sombre jusqu'au rond-point ; les 700 derniers mètres vers la côte surtout en terre","Eastern 1 km dark up to the roundabout; the last 700 m towards the coast mostly earth")]],
 d:tr("La partie sombre a probablement été revêtue. La bande correspond à la liaison annoncée entre Cascavelle et la route côtière.","The dark part has probably been surfaced. The strip matches the announced link between Cascavelle and the coast road."),
 s:tr("Si la route était ouverte fin décembre. La dernière image claire date du 8 novembre.","Whether the road was open by the end of December. The latest clear image is from 8 November.")},
{id:"riviere-des-anguilles",nom:tr("Barrage de Rivière des Anguilles","Rivière des Anguilles Dam"),lon:57.55,lat:-20.465,
 fiche:tr("Barrage · estimations de 9 à 10 milliards de roupies dans la presse, 197,5 millions de dollars dans un rapport officiel","Dam · estimates from MUR 9 to 10 billion in the press, USD 197.5 million in an official report"),
 an:tr("Début fin 2026 ; achèvement en 2029","Start by the end of 2026; completion in 2029"),vu:tr("Pas de grands terrassements (21 juil. 2026)","No large earthworks (21 Jul 2026)"),
 t:[[tr("mars 2026","Mar 2026"),"d",L("https://www.lemauricien.com/actualites/societe/eau-approvisionnement-dans-le-sud-riviere-des-anguilles-dam-debut-des-travaux-annonce-pour-novembre/700647/",tr("Début des travaux annoncé vers novembre","Start of works announced for around November"))],
    [tr("5 juin 2026","5 Jun 2026"),"d",L("https://defimedia.info/riviere-des-anguilles-dam-lappel-doffres-suscite-des-interrogations",tr("Clôture de l'appel d'offres avec deux offres ; démarrage avant fin 2026 maintenu","Tender closes with two bids; start before the end of 2026 maintained"))],
    ["2026","d",tr("Achèvement en ","Completion in ")+L("https://publicutilities.govmu.org/Documents/Annual%20Report%202025%202026.pdf",tr("juin 2029","June 2029"))+tr(" ou "," or ")+L("https://lexpress.mu/node/559261",tr("novembre 2029","November 2029"))+tr(", selon la source",", depending on the source")],
    [tr("21 juil. 2026","21 Jul 2026"),"s",tr("Aucun grand terrassement visible dans la vallée","No large earthworks visible in the valley")]],
 d:tr("Cette image peut servir de référence « avant ».","This image can serve as the “before” reference."),
 s:tr("L'emprise exacte du barrage et du lac, et l'attribution du marché : aucune confirmation publique trouvée.","The exact footprint of the dam and lake, and whether the contract has been awarded: no public confirmation was found.")}];

// --- Bulle d'aide (la bulle commune de commun.js) ---
const b = $("bulle");
function dire(h, x, y) { b.innerHTML = h; b.style.opacity = 1; b.style.left = Math.max(8, Math.min(x + 14, innerWidth - b.offsetWidth - 10)) + "px"; b.style.top = Math.max(8, y - b.offsetHeight - 14) + "px"; }
const taire = () => b.style.opacity = 0;
addEventListener("scroll", taire, { passive: true });
function suivre(g, fn) { let w0 = 0; new ResizeObserver(() => { const w = g.clientWidth; if (w && w != w0) { w0 = w; fn(w); } }).observe(g); }
const SAT = "#0f62fe", OFF = "#b45309", COU = "#8a4b08";

// --- Carte des sites (présentation) : liens vers les pages produit ---
if ($("ile")) (() => {
  const lo = 57.28, la = -19.96, k = 560, c = Math.cos(20.25 * Math.PI / 180), X = l => (l - lo) * k * c + 4, Y = l => (la - l) * k, W = X(57.82), Ht = Y(-20.54);
  const s = $("ile"), dec = { "bagatelle": -9, "cote-dor": 9 };
  s.setAttribute("viewBox", `0 0 ${W.toFixed(0)} ${Ht.toFixed(0)}`);
  let h = `<path d="M${D.ile.map(p => X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1)).join("L")}Z"/>`;
  D.reservoirs.forEach((r, i) => { const xx = X(r.lon) + (dec[r.id] || 0); h += `<a href="eau/#${r.id}" aria-label="${r.nom}"><circle cx="${xx}" cy="${Y(r.lat)}" r="11" fill="${SAT}" stroke="#fff" stroke-width="2"/><text x="${xx}" y="${Y(r.lat) + 4}">${i + 1}</text></a>`; $("l-res").innerHTML += `<li><span class="num">${i + 1}</span><a href="eau/#${r.id}">${r.nom}</a></li>`; });
  SITES.forEach((r, i) => { const n = i + 5, xx = X(r.lon) + (dec[r.id] || 0); h += `<a href="chantiers/#${r.id}" aria-label="${r.nom}"><rect x="${xx - 10}" y="${Y(r.lat) - 10}" width="20" height="20" fill="#161616" stroke="#fff" stroke-width="2"/><text x="${xx}" y="${Y(r.lat) + 4}">${n}</text></a>`; $("l-cha").innerHTML += `<li><span class="num c">${n}</span><a href="chantiers/#${r.id}">${r.nom}</a></li>`; });
  s.innerHTML = h;
})();

if ($("lac")) $("lac").innerHTML = D.lac.map(([d, u]) => `<figure><img src="${img(u)}" alt="${tr("Mare aux Vacoas le", "Mare aux Vacoas on")} ${jour(d)}"><figcaption>${jour(d)} · ${d2(D.surf[d])} ${tr("km² d'eau", "km² of water")}</figcaption></figure>`).join("");

// --- Courbes de remplissage ---
const mil = m => T(m + "-15"), N0 = T("2023-01-01"), N1 = T("2027-01-05");
const SOURCE = { "official monthly mean": tr("Moyenne mensuelle officielle", "Official monthly average"), "radar": tr("Estimation radar", "Radar estimate") };
const bulletins = n => tr(`Moyenne de ${n} bulletin${n > 1 ? "s" : ""} officiel${n > 1 ? "s" : ""}`, `Average of ${n} official bulletin${n > 1 ? "s" : ""}`);
function niveau(g, r, nom) {
  suivre(g, w => {
    const G = 40, h = 180, y = v => 10 + h * (1 - v / 100), x = t => G + (t - N0) / (N1 - N0) * (w - G - 6); let s = "";
    const S = r.serie, bas = S.map(p => [x(mil(p[0])), r.bande[p[0].slice(5) - 1]]);
    s += `<path d="M${bas.map(p => p[0].toFixed(1) + "," + y(p[1][1]).toFixed(1)).join("L")}L${bas.slice().reverse().map(p => p[0].toFixed(1) + "," + y(p[1][0]).toFixed(1)).join("L")}Z" fill="#e4e8ee"/>`;
    [0, 20, 50, 100].forEach(v => s += `<line x1="${G}" x2="${w - 6}" y1="${y(v)}" y2="${y(v)}" stroke="${v == 20 ? "#8d8d8d" : "#e0e0e0"}" ${v == 20 ? 'stroke-dasharray="4 4"' : ""}/><text x="${G - 6}" y="${y(v) + 4}" text-anchor="end">${v}${PCT}</text>`);
    [2023, 2024, 2025, 2026].forEach(a => { const X = x(T(a + "-01-01")); s += `<line x1="${X}" x2="${X}" y1="${y(0)}" y2="${y(0) + 5}" stroke="#8d8d8d"/><text x="${X}" y="${y(0) + 18}">${a}</text>`; });
    s += `<path d="M${S.map(p => x(mil(p[0])).toFixed(1) + "," + y(p[1]).toFixed(1)).join("L")}" fill="none" stroke="${OFF}" stroke-width="2" stroke-linejoin="round"/>`;
    (r.radar || []).forEach(p => s += `<circle cx="${x(T(p[0]))}" cy="${y(p[1])}" r="${w < 500 ? 2.6 : 3.6}" fill="${SAT}" stroke="#fff" stroke-width="1"/>`);
    S.filter(p => p[2] == "radar").forEach(p => s += `<circle cx="${x(mil(p[0]))}" cy="${y(p[1])}" r="7" fill="none" stroke="${SAT}" stroke-width="2"/>`);
    g.innerHTML = `<svg height="${h + 34}" viewBox="0 0 ${w} ${h + 34}" role="img" aria-label="${nom} : ${tr("taux de remplissage mensuel depuis 2023, face à la fourchette 2015-2025", "monthly fill level since 2023, against the 2015 to 2025 range")}">${s}<line class="vis" y1="10" y2="${y(0)}" stroke="#6f6f6f" stroke-dasharray="3 3" visibility="hidden"/></svg>`;
    const sv = g.firstChild, vi = sv.querySelector(".vis");
    sv.onpointermove = ev => {
      const bx = sv.getBoundingClientRect(), px = ev.clientX - bx.left, p = S.reduce((a, c) => Math.abs(x(mil(c[0])) - px) < Math.abs(x(mil(a[0])) - px) ? c : a), X = x(mil(p[0])), q = r.bande[p[0].slice(5) - 1], ra = (r.radar || []).filter(z => z[0].slice(0, 7) == p[0]);
      vi.setAttribute("x1", X); vi.setAttribute("x2", X); vi.setAttribute("visibility", "visible");
      dire(`<b>${moisL(p[0])} : ${P(p[1])}</b><br>${p[2] == "bulletins" ? bulletins(p[3]) : SOURCE[p[2]]}${ra.length && p[2] != "radar" ? `<br>Radar : ${ra.map(z => Math.round(z[1]) + PCT).join(", ")}` : ""}<br>${tr("Même mois", "Same month")}, ${q[3] == 11 ? 2015 : 2020}–2025 : ${f(q[0])} ${tr("à", "to")} ${P(q[1])}`.replace(/ : /g, EN ? ": " : " : "), bx.left + X, ev.clientY);
    };
    sv.onpointerleave = () => { taire(); vi.setAttribute("visibility", "hidden"); };
  });
}
if ($("g-total")) niveau($("g-total"), D.total, tr("Les sept réservoirs", "All seven reservoirs"));

if ($("res")) D.reservoirs.forEach(r => {
  const o = r.dernier, q = r.bande[o[0].slice(5, 7) - 1], e = document.createElement("article"), ec = Math.round(o[1] - q[2]), fin = new Date(T(o[0]) + r.jours20 * 864e5), an = q[3] == 11 ? 2015 : 2020;
  e.className = "res"; e.id = r.id;
  const moisUsuel = EN ? MO[o[0].slice(5, 7) - 1] : `de ${MOL[o[0].slice(5, 7) - 1]}`;
  e.innerHTML = `<div class="res-tete"><h3>${r.nom}</h3><span class="aide">${tr("Capacité", "Capacity")} ${d2(r.cap)} ${tr("millions de m³", "million m³")}</span></div>
  <div class="mesures"><div><b>${P(o[1])}</b>${tr("rempli le", "full,")} ${jour(o[0])}<br><a href="${o[2]}">source</a></div>
  <div><b>${ec < 0 ? "−" : "+"}${Math.abs(ec)} pts</b>${tr(`face au niveau habituel ${moisUsuel}`, `against the usual ${moisUsuel} level`)}<br>${tr("moyenne", "average")} ${an}–2025 : ${P(Math.round(q[2]))}</div>
  <div><b>${r.rythme < 0 ? "−" : "+"}${d1(Math.abs(r.rythme))} pts</b>${tr("par 30 jours", "per 30 days")}<br>${tr("rythme depuis le", "pace since")} ${jour(r.debut[0])}</div>
  ${r.jours20 ? `<div><b>${MOL[fin.getUTCMonth()].replace(/^./, c => c.toUpperCase())} ${fin.getUTCFullYear()}</b>${tr("20 % atteints à ce rythme", "20% reached at this pace")}<br>${tr("pas une prévision", "not a forecast")}</div>` : ""}</div>
  <p>${TXT[r.id]} ${tr("Erreur type du radar", "Typical radar error")} : ${d1(r.erreur)} ${tr("points", "points")}.</p><div class="gr"></div>
  <details><summary>${tr("Valeurs mensuelles et sources, 2026", "Monthly values and sources, 2026")}</summary><div class="defile"><table><thead><tr><th>${tr("Mois", "Month")}</th><th class="n">${tr("Niveau", "Level")}</th><th>Source</th><th class="n">Radar</th><th class="n">${tr("Moyenne", "Average")} ${an}–25</th></tr></thead><tbody>${r.serie.filter(p => p[0] >= "2026").map(p => {
    const ra = r.radar.filter(z => z[0].slice(0, 7) == p[0]);
    return `<tr><td>${moisL(p[0])}</td><td class="n">${P(p[1])}</td><td>${p[2] == "radar" ? SOURCE.radar : p[3] + " bulletin" + (p[3] > 1 ? "s" : "")}</td><td class="n">${ra.length ? Math.round(ra.reduce((a, z) => a + z[1], 0) / ra.length) + PCT : "–"}</td><td class="n">${Math.round(r.bande[p[0].slice(5) - 1][2])}${PCT}</td></tr>`;
  }).join("")}</tbody></table></div></details>`;
  if (EN) e.innerHTML = e.innerHTML.replace(/ : /g, ": ");
  $("res").append(e); niveau(e.querySelector(".gr"), r, r.nom);
});

// --- Pluie ---
if ($("g-pluie")) suivre($("g-pluie"), w => {
  const g = $("g-pluie"), G = 44, h = 140, mx = Math.max(...D.pluie.map(p => p[3])) * 1.02, y = v => 8 + h * (1 - Math.min(v, mx) / mx), pas = (w - G - 6) / 48; let s = "";
  [0, 100, 200].forEach(v => s += `<line x1="${G}" x2="${w - 6}" y1="${y(v)}" y2="${y(v)}" stroke="${v == 100 ? "#6f6f6f" : "#e0e0e0"}"/><text x="${G - 6}" y="${y(v) + 4}" text-anchor="end">${v}${PCT}</text>`);
  D.pluie.forEach(p => { const i = (p[0].slice(0, 4) - 2023) * 12 + +p[0].slice(5) - 1; s += `<rect x="${G + i * pas + 1}" width="${Math.max(2, pas - 2)}" y="${y(p[3])}" height="${y(0) - y(p[3])}" fill="${p[2] == "official" ? "#2f6bc4" : "#a8c6e5"}"/>`; });
  [2023, 2024, 2025, 2026].forEach((a, i) => s += `<text x="${G + i * 12 * pas}" y="${y(0) + 18}">${a}</text>`);
  g.innerHTML = `<svg height="${h + 32}" viewBox="0 0 ${w} ${h + 32}" role="img" aria-label="${tr("Pluie mensuelle en part de la moyenne de long terme", "Monthly rainfall as a share of the long-term average")}">${s}</svg>`;
  const sv = g.firstChild;
  sv.onpointermove = ev => { const bx = sv.getBoundingClientRect(), i = Math.floor((ev.clientX - bx.left - G) / pas), m = `${2023 + Math.floor(i / 12)}-${String(i % 12 + 1).padStart(2, "0")}`, p = D.pluie.find(z => z[0] == m); p ? dire(`<b>${moisL(m)} : ${f(Math.round(p[1]))} mm</b><br>${P(p[3])} ${tr("de la moyenne", "of average")}<br>${p[2] == "official" ? tr("Officiel", "Official") : tr("Estimation satellite", "Satellite estimate")}`.replace(EN ? " : " : "\u0000", ": "), ev.clientX, ev.clientY) : taire(); };
  sv.onpointerleave = taire;
});

// --- Zones ---
if ($("z-m1")) (() => {
  const Q = D.zones, V = Q.zones, an = Q.an;
  const E = {
    A: [tr("Un jour sur deux, 3 h – 8 h", "Every other day, 03:00–08:00"), "#08306b"],
    AB: [tr("Un jour sur deux à Saint-Pierre ; horaires réduits à Moka", "Every other day in Saint-Pierre; reduced hours in Moka"), "#08306b"],
    B: [tr("Horaires réduits, 5 à 6 h par jour", "Reduced hours, 5 to 6 a day"), "#2f74b5"],
    R: [tr("Horaires réduits dans une partie de la zone", "Reduced hours in part of the area"), "#8db9de"],
    N: [tr("4 h – 7 h et 16 h – 19 h", "04:00–07:00 and 16:00–19:00"), "#d3e3f1"],
    E: [tr("4 h – 7 h et 16 h – 19 h", "04:00–07:00 and 16:00–19:00"), "#d3e3f1"],
    S: [tr("5 h – 8 h et 17 h – 19 h", "05:00–08:00 and 17:00–19:00"), "#d3e3f1"],
    P: [tr("4 h – 8 h et 16 h – 20 h", "04:00–08:00 and 16:00–20:00"), "#d3e3f1"]
  };
  const matinSoir = tr("Matin et fin d'après-midi", "Morning and late afternoon");
  const W = { A: tr("Un jour sur deux", "Every other day"), AB: tr("Un jour sur deux ou réduit", "Every other day or reduced"), B: tr("Réduit, 5 à 6 h par jour", "Reduced, 5–6 hours a day"), R: tr("Réduit dans une partie de la zone", "Reduced in part of the area"), N: matinSoir, E: matinSoir, S: matinSoir, P: matinSoir };
  document.querySelectorAll(".z-an").forEach(e => e.textContent = an);
  $("z-n").textContent = V.length; $("z-rho").textContent = d2(Q.stabilite.toutes); $("z-rhoh").textContent = d2(Q.stabilite.hotels); $("z-nh").textContent = V.filter(z => z.chambres >= 100).length;
  const lo = D.ile.map(p => p[0]), la = D.ile.map(p => p[1]), x0 = Math.min(...lo), y1 = Math.max(...la), k = 300 / (Math.max(...lo) - x0), ky = k * 1.066, h = (y1 - Math.min(...la)) * ky, x = v => 10 + (v - x0) * k, y = v => 10 + (y1 - v) * ky;
  const fond = `<path d="M${D.ile.map(p => x(p[0]).toFixed(1) + "," + y(p[1]).toFixed(1)).join("L")}Z"/>`;
  const cercles = (g, rayon, coul) => {
    g.setAttribute("viewBox", `0 0 320 ${(h + 20).toFixed(0)}`);
    const Ls = V.map((z, i) => [z, i, rayon(z)]).filter(a => a[2]).sort((a, b) => b[2] - a[2]);
    g.innerHTML = fond + Ls.map(([z, i, r]) => `<circle data-i="${i}" cx="${x(z.lon).toFixed(1)}" cy="${y(z.lat).toFixed(1)}" r="${r.toFixed(1)}" fill="${coul(z)}" fill-opacity=".88"/>`).join("");
    const m = ev => { const i = ev.target.dataset.i; if (i == null) return taire(); const z = V[i]; dire(`<b>${zone(z.z)}</b><br>${z.chambres ? f(z.chambres) + tr(" chambres d'hôtel", " hotel rooms") : tr("Aucun hôtel agréé", "No licensed hotel")}<br>${z.jours} ${tr(`jours avec un avis en ${an}`, `days with a notice in ${an}`)}<br>${tr("Eau", "Water")}${EN ? ":" : " :"} ${E[z.eau][0]}`, ev.clientX, ev.clientY); };
    g.onpointermove = m; g.onpointerdown = m; g.onpointerleave = taire;
  };
  cercles($("z-m1"), z => z.chambres ? Math.sqrt(z.chambres) * .5 : 0, () => SAT);
  cercles($("z-m2"), z => Math.sqrt(z.jours) * 1.55, () => COU);
  cercles($("z-m3"), () => 9, z => E[z.eau][1]);
  $("z-cle").innerHTML = [["A", tr("Un jour sur deux, 5 h", "Every other day, 5 hours")], ["B", E.B[0]], ["R", E.R[0]], ["N", matinSoir]].map(([c, t]) => `<span><b class="bd" style="background:${E[c][1]}"></b>${t}</span>`).join("");
  const zz = n => V.find(q => q.z.startsWith(n)), Hh = V.filter(q => q.chambres >= 1000), mx = Hh.reduce((a, b) => a.jours > b.jours ? a : b), mg = Hh.reduce((a, b) => a.chambres > b.chambres ? a : b), fl = zz("Flic");
  const mav = D.reservoirs.find(r => r.id == "mare-aux-vacoas").dernier;
  $("z-constats").innerHTML = tr(
    `<div><b>${zone(mx.z)}</b>Parmi les zones de plus de 1 000 chambres, la plus souvent citée : ${mx.jours} jours avec un avis, pour ${f(mx.chambres)} chambres.</div><div><b>${zone(mg.z)}</b>La plus grande zone hôtelière, ${f(mg.chambres)} chambres, et l'une des moins citées : ${mg.jours} jours avec un avis.</div><div><b>${zone(fl.z)}</b>${f(fl.chambres)} chambres et ${fl.jours} jours avec un avis, dans une zone <a href="https://5plus.mu/six-heures-par-jour-dans-plusieurs-regions-de-lile-des-mercredi-20260613-1556">alimentée, selon la presse, par Mare aux Vacoas</a>, le plus grand réservoir de l'île, rempli à ${P(mav[1])} le ${jour(mav[0])}.</div>`,
    `<div><b>${mx.z}</b>Among the areas with over 1,000 rooms, the one most often listed: ${mx.jours} days with a notice, for ${f(mx.chambres)} rooms.</div><div><b>${mg.z}</b>The largest hotel area, ${f(mg.chambres)} rooms, and one of the least listed: ${mg.jours} days with a notice.</div><div><b>${fl.z}</b>${f(fl.chambres)} rooms and ${fl.jours} days with a notice, in an area <a href="https://5plus.mu/six-heures-par-jour-dans-plusieurs-regions-de-lile-des-mercredi-20260613-1556">reported as supplied by Mare aux Vacoas</a>, the island’s largest reservoir, ${P(mav[1])} full on ${jour(mav[0])}.</div>`);
  $("z-bloc").innerHTML = `<div class="defile"><table class="freq zt"><thead><tr><th>${tr("Zone", "Area")}</th><th class="n">${tr("Chambres d'hôtel", "Hotel rooms")}</th><th>${tr("Eau du robinet", "Tap water")}</th><th class="n">${tr("Jours avec<br>un avis,", "Days with<br>a notice,")} ${an}</th><th class="n">${tr("Soir<br>ou nuit", "Evening<br>or night")}</th><th>${tr("Avis par an*", "Notices per year*")}</th></tr></thead><tbody id="z-tab"></tbody></table></div>`;
  let tri = "chambres", tout = 0;
  const tab = () => {
    const o = { A: 0, AB: 1, B: 2, R: 3 }, Ls = V.filter(q => tout || q.chambres).sort((a, b) => tri == "eau" ? (o[a.eau] ?? 4) - (o[b.eau] ?? 4) || b.chambres - a.chambres : b[tri] - a[tri]);
    $("z-tri").innerHTML = [["chambres", tr("Trier par chambres", "Sort by rooms")], ["jours", tr("Trier par jours avec un avis", "Sort by days with a notice")], ["eau", tr("Trier par restriction d'eau", "Sort by water restriction")]].map(([c, t]) => `<button data-t="${c}" aria-pressed="${tri == c}">${t}</button>`).join("") + `<button data-t="*" aria-pressed="${!!tout}">${tout ? tr("Masquer les zones sans hôtel", "Hide areas without hotels") : tr("Afficher les zones sans hôtel", "Show areas without hotels")}</button>`;
    $("z-tab").innerHTML = Ls.map(q => { const M = Math.max(...q.hist, 1); return `<tr><td>${zone(q.z)}</td><td class="n">${q.chambres ? f(q.chambres) : "–"}</td><td>${W[q.eau]}</td><td class="n">${q.jours}</td><td class="n">${Math.round(100 * q.soir / q.n)}${PCT}</td><td style="white-space:nowrap"><span class="mb" aria-hidden="true">${q.hist.map(v => `<i style="height:${Math.round(26 * v / M)}px"></i>`).join("")}</span><span class="mbt">${q.hist.join(" · ")}</span></td></tr>`; }).join("");
  };
  $("z-tri").onclick = ev => { const t = ev.target.dataset.t; if (!t) return; t == "*" ? tout = 1 - tout : tri = t; tab(); };
  tab();
})();

// --- Coupures de courant ---
if ($("c-chapeau")) (() => {
  const K = D.coupures, c = K.compar, a = +K.an;
  $("c-chapeau").innerHTML = tr(
    `Le Central Electricity Board publie sur son site les coupures de courant par localité. <b>${f(K.n)}</b> avis locaux ont été relevés en ${a}, pour une durée typique de <b>${d1(K.mediane)}</b> heures. Sur les sept mois couverts en entier chaque année, les avis ont augmenté de <b>${Math.round(100 * (c[a] / c[a - 1] - 1))}${PCT}</b> entre ${a - 1} et ${a}.`,
    `The Central Electricity Board lists power cuts by locality on its website. <b>${f(K.n)}</b> local notices were recorded in ${a}, for a typical duration of <b>${d1(K.mediane)}</b> hours. Over the seven months fully covered in every year, notices rose <b>${Math.round(100 * (c[a] / c[a - 1] - 1))}%</b> from ${a - 1} to ${a}.`);
  $("c-apres").textContent = Math.round(100 * K.apres[0] / K.apres[1]) + PCT;
  $("c-an").textContent = a;
  $("c-dis").innerHTML = `<div class="defile"><table class="freq"><thead><tr><th>District</th><th class="n">${tr("Avis", "Notices")}</th><th class="n">${tr("Pour 10 000 habitants", "Per 10,000 people")}</th><th class="n">${tr("Durée typique", "Typical duration")}</th><th class="n">${tr("Heures, tous avis", "Hours, all notices")}</th></tr></thead><tbody>${K.districts.map(d => `<tr><td>${d.d}</td><td class="n">${f(d.n)}</td><td class="n">${d1(d.taux)}</td><td class="n">${d1(+d.med.toFixed(1))} h</td><td class="n">${f(d.h)}</td></tr>`).join("")}</tbody></table></div>`;
  $("c-loc").textContent = K.localites.filter(l => l[1] != "Rodrigues").slice(0, 5).map(l => `${l[0]} (${l[2]})`).join(", ");
  // Fiabilité officielle du CEB (heures sans courant par client et par an)
  const FIAB = [[tr("Nord", "North"), [2.58, 4.05, 3.16, 2.94, 3.32], 1.03], [tr("Centre", "Centre"), [2.49, 2.38, 2.62, 3.71, 4.25], 2.35], [tr("Sud", "South"), [3.31, 2.91, 3.29, 3.38, 4.44], 2.03]];
  $("c-fiab").innerHTML = FIAB.map(([r, v, n]) => `<tr><td>${r}</td>${v.map(x => `<td class="n">${d2(x)} h</td>`).join("")}<td class="n">${d2(n)}</td></tr>`).join("");
  // Tension sur le réseau (articles de presse en français, chiffres du CEB)
  const RES = [
    [tr("23 déc. 2026", "23 Dec 2026"), L("https://defimedia.info/coupures-delectricite-le-ceb-ecarte-tout-delestage-malgre-un-pic-de-6056-mw", tr("Coupures dans plusieurs régions, attribuées par le CEB à des fusibles ; pas de délestage signalé", "Cuts in several regions, attributed by the CEB to fuses; no load shedding reported")), `${d1(605.6)} MW`, "–"],
    [tr("22 déc. 2026", "22 Dec 2026"), L("https://defimedia.info/electricite-un-record-de-606-megawatts-enregistre-mardi-soir", tr("Demande record", "Record demand")) + " ; " + L("https://ionnews.mu/la-ceb-passe-en-alerte-jaune-ce-mardi-cest-la-quatrieme-fois-en-un-mois/", tr("quatrième alerte jaune en un mois environ", "fourth yellow alert in about a month")), "606 MW", "–"],
    [tr("7 déc. 2026", "7 Dec 2026"), L("https://defimedia.info/electricite-le-ceb-passe-en-alerte-jaune-la-demande-pourrait-atteindre-530-mw-ce-soir", tr("Alerte jaune", "Yellow alert")) + tr(", plusieurs unités indisponibles", ", several units unavailable"), tr("525-530 MW, attendus", "525–530 MW, expected"), `${d1(16.2)} MW`],
    [tr("2 déc. 2026", "2 Dec 2026"), L("https://defimedia.info/reseau-electrique-le-ceb-declenche-lalerte-jaune-ce-mercredi", tr("Alerte jaune", "Yellow alert")), tr("520-530 MW, attendus", "520–530 MW, expected"), "–"],
    [tr("20 nov. 2026", "20 Nov 2026"), L("https://fr.allafrica.com/stories/202611200574.html", tr("Alerte jaune", "Yellow alert")) + tr(" après la panne d'un moteur à Nicolay", " after an engine failure at Nicolay"), tr("520 MW environ", "520 MW, approx."), tr("16 MW environ", "16 MW, approx.")],
    [tr("févr. 2026", "Feb 2026"), L("https://fr.allafrica.com/stories/202611180579.html", tr("Pic précédent", "Previous peak")), `${d1(560.3)} MW`, "–"]];
  if (EN) RES.forEach(r => r[1] = r[1].replace(" ; ", "; "));
  $("c-reseau").innerHTML = RES.map(r => `<tr><td style="white-space:nowrap">${r[0]}</td><td>${r[1]}</td><td class="n">${r[2]}</td><td class="n">${r[3]}</td></tr>`).join("");
  suivre($("g-coupures"), w => {
    const g = $("g-coupures"), G = 36, h = 150, mx = 350, y = v => 8 + h * (1 - v / mx), N = K.mois.length, pas = (w - G - 6) / N; let s = "";
    [0, 100, 200, 300].forEach(v => s += `<line x1="${G}" x2="${w - 6}" y1="${y(v)}" y2="${y(v)}" stroke="#e0e0e0"/><text x="${G - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`);
    K.mois.forEach((p, i) => { s += `<rect x="${G + i * pas + 1}" width="${Math.max(2, pas - 2)}" y="${y(p.n)}" height="${y(0) - y(p.n)}" fill="${p.complet ? COU : "#e3c9a4"}"/>`; if (p.m.endsWith("-01")) s += `<text x="${G + i * pas}" y="${y(0) + 18}">${p.m.slice(0, 4)}</text>`; });
    g.innerHTML = `<svg height="${h + 32}" viewBox="0 0 ${w} ${h + 32}" role="img" aria-label="${tr("Avis locaux de coupure de courant par mois depuis 2023", "Local power cut notices per month since 2023")}">${s}</svg>`;
    const sv = g.firstChild;
    sv.onpointermove = ev => { const bx = sv.getBoundingClientRect(), p = K.mois[Math.floor((ev.clientX - bx.left - G) / pas)]; p ? dire(`<b>${moisL(p.m)}${EN ? ":" : " :"} ${p.n} ${tr("avis", "notices")}</b><br>${f(p.h)} ${tr("heures annoncées", "hours announced")}${p.complet ? "" : `<br>${tr(`Liste lue ${p.couv} % des jours`, `List read on ${p.couv}% of days`)}`}`, ev.clientX, ev.clientY) : taire(); };
    sv.onpointerleave = taire;
  });
})();

// --- Chantiers ---
if ($("b-tab")) $("b-tab").innerHTML = SITES.map(s => `<tr><td><a href="#${s.id}">${s.nom}</a></td><td>${s.an}</td><td>${s.vu}</td></tr>`).join("");
if ($("sites")) SITES.forEach(s => {
  const I = D.chantiers[s.id], e = document.createElement("article"); e.className = "site"; e.id = s.id;
  e.innerHTML = `<h3>${s.nom}</h3><p class="annonce">${s.fiche}</p><div class="vue-site"><figure><img src="${img(I[0][1])}" loading="lazy" alt="${s.nom}, ${jour(I[0][0])}"><figcaption>${tr("Avant", "Before")}${EN ? ":" : " :"} ${jour(I[0][0])}</figcaption></figure><figure><img alt="" loading="lazy"><figcaption></figcaption></figure></div>
  ${I.length > 2 ? `<div class="dates" role="group" aria-label="${tr("Choisir la seconde image", "Choose the second image")}">${I.slice(1).map(([d]) => `<button type="button" data-d="${d}">${jour(d)}</button>`).join("")}</div>` : ""}
  <ol class="jalons">${s.t.map(([d, k, x]) => `<li class="${k}"><time>${d}</time><span>${k == "s" ? "Satellite" : "Document"}</span><p>${EN ? x.replace(" ; ", "; ") : x}</p></li>`).join("")}</ol>
  <div class="niveaux"><div><h4>${tr("Déduit", "Deduced")}</h4><p>${s.d}</p></div><div><h4>${tr("Supposé", "Assumed")}</h4><p>${s.s}</p></div></div>`;
  const fg = e.querySelectorAll("figure")[1];
  const mettre = d => { const i = I.find(x => x[0] == d); fg.firstChild.src = img(i[1]); fg.firstChild.alt = `${s.nom}, ${jour(d)}`; fg.lastChild.textContent = (d == I.at(-1)[0] ? tr("Dernière image claire : ", "Latest clear image: ") : "") + jour(d); e.querySelectorAll("button").forEach(bt => bt.setAttribute("aria-pressed", bt.dataset.d == d)); };
  e.querySelectorAll("button").forEach(bt => bt.onclick = () => mettre(bt.dataset.d));
  mettre(I.at(-1)[0]); $("sites").append(e);
});

// --- Présentation : une carte par produit, avec son chiffre du moment ---
if ($("produits")) {
  const tot = D.total.dernier, K = D.coupures, a = +K.an, hausse = Math.round(100 * (K.compar[a] / K.compar[a - 1] - 1));
  $("chiffre-eau").textContent = P(tot[1]);
  $("legende-eau").textContent = tr(`remplissage des sept réservoirs le ${jour(tot[0])}, contre 64,6 % un an plus tôt`, `fill level of the seven reservoirs on ${jour(tot[0])}, against 64.6% a year earlier`);
  $("visuel-eau").innerHTML = `<img src="${img(D.lac.at(-1)[1])}" alt="${tr("Mare aux Vacoas le", "Mare aux Vacoas on")} ${jour(D.lac.at(-1)[0])}">`;
  $("chiffre-coupures").textContent = f(K.n);
  $("legende-coupures").textContent = tr(`avis de coupure de courant en ${a}, ${hausse > 0 ? "+" : ""}${hausse} % sur les mois comparables`, `power cut notices in ${a}, ${hausse > 0 ? "+" : ""}${hausse}% over comparable months`);
  const mx = Math.max(...K.mois.map(m => m.n)), n = K.mois.length;
  $("visuel-coupures").innerHTML = `<svg viewBox="0 0 ${n * 6} 100" preserveAspectRatio="none" aria-hidden="true">${K.mois.map((m, i) => `<rect x="${i * 6 + 1}" width="4" y="${100 - 92 * m.n / mx}" height="${92 * m.n / mx}" fill="${m.complet ? COU : "#e3c9a4"}"/>`).join("")}</svg>`;
  const derniere = Object.values(D.chantiers).map(l => l.at(-1)[0]).sort().at(-1);
  $("chiffre-chantiers").textContent = f(SITES.length);
  $("legende-chantiers").textContent = tr(`chantiers suivis ; dernière image claire le ${jour(derniere)}`, `sites tracked; latest clear image ${jour(derniere)}`);
  $("visuel-chantiers").innerHTML = `<img src="${img(D.chantiers["storsun-3"].at(-1)[1])}" alt="Stor'Sun 3, ${jour(D.chantiers["storsun-3"].at(-1)[0])}">`;
  const Z = D.zones.zones, grandes = Z.filter(z => z.chambres >= 1000), top = grandes.reduce((x, y) => x.jours > y.jours ? x : y);
  $("chiffre-zones").textContent = f(top.jours);
  $("legende-zones").textContent = tr(`jours avec un avis de coupure en ${D.zones.an} à ${zone(top.z)}, la zone de plus de 1 000 chambres la plus citée`, `days with a power cut notice in ${D.zones.an} in ${top.z}, the most listed area with over 1,000 rooms`);
  const lo = D.ile.map(p => p[0]), la = D.ile.map(p => p[1]), x0 = Math.min(...lo), y1 = Math.max(...la), k = 300 / (Math.max(...lo) - x0), hh = (y1 - Math.min(...la)) * k * 1.066;
  const X = v => 10 + (v - x0) * k, Y = v => 10 + (y1 - v) * k * 1.066;
  $("visuel-zones").innerHTML = `<svg viewBox="0 0 320 ${Math.round(hh + 20)}" aria-hidden="true"><path d="M${D.ile.map(p => X(p[0]).toFixed(1) + "," + Y(p[1]).toFixed(1)).join("L")}Z" fill="#e8ecf1"/>${Z.filter(z => z.jours).sort((x, y) => y.jours - x.jours).map(z => `<circle cx="${X(z.lon).toFixed(1)}" cy="${Y(z.lat).toFixed(1)}" r="${(Math.sqrt(z.jours) * 1.5).toFixed(1)}" fill="${COU}" fill-opacity=".75" stroke="#fff"/>`).join("")}</svg>`;
}

// Arrivée par un lien vers une section (#eau, #chantiers…) : y aller une fois la page dessinée
if (location.hash) { const cible = document.querySelector(location.hash); if (cible) cible.scrollIntoView(); }
})();
