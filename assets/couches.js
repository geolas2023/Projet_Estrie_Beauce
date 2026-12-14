/* Atlas PACES Estrie-Beauce (gabarit PACES CMM) — Forages (toutes les sources), hydrographie, couches thématiques et relief LiDAR.
   Tuiles vectorielles PMTiles générées depuis les GDB du projet (tools/exporter_atlas.py). */
(() => {
  'use strict';
  const BASE = new URL('data/couches/', location.href).href;
  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
  const nf = new Intl.NumberFormat('fr-CA', { maximumFractionDigits: 1 });
  const ni = new Intl.NumberFormat('fr-CA');

  // ---------- Sources de forages ----------
  // Listes par défaut. data/couches/index.json peut les remplacer (clés « forages », « hydro », « themes »),
  // avec les mêmes champs : id, nom, org, couleur, full (= nom de la couche dans le .pmtiles), lite (optionnel), n (optionnel).
  let FORAGES = [
    { id: 'sih', nom: 'Puits et forages (SIH)', org: 'MELCCFP — Système d\'information hydrogéologique', couleur: '#0a5a70',
      lite: 'sih_lite', full: 'sih', actif: false },
    { id: 'geotech', nom: 'Sondages géotechniques', org: 'Bases géotechniques municipales et du MTMD', couleur: '#f23500', full: 'geotech' },
    { id: 'affleurements', nom: 'Affleurements rocheux', org: 'Compilation PACES', couleur: '#8a3b12', full: 'affleurements' },
    { id: 'epaisseur_dm', nom: 'Épaisseur des dépôts meubles', org: 'Points d\'épaisseur', couleur: '#2e8b57', full: 'epaisseur_dm' },
    { id: 'observations', nom: 'Observations de terrain', org: 'PACES Estrie-Beauce — GeoLAS', couleur: '#e0a800', full: 'observations' },
  ];
  let HYDRO = [
    { id: 'hydro', nom: 'Hydrographie', type: 'fill', couleur: '#ffffff', contour: '#9fb6c3', src: 'hydro', layer: 'hydro', actif: false },
    { id: 'eau_jour', nom: 'Cours d\'eau à ciel ouvert', type: 'fill', couleur: '#ffffff', contour: '#9fb6c3', src: 'hydro', layer: 'eau_jour' },
    { id: 'bassins', nom: 'Bassins', type: 'fill', couleur: '#ffffff', contour: '#9fb6c3', src: 'hydro', layer: 'bassins' },
    { id: 'marecages', nom: 'Marécages', type: 'fill', couleur: '#6aa57a', src: 'hydro', layer: 'marecages' },
  ];
  let THEMES = [
    { id: 'mrc', nom: 'MRC', type: 'limites', src: 'thematiques', layer: 'mrc' },
    { id: 'municipalites', nom: 'Municipalités', type: 'limites', src: 'thematiques', layer: 'municipalites' },
    { id: 'socle_rocheux', nom: 'Géologie du socle rocheux', type: 'cat', champ: 'lithologie', src: 'thematiques', layer: 'socle_rocheux' },
    { id: 'contours_epaisseur', nom: 'Isopaques des dépôts meubles', type: 'isolignes', champ: 'epaisseur', src: 'thematiques', layer: 'contours_epaisseur' },
    { id: 'zones_morphosed', nom: 'Zones morphosédimentologiques', type: 'cat', champ: 'code', src: 'thematiques', layer: 'zones_morphosed' },
  ];

  const pal = ['#8dd3c7', '#ffffb3', '#bebada', '#fb8072', '#80b1d3', '#fdb462', '#b3de69', '#fccde5', '#d9d9d9', '#bc80bd', '#ccebc5', '#ffed6f',
    '#a6cee3', '#b2df8a', '#fb9a99', '#fdbf6f', '#cab2d6', '#e5c494', '#66c2a5', '#fc8d62'];
  // couleur stable dérivée du texte (hash) — pour les cartes catégorielles
  const ALPH = 'abcdefghijklmnopqrstuvwxyz0123456789';
  const hashCouleur = (champ) => {
    const t = ['downcase', ['to-string', ['coalesce', ['get', champ], '']]];
    const idx = ['%', ['+', ['*', ['length', t], 7], ['max', 0, ['index-of', ['slice', t, 0, 1], ALPH]], ['*', 3, ['max', 0, ['index-of', ['slice', t, 1, 2], ALPH]]], ['*', 5, ['max', 0, ['index-of', ['slice', t, 2, 3], ALPH]]]], pal.length];
    return ['to-color', ['at', idx, ['literal', pal]]];
  };

  // ---------- Stratigraphie : couleurs par matériau = couleurs des unités de la légende de la carte de surface ----------
  // Remblai → Remblai, organique → O, argile → MGa, silt → MGb, sable → At, gravier → Gx, till → Tc, roc → R
  const MATS = [
    [/remblai|fill|asphalte|béton|beton/i, 'rgb(200,200,200)', 'Remblai'],
    [/organ|tourbe|terre noire|humus|terre v/i, 'rgb(204,204,204)', 'Organique'],
    [/argile|clay/i, 'rgb(102,230,255)', 'Argile'],
    [/silt|limon/i, 'rgb(178,230,255)', 'Silt'],
    [/gravier|gravel|cailloux|galet/i, 'rgb(255,128,38)', 'Gravier'],
    [/sable|sand/i, 'rgb(255,230,0)', 'Sable'],
    [/till|moraine|diamict/i, 'rgb(76,204,0)', 'Till'],
    [/roc|calcaire|shale|schiste|grès|gres|dolomie|socle|bedrock|ardoise/i, 'rgb(255,0,0)', 'Roc'],
  ];
  const matCouleur = (d) => { for (const [re, c] of MATS) if (re.test(d)) return c; return '#cfd8dc'; };
  function journal(strat, profMax) {
    if (!strat) return '';
    const cs = strat.split(' | ').map((s) => {
      const m = s.match(/^([\d,?]+)(?:–([\d,?]+))?\s*m\+?\s*:?\s*(.*)$/);
      if (!m) return null;
      const a = parseFloat((m[1] || '').replace(',', '.')); const b = parseFloat((m[2] || '').replace(',', '.'));
      return { a: isNaN(a) ? null : a, b: isNaN(b) ? null : b, d: m[3] || '' };
    }).filter(Boolean);
    if (!cs.length) return '';
    const fond = Math.max(profMax || 0, ...cs.map((c) => c.b || c.a || 0)) || 1;
    const H = Math.min(220, Math.max(90, cs.length * 26));
    const bars = cs.map((c) => {
      const a = c.a ?? 0; const b = c.b ?? Math.min(fond, a + fond * 0.08);
      const top = (a / fond) * H; const h = Math.max(3, ((b - a) / fond) * H);
      return `<div class="lg-bar" style="top:${top}px;height:${h}px;background:${matCouleur(c.d)}" title="${esc(nf.format(a))}–${esc(nf.format(b))} m : ${esc(c.d)}"></div>`;
    }).join('');
    const rows = cs.map((c) => `<tr><td><i style="background:${matCouleur(c.d)}"></i>${c.a != null ? nf.format(c.a) : '?'}–${c.b != null ? nf.format(c.b) : '?'} m</td><td>${esc(c.d)}</td></tr>`).join('');
    return `<div class="lg"><div class="lg-col" style="height:${H}px">${bars}<span class="lg-0">0 m</span><span class="lg-f">${nf.format(fond)} m</span></div>
      <div class="lg-tab"><table>${rows}</table></div></div>`;
  }

  window.atlasJournal = journal;

  // ---------- Log stratigraphique par code de faciès CGC (base PACES) ----------
  // Couleur = unité équivalente de la légende CGC de la carte de surface (data/legende.json)
  const FACIES = {
    q_O: ['rgb(204,204,204)', 'Organique', 'O'], q_X: ['rgb(130,130,130)', 'Remblai', 'Dg'], Vd: ['#ffffff', 'Vide', ''],
    q_D: ['rgb(76,204,0)', 'Diamicton (till)', 'Tc'], q_D1: ['rgb(153,230,76)', 'Diamicton fin', 'Tr'], q_D2: ['rgb(76,204,0)', 'Diamicton moyen', 'Tc'], q_D3: ['rgb(38,178,76)', 'Diamicton grossier', 'Tf'],
    q_F1: ['rgb(102,230,255)', 'Argile', 'MGa'], q_F2: ['rgb(178,230,255)', 'Silt', 'MGb'], q_F: ['rgb(178,230,255)', 'Silt et argile', 'MGb'],
    q_S: ['rgb(255,230,0)', 'Sable', 'At'], q_S1: ['rgb(255,230,128)', 'Sable fin', 'Ax'], q_S2: ['rgb(255,230,0)', 'Sable moyen', 'At'], q_S3: ['rgb(255,204,38)', 'Sable grossier', 'Go'],
    q_G: ['rgb(255,128,38)', 'Gravier', 'Gx'], q_G1: ['rgb(255,178,38)', 'Gravier fin', 'G'], q_G2: ['rgb(255,128,38)', 'Gravier moyen', 'Gx'], q_G3: ['rgb(255,102,0)', 'Gravier grossier', 'GxT'],
    q_B: ['rgb(255,102,0)', 'Blocs', 'GxT'], q: ['#d9d4c7', 'Dépôts meubles (non précisé)', ''],
    r: ['rgb(255,0,0)', 'Roc', 'R'], r_S: ['rgb(255,0,0)', 'Roc sédimentaire', 'R'], r_M: ['rgb(255,0,0)', 'Roc métamorphique', 'R'], r_I: ['rgb(255,0,0)', 'Roc igné', 'R'], r_V: ['rgb(255,0,0)', 'Roc volcanique', 'R'],
  };
  // Unités de la légende CGC (coupes de la CGC, Shilts et Smith) — ordre stratigraphique du haut vers le bas
  Object.assign(FACIES, {
    u_O: ['rgb(204,204,204)', 'Sédiments organiques', 'O'], u_C: ['rgb(230,204,0)', 'Colluvions', 'C'],
    u_Ap: ['rgb(255,255,178)', 'Alluvions actuelles', 'Ap'], u_At: ['rgb(255,230,0)', 'Alluvions de terrasses', 'At'],
    u_MGd: ['rgb(153,153,255)', 'Glaciomarin deltaïque', 'MGd'], u_MGb: ['rgb(178,230,255)', 'Glaciomarin littoral', 'MGb'], u_MGa: ['rgb(102,230,255)', 'Glaciomarin d\'eau profonde', 'MGa'],
    u_LGd: ['rgb(153,76,230)', 'Glaciolacustre deltaïque', 'LGd'], u_LGb: ['rgb(204,178,255)', 'Glaciolacustre littoral', 'LGb'], u_LGa: ['rgb(204,153,255)', 'Glaciolacustre d\'eau profonde', 'LGa'],
    u_Gs: ['rgb(255,204,128)', 'Épandage proglaciaire subaquatique', 'Gs'], u_Gx: ['rgb(255,128,38)', 'Sédiments juxtaglaciaires', 'Gx'],
    u_Gxi: ['rgb(255,128,38)', 'Sédiments juxtaglaciaires (Gxi)', 'Gx'], u_GxT: ['rgb(255,102,0)', 'Moraine frontale', 'GxT'], u_G: ['rgb(255,178,38)', 'Sédiments proglaciaires', 'G'],
    u_T: ['rgb(38,255,38)', 'Till', 'T'], u_GH: ['rgb(178,153,204)', 'Formation de Gayhurst (glaciolacustre)', 'LG'],
    u_TC: ['rgb(38,178,76)', 'Till de Chaudière', 'T'], u_MASW: ['rgb(204,178,255)', 'Formation de Massawippi', 'LG'],
    u_PW: ['rgb(150,130,110)', 'Unités plus anciennes (PW/PT)', ''], u_R: ['rgb(255,0,0)', 'Roc', 'R'],
  });
  const faciesDe = (c) => { if (!c) return ['#cfd8dc', 'Non codé', '']; if (FACIES[c]) return FACIES[c];
    const b = c.replace(/\d+$/, ''); if (FACIES[b]) return [FACIES[b][0], c, FACIES[b][2]]; if (c[0] === 'r') return FACIES.r; return ['#cfd8dc', c, '']; };
  function journalCodes(couches, profMax) {
    if (!couches || !couches.length) return '';
    const fond = Math.max(profMax || 0, ...couches.map((c) => c.b || c.a || 0)) || 1;
    const H = Math.min(320, Math.max(120, couches.length * 30));
    const bars = couches.map((c) => {
      const a = c.a ?? 0, b = c.b ?? Math.min(fond, a + fond * 0.05), [col, lib] = faciesDe(c.c);
      return `<div class="lg-bar" style="top:${(a / fond) * H}px;height:${Math.max(2, ((b - a) / fond) * H)}px;background:${col};outline:1px solid rgba(0,0,0,.25)" title="${esc(nf.format(a))}–${esc(nf.format(b))} m : ${esc(lib)}"></div>`;
    }).join('');
    const rows = couches.map((c) => { const [col, lib, u] = faciesDe(c.c);
      const sec = c.c2 ? ` <span class="muted">+ ${esc(faciesDe(String(c.c2).trim())[1].toLowerCase())}</span>` : '';
      return `<tr><td style="white-space:nowrap"><i style="background:${col};outline:1px solid rgba(0,0,0,.25)"></i>${c.a != null ? nf.format(c.a) : '?'}–${c.b != null ? nf.format(c.b) : '?'} m</td>
        <td><b>${esc(lib)}</b> <span class="muted">(${esc(String(c.c || '—').replace(/^u_/, ''))}${u ? ' · ' + u : ''})</span>${sec}${c.d ? '<br>' + esc(c.d) : ''}</td></tr>`; }).join('');
    return `<div class="lg"><div class="lg-col" style="height:${H}px">${bars}<span class="lg-0">0 m</span><span class="lg-f">${nf.format(fond)} m</span></div>
      <div class="lg-tab"><table>${rows}</table></div></div>
      <div class="muted" style="font-size:11px;margin-top:4px">Couleurs : unités de la légende CGC de la carte (code de faciès · unité).</div>`;
  }
  // Opacité générique d'une liste de couches MapLibre (selon leur type)
  const PROP_OP = { fill: ['fill-opacity'], line: ['line-opacity'], circle: ['circle-opacity', 'circle-stroke-opacity'], symbol: ['text-opacity', 'icon-opacity'], raster: ['raster-opacity'], 'fill-extrusion': ['fill-extrusion-opacity'] };
  function opacite(map, ids, v) {
    for (const id of ids) { const l = map.getLayer(id); if (!l) continue;
      const base = l.metadata && l.metadata.op0 != null ? l.metadata.op0 : null;
      for (const pr of PROP_OP[l.type] || []) { try {
        const k = 'op0_' + pr; if (!(k in (opacite.memo[id] || {}))) { (opacite.memo[id] = opacite.memo[id] || {})[k] = map.getPaintProperty(id, pr); }
        const o = opacite.memo[id][k]; const b = typeof o === 'number' ? o : 1;
        map.setPaintProperty(id, pr, typeof o === 'number' || o == null ? b * v : (v >= 0.999 ? o : ['*', v, ['to-number', o, 1]]));
      } catch (e) { /* propriété non applicable */ } } }
  }
  opacite.memo = {};
  const curseurOp = (titre, f) => { const w = document.createElement('div'); w.className = 'op-row'; w.style.cssText = 'display:flex;align-items:center;gap:8px;margin:2px 0 6px 26px;font-size:12px;color:#567';
    w.innerHTML = `<span style="min-width:52px">Opacité</span><input type="range" min="0" max="100" value="100" style="flex:1" title="${esc(titre)}"><output style="min-width:34px;text-align:right">100 %</output>`;
    const sl = w.querySelector('input'), out = w.querySelector('output'); sl.addEventListener('input', () => { out.textContent = sl.value + ' %'; f(sl.value / 100); }); return w; };

  function attendreCarte() {
    return new Promise((res) => { const t = setInterval(() => { const m = window.atlasMap; if (m && m.loaded() && m.getSource('quat')) { clearInterval(t); res(m); } }, 150); });
  }

  attendreCarte().then(async (map) => {
    let index;
    const vide = () => { const e = $('#forages-empty'); if (e) e.innerHTML = 'Aucun forage pour le moment. Déposez <code>data/couches/forages.pmtiles</code> et ajoutez « forages » à <code>data/couches/index.json</code> (voir <code>data/README.md</code>).'; };
    try { index = await fetch(BASE + 'index.json?v=' + (window.ATLAS_V || '')).then((r) => r.json()); } catch (e) { vide(); return; }
    if (Array.isArray(index.forages)) FORAGES = index.forages;
    if (Array.isArray(index.hydro)) HYDRO = index.hydro;
    if (Array.isArray(index.themes)) THEMES = index.themes;
    const dispo = new Set(index.fichiers || []);
    if (!dispo.has('forages')) vide();
    const src = (nom) => { if (!map.getSource('v-' + nom)) map.addSource('v-' + nom, { type: 'vector', url: 'pmtiles://' + BASE + nom + '.pmtiles' }); return 'v-' + nom; };
    const avant = map.getLayer('hist-foot-fill') ? 'hist-foot-fill' : 'quat-hover';

    // ---------- Relief ombré et MNT LiDAR (sous la géologie, qu'on peut rendre transparente) ----------
    const RASTERS = [
      { id: 'mnt', nom: 'Élévation LiDAR (MNT)', op: 0.85, leg: true },
      { id: 'relief', nom: 'Effet de relief (LiDAR)', op: 0.4, dessus: true },
    ].filter((r) => index[r.id]);
    const rasterIds = {};
    for (const r of RASTERS) {
      const hd = r.id === 'relief' ? (index.relief_hd || []) : [];
      const zs = [...new Set(hd.map((h) => h.zoom))].sort();
      // Le relief ombré haute résolution (1 m, découpé sur la CMM) est servi depuis Cloudflare R2 (index[id].url) ;
      // il se pose PAR-DESSUS les couleurs de la géologie (sous les contours) pour donner l'effet de relief.
      const ri = index[r.id]; const dessus = r.dessus && ri.url;
      map.addSource('r-' + r.id, { type: 'raster', url: 'pmtiles://' + (ri.url || (BASE + 'rasters/' + ri.fichier)), tileSize: 256, ...(ri.bounds ? { bounds: ri.bounds } : {}), ...(ri.source ? { attribution: ri.source } : {}) });
      map.addLayer({ id: 'r-' + r.id, type: 'raster', source: 'r-' + r.id, ...(zs.length ? { maxzoom: zs[0] } : {}), layout: { visibility: 'none' },
        paint: { 'raster-opacity': r.op, 'raster-resampling': 'linear', ...(dessus ? { 'raster-contrast': 0.25 } : {}) } }, dessus ? 'quat-line' : 'quat-fill');
      r.surGeologie = !!dessus;
      rasterIds[r.id] = ['r-' + r.id];
      // niveaux haute résolution du relief ombré (un fichier par zoom, parfois découpé en bandes)
      hd.forEach((h, i) => {
        const id = 'r-' + r.id + '-hd' + i; const nz = zs.find((z) => z > h.zoom);
        map.addSource(id, { type: 'raster', url: 'pmtiles://' + (h.url || (BASE + 'rasters/' + h.fichier)), tileSize: 256, bounds: h.bounds });
        map.addLayer({ id, type: 'raster', source: id, minzoom: h.zoom, layout: { visibility: 'none' },
          paint: { 'raster-opacity': r.op, 'raster-resampling': 'linear', ...(dessus ? { 'raster-contrast': 0.25 } : {}) } }, dessus ? 'quat-line' : 'quat-fill');
        rasterIds[r.id].push(id);
      });
    }

    // ---------- Hydro + thèmes (sous les points, au-dessus de la géologie) ----------
    const themeLayers = {};
    for (const h of HYDRO.filter((x) => dispo.has(x.src))) {
      const s = src(h.src);
      map.addLayer({ id: 'h-' + h.id, type: 'fill', source: s, 'source-layer': h.layer, layout: { visibility: h.actif ? 'visible' : 'none' },
        paint: { 'fill-color': h.couleur, 'fill-opacity': h.couleur === '#ffffff' ? 0.95 : 0.75, 'fill-outline-color': h.contour || '#1f5f8b' } }, avant);
      map.addLayer({ id: 'h-' + h.id + '-lbl', type: 'symbol', source: s, 'source-layer': h.layer, minzoom: 12, layout: { visibility: h.actif ? 'visible' : 'none',
        'text-field': ['coalesce', ['get', 'nom'], ''], 'text-font': ['Open Sans Bold'], 'text-size': 11, 'symbol-placement': 'point' },
        paint: { 'text-color': '#0d3c61', 'text-halo-color': 'rgba(255,255,255,.85)', 'text-halo-width': 1.3 } });
      themeLayers[h.id] = ['h-' + h.id, 'h-' + h.id + '-lbl'];
    }
    for (const t of THEMES.filter((x) => dispo.has(x.src))) {
      const s = src(t.src); const ids = [];
      if (t.type === 'limites') {
        map.addLayer({ id: 't-' + t.id, type: 'line', source: s, 'source-layer': t.layer, layout: { visibility: 'none' },
          paint: { 'line-color': '#12323c', 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 0.8, 13, 2], 'line-dasharray': [4, 2] } });
        map.addLayer({ id: 't-' + t.id + '-lbl', type: 'symbol', source: s, 'source-layer': t.layer, minzoom: 9, layout: { visibility: 'none',
          'text-field': ['get', 'nom'], 'text-font': ['Open Sans Bold'], 'text-size': 12, 'text-transform': 'uppercase', 'text-letter-spacing': 0.05 },
          paint: { 'text-color': '#12323c', 'text-halo-color': 'rgba(255,255,255,.9)', 'text-halo-width': 1.5 } });
        ids.push('t-' + t.id, 't-' + t.id + '-lbl');
      } else if (t.type === 'isolignes') {
        map.addLayer({ id: 't-' + t.id, type: 'line', source: s, 'source-layer': t.layer, layout: { visibility: 'none' },
          paint: { 'line-color': ['interpolate', ['linear'], ['to-number', ['get', t.champ], 0], 0, '#fde725', 10, '#5ec962', 30, '#21918c', 60, '#3b528b', 100, '#440154'],
            'line-width': ['interpolate', ['linear'], ['zoom'], 9, 0.8, 14, 2] } });
        map.addLayer({ id: 't-' + t.id + '-lbl', type: 'symbol', source: s, 'source-layer': t.layer, minzoom: 11, layout: { visibility: 'none',
          'symbol-placement': 'line', 'text-field': ['concat', ['to-string', ['get', t.champ]], ' m'], 'text-font': ['Open Sans Bold'], 'text-size': 10 },
          paint: { 'text-color': '#12323c', 'text-halo-color': '#fff', 'text-halo-width': 1.2 } });
        ids.push('t-' + t.id, 't-' + t.id + '-lbl');
      } else {
        map.addLayer({ id: 't-' + t.id, type: 'fill', source: s, 'source-layer': t.layer, layout: { visibility: 'none' },
          paint: { 'fill-color': hashCouleur(t.champ), 'fill-opacity': 0.7, 'fill-outline-color': 'rgba(0,0,0,.45)' } }, avant);
        ids.push('t-' + t.id);
      }
      themeLayers[t.id] = ids;
    }

    // ---------- Forages (au-dessus de tout) ----------
    const fsrc0 = dispo.has('forages') ? src('forages') : null;
    const srcDe = (f) => {
      if (f.geojson) { const id = 'g-' + f.id; if (!map.getSource(id)) map.addSource(id, { type: 'geojson', data: BASE + f.geojson + '?v=' + (window.ATLAS_V || '') }); return id; }
      if (f.pmtiles) return src(f.pmtiles);
      return fsrc0;
    };
    const srcLite = (f) => (f.pmtiles_lite ? src(f.pmtiles_lite) : srcDe(f));
    FORAGES = FORAGES.filter((f) => srcDe(f));
    const fsrc = FORAGES.length ? true : null;
    const colorParProf = ['interpolate', ['linear'], ['to-number', ['coalesce', ['get', 'prof'], 0], 0], 0, '#ffffcc', 5, '#a1dab4', 15, '#41b6c4', 40, '#2c7fb8', 100, '#253494'];
    const etat = { parProf: false, profMin: 0 };
    const pointLayers = {};
    if (fsrc) {
      for (const f of FORAGES) {
        const ids = [];
        const paint = (r0, r1) => ({ 'circle-color': f.couleur, 'circle-radius': ['interpolate', ['linear'], ['zoom'], 8, r0, 12, r1, 16, r1 * 2.2],
          'circle-stroke-color': '#ffffff', 'circle-stroke-width': ['interpolate', ['linear'], ['zoom'], 7, 0.8, 12, 1.4], 'circle-opacity': 0.95 });
        if (f.lite) {
          map.addLayer({ id: 'f-' + f.id + '-lite', type: 'circle', source: srcLite(f), ...(f.geojson ? {} : { 'source-layer': f.lite }), maxzoom: 13,
            layout: { visibility: f.actif ? 'visible' : 'none' }, paint: paint(1.8, 3.5) });
          ids.push('f-' + f.id + '-lite');
        }
        map.addLayer({ id: 'f-' + f.id, type: 'circle', source: srcDe(f), ...(f.geojson ? {} : { 'source-layer': f.full }), ...(f.filtre ? { filter: ['==', ['get', f.filtre[0]], f.filtre[1]] } : {}), minzoom: f.lite ? 13 : 0,
          layout: { visibility: f.actif ? 'visible' : 'none' }, paint: paint(f.lite ? 3.5 : 4, f.lite ? 5.5 : 6.5) });
        ids.push('f-' + f.id);
        pointLayers[f.id] = ids;
      }
      window.atlasForages = { liste: FORAGES, couches: pointLayers };   // pour l'outil de coupe (coupe.js)
      const tous = () => Object.values(pointLayers).flat();
      const majStyle = () => {
        for (const f of FORAGES) for (const id of pointLayers[f.id]) {
          map.setPaintProperty(id, 'circle-color', etat.parProf ? colorParProf : f.couleur);
          const fp = etat.profMin > 0 ? ['>=', ['to-number', ['coalesce', ['get', 'prof'], 0], 0], etat.profMin] : null, fs = f.filtre ? ['==', ['get', f.filtre[0]], f.filtre[1]] : null;
          map.setFilter(id, fp && fs ? ['all', fp, fs] : (fp || fs));
        }
        $('#f-prof-legende').hidden = !etat.parProf;
      };

      // Survol + fiches
      tous().forEach((id) => {
        map.on('mouseenter', id, () => { map.getCanvas().style.cursor = 'pointer'; });
        map.on('mouseleave', id, () => { map.getCanvas().style.cursor = ''; });
      });
      map.on('click', (e) => { if (window.coupeActive) return;
        const visibles = tous().filter((id) => map.getLayoutProperty(id, 'visibility') !== 'none');
        const fs = map.queryRenderedFeatures([[e.point.x - 6, e.point.y - 6], [e.point.x + 6, e.point.y + 6]], { layers: visibles });
        if (!fs.length) return;
        document.querySelectorAll('.maplibregl-popup').forEach((p) => p.remove());
        const f = fs[0]; const srcDef = FORAGES.find((s) => f.layer.id === 'f-' + s.id || f.layer.id === 'f-' + s.id + '-lite');
        new maplibregl.Popup({ maxWidth: srcDef && srcDef.fiche ? '460px' : '380px', offset: 8, className: 'pop-forage' })
          .setLngLat(f.geometry.coordinates).setHTML(ficheForage(srcDef, f.properties, f.layer.id.endsWith('-lite'), fs.length)).addTo(map);
      });
      // la fiche de géologie ne doit pas s'ouvrir par-dessus une fiche de forage
      map.on('click', 'quat-fill', (e) => { if (window.coupeActive) return;
        const visibles = tous().filter((id) => map.getLayoutProperty(id, 'visibility') !== 'none');
        if (map.queryRenderedFeatures([[e.point.x - 6, e.point.y - 6], [e.point.x + 6, e.point.y + 6]], { layers: visibles }).length) {
          setTimeout(() => document.querySelectorAll('.maplibregl-popup:not(.pop-forage)').forEach((p) => p.remove()), 0);
        }
      });

      // Panneau
      const box = $('#forages-list');
      for (const f of FORAGES) {
        const el = document.createElement('label'); el.className = 'fsrc';
        el.innerHTML = `<input type="checkbox" ${f.actif ? 'checked' : ''}><span class="fdot" style="background:${f.couleur}"></span>
          <span><span class="fn">${esc(f.nom)}</span><span class="fo">${esc(f.org)}${f.n ? ' · ' + ni.format(f.n) : ''}</span></span>`;
        el.querySelector('input').addEventListener('change', (ev) => pointLayers[f.id].forEach((id) => map.setLayoutProperty(id, 'visibility', ev.target.checked ? 'visible' : 'none')));
        box.appendChild(el);
        box.appendChild(curseurOp(f.nom, (v) => opacite(map, pointLayers[f.id], v)));
      }
      $('#f-parprof').addEventListener('change', (e) => { etat.parProf = e.target.checked; majStyle(); });
      $('#f-profmin').addEventListener('input', (e) => { etat.profMin = +e.target.value; $('#f-profmin-val').textContent = etat.profMin ? `≥ ${etat.profMin} m` : 'toutes'; majStyle(); });
      $('#f-tous').addEventListener('click', () => { box.querySelectorAll('input').forEach((i, k) => { i.checked = true; pointLayers[FORAGES[k].id].forEach((id) => map.setLayoutProperty(id, 'visibility', 'visible')); }); });
      $('#f-aucun').addEventListener('click', () => { box.querySelectorAll('input').forEach((i, k) => { i.checked = false; pointLayers[FORAGES[k].id].forEach((id) => map.setLayoutProperty(id, 'visibility', 'none')); }); });
      $('#forages-empty').hidden = true;
    }

    // Panneau des couches thématiques
    const tbox = $('#themes-list');
    const ajouterTheme = (d, groupe) => {
      if (!themeLayers[d.id]) return;
      const el = document.createElement('label'); el.className = 'switch theme-sw';
      el.innerHTML = `<input type="checkbox" ${d.actif ? 'checked' : ''}><span></span>${esc(d.nom)}`;
      el.querySelector('input').addEventListener('change', (e) => themeLayers[d.id].forEach((id) => map.setLayoutProperty(id, 'visibility', e.target.checked ? 'visible' : 'none')));
      groupe.appendChild(el);
      groupe.appendChild(curseurOp(d.nom, (v) => opacite(map, themeLayers[d.id], v)));
    };
    // Légende du MNT : index.json peut fournir « legende » (étiquettes réparties également) et « degrade » (dégradé CSS).
    const legendeMnt = (ri) => {
      const et = ri.legende || ['0 m', '60', '130', '220 m +'];
      const deg = ri.degrade ? ` style="background: ${esc(ri.degrade)}"` : '';
      return `<div class="mnt-leg" hidden><i${deg}></i>${et.map((t) => `<span>${esc(t)}</span>`).join('')}</div>`;
    };
    const rbox = $('#relief-list');
    for (const r of RASTERS) {
      const w = document.createElement('div'); w.className = 'rl';
      w.innerHTML = `<label class="switch theme-sw"><input type="checkbox"><span></span>${esc(r.nom)}</label>
        <input type="range" min="10" max="100" value="${Math.round(r.op * 100)}" title="${r.dessus ? 'Intensité du relief' : 'Opacité'}" disabled>
        ${r.leg ? legendeMnt(index[r.id]) : ''}`;
      const cb = w.querySelector('input[type=checkbox]'); const sl = w.querySelector('input[type=range]'); const lg = w.querySelector('.mnt-leg');
      cb.addEventListener('change', () => {
        rasterIds[r.id].forEach((id) => map.setLayoutProperty(id, 'visibility', cb.checked ? 'visible' : 'none')); sl.disabled = !cb.checked; if (lg) lg.hidden = !cb.checked;
        if (cb.checked && !r.surGeologie && map.getPaintProperty('quat-fill', 'fill-opacity') > 0.6) {
          const op = $('#opacity'); op.value = 45; op.dispatchEvent(new Event('input'));  // rendre la géologie transparente pour voir le relief
        }
      });
      sl.addEventListener('input', () => rasterIds[r.id].forEach((id) => map.setPaintProperty(id, 'raster-opacity', sl.value / 100)));
      rbox.appendChild(w);
    }
    if (RASTERS.length) $('#relief-wrap').hidden = false;
    HYDRO.forEach((h) => ajouterTheme(h, tbox));
    THEMES.forEach((t) => ajouterTheme(t, tbox));
    if (tbox.children.length) $('#themes-wrap').hidden = false;

    // Fiches des couches thématiques (clic) — seulement si aucune autre fiche
    const themeFill = Object.values(themeLayers).flat().filter((id) => map.getLayer(id) && map.getLayer(id).type !== 'symbol');
    map.on('click', (e) => { if (window.coupeActive) return;
      setTimeout(() => {
        if (document.querySelector('.pop-forage')) return;
        const vis = themeFill.filter((id) => map.getLayoutProperty(id, 'visibility') !== 'none');
        if (!vis.length) return;
        const fs = map.queryRenderedFeatures(e.point, { layers: vis }); if (!fs.length) return;
        document.querySelectorAll('.maplibregl-popup').forEach((x) => x.remove());
        const p = fs[0].properties; const nom = [...HYDRO, ...THEMES].find((d) => fs[0].layer.id.startsWith('t-' + d.id) || fs[0].layer.id.startsWith('h-' + d.id));
        new maplibregl.Popup({ maxWidth: '320px' }).setLngLat(e.lngLat).setHTML(
          `<div class="pop-head"><div><div class="pop-code" style="font-size:17px">${esc(nom ? nom.nom : '')}</div></div></div>
           <div class="pop-body"><table>${Object.entries(p).filter(([k, v]) => v !== '' && v != null).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${esc(v)}</td></tr>`).join('')}</table></div>`).addTo(map);
      }, 30);
    });
  });

  function ficheForage(s, p, lite, n) {
    const D = (v) => (v ? String(v).replace(/[T ]00:00:00.*$/, '').replace(/\//g, '-') : v);
    const L = (k, v, suf = '') => (v === undefined || v === null || v === '' ? '' : `<tr><td>${k}</td><td>${typeof v === 'number' ? nf.format(v) : esc(v)}${suf}</td></tr>`);
    let rows = '';
    if (lite) {
      rows = L('Profondeur', p.prof, ' m') + L('Profondeur du roc', p.prof_roc, ' m') + `<tr><td colspan="2" class="muted">Zoomez davantage pour voir la fiche complète.</td></tr>`;
    } else if (s.id === 'sih') {
      rows = L('Puits', p.cle) + L('Contexte', p.contexte) + L('Date de forage', D(p.date)) + L('Municipalité', p.ville) + L('Entreprise', p.entreprise) +
        L('Méthode', p.methode) + L('Profondeur', p.prof, ' m') + L('Tubage', p.tubage, ' m') + L('Crépine (prof.)', p.prof_crepine, ' m') +
        L('Niveau d\'eau', p.niveau, ' m') + L('Débit d\'essai', p.debit) + L('Indicateur hydro', p.ind_hydro);
    } else if (s.id === 'geotech') {
      rows = L('Site / sondage', [p.site, p.sondage].filter(Boolean).join(' / ')) + L('Type', p.type) + L('Date', D(p.date)) +
        L('Profondeur max.', p.prof, ' m') + L('Épaisseur de sol', p.prof_sol, ' m') + L('Profondeur du roc', p.prof_roc, ' m') +
        L('Nappe', p.prof_nappe, ' m') + L('Élévation du terrain', p.niveau_tn, ' m') + L('Arrêt', p.arret) + L('Source', p.source);
    } else if (s.id.startsWith('bdg')) {
      rows = L('Site / sondage', [p.site, p.sondage].filter(Boolean).join(' / ')) + L('Type', p.type) + L('Profondeur max.', p.prof, ' m') +
        L('Élévation', p.z, ' m') + L('Arrêt', p.arret) + L('Rapport', p.rapport) + L('Description', p.description) +
        (p.lien ? `<tr><td>Lien</td><td><a href="${esc(p.lien)}" target="_blank" rel="noopener">Ouvrir le rapport</a></td></tr>` : '');
    } else if (s.fiche === 'sih' || s.fiche === 'sigeom') {
      const T = (t) => `<tr><td colspan="2" class="pop-hist-t" style="padding-top:8px">${t}</td></tr>`;
      let titre;
      if (s.fiche === 'sih') {
        titre = 'Puits ' + (p.cle || '');
        rows = L('Numéro du puits (SIH)', p.cle) + L('Municipalité', p.ville) + L('Date de forage', D(p.date)) + L('Entreprise de forage', p.entreprise) +
          T('Forage') + L('Méthode', p.methode) + L('Profondeur', p.prof, ' m') + L('Profondeur du roc', p.prof_roc, ' m') +
          L('Épaisseur des dépôts meubles', p.ep_dm, ' m') +
          T('Aménagement') + L('Tubage', p.tubage, ' m') + L('Diamètre du tubage', p.tubage_diam, ' cm') + L('Type de tubage', p.tubage_type) +
          L('Hauteur hors sol', p.excede_sol, ' m') + L('Cimentation', p.ciment, ' m') + L('Matériau de cimentation', p.ciment_mat) + L('Bentonite', p.bentonite) +
          L('Crépine (longueur)', p.crepine_long, ' m') + L('Crépine (diamètre)', p.crepine_diam, ' cm') + L('Crépine (profondeur)', p.prof_crepine, ' m') +
          T('Hydrogéologie') + L('Niveau d\'eau', p.niveau, ' m') + L('Débit de l\'essai de pompage', p.debit, ' L/min') + L('Durée de l\'essai', p.essai_duree, ' h') +
          L('Date de l\'essai', D(p.essai_date)) + L('Méthode de pompage', p.essai_meth) +
          T('Source') + L('Base de données', 'Système d\'information hydrogéologique (SIH), MELCCFP') + L('Contexte', p.contexte) +
          `<tr><td colspan="2" class="muted">Log : description du puisatier (matériaux recoupés), codée selon les faciès CGC.</td></tr>`;
      } else {
        titre = 'Forage ' + (p.ref || p.num || '');
        rows = L('Numéro d\'origine', p.ref) + L('Numéro SIGEOM', p.num != null ? String(p.num) : null) + L('Année', p.annee != null ? String(p.annee) : null) + L('Canton / seigneurie', p.canton) + L('Rang', p.rang) + L('Lot', p.lot) +
          T('Forage au diamant') + L('Longueur forée', p.prof, ' m') + L('Mort-terrain (longueur dans le trou)', p.prof_roc, ' m') +
          L('Azimut au collet', p.azimut, '°') + L('Plongée au collet', p.plongee, '°') + L('Azimut en fin de trou', p.azimut_fin, '°') + L('Plongée en fin de trou', p.plongee_fin, '°') +
          L('Altitude du collet', p.altitude, ' m') + L('Sommaire lithologique', p.somr_lith) + L('Commentaire', p.commentaire) +
          T('Source') + L('Base de données', 'SIGEOM, ministère des Ressources naturelles et des Forêts') + L('Rapport', p.rapport) +
          (p.lien ? `<tr><td>Document</td><td><a href="${esc(p.lien.replace(/^http:/, 'https:'))}" target="_blank" rel="noopener">Ouvrir le rapport ${esc(p.rapport || '')}</a></td></tr>` : '') +
          L('Feuillet SNRC', p.feuillet) + L('UTM (fuseau ' + (p.fuseau ?? '?') + ')', p.x_utm != null ? `${ni.format(p.x_utm)}, ${ni.format(p.y_utm)}` : null) +
          `<tr><td colspan="2" class="muted">Profondeurs mesurées le long du trou (forage incliné). Codes lithologiques du SIGEOM.</td></tr>`;
      }
      let cs = null; try { cs = p.strat_json ? JSON.parse(p.strat_json) : null; } catch (e) { cs = null; }
      return `<div class="pop-head"><div class="pop-sw" style="background:${s.couleur};border-radius:50%"></div>
        <div><div class="pop-code" style="font-size:17px">${esc(titre)}</div><div class="pop-fam">${esc(s.nom)}${n > 1 ? ` · ${n} points ici` : ''}</div></div></div>
        <div class="pop-body" style="max-height:60vh;overflow:auto">${cs ? '<div class="pop-hist-t">Log stratigraphique</div>' + journalCodes(cs, +p.prof || 0) : '<p class="muted">Pas de log pour ce point.</p>'}
        <table style="margin-top:8px">${rows}</table></div>`;
    } else if (s.fiche === 'shilts') {
      let cs = null; try { cs = p.strat_json ? JSON.parse(p.strat_json) : null; } catch (e) { cs = null; }
      rows = L('Coupe / forage', p.ref) + L('Localisation', p.localisation) + L('Année', p.annee) + L('Épaisseur totale décrite', p.tot, ' m') +
        L('Roc atteint', p.roc) + L('Profondeur du roc', p.prof_roc, ' m') + L('Cité dans les articles de 2015', p.article2015) +
        L('UTM NAD83 (fuseau ' + (p.fuseau ?? '?') + ')', p.x_utm != null ? `${ni.format(Math.round(p.x_utm))}, ${ni.format(Math.round(p.y_utm))}` : null) +
        L('Source', 'Commission géologique du Canada, Shilts et Smith') + L('Code de la source', p.source) +
        `<tr><td colspan="2" class="muted">La source donne l'épaisseur de chaque unité ; le log les empile dans l'ordre stratigraphique de la table (du haut vers le bas).</td></tr>`;
      return `<div class="pop-head"><div class="pop-sw" style="background:${s.couleur};border-radius:50%"></div>
        <div><div class="pop-code" style="font-size:17px">Coupe ${esc(p.ref || '')}</div><div class="pop-fam">${esc(s.nom)}${n > 1 ? ` · ${n} points ici` : ''}</div></div></div>
        <div class="pop-body" style="max-height:60vh;overflow:auto">${cs ? '<div class="pop-hist-t">Log stratigraphique</div>' + journalCodes(cs, +p.tot || 0) : '<p class="muted">Pas de log pour ce point.</p>'}
        <table style="margin-top:8px">${rows}</table></div>`;
    } else if (s.fiche === 'paces') {
      const T = (t) => `<tr><td colspan="2" class="pop-hist-t" style="padding-top:8px">${t}</td></tr>`;
      rows = L('Référence', p.ref) + L('Source', p.source) + L('Rapport', p.rapport) + L('Nom', p.nom) + L('Type', p.type) + L('Installation', p.installation) + L('Captage', p.captage) +
        L('Utilisation', p.utilisation) + L('Propriétaire', p.proprio) + L('Municipalité', p.ville) + L('Année', p.annee) +
        T('Forage') + L('Méthode', p.methode) + L('Profondeur', p.prof, ' m') + L('Diamètre', p.diam_cm, ' cm') + L('Profondeur du roc', p.prof_roc, ' m') +
        L('Épaisseur des dépôts meubles', p.ep_dm, ' m') + L('Puisatier', p.puisatier) +
        T('Hydrogéologie') + L('Aquifère', p.aquifere) + L('Nappe', p.nappe) + L('Niveau d\'eau', p.niveau) + L('Venues d\'eau', p.venues_eau) +
        L('Essais de pompage', p.essais) + L('K (aire d\'alimentation)', p.k_aire) + L('Relié à un aqueduc', p.aqueduc) +
        T('Aménagement') + L('Crépine', p.crepine) + L('Bas de la crépine', p.crepine_bas, ' m') + L('Longueur de crépine', p.crepine_long, ' m') +
        L('Crépine dans le roc', p.crepine_roc, ' m') + L('Diamètre de crépine', p.crepine_diam, ' cm') + L('Note', p.crepine_note) + L('Tubage', p.tubage, ' m') +
        L('Massif filtrant', p.massif) + L('Margelle', p.margelle) + L('Hauteur hors sol', p.margelle_h, ' m') +
        T('Source') + L('Source des données', p.source) + L('Rapport (référence EndNote)', p.rapport) + L('Compilé par', p.compilateur) + L('Coordonnées', p.coord_source) +
        L('X, Y (Québec Lambert)', p.x_qc != null ? `${ni.format(Math.round(p.x_qc))}, ${ni.format(Math.round(p.y_qc))}` : null) + L('Notes', p.notes);
      let cs = null; try { cs = p.strat_json ? JSON.parse(p.strat_json) : null; } catch (e) { cs = null; }
      return `<div class="pop-head"><div class="pop-sw" style="background:${s.couleur};border-radius:50%"></div>
        <div><div class="pop-code" style="font-size:17px">${esc(p.ref || s.nom)}</div><div class="pop-fam">${esc(s.nom)}${n > 1 ? ` · ${n} points ici` : ''}</div></div></div>
        <div class="pop-body" style="max-height:60vh;overflow:auto">${cs ? '<div class="pop-hist-t">Log stratigraphique</div>' + journalCodes(cs, +p.prof_strat || 0) : '<p class="muted">Pas de stratigraphie pour ce point.</p>'}
        <table style="margin-top:8px">${rows}</table></div>`;
    } else if (s.fiche === 'these' || s.fiche === 'usa') {
      const T = (t) => `<tr><td colspan="2" class="pop-hist-t" style="padding-top:8px">${t}</td></tr>`;
      const J = (k) => { try { return p[k] ? JSON.parse(p[k]) : null; } catch (e) { return null; } };
      const cs = J('strat_json'), co = J('strat_orig_json');
      const fond = Math.max(+p.prof || 0, +p.tot || 0);
      if (s.fiche === 'these') {
        rows = L('Forage / coupe', p.ref) + L('Identifiant', p.id_coupe) + L('Localisation', p.localisation) + L('Année', p.annee) + L('Date', D(p.date)) +
          T('Forage') + L('Méthode', p.methode) + L('Épaisseur totale décrite', p.tot, ' m') + L('Profondeur', p.prof, ' m') + L('Roc atteint', p.roc) +
          L('Profondeur du roc', p.prof_roc, ' m') + L('Altitude', p.altitude, ' m') + L('Niveau d\'eau', p.niveau, ' m') + L('Débit d\'essai', p.debit, ' m³/j') +
          T('Source') + L('Source', p.source) + L('Code de la source', p.source_code) + L('Compilation', p.compil) + L('Log', p.interp) +
          L('Description d\'origine', p.source_orig) + L('Feuillet SNRC', p.feuillet) +
          L('UTM NAD83 (fuseau ' + (p.fuseau ?? '?') + ')', p.x_utm != null && p.y_utm != null ? `${ni.format(Math.round(p.x_utm))}, ${ni.format(Math.round(p.y_utm))}` : null) + L('Notes', p.notes) +
          `<tr><td colspan="2" class="muted">Données du dossier FORAGES_DATAS (thèse de doctorat d'O. Caron). Log interprété : épaisseur de chaque unité CGC empilée dans l'ordre stratigraphique. Description d'origine : matériaux du rapport, classés par mots clés.</td></tr>`;
      } else {
        rows = L('Puits', p.ref) + L('Localité', p.localisation) + L('Date', D(p.date)) + L('Profondeur', p.prof, ' m') + L('Épaisseur des dépôts meubles', p.prof_roc, ' m') +
          L('Niveau statique', p.niveau, ' m') + L('Tubage', p.tubage, ' m') + L('Débit', p.debit_gpm, ' gal US/min') + L('Usage', p.usage) + L('Type', p.type) + L('Méthode', p.methode) +
          T('Source') + L('Base de données', p.source) + `<tr><td colspan="2" class="muted">Profondeurs converties de pieds en mètres.</td></tr>`;
      }
      return `<div class="pop-head"><div class="pop-sw" style="background:${s.couleur};border-radius:50%"></div>
        <div><div class="pop-code" style="font-size:17px">${esc(p.ref || s.nom)}</div><div class="pop-fam">${esc(s.nom)}${n > 1 ? ` · ${n} points ici` : ''}</div></div></div>
        <div class="pop-body" style="max-height:60vh;overflow:auto">${cs ? '<div class="pop-hist-t">Log stratigraphique</div>' + journalCodes(cs, fond) : '<p class="muted">Pas de log pour ce point.</p>'}
        ${co ? '<div class="pop-hist-t" style="margin-top:10px">Description d\'origine</div>' + journalCodes(co, fond) : ''}
        <table style="margin-top:8px">${rows}</table></div>`;
    } else if (s.id === 'affleurements') {
      rows = L('Type', p.type) + L('Formation', p.formation) + L('Identifiant', p.id);
    } else if (s.id === 'epaisseur_dm') {
      rows = L('Épaisseur des dépôts meubles', p.epaisseur, ' m');
    } else {
      rows = Object.entries(p).map(([k, v]) => L(k, v)).join('');
    }
    return `<div class="pop-head"><div class="pop-sw" style="background:${s.couleur};border-radius:50%"></div>
        <div><div class="pop-code" style="font-size:17px">${esc(s.nom)}</div><div class="pop-fam">${esc(s.org)}${n > 1 ? ` · ${n} points ici` : ''}</div></div></div>
      <div class="pop-body"><table>${rows}</table>${!lite && p.strat ? '<div class="pop-hist-t" style="margin-top:10px">Stratigraphie</div>' + journal(p.strat, p.prof) : ''}</div>`;
  }
})();
