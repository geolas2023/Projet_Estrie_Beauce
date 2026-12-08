/* Atlas PACES Estrie-Beauce (gabarit PACES CMM) — onglet Archéologie.
   Données ouvertes (licence CC-BY 4.0) chargées à la demande depuis Données Québec.
   Les couches à diffusion restreinte (ISAQ complet, rapports) seront ajoutées seulement avec l'autorisation du ministère. */
(() => {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
  const CMM = (window.ATLAS_CONFIG && window.ATLAS_CONFIG.filtre) || [-73.25, 44.95, -69.95, 46.75]; // emprise de filtrage (config.js)
  const DQ = 'https://www.donneesquebec.ca/recherche/dataset/';
  const VM = 'https://donnees.montreal.ca/fr/dataset/';
  const COUCHES = [
    { id: 'classes', nom: 'Sites patrimoniaux classés (dont sites archéologiques)', org: 'Ministère de la Culture et des Communications', type: 'fill', couleur: '#1f6f8b',
      url: DQ + '578d182d-4897-4c11-aa7f-ee0cfed222a0/resource/5abd7e57-bfeb-49ba-a76c-93d961ae0633/download/sites_classes_pg.geojson',
      fiche: DQ + '578d182d-4897-4c11-aa7f-ee0cfed222a0', props: mcc },
    { id: 'declares', nom: 'Sites patrimoniaux déclarés', org: 'Ministère de la Culture et des Communications', type: 'fill', couleur: '#2a9d8f',
      url: DQ + 'b35078ae-f1a6-4f9a-a9d2-b00244ae1e84/resource/059897d4-f927-4c30-b345-bf6810f2d00f/download/sites_declares_pg.geojson',
      fiche: DQ + 'b35078ae-f1a6-4f9a-a9d2-b00244ae1e84', props: mcc },
  ];
  // Rapports de la Bibliothèque numérique en archéologie (MCC) : fiches et positions (diffusion autorisée)
  const BNA_URL = 'data/archeo/bna_rapports.geojson?v=' + (window.ATLAS_V || '');
  const BNA = { id: 'bna', nom: 'Rapports d\'interventions archéologiques (Bibliothèque numérique, MCC)', org: 'Ministère de la Culture et des Communications — Bibliothèque numérique en archéologie', type: 'point', couleur: '#5b2a86',
    fiche: 'https://biblioisaq.mcc.gouv.qc.ca/',
    props: (p) => [['Titre', p.titre], ['Description', p.sujet], ['Auteur', p.auteur], ['Date', p.date], ['Type', p.type_doc], ['Site', p.site], ['Code Borden', p.borden], ['Municipalité', p.municipalite], ['Position', p.precision], ['Fichiers', p.fichiers ? p.fichiers + ' archive(s), ' + (p.octets / 1e9).toFixed(2) + ' Go' : 'aucun en ligne'], ['Rapport', p.lien]] };
  function mcc(p) { return [['Nom', p.nom_bien], ['Statut', p.statut_juridique_princ], ['Date du statut', p.date_attri_stat_jurid_princ], ['Municipalité', p.municipalite], ['Répertoire du patrimoine culturel', p.url_rpcq]]; }

  const pret = () => new Promise((res) => { const t = setInterval(() => { const m = window.atlasMap; if (m && m.loaded() && m.getSource('quat')) { clearInterval(t); res(m); } }, 150); });
  let proj = null;
  async function mtm8() {
    if (proj) return proj;
    const p4 = (await import('https://cdn.jsdelivr.net/npm/proj4@2.11.0/+esm')).default;
    p4.defs('EPSG:32188', '+proj=tmerc +lat_0=0 +lon_0=-73.5 +k=0.9999 +x_0=304800 +y_0=0 +ellps=GRS80 +units=m +no_defs');
    proj = p4('EPSG:32188', 'EPSG:4326'); return proj;
  }
  const mapC = (c, f) => (typeof c[0] === 'number' ? f(c) : c.map((x) => mapC(x, f)));
  function dansCMM(g) { let ok = false; mapC(g.coordinates, (p) => { if (p[0] > CMM[0] && p[0] < CMM[2] && p[1] > CMM[1] && p[1] < CMM[3]) ok = true; return p; }); return ok; }

  async function charger(c) {
    const g = await (await fetch(c.url)).json();
    let tr = null; if (c.mtm8) tr = await mtm8();
    g.features = (g.features || []).filter((f) => f.geometry).map((f) => {
      if (tr) f.geometry.coordinates = mapC(f.geometry.coordinates, (p) => tr.forward([p[0], p[1]]));
      f.properties = Object.assign({}, f.properties, { _c: c.id }); return f;
    }).filter((f) => dansCMM(f.geometry));
    delete g.crs; return g;
  }

  // Géologie et schémas tirés des rapports (lecture des PDF) ; figures servies par lectures partielles d'un seul fichier sur R2
  const FIG_URL = 'data/archeo/figures_bna_v9';
  const js = (v, d) => { if (v == null || v === '') return d; if (typeof v !== 'string') return v; try { return JSON.parse(v); } catch (e) { return d; } };
  function geoRapport(p) {
    const mats = js(p.mats, {}); const strat = js(p.strat, []); const figs = js(p.figs, []);
    const tot = Object.values(mats).reduce((a, b) => a + b, 0);
    if (p.texte == null && !tot && !strat.length && !figs.length && !p.log) return '';
    let h = '';
    const log = js(p.log, []);
    if (log.length && p.log_n >= 4) h += logSVG(log, p.log_n, js(p.log_src, []));
    else if (tot) h += '<div class="arch-vide">Pas de profondeurs chiffrées dans le rapport ; matériaux décrits : ' + Object.keys(mats).map(esc).join(', ') + '.</div>';
    if (strat.length) h += '<div class="arch-sous">Extraits du rapport</div><ul class="arch-strat">' + strat.slice(0, 8).map((x) => `<li>« ${esc(x.s.length > 320 ? x.s.slice(0, 320) + '…' : x.s)} » <span>p. ${x.p}</span></li>`).join('') + '</ul>';
    if (figs.length) h += '<div class="arch-figs">' + figs.map((f, i) => `<figure data-b="${f.b ?? ''}" data-o="${f.o}" data-l="${f.l}" title="${esc(f.cap)}"><div class="arch-fig-img">…</div><figcaption>${esc(f.cap.slice(0, 90))} (p. ${f.p})</figcaption></figure>`).join('') + '</div>';
    if (!h) h = `<div class="arch-vide">${p.texte === 'non' ? 'Rapport numérisé sans texte lisible : description géologique à extraire par OCR.' : (p.fichiers ? 'Aucune description stratigraphique repérée dans le rapport.' : 'Pas de fichier PDF disponible pour ce rapport.')}</div>`;
    return `<div class="arch-geo-r"><b>Géologie et stratigraphie (rapport)</b>${h}</div>`;
  }
  // Colonne stratigraphique type (profondeurs tirées des descriptions du rapport)
  // couleurs des unités de la légende de la carte de surface (Remblai, O, MGa, MGb, At, Gx, Tc, R)
  const LITHO = { remblai: ['rgb(200,200,200)', 'Remblai', 'Remblai'], 'sol organique': ['rgb(204,204,204)', 'Sol organique / terre végétale', 'O'], sable: ['rgb(255,230,0)', 'Sable', 'At'], silt: ['rgb(178,230,255)', 'Silt / limon', 'MGb'],
    argile: ['rgb(102,230,255)', 'Argile', 'MGa'], gravier: ['rgb(255,128,38)', 'Gravier', 'Gx'], till: ['rgb(76,204,0)', 'Till', 'Tc'], roc: ['rgb(255,0,0)', 'Roc', 'R'] };
  const legendeLitho = () => '<div class="arch-leglith">' + Object.values(LITHO).map(([c, n, u]) => `<span><i style="background:${c}"></i>${esc(n.split(' /')[0])} <b>${esc(u)}</b></span>`).join('') + '<em>Couleurs des unités de la légende de la carte de surface</em></div>';
  function logSVG(log, n, src) {
    const fond = Math.max(...log.map((c) => c.b)); const H = Math.max(180, Math.min(380, fond * 160)); const k = H / fond; const W = 300, x0 = 46, lw = 56;
    const motif = `<defs>
      <pattern id="pt-sable" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="${LITHO.sable[0]}"/><circle cx="2" cy="2" r=".9" fill="#6b5a00"/><circle cx="6" cy="6" r=".9" fill="#6b5a00"/></pattern>
      <pattern id="pt-gravier" width="12" height="10" patternUnits="userSpaceOnUse"><rect width="12" height="10" fill="${LITHO.gravier[0]}"/><circle cx="3" cy="3" r="2.2" fill="none" stroke="#7a4b22" stroke-width=".8"/><circle cx="9" cy="7.5" r="1.8" fill="none" stroke="#7a4b22" stroke-width=".8"/></pattern>
      <pattern id="pt-argile" width="10" height="5" patternUnits="userSpaceOnUse"><rect width="10" height="5" fill="${LITHO.argile[0]}"/><line x1="0" y1="2.5" x2="10" y2="2.5" stroke="#4e6b8f" stroke-width=".7"/></pattern>
      <pattern id="pt-silt" width="10" height="6" patternUnits="userSpaceOnUse"><rect width="10" height="6" fill="${LITHO.silt[0]}"/><line x1="1" y1="3" x2="5" y2="3" stroke="#7d6f3e" stroke-width=".7"/><circle cx="8" cy="3" r=".6" fill="#7d6f3e"/></pattern>
      <pattern id="pt-till" width="14" height="12" patternUnits="userSpaceOnUse"><rect width="14" height="12" fill="${LITHO.till[0]}"/><path d="M2 3l2 2-2 1z M9 8l3 1-2 2z" fill="#3e5d31"/><circle cx="10" cy="3" r=".7" fill="#3e5d31"/></pattern>
      <pattern id="pt-roc" width="16" height="10" patternUnits="userSpaceOnUse"><rect width="16" height="10" fill="${LITHO.roc[0]}"/><path d="M0 5h16M8 0v5M0 10M4 5v5M12 5v5" stroke="#5e3141" stroke-width=".8"/></pattern>
      <pattern id="pt-remblai" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" fill="${LITHO.remblai[0]}"/><path d="M0 12L12 0" stroke="#7a6658" stroke-width=".8"/><rect x="7" y="7" width="2.5" height="2" fill="#7a6658"/></pattern>
      <pattern id="pt-sol" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="${LITHO['sol organique'][0]}"/><path d="M1 6c1-2 2-2 3 0M5 3c1-2 2-2 2 0" stroke="#a88f6e" stroke-width=".7" fill="none"/></pattern></defs>`;
    const pid = (m) => ({ remblai: 'remblai', 'sol organique': 'sol', sable: 'sable', silt: 'silt', argile: 'argile', gravier: 'gravier', till: 'till', roc: 'roc' }[m]);
    let g = '';
    log.forEach((c) => { const y = 8 + c.h * k, hh = (c.b - c.h) * k;
      g += `<rect x="${x0}" y="${y}" width="${lw}" height="${hh}" fill="url(#pt-${pid(c.mat)})" stroke="#333" stroke-width=".8"/>`;
      if (hh >= 11) g += `<text x="${x0 + lw + 8}" y="${y + hh / 2 + 4}" font-size="11.5" fill="#222">${esc(LITHO[c.mat][1])} <tspan fill="#777" font-size="10">${c.h.toFixed(2).replace('.', ',')}–${c.b.toFixed(2).replace('.', ',')} m</tspan></text>`; });
    let ech = ''; const pas = fond > 2 ? 0.5 : 0.25;
    for (let z = 0; z <= fond + 1e-6; z += pas) { const y = 8 + z * k; ech += `<line x1="${x0 - 5}" x2="${x0}" y1="${y}" y2="${y}" stroke="#555"/><text x="${x0 - 8}" y="${y + 4}" font-size="10" text-anchor="end" fill="#555">${z.toFixed(2).replace('.', ',')}</text>`; }
    const svg = `<svg class="arch-log" viewBox="0 0 ${W} ${H + 26}" width="100%">${motif}<line x1="${x0}" x2="${x0}" y1="8" y2="${H + 8}" stroke="#555"/>${ech}<text x="${x0 - 30}" y="${H + 22}" font-size="10" fill="#555">prof. (m)</text>${g}</svg>`;
    return `<div class="arch-sous">Colonne stratigraphique d’après le rapport</div>${svg}${legendeLitho()}<div class="arch-note">Couleurs des unités de la légende de la carte. Colonne reconstituée à partir de ${n} intervalle${n > 1 ? 's' : ''} de profondeur décrit${n > 1 ? 's' : ''} dans le rapport (matériau le plus souvent décrit à chaque profondeur, tous sondages confondus). À valider avec les coupes du rapport ci-dessous.</div>`;
  }
  const figCache = {};
  async function chargerFigs(el) {
    for (const fg of el.querySelectorAll('.arch-figs figure')) {
      const o = +fg.dataset.o, l = +fg.dataset.l, bp = fg.dataset.b, url = bp === '' || bp == null ? FIG_URL + '.bin' : FIG_URL + '_' + bp + '.bin', k = url + o + ':' + l;
      try {
        if (!figCache[k]) figCache[k] = fetch(url, { headers: { Range: `bytes=${o}-${o + l - 1}` } }).then((r) => r.blob()).then((b) => URL.createObjectURL(new Blob([b], { type: 'image/jpeg' })));
        const u = await figCache[k];
        fg.querySelector('.arch-fig-img').innerHTML = `<img src="${u}" alt="">`;
        fg.onclick = () => { const d = document.createElement('div'); d.className = 'arch-lb'; d.innerHTML = `<img src="${u}"><p>${esc(fg.title)}</p>`; d.onclick = () => d.remove(); document.body.appendChild(d); };
      } catch (e) { fg.querySelector('.arch-fig-img').textContent = 'image indisponible'; }
    }
  }

  // Panneau latéral défilant : les fiches des rapports y sont lisibles en entier
  let marque = null;
  function panneau(map, html, lngLat) {
    let d = document.getElementById('arch-panneau');
    if (!d) {
      d = document.createElement('aside'); d.id = 'arch-panneau';
      d.innerHTML = '<button class="arch-x" title="Fermer (Échap)">×</button><div class="arch-pc"></div>';
      document.body.appendChild(d);
      d.querySelector('.arch-x').onclick = () => fermer();
      document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !document.querySelector('.arch-lb')) fermer(); });
    }
    const fermer = () => { d.classList.remove('on'); if (marque) { marque.remove(); marque = null; } };
    d._fermer = fermer;
    const c = d.querySelector('.arch-pc'); c.innerHTML = html; c.scrollTop = 0; d.classList.add('on');
    if (marque) marque.remove();
    if (lngLat) { const el = document.createElement('div'); el.className = 'arch-marque'; marque = new maplibregl.Marker({ element: el }).setLngLat(lngLat).addTo(map); }
    return c;
  }

  // Forage le plus proche avec stratigraphie (géotechnique Montréal, SIH, BDG) : un vrai log à côté du site
  const COUCHES_FOR = [['geotech', 'Sondage géotechnique'], ['bdg_bleu', 'Sondage géotechnique (BDG)'], ['bdg_gris_strati', 'Sondage géotechnique (BDG)'], ['sih', 'Puits (SIH, MELCCFP)']];
  function preparerForages(map) {
    if (!map.getSource('v-forages')) return;
    COUCHES_FOR.forEach(([l]) => { const id = 'arch-for-' + l; if (!map.getLayer(id)) map.addLayer({ id, type: 'circle', source: 'v-forages', 'source-layer': l, paint: { 'circle-opacity': 0, 'circle-stroke-opacity': 0, 'circle-radius': 1 } }); });
  }
  function distM(a, b) { const R = 6371000, r = Math.PI / 180; const x = (b[0] - a[0]) * r * Math.cos((a[1] + b[1]) / 2 * r), y = (b[1] - a[1]) * r; return Math.hypot(x, y) * R; }
  function forageProche(map, ll) {
    let best = null;
    COUCHES_FOR.forEach(([l, nom]) => {
      let fs = []; try { fs = map.querySourceFeatures('v-forages', { sourceLayer: l }); } catch (e) {}
      fs.forEach((f) => { if (!f.properties.strat || f.geometry.type !== 'Point') return; const d = distM([ll.lng, ll.lat], f.geometry.coordinates); if (d < 600 && (!best || d < best.d)) best = { d, p: f.properties, nom }; });
    });
    return best;
  }
  function blocForage(map, ll) {
    const b = forageProche(map, ll);
    if (!b || !window.atlasJournal) return `<div class="arch-sous">Log de forage à proximité</div><div class="arch-vide">Aucun forage avec stratigraphie à moins de 600 m (ou zoomez davantage sur le site pour charger les forages).</div>`;
    const p = b.p;
    return `<div class="arch-sous">Log du forage le plus proche — à ${Math.round(b.d)} m</div><div class="arch-note">${esc(b.nom)}${p.site || p.cle ? ' · ' + esc([p.site, p.sondage, p.cle].filter(Boolean).join(' / ')) : ''}${p.prof ? ' · profondeur ' + esc(String(p.prof).replace('.', ',')) + ' m' : ''}${p.prof_roc ? ' · roc à ' + esc(String(p.prof_roc).replace('.', ',')) + ' m' : ''}</div>${window.atlasJournal(p.strat, p.prof)}${legendeLitho()}`;
  }

  function listeRapports(map, c, rs, titre, lngLat) {
    rs = rs.slice().sort((a, b) => String(b.date).localeCompare(String(a.date)));
    const q = map.queryRenderedFeatures(map.project(lngLat), { layers: ['quat-fill'] })[0];
    const geo = q ? `<div class="arch-geo"><b>Géologie (carte du Quaternaire v8)</b> : ${esc(q.properties.CODE_CGC)}${window.atlasDesc && window.atlasDesc(q.properties.CODE_CGC) ? ' — ' + esc(window.atlasDesc(q.properties.CODE_CGC)) : ''}</div>` : '';
    const lignes = rs.map((p) => `<li data-t="${esc((p.titre + ' ' + p.sujet + ' ' + (p.borden || '')).toLowerCase())}"><details><summary><b>${esc((p.site || p.titre || '').split('|')[0].replace(/\(Document racine\)/, ''))}</b>${js(p.figs, []).length ? ' <i class="arch-ic">schémas</i>' : ''}<br><span>${esc((p.titre || '').replace(/\(Document racine\)/, ''))} · ${esc((p.sujet || '').slice(0, 140))}</span></summary>${geoRapport(p)}<a href="${esc(p.lien)}" target="_blank" rel="noopener">Ouvrir dans la Bibliothèque numérique</a></details></li>`).join('');
    const el = panneau(map, `<div class="arch-pop"><div class="arch-t" style="border-color:${c.couleur}">${esc(titre)}</div>${geo}${blocForage(map, lngLat)}
      <input class="arch-filtre" placeholder="Filtrer (rue, site, code Borden, année…)"><ul class="arch-liste">${lignes}</ul><div class="arch-src">Source : ${esc(c.org)} · diffusion autorisée</div></div>`, lngLat);
    el.querySelectorAll('.arch-liste details').forEach((d) => d.addEventListener('toggle', () => d.open && chargerFigs(d), { once: true }));
    el.querySelector('.arch-filtre').addEventListener('input', (e) => { const v = e.target.value.toLowerCase(); el.querySelectorAll('.arch-liste li').forEach((li) => { li.hidden = v && !li.dataset.t.includes(v); }); });
  }

  function popup(map, f, lngLat) {
    const c = f.properties._c === 'bna' ? BNA : COUCHES.find((x) => x.id === f.properties._c); if (!c) return;
    const rows = c.props(f.properties).filter((r) => r[1] != null && String(r[1]).trim() !== '').map(([k, v]) => {
      const s = String(v); const val = /^https?:\/\//.test(s) ? `<a href="${esc(s)}" target="_blank" rel="noopener">${c.id === 'bna' ? 'Ouvrir dans la Bibliothèque numérique' : 'Ouvrir la fiche'}</a>` : esc(s.length > 400 ? s.slice(0, 400) + '…' : s);
      return `<tr><th>${esc(k)}</th><td>${val}</td></tr>`;
    }).join('');
    // unité géologique (carte du Quaternaire) sous le point cliqué
    const q = map.queryRenderedFeatures(map.project(lngLat), { layers: ['quat-fill'] })[0];
    const geo = q ? `<div class="arch-geo"><b>Géologie (carte du Quaternaire v8)</b> : ${esc(q.properties.CODE_CGC)}${window.atlasDesc && window.atlasDesc(q.properties.CODE_CGC) ? ' — ' + esc(window.atlasDesc(q.properties.CODE_CGC)) : ''}</div>` : '';
    const html = `<div class="arch-pop"><div class="arch-t" style="border-color:${c.couleur}">${esc(c.id === 'bna' ? (f.properties.site || f.properties.titre || c.nom).split('|')[0] : c.nom)}</div>${c.id === 'bna' ? geo + blocForage(map, lngLat) + geoRapport(f.properties) + (rows ? `<details class="arch-fiche"><summary>Fiche du rapport</summary><table>${rows}</table></details>` : '') : (rows ? `<table>${rows}</table>` : '') + geo}<div class="arch-src">Source : ${esc(c.org)}${c.id === 'bna' ? ' · diffusion autorisée' : ` · <a href="${c.fiche}" target="_blank" rel="noopener">données ouvertes</a> (CC-BY 4.0)`}</div></div>`;
    if (c.id === 'bna') { chargerFigs(panneau(map, html, lngLat)); return; }
    new maplibregl.Popup({ maxWidth: '340px' }).setLngLat(lngLat).setHTML(html).addTo(map);
  }

  // Rapports localisés seulement à la municipalité : polygones des municipalités (couche thématique) avec la liste des rapports
  const norm = (t) => String(t || '').split('|')[0].normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  let parMuni = {};
  function ajouterMunicipalites(map, c, data) {
    parMuni = {};
    data.features.filter((f) => /municipalit|borden/i.test(f.properties.precision || '')).forEach((f) => { const k = norm(f.properties.municipalite); (parMuni[k] = parMuni[k] || []).push(f.properties); });
    if (!map.getSource('v-thematiques')) map.addSource('v-thematiques', { type: 'vector', url: 'pmtiles://' + new URL('data/couches/thematiques.pmtiles', location.href).href });
    const noms = new Set(Object.keys(parMuni));
    // expression : nom normalisé de la municipalité (même règle que norm())
    window.__archMuni = parMuni;
    const id = 'arch-bna-muni';
    map.addLayer({ id, type: 'fill', source: 'v-thematiques', 'source-layer': 'municipalites', paint: { 'fill-color': c.couleur, 'fill-opacity': 0.12 }, filter: ['==', ['get', 'nom'], '__aucun__'] });
    map.addLayer({ id: id + '-l', type: 'line', source: 'v-thematiques', 'source-layer': 'municipalites', paint: { 'line-color': c.couleur, 'line-width': 1.8, 'line-dasharray': [3, 2] }, filter: ['==', ['get', 'nom'], '__aucun__'] });
    map.addLayer({ id: id + '-t', type: 'symbol', source: 'v-thematiques', 'source-layer': 'municipalites', filter: ['==', ['get', 'nom'], '__aucun__'],
      layout: { 'text-field': '', 'text-font': ['Open Sans Bold'], 'text-size': 11, 'symbol-placement': 'point', 'text-max-width': 20 }, minzoom: 9.5, paint: { 'text-color': c.couleur, 'text-halo-color': '#fff', 'text-halo-width': 1.6 } });
    // le filtre se fait sur les noms tels qu'ils apparaissent dans les tuiles : on les relève à la volée
    const appliquer = () => {
      const vus = {}; map.querySourceFeatures('v-thematiques', { sourceLayer: 'municipalites' }).forEach((f) => { const k = norm(f.properties.nom); if (noms.has(k)) vus[f.properties.nom] = parMuni[k].length; });
      const liste = Object.keys(vus); if (!liste.length) return;
      const filt = ['in', ['get', 'nom'], ['literal', liste]];
      [id, id + '-l', id + '-t'].forEach((l) => map.setFilter(l, filt));
      map.setLayoutProperty(id + '-t', 'text-field', ['match', ['get', 'nom'], ...liste.flatMap((n) => [n, vus[n] + ' rapport' + (vus[n] > 1 ? 's' : '')]), '']);
    };
    map.on('sourcedata', (e) => { if (e.sourceId === 'v-thematiques' && e.isSourceLoaded) appliquer(); });
    map.on('moveend', appliquer); setTimeout(appliquer, 800);
    map.on('click', id, (ev) => {
      // un point (rapport localisé ou autre couche) sous le clic a priorité sur le polygone de la municipalité
      const pts = map.getStyle().layers.filter((l) => l.id.startsWith('arch-') && !l.id.startsWith(id) && map.getLayoutProperty(l.id, 'visibility') !== 'none').map((l) => l.id);
      if (pts.length && map.queryRenderedFeatures([[ev.point.x - 4, ev.point.y - 4], [ev.point.x + 4, ev.point.y + 4]], { layers: pts }).length) return;
      const nom = ev.features[0].properties.nom; const rs = (parMuni[norm(nom)] || []).slice().sort((a, b) => String(b.date).localeCompare(String(a.date)));
      const lignes = rs.map((p) => `<li data-t="${esc((p.titre + ' ' + p.sujet + ' ' + (p.borden || '')).toLowerCase())}"><details><summary><b>${esc((p.titre || '').replace(/\(Document racine\)/, ''))}</b>${js(p.figs, []).length ? ' <i class="arch-ic">schémas</i>' : ''}<br><span>${esc((p.sujet || '').slice(0, 160))}${p.borden ? ' · ' + esc(p.borden) : ''}</span></summary>${geoRapport(p)}<a href="${esc(p.lien)}" target="_blank" rel="noopener">Ouvrir dans la Bibliothèque numérique</a></details></li>`).join('');
      const el = panneau(map, 
        `<div class="arch-pop"><div class="arch-t" style="border-color:${c.couleur}">${esc(nom)} — ${rs.length} rapport${rs.length > 1 ? 's' : ''} dont la position exacte reste à préciser</div>
         <input class="arch-filtre" placeholder="Filtrer (rue, site, code Borden, année…)"><ul class="arch-liste">${lignes}</ul>
         <div class="arch-src">Source : ${esc(c.org)}</div></div>`, ev.lngLat); el.querySelectorAll('.arch-liste details').forEach((d) => d.addEventListener('toggle', () => d.open && chargerFigs(d), { once: true }));
      el.querySelector('.arch-filtre').addEventListener('input', (e) => { const q = e.target.value.toLowerCase(); el.querySelectorAll('.arch-liste li').forEach((li) => { li.hidden = q && !li.dataset.t.includes(q); }); });
    });
    map.on('mouseenter', id, () => { map.getCanvas().style.cursor = 'pointer'; });
    map.on('mouseleave', id, () => { map.getCanvas().style.cursor = ''; });
  }

  async function init() {
    const box = $('#arch-list'); if (!box) return;
    let donneesBNA = null;
    // Rapports BNA : couche locale facultative (data/archeo/bna_rapports.geojson) ; absente = pas de case à cocher
    const aBNA = await fetch(BNA_URL, { method: 'HEAD' }).then((r) => r.ok).catch(() => false);
    if (aBNA) COUCHES.unshift(Object.assign({}, BNA, { charger: async () => {
      if (!donneesBNA) donneesBNA = await (await fetch(BNA_URL)).json();
      const g = JSON.parse(JSON.stringify(donneesBNA));
      g.features.forEach((f) => { f.properties._c = 'bna'; });
      g.features = g.features.filter((f) => !/municipalit|borden/i.test(f.properties.precision || ''));
      return g; } }));
    box.innerHTML = COUCHES.map((c) => `<div class="arch-row"><label class="switch"><input type="checkbox" data-arch="${c.id}"><span></span>
      <i class="arch-sym ${c.type}" style="--c:${c.couleur}"></i>${esc(c.nom)}</label><div class="arch-org">${esc(c.org)} · <a href="${c.fiche}" target="_blank" rel="noopener">fiche</a> <span class="arch-n" id="arch-n-${c.id}"></span></div></div>`).join('');
    const map = await pret();
    box.addEventListener('change', async (e) => {
      const cb = e.target.closest('[data-arch]'); if (!cb) return;
      const c = COUCHES.find((x) => x.id === cb.dataset.arch); const id = 'arch-' + c.id;
      if (!map.getSource(id)) {
        if (!cb.checked) return;
        const n = $('#arch-n-' + c.id); n.textContent = '· chargement…';
        try {
          const g = c.charger ? await c.charger() : await charger(c);
          map.addSource(id, { type: 'geojson', data: g, attribution: c.org + ' (CC-BY 4.0)' });
          if (c.id === 'bna') {
            map.addLayer({ id, type: 'circle', source: id, paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 9, 4, 15, 8], 'circle-color': c.couleur, 'circle-stroke-color': '#fff', 'circle-stroke-width': 1.5 } });
            ajouterMunicipalites(map, c, donneesBNA);
            preparerForages(map); setTimeout(() => preparerForages(map), 4000);
          } else if (c.type === 'point') {
            map.addLayer({ id, type: 'circle', source: id, paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 9, 4, 15, 8], 'circle-color': c.couleur, 'circle-stroke-color': '#fff', 'circle-stroke-width': 1.5 } });
          } else {
            map.addLayer({ id, type: 'fill', source: id, paint: { 'fill-color': c.couleur, 'fill-opacity': 0.35 } });
            map.addLayer({ id: id + '-l', type: 'line', source: id, paint: { 'line-color': c.couleur, 'line-width': 1.6 } });
          }
          map.on('click', id, (ev) => { ev.preventDefault && ev.preventDefault(); ev.originalEvent && (ev.originalEvent._arch = true); if (c.id === 'bna' && ev.features.length > 1) { listeRapports(map, c, ev.features.map((f) => f.properties), ev.features.length + ' rapports à cet endroit', ev.lngLat); return; } popup(map, ev.features[0], ev.lngLat); });
          map.on('mouseenter', id, () => { map.getCanvas().style.cursor = 'pointer'; });
          map.on('mouseleave', id, () => { map.getCanvas().style.cursor = ''; });
          n.textContent = '· ' + g.features.length + ' élément' + (g.features.length > 1 ? 's' : '') + ' dans la région';
        } catch (err) { n.textContent = '· source indisponible'; cb.checked = false; return; }
      }
      const vis = cb.checked ? 'visible' : 'none';
      [id, id + '-l', id + '-muni', id + '-muni-l', id + '-muni-t'].forEach((l) => map.getLayer(l) && map.setLayoutProperty(l, 'visibility', vis));
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
