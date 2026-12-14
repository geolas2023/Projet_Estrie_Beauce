/* Carte interactive — Géologie du Quaternaire, PACES Estrie-Beauce (gabarit repris de PACES CMM)
   Symbologie : Carte_Quaternaire_v4_CGC_gdb.lyrx (valeurs uniques sur CODE_CGC)
   + contour noir fin, comme dans le projet ArcGIS Pro. */
(() => {
  'use strict';

  const DATA_URL = 'data/carte_quaternaire.topojson?v=' + (window.ATLAS_V || '');
  const LEGEND_URL = 'data/legende.json?v=' + (window.ATLAS_V || '');
  const CFG = window.ATLAS_CONFIG || {};
  const DEFAULT_RGB = [130, 130, 130]; // « toutes les autres valeurs » du .lyrx

  const FAMILIES = [
    ['W', 'Eau de surface'],
    ['C', 'Dépôts de versant (colluvions)'],
    ['O', 'Dépôts organiques'],
    ['E', 'Dépôts éoliens'],
    ['A', 'Dépôts alluviaux'],
    ['L', 'Dépôts lacustres'],
    ['M', 'Dépôts marins'],
    ['MG', 'Dépôts glaciomarins'],
    ['LG', 'Dépôts glaciolacustres'],
    ['G', 'Dépôts glaciofluviaux'],
    ['T', 'Till (dépôts glaciaires)'],
    ['Q', 'Formations du Quaternaire ancien'],
    ['R', 'Roc'],
    ['X', 'Dépôts anthropiques et terrains remaniés'],
    ['Z', 'Autres codes (hors légende CGC)'],
  ];
  const FAMILY_NAME = Object.fromEntries(FAMILIES);

  const T = (z, x, y) => ({ z, x, y });
  const THUMB = CFG.vignette ? T(CFG.vignette.z, CFG.vignette.x, CFG.vignette.y) : T(9, 153, 183); // tuile de vignette (config.js)
  const BASEMAPS = [
    { id: 'sat', name: 'Satellite', tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'],
      attribution: 'Imagerie © Esri, Maxar, Earthstar Geographics', labels: true, hd: true },
    { id: 'hill', name: 'Relief ombré', tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/Elevation/World_Hillshade/MapServer/tile/{z}/{y}/{x}'],
      attribution: 'Relief © Esri, USGS', labels: true },
    { id: 'light', name: 'Plan clair', tiles: ['https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}@2x.png', 'https://b.basemaps.cartocdn.com/light_all/{z}/{x}/{y}@2x.png'],
      attribution: '© OpenStreetMap, © CARTO', tileSize: 512 },
    { id: 'topo', name: 'Topographique', tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}'],
      attribution: 'Carte © Esri, HERE, Garmin, USGS' },
  ];
  // Toponymie vectorielle (OpenFreeMap / OpenMapTiles) : texte net à tous les zooms, au lieu des tuiles raster floues
  const OFM_URL = 'https://tiles.openfreemap.org/planet';
  const HIDPI = (window.devicePixelRatio || 1) > 1;
  // Tuiles 256 px affichées en 128 px : on charge le niveau z+1, deux fois plus détaillé (imagerie plus nette)
  const rasterTileSize = (b) => b.tileSize || (b.hd || HIDPI ? 128 : 256);
  const NOM = ['coalesce', ['get', 'name:fr'], ['get', 'name']];
  const TOPO_LAYERS = [
    { id: 'topo-eau', 'source-layer': 'water_name', minzoom: 9, filter: ['!=', ['get', 'class'], 'ocean'],
      layout: { 'text-font': ['Open Sans Italic'], 'text-size': ['interpolate', ['linear'], ['zoom'], 9, 11, 14, 14], 'symbol-placement': ['step', ['zoom'], 'point', 11, 'line'], 'text-letter-spacing': 0.08, 'text-max-angle': 30 }, eau: true },
    { id: 'topo-route', 'source-layer': 'transportation_name', minzoom: 12.5, filter: ['in', ['get', 'class'], ['literal', ['motorway', 'trunk', 'primary', 'secondary', 'tertiary']]],
      layout: { 'text-font': ['Open Sans Regular'], 'text-size': ['interpolate', ['linear'], ['zoom'], 13, 10.5, 17, 13], 'symbol-placement': 'line', 'text-max-angle': 30 } },
    { id: 'topo-quartier', 'source-layer': 'place', minzoom: 12, filter: ['in', ['get', 'class'], ['literal', ['suburb', 'neighbourhood', 'quarter', 'hamlet']]],
      layout: { 'text-font': ['Open Sans Semibold'], 'text-size': ['interpolate', ['linear'], ['zoom'], 12, 11, 16, 14], 'text-transform': 'uppercase', 'text-letter-spacing': 0.06, 'text-max-width': 8 } },
    { id: 'topo-village', 'source-layer': 'place', minzoom: 9.5, filter: ['==', ['get', 'class'], 'village'],
      layout: { 'text-font': ['Open Sans Semibold'], 'text-size': ['interpolate', ['linear'], ['zoom'], 10, 11.5, 15, 15], 'text-max-width': 8 } },
    { id: 'topo-ville', 'source-layer': 'place', minzoom: 7, filter: ['==', ['get', 'class'], 'town'],
      layout: { 'text-font': ['Open Sans Bold'], 'text-size': ['interpolate', ['linear'], ['zoom'], 8, 12, 14, 17], 'text-max-width': 8 } },
    { id: 'topo-metropole', 'source-layer': 'place', minzoom: 5, filter: ['==', ['get', 'class'], 'city'],
      layout: { 'text-font': ['Open Sans Bold'], 'text-size': ['interpolate', ['linear'], ['zoom'], 6, 14, 12, 22], 'text-max-width': 8 } },
  ];
  const TOPO_IDS = TOPO_LAYERS.map((l) => l.id);
  function topoPaint(dark) {
    return (l) => (l.eau
      ? { 'text-color': dark ? '#d6ecff' : '#1f5f9a', 'text-halo-color': dark ? 'rgba(0,25,50,.85)' : 'rgba(255,255,255,.9)', 'text-halo-width': 1.4 }
      : { 'text-color': dark ? '#ffffff' : '#1d2a30', 'text-halo-color': dark ? 'rgba(0,0,0,.85)' : 'rgba(255,255,255,.92)', 'text-halo-width': 1.6, 'text-halo-blur': 0.3 });
  }

  const $ = (s) => document.querySelector(s);
  const fmt = new Intl.NumberFormat('fr-CA', { maximumFractionDigits: 0 });
  const fmt1 = new Intl.NumberFormat('fr-CA', { maximumFractionDigits: 1 });
  const rgb = (c) => `rgb(${c[0]},${c[1]},${c[2]})`;
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));

  const state = {
    opacity: 0.85,
    outline: true,
    outlineFactor: 1,
    hidden: new Set(),
    basemap: 'sat',
    classes: [],
    byCode: {},
    bbox: {},
  };

  // ---------- Carte ----------
  const map = new maplibregl.Map({
    container: 'map',
    style: {
      version: 8,
      glyphs: 'https://fonts.openmaptiles.org/{fontstack}/{range}.pbf',
      sources: Object.fromEntries([
        ...BASEMAPS.map((b) => [`bm-${b.id}`, { type: 'raster', tiles: b.tiles, tileSize: rasterTileSize(b), attribution: b.attribution, maxzoom: 19 }]),
        ['ofm', { type: 'vector', url: OFM_URL, attribution: '<a href="https://openfreemap.org">OpenFreeMap</a> © OpenMapTiles © OpenStreetMap' }],
      ]),
      layers: [
        { id: 'bg', type: 'background', paint: { 'background-color': '#dfe7e9' } },
        ...BASEMAPS.map((b) => ({ id: `bm-${b.id}`, type: 'raster', source: `bm-${b.id}`, layout: { visibility: b.id === state.basemap ? 'visible' : 'none' } })),
      ],
    },
    // Vue d'ouverture : toute la région (emprise dans assets/config.js), à droite du panneau
    bounds: CFG.bounds ? [[CFG.bounds[0], CFG.bounds[1]], [CFG.bounds[2], CFG.bounds[3]]] : [[-73.1, 44.99], [-70.1, 46.65]],
    fitBoundsOptions: { padding: { top: 0, bottom: 0, left: window.innerWidth > 640 ? 422 : 0, right: 0 } },
    maxZoom: 18,
    attributionControl: { compact: true, customAttribution: 'Carte quaternaire : ' + (CFG.sigle || 'PACES') + ' · GeoLAS (UQAM)' },
  });
  map.addControl(new maplibregl.NavigationControl({ visualizePitch: false }), 'top-right');
  map.addControl(new maplibregl.FullscreenControl(), 'top-right');
  map.addControl(new maplibregl.GeolocateControl({ positionOptions: { enableHighAccuracy: true } }), 'top-right');
  map.addControl(new maplibregl.ScaleControl({ unit: 'metric', maxWidth: 140 }), 'bottom-right');
  // Logos des partenaires, discrets, au-dessus de l'échelle
  map.addControl({
    onAdd() {
      const d = document.createElement('div');
      d.className = 'maplibregl-ctrl partenaires';
      d.setAttribute('aria-label', 'Partenaires');
      d.innerHTML = '<img src="assets/img/logo-uqam.webp" alt="UQAM" title="Université du Québec à Montréal">'
        + '<img src="assets/img/logo-geotop.webp" alt="Geotop" title="Geotop">';
      return d;
    },
    onRemove() {},
  }, 'bottom-right');
  window.atlasMap = map;
  map.dragRotate.disable();
  map.touchZoomRotate.disableRotation();

  // ---------- Chargement ----------
  const setLoader = (t) => { $('#loader-text').textContent = t; };

  // La carte du Quaternaire (data/carte_quaternaire.topojson) peut ne pas encore exister :
  // le portail s'ouvre quand même (fonds de carte, onglets) et la légende annonce les données à venir.
  const lireJSON = (url) => fetch(url).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  Promise.all([
    lireJSON(LEGEND_URL),
    lireJSON(DATA_URL).then((t) => { setLoader('Lecture des polygones…'); return t; }),
    // « load » peut ne jamais partir si le style finit de charger pendant une longue tâche (gros fichier) : on vérifie aussi l'état du style
    new Promise((res) => { map.once('load', res); const t = setInterval(() => { if (map.isStyleLoaded()) { clearInterval(t); map.triggerRepaint(); res(); } }, 250); }),
  ]).then(([legend, topo]) => {
    setLoader('Préparation de la symbologie…');
    legend = legend || [];
    state.classes = legend;
    legend.forEach((c) => c.values.forEach((v) => { state.byCode[v] = c; }));
    window.atlasDesc = (code) => (state.byCode[code] && state.byCode[code].desc) || '';
    const obj = topo && topo.objects && (topo.objects.carte || Object.values(topo.objects)[0]);
    const geo = obj ? topojson.feature(topo, obj) : { type: 'FeatureCollection', features: [] };
    geo.features = geo.features.filter((f) => f.geometry);           // polygones minuscules disparus à la simplification
    state.vide = !geo.features.length;
    computeBboxes(geo);
    completerLegende(geo);
    $('#stat-n').textContent = state.vide ? 'à venir' : fmt.format(geo.features.length);
    addLayers(geo);
    buildLegend();
    buildBasemaps(); lierOpaciteFond();
    bindControls();
    requestAnimationFrame(() => $('#loader').classList.add('done'));
  }).catch((err) => {
    console.error(err);
    setLoader('Impossible de charger les données de la carte.');
  });

  // Nombre de polygones et superficie par classe : calculés depuis les données si legende.json ne les donne pas (n = 0).
  // Un code absent de la légende reçoit une classe « Autres codes » grise.
  function completerLegende(geo) {
    if (!geo.features.length) return;
    const n = {}, m2 = {};
    for (const f of geo.features) {
      const k = f.properties.CODE_CGC; n[k] = (n[k] || 0) + 1; m2[k] = (m2[k] || 0) + (+f.properties.AIRE_M2 || 0);
    }
    for (const c of state.classes) {
      if (c.n) continue;
      c.n = c.values.reduce((s, v) => s + (n[v] || 0), 0);
      c.m2 = c.values.reduce((s, v) => s + (m2[v] || 0), 0);
    }
    for (const k of Object.keys(n)) if (!state.byCode[k]) {
      const c = { label: k, values: [k], rgb: DEFAULT_RGB, famille: 'Z', ajout: true, n: n[k], m2: m2[k], desc: '' };
      state.classes.push(c); state.byCode[k] = c;
    }
  }

  function computeBboxes(geo) {
    const bb = state.bbox;
    for (const f of geo.features) {
      const k = f.properties.CODE_CGC;
      const b = bb[k] || (bb[k] = [180, 90, -180, -90]);
      const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
      for (const p of polys) for (const [x, y] of p[0]) {
        if (x < b[0]) b[0] = x; if (y < b[1]) b[1] = y; if (x > b[2]) b[2] = x; if (y > b[3]) b[3] = y;
      }
    }
  }

  function colorExpression() {
    const m = ['match', ['get', 'CODE_CGC']];
    const seen = new Set();
    for (const c of state.classes) for (const v of c.values) {
      if (seen.has(v)) continue; seen.add(v); m.push(v, rgb(c.rgb));
    }
    m.push(rgb(DEFAULT_RGB));
    return m;
  }

  function outlineWidth() {
    const k = state.outlineFactor;
    return ['interpolate', ['exponential', 1.6], ['zoom'], 8, 0.12 * k, 11, 0.35 * k, 14, 0.9 * k, 17, 1.6 * k];
  }

  function visibleFilter() {
    return state.hidden.size ? ['!', ['in', ['get', 'CODE_CGC'], ['literal', [...state.hidden]]]] : true;
  }

  function addLayers(geo) {
    map.addSource('quat', { type: 'geojson', data: geo, generateId: true, tolerance: 0.15, buffer: 128, maxzoom: 18 });

    map.addLayer({ id: 'quat-fill', type: 'fill', source: 'quat',
      paint: { 'fill-color': colorExpression(), 'fill-opacity': state.opacity, 'fill-antialias': true } });

    map.addLayer({ id: 'quat-line', type: 'line', source: 'quat',
      layout: { 'line-join': 'round' },
      paint: { 'line-color': '#000', 'line-width': outlineWidth(), 'line-opacity': Math.min(1, state.opacity + 0.1) } });

    map.addLayer({ id: 'quat-chg', type: 'line', source: 'quat', filter: ['==', ['get', 'CHG_CGC'], 'oui'],
      layout: { visibility: 'none', 'line-join': 'round' },
      paint: { 'line-color': '#c800c8', 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.8, 14, 2.2] } });

    map.addLayer({ id: 'quat-hover', type: 'line', source: 'quat',
      // Surbrillance discrète : contour fin et semi-transparent (les grands polygones comme Tc ont des centaines de trous)
      layout: { 'line-join': 'round' },
      paint: { 'line-color': '#ffffff',
        'line-width': ['interpolate', ['linear'], ['zoom'],
          8, ['case', ['boolean', ['feature-state', 'hover'], false], 0.6, 0],
          12, ['case', ['boolean', ['feature-state', 'hover'], false], 1, 0],
          16, ['case', ['boolean', ['feature-state', 'hover'], false], 1.6, 0]],
        'line-opacity': ['case', ['boolean', ['feature-state', 'hover'], false], 0.55, 0] } });

    map.addLayer({ id: 'quat-sel', type: 'line', source: 'quat',
      paint: { 'line-color': '#f23500', 'line-width': ['case', ['boolean', ['feature-state', 'sel'], false], 3.2, 0],
        'line-opacity': ['case', ['boolean', ['feature-state', 'sel'], false], 1, 0] } });

    // Étiquettes des codes : actives à l'ouverture ; les grands polygones sont étiquetés en priorité, pas l'eau
    map.addLayer({ id: 'quat-labels', type: 'symbol', source: 'quat', minzoom: 8,
      filter: ['!=', ['get', 'CODE_CGC'], 'Eau'],
      layout: { visibility: $('#labels').checked ? 'visible' : 'none', 'text-field': ['get', 'CODE_CGC'], 'text-font': ['Open Sans Bold'], 'text-size': ['interpolate', ['linear'], ['zoom'], 8, 9, 11, 10.5, 16, 14],
        'symbol-placement': 'point', 'text-padding': 4, 'symbol-sort-key': ['-', 0, ['coalesce', ['get', 'AIRE_M2'], 0]] },
      paint: { 'text-color': '#12323c', 'text-halo-color': 'rgba(255,255,255,.9)', 'text-halo-width': 1.4 } });

    const paint0 = topoPaint(state.basemap === 'sat');
    for (const l of TOPO_LAYERS) {
      map.addLayer({ id: l.id, type: 'symbol', source: 'ofm', 'source-layer': l['source-layer'], minzoom: l.minzoom, filter: l.filter,
        layout: { ...l.layout, 'text-field': NOM, visibility: BASEMAPS.find((b) => b.id === state.basemap).labels ? 'visible' : 'none' },
        paint: paint0(l) });
    }

    // Survol
    let hoverId = null;
    const chip = $('#hover-chip');
    map.on('mousemove', 'quat-fill', (e) => {
      const f = e.features[0];
      if (hoverId !== null && hoverId !== f.id) map.setFeatureState({ source: 'quat', id: hoverId }, { hover: false });
      hoverId = f.id;
      map.setFeatureState({ source: 'quat', id: hoverId }, { hover: true });
      map.getCanvas().style.cursor = 'pointer';
      const c = state.byCode[f.properties.CODE_CGC];
      chip.innerHTML = `<i style="background:${rgb(c ? c.rgb : DEFAULT_RGB)}"></i>${esc(f.properties.CODE_CGC)}`;
      chip.style.left = `${e.point.x}px`; chip.style.top = `${e.point.y}px`; chip.style.display = 'block';
    });
    map.on('mouseleave', 'quat-fill', () => {
      if (hoverId !== null) map.setFeatureState({ source: 'quat', id: hoverId }, { hover: false });
      hoverId = null; map.getCanvas().style.cursor = ''; chip.style.display = 'none';
    });

    // Clic : fiche du polygone
    let selId = null;
    const popup = new maplibregl.Popup({ maxWidth: '320px', offset: 6 });
    popup.on('close', () => { if (selId !== null) map.setFeatureState({ source: 'quat', id: selId }, { sel: false }); selId = null; });
    map.on('click', 'quat-fill', (e) => { if (window.coupeActive) return;
      // un clic sur un site archéologique ouvre sa propre fiche (onglet Archéologie)
      const archL = map.getStyle().layers.filter((l) => l.id.startsWith('arch-') && map.getLayoutProperty(l.id, 'visibility') !== 'none').map((l) => l.id);
      if (archL.length && map.queryRenderedFeatures(e.point, { layers: archL }).length) return;
      const f = e.features[0];
      if (selId !== null) map.setFeatureState({ source: 'quat', id: selId }, { sel: false });
      selId = f.id; map.setFeatureState({ source: 'quat', id: selId }, { sel: true });
      popup.setLngLat(e.lngLat).setHTML(popupHTML(f.properties) + histHTML(e.lngLat)).addTo(map);
    });
  }

  // Superficies affichées en km² (le champ AIRE_M2 reste en m²)
  function km2(m2) {
    const k = m2 / 1e6;
    const d = k >= 100 ? 0 : k >= 10 ? 1 : k >= 0.01 ? 2 : 4;
    return `${new Intl.NumberFormat('fr-CA', { minimumFractionDigits: d, maximumFractionDigits: d }).format(k)} km²`;
  }

  function popupHTML(p) {
    const c = state.byCode[p.CODE_CGC];
    const col = rgb(c ? c.rgb : DEFAULT_RGB);
    const fam = c ? (c.desc || FAMILY_NAME[c.famille]) : 'Autre valeur';
    const rows = [
      ['Code d\'origine', p.CODE],
      ['Matériau (IRDA)', p.MAT_IRDA],
      ['Règle de conversion', p.REGLE_CGC],
      ['Reclassé', p.CHG_CGC ? `<span class="tag ${p.CHG_CGC === 'oui' ? 'yes' : ''}">${esc(p.CHG_CGC)}</span>` : null, true],
      ['Superficie', p.AIRE_M2 != null ? km2(p.AIRE_M2) : null],
      ['Polygones fusionnés', p.NB_POLY != null ? fmt.format(p.NB_POLY) : null],
      ['Série de sol', p.SOL1],
      ['Identifiant', p.IDENTIF],
    ].filter((r) => r[1] != null && r[1] !== '');
    return `<div class="pop-head"><div class="pop-sw" style="background:${col}"></div>
      <div><div class="pop-code">${esc(p.CODE_CGC)}</div><div class="pop-fam">${esc(fam)}</div></div></div>
      <div class="pop-body"><table>${rows.map(([k, v, raw]) => `<tr><td>${k}</td><td>${raw ? v : esc(v)}</td></tr>`).join('')}</table></div>`;
  }

  function histHTML(ll) {
    const H = window.atlasHistorique; if (!H) return '';
    const cs = H.couvrant(ll); if (!cs.length) return '';
    return `<div class="pop-hist"><div class="pop-hist-t">Cartes anciennes ici</div>${cs.map((c) =>
      `<button class="pop-hist-b${H.actives.has(c.id) ? ' on' : ''}" data-show="${esc(c.id)}" title="${H.actives.has(c.id) ? 'Cliquer pour retirer cette carte' : 'Cliquer pour afficher cette carte'}"><b>${esc(c.annee || '—')}</b> ${esc(c.titre)}</button>`).join('')}</div>`;
  }

  // ---------- Légende ----------
  function buildLegend() {
    const root = $('#legend');
    root.innerHTML = '';
    if (state.vide) {
      root.innerHTML = '<div class="hist-intro"><strong>Carte du Quaternaire à venir.</strong> Déposez le fichier <code>data/carte_quaternaire.topojson</code> '
        + '(voir <code>data/README.md</code>) : la légende CGC, les superficies et les fiches s\'afficheront ici automatiquement.</div>';
      return;
    }
    for (const [fid, fname] of FAMILIES) {
      const items = state.classes.filter((c) => c.famille === fid && c.n > 0);
      if (!items.length) continue;
      const m2 = items.reduce((s, c) => s + c.m2, 0);
      const n = items.reduce((s, c) => s + c.n, 0);
      const fam = document.createElement('div');
      fam.className = 'family';
      fam.dataset.fam = fid;
      const bar = items.slice().sort((a, b) => b.m2 - a.m2)
        .map((c) => `<span style="width:${(100 * c.m2) / m2}%;background:${rgb(c.rgb)}" title="${esc(c.label)}"></span>`).join('');
      fam.innerHTML = `
        <div class="family-head" title="Afficher ou masquer le détail">
          <span class="ring"></span>
          <span class="family-name">${fname}</span>
          <span class="family-meta">${km2(m2)}</span>
          <svg class="chev" viewBox="0 0 24 24"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
        </div>
        <div class="family-bar">${bar}</div>
        <div class="family-items"></div>`;
      const list = fam.querySelector('.family-items');
      for (const c of items) {
        const it = document.createElement('div');
        it.className = 'item';
        it.dataset.code = c.label + ' ' + (c.desc || '');
        it.title = `${c.label} — ${fmt.format(c.n)} polygone${c.n > 1 ? 's' : ''}, ${km2(c.m2)}` + (c.ajout ? '\nCode absent de la légende de référence (.lyrx de la CMM) : couleur provisoire' : '');
        it.innerHTML = `<span class="sw" style="background:${rgb(c.rgb)}"></span>
          <span class="code"><b>${esc(c.label)}</b>${c.desc ? ` <span class="desc">— ${esc(c.desc)}</span>` : ''}${c.ajout ? '<em>ajout</em>' : ''}</span>
          <span class="area">${km2(c.m2)}</span>
          <button class="zoom" title="Centrer sur cette classe" aria-label="Centrer sur ${esc(c.label)}">
            <svg viewBox="0 0 24 24" width="14" height="14"><circle cx="11" cy="11" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M20 20l-4.5-4.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>
          </button>`;
        it.addEventListener('click', (e) => {
          if (e.target.closest('.zoom')) { zoomToClass(c); return; }
          toggleClass(c);
        });
        list.appendChild(it);
      }
      fam.querySelector('.family-head').addEventListener('click', () => fam.classList.toggle('closed'));
      root.appendChild(fam);
    }
  }

  function toggleClass(c, force) {
    const hide = force !== undefined ? force : !state.hidden.has(c.values[0]);
    c.values.forEach((v) => (hide ? state.hidden.add(v) : state.hidden.delete(v)));
    document.querySelectorAll(`.item[data-code="${CSS.escape(c.label)}"]`).forEach((el) => el.classList.toggle('off', hide));
    applyFilter();
  }

  function applyFilter() {
    const f = visibleFilter();
    ['quat-fill', 'quat-line', 'quat-hover', 'quat-sel'].forEach((id) => map.setFilter(id, f));
    map.setFilter('quat-labels', ['all', f, ['!=', ['get', 'CODE_CGC'], 'Eau']]);
    map.setFilter('quat-chg', state.hidden.size ? ['all', ['==', ['get', 'CHG_CGC'], 'oui'], f] : ['==', ['get', 'CHG_CGC'], 'oui']);
  }

  function zoomToClass(c) {
    const b = c.values.map((v) => state.bbox[v]).filter(Boolean)
      .reduce((a, x) => [Math.min(a[0], x[0]), Math.min(a[1], x[1]), Math.max(a[2], x[2]), Math.max(a[3], x[3])], [180, 90, -180, -90]);
    if (b[0] > b[2]) return;
    if (state.hidden.has(c.values[0])) toggleClass(c, false);
    const panelOpen = !$('#panel').classList.contains('collapsed') && window.innerWidth > 640;
    map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: { top: 40, bottom: 40, right: 40, left: panelOpen ? 400 : 40 }, maxZoom: 15, duration: 900 });
  }

  // ---------- Fonds de carte ----------
  function buildBasemaps() {
    const root = $('#basemaps');
    for (const b of BASEMAPS) {
      const url = b.tiles[0].replace('{z}', THUMB.z).replace('{x}', THUMB.x).replace('{y}', THUMB.y).replace('@2x', '');
      const el = document.createElement('button');
      el.className = `bm${b.id === state.basemap ? ' active' : ''}`;
      el.innerHTML = `<img src="${url}" alt="" loading="lazy"><div>${b.name}</div>`;
      el.addEventListener('click', () => setBasemap(b.id));
      el.dataset.id = b.id;
      root.appendChild(el);
    }
  }

  // Opacité du fond de carte (tous les fonds raster)
  function lierOpaciteFond() {
    const sl = $('#bm-op'); if (!sl) return;
    sl.addEventListener('input', () => { const v = sl.value / 100; $('#bm-op-val').textContent = sl.value + ' %';
      for (const b of BASEMAPS) if (map.getLayer(`bm-${b.id}`)) map.setPaintProperty(`bm-${b.id}`, 'raster-opacity', v); });
  }
  function setBasemap(id) {
    state.basemap = id;
    for (const b of BASEMAPS) map.setLayoutProperty(`bm-${b.id}`, 'visibility', b.id === id ? 'visible' : 'none');
    const b = BASEMAPS.find((x) => x.id === id);
    const pf = topoPaint(id === 'sat');
    for (const l of TOPO_LAYERS) {
      if (!map.getLayer(l.id)) continue;
      map.setLayoutProperty(l.id, 'visibility', b.labels ? 'visible' : 'none');
      for (const [k, v] of Object.entries(pf(l))) map.setPaintProperty(l.id, k, v);
    }
    document.querySelectorAll('.bm').forEach((el) => el.classList.toggle('active', el.dataset.id === id));
  }

  // ---------- Contrôles ----------
  function bindControls() {
    const op = $('#opacity');
    op.value = Math.round((1 - state.opacity) * 100);
    const updOp = () => {
      state.opacity = 1 - op.value / 100;
      $('#opacity-val').textContent = `${op.value} %`;
      map.setPaintProperty('quat-fill', 'fill-opacity', state.opacity);
      map.setPaintProperty('quat-line', 'line-opacity', Math.min(1, state.opacity + 0.1));
    };
    op.addEventListener('input', updOp); updOp();

    $('#outline').addEventListener('change', (e) => map.setLayoutProperty('quat-line', 'visibility', e.target.checked ? 'visible' : 'none'));
    const ow = $('#outline-w');
    ow.addEventListener('input', () => {
      state.outlineFactor = ow.value / 10;
      $('#outline-w-val').textContent = `${fmt1.format(state.outlineFactor)}×`;
      map.setPaintProperty('quat-line', 'line-width', outlineWidth());
    });
    $('#chg').addEventListener('change', (e) => map.setLayoutProperty('quat-chg', 'visibility', e.target.checked ? 'visible' : 'none'));
    $('#labels').addEventListener('change', (e) => map.setLayoutProperty('quat-labels', 'visibility', e.target.checked ? 'visible' : 'none'));

    $('#show-all').addEventListener('click', () => { state.hidden.clear(); document.querySelectorAll('.item.off').forEach((el) => el.classList.remove('off')); applyFilter(); });
    $('#hide-all').addEventListener('click', () => {
      state.classes.forEach((c) => c.values.forEach((v) => state.hidden.add(v)));
      document.querySelectorAll('.item').forEach((el) => el.classList.add('off')); applyFilter();
    });

    $('#legend-search').addEventListener('input', (e) => {
      const q = e.target.value.trim().toLowerCase();
      document.querySelectorAll('.family').forEach((fam) => {
        const famMatch = FAMILY_NAME[fam.dataset.fam].toLowerCase().includes(q);
        let any = false;
        fam.querySelectorAll('.item').forEach((it) => {
          const show = !q || famMatch || it.dataset.code.toLowerCase().includes(q);
          it.style.display = show ? '' : 'none'; any = any || show;
        });
        fam.style.display = any ? '' : 'none';
        if (q && any) fam.classList.remove('closed');
      });
    });
  }

  // ---------- Panneau ----------
  document.querySelectorAll('.tab').forEach((t) => t.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach((x) => x.classList.toggle('active', x === t));
    document.querySelectorAll('.tab-body').forEach((x) => x.classList.toggle('active', x.id === `tab-${t.dataset.tab}`));
  }));
  $('#collapse').addEventListener('click', () => $('#panel').classList.add('collapsed'));
  $('#expand').addEventListener('click', () => $('#panel').classList.remove('collapsed'));
})();
