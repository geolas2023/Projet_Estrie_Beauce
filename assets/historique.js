/* Atlas PACES CMM — module « Cartes anciennes »
   Cartes historiques et photos aériennes géoréférencées, servies en PMTiles depuis Cloudflare R2.
   Elles sont dessinées dans une 2e carte superposée, synchronisée, que le swipe peut découper. */
(() => {
  'use strict';

  const CATALOGUE_URL = 'data/cartes_historiques.json?v=' + (window.ATLAS_V || '');

  const $ = (s) => document.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (m) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m]));
  const fmt = new Intl.NumberFormat('fr-CA', { maximumFractionDigits: 1 });

  const st = { cartes: [], actives: new Set(), opacite: 1, swipe: false, pos: 0.5, base: '' };

  const proto = new pmtiles.Protocol();
  maplibregl.addProtocol('pmtiles', proto.tile);

  function attendreCarte() {
    return new Promise((res) => {
      const t = setInterval(() => {
        const m = window.atlasMap;
        if (m && m.loaded() && m.getSource('quat')) { clearInterval(t); res(m); }
      }, 150);
    });
  }

  Promise.all([attendreCarte(), fetch(CATALOGUE_URL).then((r) => (r.ok ? r.json() : null)).catch(() => null)])
    .then(([map, cat]) => {
      if (!cat || !cat.cartes || !cat.cartes.length) { $('#hist-empty').hidden = false; return; }
      st.base = new URL(cat.base_url.replace(/\/?$/, '/'), location.href).href;
      const rang = (c) => (c.groupe ? 100000 : (c.annee || 99999));
      st.cartes = cat.cartes.slice().sort((a, b) => rang(a) - rang(b) || (a.annee || 0) - (b.annee || 0) || a.titre.localeCompare(b.titre));
      init(map);
    });

  function init(map) {
    // --- 2e carte, superposée et synchronisée ---
    const hist = new maplibregl.Map({
      container: 'map-hist', interactive: false, attributionControl: false,
      style: { version: 8, sources: {}, layers: [] },
      center: map.getCenter(), zoom: map.getZoom(), bearing: map.getBearing(), pitch: map.getPitch(),
    });
    const sync = () => hist.jumpTo({ center: map.getCenter(), zoom: map.getZoom(), bearing: map.getBearing(), pitch: map.getPitch() });
    map.on('move', sync);
    window.addEventListener('resize', () => setTimeout(() => { hist.resize(); sync(); }, 50));

    // --- Emprises (dans la carte principale, cliquables) ---
    const fc = { type: 'FeatureCollection', features: st.cartes.map((c, i) => {
      const [w, s, e, n] = c.bounds;
      return { type: 'Feature', id: i, properties: { id: c.id, titre: c.titre, annee: c.annee || '' },
        geometry: { type: 'Polygon', coordinates: [[[w, s], [e, s], [e, n], [w, n], [w, s]]] } };
    }) };
    map.addSource('hist-foot', { type: 'geojson', data: fc });
    map.addLayer({ id: 'hist-foot-fill', type: 'fill', source: 'hist-foot', layout: { visibility: 'none' },
      paint: { 'fill-color': '#f23500', 'fill-opacity': ['case', ['boolean', ['feature-state', 'on'], false], 0, ['boolean', ['feature-state', 'hover'], false], 0.18, 0.04] } });
    map.addLayer({ id: 'hist-foot-line', type: 'line', source: 'hist-foot', layout: { visibility: 'none' },
      paint: { 'line-color': '#f23500', 'line-width': ['case', ['boolean', ['feature-state', 'hover'], false], 2.6, 1.4], 'line-dasharray': [3, 2] } });
    map.addLayer({ id: 'hist-foot-lbl', type: 'symbol', source: 'hist-foot', minzoom: 9,
      layout: { visibility: 'none', 'text-field': ['to-string', ['get', 'annee']], 'text-font': ['Open Sans Bold'], 'text-size': 12, 'symbol-placement': 'point', 'text-allow-overlap': false },
      paint: { 'text-color': '#ffffff', 'text-halo-color': '#f23500', 'text-halo-width': 2 } });

    let hov = null;
    map.on('mousemove', 'hist-foot-fill', (e) => {
      if (!e.features.length) return;
      if (hov !== null) map.setFeatureState({ source: 'hist-foot', id: hov }, { hover: false });
      hov = e.features[0].id; map.setFeatureState({ source: 'hist-foot', id: hov }, { hover: true });
    });
    map.on('mouseleave', 'hist-foot-fill', () => { if (hov !== null) map.setFeatureState({ source: 'hist-foot', id: hov }, { hover: false }); hov = null; });
    // --- Couches raster ---
    function ajouterCouche(c) {
      if (hist.getLayer('h-' + c.id)) return;
      hist.addSource('h-' + c.id, { type: 'raster', url: 'pmtiles://' + (c.url || st.base + c.fichier), tileSize: 256 });  // c.url : carte servie depuis Cloudflare R2
      hist.addLayer({ id: 'h-' + c.id, type: 'raster', source: 'h-' + c.id, paint: { 'raster-opacity': st.opacite, 'raster-fade-duration': 150 } });
      // ordre : années récentes au-dessus
      const ordre = st.cartes.filter((x) => hist.getLayer('h-' + x.id));
      ordre.forEach((x) => hist.moveLayer('h-' + x.id));
    }
    function retirerCouche(c) {
      if (hist.getLayer('h-' + c.id)) hist.removeLayer('h-' + c.id);
      if (hist.getSource('h-' + c.id)) hist.removeSource('h-' + c.id);
    }
    function basculer(id, force) {
      const i = st.cartes.findIndex((x) => x.id === id); const c = st.cartes[i];
      const on = force !== undefined ? force : !st.actives.has(id);
      if (on) { st.actives.add(id); ajouterCouche(c); } else { st.actives.delete(id); retirerCouche(c); }
      map.setFeatureState({ source: 'hist-foot', id: i }, { on });
      document.querySelectorAll(`.hmap[data-id="${CSS.escape(id)}"]`).forEach((el) => { el.classList.toggle('on', on); el.querySelector('input').checked = on; });
      majAnnees();
    }

    // --- Liste par année ---
    const parAnnee = new Map();
    st.cartes.forEach((c) => { const a = c.groupe || c.annee || 'Sans date'; if (!parAnnee.has(a)) parAnnee.set(a, []); parAnnee.get(a).push(c); });
    const tl = $('#hist-timeline'); const list = $('#hist-list');
    for (const [a, cs] of parAnnee) {
      const chip = document.createElement('button'); chip.className = 'yr'; chip.dataset.an = a;
      chip.innerHTML = `${typeof a === 'string' && a.length > 6 ? 'Géologie' : a}<small>${cs.length}</small>`;
      chip.title = `Afficher ou masquer les ${cs.length} carte(s) de ${a}`;
      chip.addEventListener('click', () => {
        const toutes = cs.every((c) => st.actives.has(c.id));
        cs.forEach((c) => basculer(c.id, !toutes));
        if (!toutes) cadrer(cs);
      });
      tl.appendChild(chip);
      const g = document.createElement('div'); g.className = 'hist-year';
      g.innerHTML = `<div class="hist-year-head"><b${typeof a === 'string' && a.length > 6 ? ' style="font-size:15px"' : ''}>${a}</b><span></span></div>`;
      for (const c of cs) {
        const it = document.createElement('div'); it.className = 'hmap'; it.dataset.id = c.id;
        it.innerHTML = `<input type="checkbox" aria-label="Afficher ${esc(c.titre)}">
          <div><div class="ht">${esc(c.titre)}</div><div class="hm">${c.pixel_m ? fmt.format(c.pixel_m) + ' m/pixel' : ''}${c.qualite ? ` · <span class="q">${esc(c.qualite)}</span>` : ''}</div></div>
          <button class="zoom" title="Centrer sur cette carte"><svg viewBox="0 0 24 24" width="14" height="14"><circle cx="11" cy="11" r="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="M20 20l-4.5-4.5" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>`;
        it.addEventListener('click', (e) => {
          if (e.target.closest('.zoom')) { basculer(c.id, true); cadrer([c]); return; }
          if (e.target.tagName !== 'INPUT') { basculer(c.id); if (st.actives.has(c.id)) cadrer([c], true); return; }
          basculer(c.id, e.target.checked); if (e.target.checked) cadrer([c], true);
        });
        g.appendChild(it);
      }
      list.appendChild(g);
    }
    function majAnnees() {
      document.querySelectorAll('.yr').forEach((ch) => {
        const cs = parAnnee.get(isNaN(+ch.dataset.an) ? ch.dataset.an : +ch.dataset.an) || [];
        ch.classList.toggle('on', cs.length && cs.every((c) => st.actives.has(c.id)));
      });
    }
    function cadrer(cs, siHorsVue) {
      const b = cs.reduce((a, c) => [Math.min(a[0], c.bounds[0]), Math.min(a[1], c.bounds[1]), Math.max(a[2], c.bounds[2]), Math.max(a[3], c.bounds[3])], [180, 90, -180, -90]);
      if (siHorsVue) {
        const v = map.getBounds();
        if (b[0] < v.getEast() && b[2] > v.getWest() && b[1] < v.getNorth() && b[3] > v.getSouth() && map.getZoom() >= 11) return;
      }
      const panel = !$('#panel').classList.contains('collapsed') && window.innerWidth > 640;
      map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: { top: 50, bottom: 50, right: 50, left: panel ? 410 : 50 }, maxZoom: 15, duration: 900 });
    }

    // --- Contrôles ---
    $('#hist-foot').addEventListener('change', (e) => ['hist-foot-fill', 'hist-foot-line', 'hist-foot-lbl']
      .forEach((id) => map.setLayoutProperty(id, 'visibility', e.target.checked ? 'visible' : 'none')));
    $('#hist-op').addEventListener('input', (e) => {
      st.opacite = e.target.value / 100; $('#hist-op-val').textContent = `${e.target.value} %`;
      st.actives.forEach((id) => hist.getLayer('h-' + id) && hist.setPaintProperty('h-' + id, 'raster-opacity', st.opacite));
    });

    // --- Swipe avant / après ---
    const sw = $('#swipe'); const mh = $('#map-hist');
    function placer() {
      const w = map.getContainer().clientWidth; const x = Math.round(st.pos * w);
      sw.style.left = x + 'px';
      mh.style.clipPath = st.swipe ? `inset(0 ${w - x}px 0 0)` : 'none';
    }
    $('#hist-swipe').addEventListener('change', (e) => {
      st.swipe = e.target.checked; sw.hidden = !st.swipe;
      if (st.swipe && !st.actives.size) {
        const vis = st.cartes.filter((c) => { const v = map.getBounds(); return c.bounds[0] < v.getEast() && c.bounds[2] > v.getWest() && c.bounds[1] < v.getNorth() && c.bounds[3] > v.getSouth(); });
        (vis.length ? vis : st.cartes.slice(0, 1)).slice(0, 6).forEach((c) => basculer(c.id, true));
      }
      placer();
    });
    let drag = false;
    sw.querySelector('.swipe-handle').addEventListener('pointerdown', (e) => { drag = true; e.target.setPointerCapture(e.pointerId); });
    window.addEventListener('pointermove', (e) => {
      if (!drag) return;
      const r = map.getContainer().getBoundingClientRect();
      st.pos = Math.min(0.98, Math.max(0.02, (e.clientX - r.left) / r.width)); placer();
    });
    window.addEventListener('pointerup', () => { drag = false; });
    window.addEventListener('resize', placer);

    document.addEventListener('click', (e) => {
      // Un clic affiche la carte ancienne, un 2e clic la retire
      const b = e.target.closest('[data-show]'); if (!b) return;
      basculer(b.dataset.show);
      b.classList.toggle('on', st.actives.has(b.dataset.show));
      b.title = st.actives.has(b.dataset.show) ? 'Cliquer pour retirer cette carte' : 'Cliquer pour afficher cette carte';
    });
    function couvrant(ll) {
      return st.cartes.filter((c) => ll.lng >= c.bounds[0] && ll.lng <= c.bounds[2] && ll.lat >= c.bounds[1] && ll.lat <= c.bounds[3]);
    }
    window.atlasHistorique = { basculer, couvrant, actives: st.actives, cartes: st.cartes };
  }
})();
