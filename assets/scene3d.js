/* PACES Estrie-Beauce (gabarit PACES CMM) — environnement 3D : surface (MNT + imagerie + bâtiments), surface du roc et épaisseur des sédiments.
   Données : data/3d/ (grilles Int16 en décimètres ; projection MTM de assets/config.js, ou « proj » dans meta.json). */
import * as THREE from 'three';
import { MapControls } from 'three/addons/controls/MapControls.js';

const BASE = 'data/3d/';
const V = window.ATLAS_V || '1';
const $ = (s) => document.querySelector(s);
const nf1 = new Intl.NumberFormat('fr-CA', { maximumFractionDigits: 1, minimumFractionDigits: 1 });
const nf0 = new Intl.NumberFormat('fr-CA', { maximumFractionDigits: 0 });
const status = (t) => { const el = $('#s3-status'); if (el) { el.textContent = t || ''; el.hidden = !t; } };

/* ---------- Projection MTM (NAD83 SCRS, GRS80) — fuseau dans assets/config.js ; meta.json « proj » a priorité ---------- */
const CFG = window.ATLAS_CONFIG || {};
const PJ = CFG.projection || { nom: 'MTM7', lon0: -70.5, k0: 0.9999, x0: 304800 };
const A = 6378137.0, F = 1 / 298.257222101, E2 = F * (2 - F), EP2 = E2 / (1 - E2);
let K0 = PJ.k0 || 0.9999, LON0 = PJ.lon0 * Math.PI / 180, FE = PJ.x0 || 304800.0;
function mtm8(lon, lat) {
  const phi = lat * Math.PI / 180, lam = lon * Math.PI / 180, s = Math.sin(phi), c = Math.cos(phi);
  const N = A / Math.sqrt(1 - E2 * s * s), T = Math.tan(phi) ** 2, C = EP2 * c * c, Aa = (lam - LON0) * c;
  const M = A * ((1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256) * phi - (3 * E2 / 8 + 3 * E2 ** 2 / 32 + 45 * E2 ** 3 / 1024) * Math.sin(2 * phi)
    + (15 * E2 ** 2 / 256 + 45 * E2 ** 3 / 1024) * Math.sin(4 * phi) - (35 * E2 ** 3 / 3072) * Math.sin(6 * phi));
  const x = FE + K0 * N * (Aa + (1 - T + C) * Aa ** 3 / 6 + (5 - 18 * T + T * T + 72 * C - 58 * EP2) * Aa ** 5 / 120);
  const y = K0 * (M + N * Math.tan(phi) * (Aa * Aa / 2 + (5 - T + 9 * C + 4 * C * C) * Aa ** 4 / 24 + (61 - 58 * T + T * T + 600 * C - 330 * EP2) * Aa ** 6 / 720));
  return [x, y];
}

/* ---------- Palettes ---------- */
const hex = (h) => [parseInt(h.slice(1, 3), 16) / 255, parseInt(h.slice(3, 5), 16) / 255, parseInt(h.slice(5, 7), 16) / 255];
let RAMP_EP = [[0, '#fff7bc'], [3, '#fee391'], [6, '#fec44f'], [10, '#fe9929'], [15, '#ec7014'], [22, '#cc4c02'], [35, '#8c2d04']].map(([v, c]) => [v, hex(c)]);
let RAMP_ROC = [[-40, '#1b2640'], [0, '#2f4a6e'], [15, '#4d6d8f'], [30, '#71819b'], [50, '#8f87a3'], [80, '#9d7493'], [130, '#7f4a6e'], [230, '#d8c9d9']].map(([v, c]) => [v, hex(c)]);
function ramp(r, v, out, o) {
  if (v <= r[0][0]) { out[o] = r[0][1][0]; out[o + 1] = r[0][1][1]; out[o + 2] = r[0][1][2]; return; }
  for (let k = 1; k < r.length; k++) if (v <= r[k][0]) {
    const t = (v - r[k - 1][0]) / (r[k][0] - r[k - 1][0]), a = r[k - 1][1], b = r[k][1];
    out[o] = a[0] + (b[0] - a[0]) * t; out[o + 1] = a[1] + (b[1] - a[1]) * t; out[o + 2] = a[2] + (b[2] - a[2]) * t; return;
  }
  const l = r[r.length - 1][1]; out[o] = l[0]; out[o + 1] = l[1]; out[o + 2] = l[2];
}
const cssRamp = (r, lo, hi) => 'linear-gradient(90deg,' + r.map(([v, c]) => `rgb(${c.map((x) => Math.round(x * 255)).join(',')}) ${((v - lo) / (hi - lo) * 100).toFixed(1)}%`).join(',') + ')';

/* ---------- Scène ---------- */
const box = $('#s3');
const renderer = new THREE.WebGLRenderer({ antialias: true, logarithmicDepthBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.localClippingEnabled = true;
box.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color('#dfe9ec');
scene.fog = new THREE.Fog('#dfe9ec', 60000, 140000);
const camera = new THREE.PerspectiveCamera(45, 1, 10, 300000);
const controls = new MapControls(camera, renderer.domElement);
controls.enableDamping = true; controls.dampingFactor = 0.08; controls.screenSpacePanning = false;
// Comme Google Earth : molette enfoncée (bouton du milieu) = pivoter librement autour du point visé ; molette = zoom vers le curseur
controls.mouseButtons = { LEFT: THREE.MOUSE.PAN, MIDDLE: null, RIGHT: THREE.MOUSE.ROTATE };   // milieu : géré plus bas
controls.minPolarAngle = 0.001; controls.maxPolarAngle = Math.PI - 0.001;   // inclinaison complète, y compris par-dessous
controls.zoomToCursor = true; controls.rotateSpeed = 0.9;
scene.add(new THREE.HemisphereLight('#ffffff', '#5b6a70', 1.05));
const sun = new THREE.DirectionalLight('#ffffff', 1.35); sun.position.set(-1, 1.3, -1).multiplyScalar(50000); scene.add(sun);

const etat = { ex: 3, mode: 'imagerie', surface: true, bati: true, roc: true, opac: 1, decol: 0, coupe: 'aucune', pos: 0.5, ile: false };
let M, nx, ny, pix, X0, Y1, CX, CY, mnt, roc;            // grilles (Float32, NaN = vide)
const terrain = new THREE.Group(); scene.add(terrain);   // échelle verticale = exagération
const surfGroup = new THREE.Group(); scene.add(surfGroup); // surface + bâtiments (décollement)
let surfMesh, rocMesh, curtain, texOmbre, texImg = null, uvOmbre, uvImg, colEp;
const planes = [new THREE.Plane(new THREE.Vector3(-1, 0, 0), 1e9), new THREE.Plane(new THREE.Vector3(-1, 0, 0), 1e9)];
const resize = () => { const w = box.clientWidth, h = box.clientHeight; renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); };
addEventListener('resize', resize);

const sx = (x) => x - CX, sz = (y) => -(y - CY);                       // MTM8 -> scène
const gx = (i) => X0 + (i + 0.5) * pix, gy = (j) => Y1 - (j + 0.5) * pix; // grille -> MTM8
function echant(g, x, y) {                                             // valeur bilinéaire (m)
  const fi = (x - X0) / pix - 0.5, fj = (Y1 - y) / pix - 0.5, i = Math.floor(fi), j = Math.floor(fj);
  if (i < 0 || j < 0 || i >= nx - 1 || j >= ny - 1) return NaN;
  const ti = fi - i, tj = fj - j, k = j * nx + i;
  const a = g[k], b = g[k + 1], c = g[k + nx], d = g[k + nx + 1];
  if (Number.isNaN(a + b + c + d)) { const v = g[(tj < 0.5 ? j : j + 1) * nx + (ti < 0.5 ? i : i + 1)]; return v; }
  return (a * (1 - ti) + b * ti) * (1 - tj) + (c * (1 - ti) + d * ti) * tj;
}

function grilleGeom(g, masque) {
  const n = nx * ny, pos = new Float32Array(n * 3);
  for (let j = 0, k = 0; j < ny; j++) for (let i = 0; i < nx; i++, k++) {
    const v = g[k]; pos[k * 3] = sx(gx(i)); pos[k * 3 + 1] = Number.isNaN(v) ? 0 : v; pos[k * 3 + 2] = sz(gy(j));
  }
  const ok = (k) => !Number.isNaN(g[k]) && (!masque || !Number.isNaN(masque[k]));
  const idx = [];
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1;
    if (ok(a) && ok(c) && ok(b)) idx.push(a, c, b);
    if (ok(b) && ok(c) && ok(d)) idx.push(b, c, d);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setIndex(n > 65535 ? new THREE.Uint32BufferAttribute(idx, 1) : new THREE.Uint16BufferAttribute(idx, 1));
  geo.computeVertexNormals();
  return geo;
}

// Recalage d'une palette sur une autre plage de valeurs (les grilles d'Estrie-Beauce vont de ~50 à ~1 100 m)
const recaler = (r, lo, hi) => { const a = r[0][0], b = r[r.length - 1][0]; return r.map(([v, c]) => [lo + (v - a) / (b - a) * (hi - lo), c]); };
const etiquettes = (sel, r) => { const el = $(sel) && $(sel).nextElementSibling; if (!el) return; const n = el.children.length, a = r[0][0], b = r[r.length - 1][0];
  [...el.children].forEach((sp, i) => { sp.textContent = nf0.format(a + (b - a) * i / (n - 1)) + (i === 0 || i === n - 1 ? ' m' : ''); }); };

async function charger() {
  status('Chargement des grilles…');
  const rm = await fetch(BASE + 'meta.json?v=' + V).catch(() => null);
  if (!rm || !rm.ok) { status('Environnement 3D prêt : les grilles (data/3d/) seront ajoutées avec les données du projet.'); return; }
  M = await rm.json();
  M.mtm8 = M.mtm8 || M.bornes;
  if (M.proj) { if (M.proj.lon0 != null) LON0 = M.proj.lon0 * Math.PI / 180; if (M.proj.k0) K0 = M.proj.k0; if (M.proj.x0) FE = M.proj.x0; if (M.proj.nom) PJ.nom = M.proj.nom; }
  const st = M.stats || {};
  if (Number.isFinite(st.roc_min) && Number.isFinite(st.roc_max)) RAMP_ROC = recaler(RAMP_ROC, Math.floor(st.roc_min / 10) * 10, Math.ceil(st.roc_max / 10) * 10);
  // Palette de l'épaisseur : bornée au 98e centile (ep_p98) pour que les épaisseurs courantes restent contrastées
  const epHaut = Number.isFinite(st.ep_p98) ? st.ep_p98 : (Number.isFinite(st.ep_max) ? st.ep_max * 0.9 : NaN);
  if (epHaut > 35) RAMP_EP = recaler(RAMP_EP, 0, Math.ceil(epHaut / 5) * 5);
  nx = M.nx; ny = M.ny; pix = M.pixel; [X0, , , Y1] = M.mtm8; CX = (M.mtm8[0] + M.mtm8[2]) / 2; CY = (M.mtm8[1] + M.mtm8[3]) / 2;
  const lire = async (f) => {
    const r = await fetch(BASE + f + '?v=' + V).catch(() => null);
    if (!r || !r.ok) return new Float32Array(nx * ny).fill(NaN);          // grille absente (ex. roc pas encore livré)
    const b = await r.arrayBuffer(), q = new Int16Array(b), o = new Float32Array(q.length);
    for (let k = 0; k < q.length; k++) o[k] = q[k] === M.nodata ? NaN : q[k] * M.echelle; return o;
  };
  [mnt, roc] = await Promise.all([lire('mnt_40m.i16'), lire('roc_40m.i16')]);
  status('Construction des surfaces…');
  texOmbre = await new THREE.TextureLoader().loadAsync(BASE + M.texture + '?v=' + V);
  texOmbre.colorSpace = THREE.SRGBColorSpace; texOmbre.anisotropy = 8;

  // Surface
  const gs = grilleGeom(mnt, null);
  uvOmbre = new Float32Array(nx * ny * 2); uvImg = new Float32Array(nx * ny * 2); colEp = new Float32Array(nx * ny * 3);
  const c = M.coins_lonlat;
  for (let j = 0, k = 0; j < ny; j++) for (let i = 0; i < nx; i++, k++) {
    const u = (i + 0.5) / nx, v = (j + 0.5) / ny;
    uvOmbre[k * 2] = u; uvOmbre[k * 2 + 1] = 1 - v;
    const lon = (c.no[0] * (1 - u) + c.ne[0] * u) * (1 - v) + (c.so[0] * (1 - u) + c.se[0] * u) * v;
    const lat = (c.no[1] * (1 - u) + c.ne[1] * u) * (1 - v) + (c.so[1] * (1 - u) + c.se[1] * u) * v;
    uvImg[k * 2] = lon; uvImg[k * 2 + 1] = lat;                          // converti en UV quand l'imagerie est prête
    const e = mnt[k] - roc[k];
    if (Number.isNaN(e)) { colEp[k * 3] = colEp[k * 3 + 1] = colEp[k * 3 + 2] = 0.86; } else ramp(RAMP_EP, Math.max(e, 0), colEp, k * 3);
  }
  gs.setAttribute('uv', new THREE.BufferAttribute(uvOmbre.slice(), 2));
  gs.setAttribute('color', new THREE.BufferAttribute(colEp, 3));
  surfMesh = new THREE.Mesh(gs, new THREE.MeshLambertMaterial({ map: texOmbre, side: THREE.DoubleSide, clippingPlanes: planes, transparent: false }));
  surfGroup.add(surfMesh);

  // Roc
  const gr = grilleGeom(roc, null);
  const cr = new Float32Array(nx * ny * 3);
  for (let k = 0; k < nx * ny; k++) if (!Number.isNaN(roc[k])) ramp(RAMP_ROC, roc[k], cr, k * 3);
  gr.setAttribute('color', new THREE.BufferAttribute(cr, 3));
  rocMesh = new THREE.Mesh(gr, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide, clippingPlanes: planes }));
  terrain.add(rocMesh);

  // Rideau de coupe
  curtain = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide }));
  terrain.add(curtain);

  $('#leg-ep').style.background = cssRamp(RAMP_EP, RAMP_EP[0][0], RAMP_EP[RAMP_EP.length - 1][0]);
  $('#leg-roc').style.background = cssRamp(RAMP_ROC, RAMP_ROC[0][0], RAMP_ROC[RAMP_ROC.length - 1][0]);
  etiquettes('#leg-ep', RAMP_EP); etiquettes('#leg-roc', RAMP_ROC);
  // Échelle de la région : brouillard, plan lointain, curseurs de tranche
  const L = Math.max(M.mtm8[2] - M.mtm8[0], M.mtm8[3] - M.mtm8[1]);
  scene.fog.near = Math.max(60000, L * 1.2); scene.fog.far = Math.max(140000, L * 3); camera.far = Math.max(300000, L * 4); camera.updateProjectionMatrix();
  const so = $('#sl-off'); if (so) { so.min = -Math.round(L / 2); so.max = Math.round(L / 2); so.step = Math.max(20, Math.round(L / 1000)); }
  const zmin = Math.min(st.roc_min ?? Infinity, st.mnt_min ?? Infinity), zmax = Math.max(st.roc_max ?? -Infinity, st.mnt_max ?? -Infinity);
  const sh = $('#sl-h'); if (sh && Number.isFinite(zmin) && Number.isFinite(zmax)) { sh.min = Math.floor(zmin); sh.max = Math.ceil(zmax); }
  if (!roc.some((v) => !Number.isNaN(v))) { const n = $('#roc-note'); if (n) n.hidden = false; }
  construireVolumeSed(); appliquer(); vueInitiale(); initToponymes(); status(''); chargerForages().catch((e) => console.error(e));
  chargerImagerie().catch(() => { const o = $('#opt-img'); if (o) o.disabled = true; if (etat.mode === 'imagerie') { etat.mode = 'ombrage'; $('#mode').value = 'ombrage'; appliquer(); } });
  initBatiments();
}

/* ---------- Imagerie (Esri World Imagery) ---------- */
async function chargerImagerie() {
  const c = M.coins_lonlat;
  // Zoom choisi pour que la mosaïque tienne dans une texture de 8 192 px au plus (13 sur l'île de Montréal, ~10 sur toute la région)
  const larg = Math.max(...[c.no[0], c.ne[0], c.so[0], c.se[0]]) - Math.min(...[c.no[0], c.ne[0], c.so[0], c.se[0]]);
  let z = 13; while (z > 8 && (larg / 360) * 2 ** z > 30) z--;
  const lons = [c.no[0], c.ne[0], c.so[0], c.se[0]], lats = [c.no[1], c.ne[1], c.so[1], c.se[1]];
  const tx = (lon) => (lon + 180) / 360 * 2 ** z;
  const ty = (lat) => { const r = lat * Math.PI / 180; return (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * 2 ** z; };
  const x0 = Math.floor(tx(Math.min(...lons))), x1 = Math.floor(tx(Math.max(...lons))), y0 = Math.floor(ty(Math.max(...lats))), y1 = Math.floor(ty(Math.min(...lats)));
  const W = (x1 - x0 + 1) * 256, H = (y1 - y0 + 1) * 256;
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d');
  const jobs = [];
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) jobs.push([x, y]);
  let fait = 0, erreurs = 0;
  await Promise.all(jobs.map(([x, y]) => new Promise((ok) => {
    const im = new Image(); im.crossOrigin = 'anonymous';
    im.onload = () => { g.drawImage(im, (x - x0) * 256, (y - y0) * 256); fait++; if (etat.mode === 'imagerie') status(`Imagerie ${fait}/${jobs.length}…`); ok(); };
    im.onerror = () => { erreurs++; ok(); };
    im.src = `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${z}/${y}/${x}`;
  })));
  if (erreurs > jobs.length / 2) throw new Error('imagerie');
  texImg = new THREE.CanvasTexture(cv); texImg.colorSpace = THREE.SRGBColorSpace; texImg.anisotropy = 8;
  for (let k = 0; k < nx * ny; k++) {
    const lon = uvImg[k * 2], lat = uvImg[k * 2 + 1];
    uvImg[k * 2] = (tx(lon) - x0) * 256 / W; uvImg[k * 2 + 1] = 1 - (ty(lat) - y0) * 256 / H;
  }
  status(''); appliquer();
}

/* ---------- Bâtiments (OpenFreeMap / OpenStreetMap) ---------- */
let VT = null, Pbf = null, tuileURL = null;
const tuiles = new Map(); let dernierCentre = null, chargeEnCours = false;
const matBati = new THREE.MeshLambertMaterial({ color: '#f4f1ea', clippingPlanes: planes });
async function initBatiments() {
  try {
    [VT, Pbf] = await Promise.all([import('https://esm.sh/@mapbox/vector-tile@2.0.3').then((m) => m.VectorTile), import('https://esm.sh/pbf@4.0.1').then((m) => m.default)]);
    const tj = await fetch('https://tiles.openfreemap.org/planet').then((r) => r.json());
    tuileURL = tj.tiles[0];
    majBatiments();
  } catch (e) { const el = $('#chk-bati'); if (el) { el.disabled = true; el.parentElement.title = 'Bâtiments indisponibles'; } }
}
function tuileLonLat(z, x, y, px, py, ext) {
  const n = 2 ** z, lon = (x + px / ext) / n * 360 - 180;
  const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * (y + py / ext) / n))) * 180 / Math.PI; return [lon, lat];
}
function aireSignee(r) { let s = 0; for (let k = 0, n = r.length; k < n; k++) { const a = r[k], b = r[(k + 1) % n]; s += a.x * b.y - b.x * a.y; } return s / 2; }
async function chargerTuile(z, x, y) {
  const key = `${z}/${x}/${y}`; if (tuiles.has(key)) return;
  tuiles.set(key, null);
  const buf = await fetch(tuileURL.replace('{z}', z).replace('{x}', x).replace('{y}', y)).then((r) => r.ok ? r.arrayBuffer() : null).catch(() => null);
  if (!buf) return;
  const t = new VT(new Pbf(buf)), L = t.layers.building; if (!L) return;
  const P = [], N = [], BASEv = [], OFF = [], IDX = [], CENT = [];
  let cxB = 0, czB = 0;
  const push = (X, Z, base, off, nxv, nyv, nzv) => { P.push(X, 0, Z); BASEv.push(base); OFF.push(off); N.push(nxv, nyv, nzv); CENT.push(cxB, czB); return P.length / 3 - 1; };
  for (let f = 0; f < L.length; f++) {
    const ft = L.feature(f); if (ft.type !== 3) continue;
    const pr = ft.properties, h = +(pr.render_height ?? pr.height ?? 6) || 6, h0 = +(pr.render_min_height ?? pr.min_height ?? 0) || 0;
    if (h - h0 <= 0.5) continue;
    const rings = ft.loadGeometry(); if (!rings.length) continue;
    const s0 = Math.sign(aireSignee(rings[0])) || 1;
    const polys = [];
    for (const r of rings) { if (r.length < 4) continue; if (Math.sign(aireSignee(r)) === s0 || !polys.length) polys.push([r]); else polys[polys.length - 1].push(r); }
    for (const poly of polys) {
      const pts = poly.map((r) => r.slice(0, -1).map((p) => { const [lo, la] = tuileLonLat(z, x, y, p.x, p.y, L.extent); const [mx, my] = mtm8(lo, la); return new THREE.Vector2(sx(mx), sz(my)); }));
      let cxv = 0, czv = 0; pts[0].forEach((p) => { cxv += p.x; czv += p.y; }); cxv /= pts[0].length; czv /= pts[0].length;
      const sol = hauteur('mnt', cxv + CX, CY - czv); if (Number.isNaN(sol)) continue;
      cxB = cxv; czB = czv;
      // toit
      const flat = pts.flat(), tri = THREE.ShapeUtils.triangulateShape(pts[0], pts.slice(1));
      const i0 = P.length / 3; flat.forEach((p) => push(p.x, p.y, sol, h, 0, 1, 0));
      tri.forEach(([a, b, c]) => IDX.push(i0 + a, i0 + c, i0 + b));
      // murs
      for (const r of pts) for (let k = 0; k < r.length; k++) {
        const a = r[k], b = r[(k + 1) % r.length], dx = b.x - a.x, dz = b.y - a.y, l = Math.hypot(dx, dz) || 1, nxv = dz / l, nzv = -dx / l;
        const v0 = push(a.x, a.y, sol, h0, nxv, 0, nzv), v1 = push(b.x, b.y, sol, h0, nxv, 0, nzv), v2 = push(b.x, b.y, sol, h, nxv, 0, nzv), v3 = push(a.x, a.y, sol, h, nxv, 0, nzv);
        IDX.push(v0, v1, v2, v0, v2, v3);
      }
    }
  }
  if (!IDX.length) return;
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3));
  g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(N), 3));
  g.setIndex(new THREE.Uint32BufferAttribute(IDX, 1));
  const m = new THREE.Mesh(g, matBati); m.userData = { base: new Float32Array(BASEv), off: new Float32Array(OFF), cent: new Float32Array(CENT) };
  placerBati(m); m.visible = etat.bati && etat.surface; surfGroup.add(m); tuiles.set(key, m);
}
function placerBati(m) {
  const p = m.geometry.attributes.position.array, { base, off } = m.userData;
  for (let k = 0; k < base.length; k++) p[k * 3 + 1] = base[k] * etat.ex + off[k];
  m.geometry.attributes.position.needsUpdate = true; m.geometry.computeBoundingSphere();
}
async function majBatiments() {
  if (!tuileURL || chargeEnCours || !etat.bati) return;
  const t = controls.target, d = camera.position.distanceTo(t);
  if (d > 16000) return;                                     // trop loin : pas de nouveaux bâtiments
  if (dernierCentre && dernierCentre.distanceTo(t) < 700) return;
  dernierCentre = t.clone(); chargeEnCours = true;
  const R = 2600, z = 14, lonlat = (X, Z) => inverse(X + CX, CY - Z);
  const [lo0, la0] = lonlat(t.x - R, t.z + R), [lo1, la1] = lonlat(t.x + R, t.z - R);
  const n = 2 ** z, txf = (lon) => Math.floor((lon + 180) / 360 * n), tyf = (lat) => { const r = lat * Math.PI / 180; return Math.floor((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n); };
  const liste = [];
  for (let x = txf(lo0); x <= txf(lo1); x++) for (let y = tyf(la1); y <= tyf(la0); y++) liste.push([x, y]);
  status('Bâtiments…');
  for (let k = 0; k < liste.length; k += 4) await Promise.all(liste.slice(k, k + 4).map(([x, y]) => chargerTuile(z, x, y)));
  // limite mémoire
  if (tuiles.size > 90) for (const [key, m] of tuiles) { if (tuiles.size <= 70) break; if (!m) continue; const bs = m.geometry.boundingSphere; if (bs && bs.center.distanceTo(new THREE.Vector3(t.x, bs.center.y, t.z)) > 4000) { surfGroup.remove(m); m.geometry.dispose(); tuiles.delete(key); } }
  status(''); chargeEnCours = false;
}
function inverse(x, y) {                                     // MTM8 -> lon/lat (interpolation des coins, suffisant pour choisir les tuiles)
  const u = (x - M.mtm8[0]) / (M.mtm8[2] - M.mtm8[0]), v = (M.mtm8[3] - y) / (M.mtm8[3] - M.mtm8[1]), c = M.coins_lonlat;
  return [(c.no[0] * (1 - u) + c.ne[0] * u) * (1 - v) + (c.so[0] * (1 - u) + c.se[0] * u) * v, (c.no[1] * (1 - u) + c.ne[1] * u) * (1 - v) + (c.so[1] * (1 - u) + c.se[1] * u) * v];
}

/* ---------- Trancher (« Slice », comme dans ArcGIS Pro) ---------- */
const slice = { mode: 'aucune', cx: 0, cy: 0, az: 90, off: 0, ep: 0, inv: false, h: 10, place: null, down: null };
const matRideau = () => new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide });
const curtain2 = new THREE.Mesh(new THREE.BufferGeometry(), matRideau()); terrain.add(curtain2);
const horiz = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })); terrain.add(horiz);
const SED = hex('#f4c14f'), ROC = hex('#9d968e'), EP_ROC = 20;

// Rideaux de coupe : la partie « roc » reste en place, la partie « sédiments » suit la surface (soulèvement)
const sedCurt = new THREE.Group(); surfGroup.add(sedCurt);
function poserRideau(mesh, ech) {                                // ech : [X, Z, s, r] ou null (coupure)
  const PR = [], CR = [], IR = [], PS = [], CS = [], IS = []; let prev = null;
  for (const e of ech) {
    if (!e) { prev = null; continue; }
    const [X, Z, s, r] = e, k = PR.length / 3;
    PR.push(X, r, Z, X, r - EP_ROC, Z); CR.push(...ROC, ...ROC);
    PS.push(X, s, Z, X, r, Z); CS.push(...SED, ...SED);
    if (prev !== null) { IR.push(prev, prev + 1, k, k, prev + 1, k + 1); IS.push(prev, prev + 1, k, k, prev + 1, k + 1); }
    prev = k;
  }
  const geo = (P, C, I) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(C), 3)); g.setIndex(I); return g; };
  mesh.geometry.dispose(); mesh.geometry = geo(PR, CR, IR); mesh.visible = true;
  if (!mesh.userData.sed) { mesh.userData.sed = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })); sedCurt.add(mesh.userData.sed); }
  const sm = mesh.userData.sed; sm.geometry.dispose(); sm.geometry = geo(PS, CS, IS); sm.visible = true;
}
function cacherRideau(mesh) { mesh.visible = false; if (mesh.userData.sed) mesh.userData.sed.visible = false; }

function rideauSur(mesh, cx, cy, ue, un) {                   // rideau le long de la droite (cx,cy) + t·(ue,un), sur toute l'emprise
  const ech = [];
  for (let t = -60000; t <= 60000; t += pix / 2) {
    const x = cx + ue * t, y = cy + un * t;
    if (x < M.mtm8[0] || x > M.mtm8[2] || y < M.mtm8[1] || y > M.mtm8[3]) { ech.push(null); continue; }
    const s = hauteur('mnt', x, y), r = hauteur('roc', x, y);
    ech.push(Number.isNaN(s + r) ? null : [sx(x), sz(y), s, r]);
  }
  poserRideau(mesh, ech);
}
// tranche horizontale : à l'altitude h, on colore ce qui est dans les sédiments ou dans le roc
let hGrid = null;
function majHoriz() {
  const st = 2, w = Math.floor(nx / st), hh = Math.floor(ny / st);
  if (!hGrid) {
    const pos = new Float32Array(w * hh * 3);
    for (let j = 0; j < hh; j++) for (let i = 0; i < w; i++) { const k = j * w + i; pos[k * 3] = sx(gx(i * st)); pos[k * 3 + 1] = 0; pos[k * 3 + 2] = sz(gy(j * st)); }
    hGrid = { w, hh, pos, col: new Float32Array(w * hh * 3) };
    horiz.geometry.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    horiz.geometry.setAttribute('color', new THREE.BufferAttribute(hGrid.col, 3));
  }
  const h = slice.h, ok = new Uint8Array(w * hh), col = hGrid.col;
  for (let j = 0; j < hh; j++) for (let i = 0; i < w; i++) {
    const k = j * w + i, g = (j * st) * nx + i * st, s = mnt[g], r = roc[g];
    if (Number.isNaN(s) || Number.isNaN(r) || h >= s) continue;
    if (!etat.surface && h > r) continue;
    ok[k] = 1; const c = h > r ? SED : ROC; col[k * 3] = c[0]; col[k * 3 + 1] = c[1]; col[k * 3 + 2] = c[2];
  }
  const I = [];
  for (let j = 0; j < hh - 1; j++) for (let i = 0; i < w - 1; i++) { const a = j * w + i, b = a + 1, c = a + w, d = c + 1; if (ok[a] && ok[b] && ok[c] && ok[d]) I.push(a, c, b, b, c, d); }
  horiz.geometry.setIndex(I); horiz.geometry.attributes.color.needsUpdate = true; horiz.geometry.computeBoundingSphere();
  horiz.position.y = h; horiz.visible = true;
}
function placerSliceVue(az) {                                 // plan passant par le point regardé
  slice.cx = controls.target.x + CX; slice.cy = CY - controls.target.z; slice.off = 0; slice.az = az;
  $('#sl-off').value = 0; $('#sl-rot').value = Math.round(az);
  coteAuto();
}
function normale() { const a = slice.az * Math.PI / 180; return [Math.cos(a), -Math.sin(a)]; }   // (est, nord), perpendiculaire à la ligne
function coteAuto() {                                        // on cache le côté de la caméra : la face coupée est tournée vers nous
  const [ne, nn] = normale(), ce = camera.position.x + CX - slice.cx, cn = CY - camera.position.z - slice.cy;
  slice.inv = (ce * ne + cn * nn) > 0; $('#sl-inv').checked = slice.inv;
}
function majCoupe() {
  const [p0, p1] = planes;
  p0.set(new THREE.Vector3(-1, 0, 0), 1e9); p1.set(new THREE.Vector3(-1, 0, 0), 1e9);
  cacherRideau(curtain); cacherRideau(curtain2); horiz.visible = false;
  if (slice.mode === 'aucune' || slice.place) return;
  if (slice.mode === 'horiz') { p0.set(new THREE.Vector3(0, -1, 0), slice.h * etat.ex + 0.5); majHoriz(); return; }
  const a = slice.az * Math.PI / 180, ue = Math.sin(a), un = Math.cos(a);
  let [ne, nn] = normale();
  const cx = slice.cx + ne * slice.off, cy = slice.cy + nn * slice.off;
  if (slice.inv) { ne = -ne; nn = -nn; }
  p0.setFromNormalAndCoplanarPoint(new THREE.Vector3(ne, 0, -nn), new THREE.Vector3(sx(cx), 0, sz(cy)));
  rideauSur(curtain, cx, cy, ue, un);
  if (slice.ep > 0) {                                         // tranche épaisse : on ne garde qu'une bande
    const cx2 = cx + ne * slice.ep, cy2 = cy + nn * slice.ep;
    p1.setFromNormalAndCoplanarPoint(new THREE.Vector3(-ne, 0, nn), new THREE.Vector3(sx(cx2), 0, sz(cy2)));
    rideauSur(curtain2, cx2, cy2, ue, un);
  }
}
let rafCoupe = 0;
const majCoupeBientot = () => { if (!rafCoupe) rafCoupe = requestAnimationFrame(() => { rafCoupe = 0; majCoupe(); }); };
function choisirSlice(mode) {
  slice.mode = mode; slice.place = null;
  if (mode === 'ew') placerSliceVue(90);
  else if (mode === 'ns') placerSliceVue(0);
  else if (mode === 'libre') { slice.place = []; status('Cliquez deux points sur le terrain pour placer le plan de coupe'); renderer.domElement.style.cursor = 'crosshair'; }
  else if (mode === 'horiz') { const t = echant(roc, controls.target.x + CX, CY - controls.target.z); if (!Number.isNaN(t)) { slice.h = Math.round(t + 3); $('#sl-h').value = slice.h; } }
  majSliceUI(); majCoupe();
}
function majSliceUI() {
  $('#slice-v').hidden = !['libre', 'ew', 'ns'].includes(slice.mode) || !!slice.place;
  $('#slice-h').hidden = slice.mode !== 'horiz';
  $('#slice-leg').hidden = slice.mode === 'aucune';
  $('#sl-rot-val').textContent = Math.round(slice.az) + '°'; $('#sl-off-val').textContent = nf0.format(slice.off) + ' m';
  $('#sl-ep-val').textContent = slice.ep ? nf0.format(slice.ep) + ' m' : 'non'; $('#sl-h-val').textContent = slice.h + ' m';
}
renderer.domElement.addEventListener('pointerdown', (e) => { if (slice.place && e.button === 0) slice.down = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener('pointerup', (e) => {
  if (!slice.place || e.button !== 0 || !slice.down) return;
  const moved = Math.hypot(e.clientX - slice.down[0], e.clientY - slice.down[1]); slice.down = null; if (moved > 5) return;
  const h = viser(e.clientX, e.clientY); if (!h) return;
  slice.place.push(h.mtm);
  if (slice.place.length === 2) {
    const [[x0, y0], [x1, y1]] = slice.place; slice.place = null; status(''); renderer.domElement.style.cursor = '';
    slice.cx = (x0 + x1) / 2; slice.cy = (y0 + y1) / 2; slice.off = 0; $('#sl-off').value = 0;
    slice.az = ((Math.atan2(x1 - x0, y1 - y0) * 180 / Math.PI) + 360) % 180; $('#sl-rot').value = Math.round(slice.az);
    coteAuto(); majSliceUI(); majCoupe();
  } else status('Encore un point…');
});


/* ---------- Bâtiments photoréalistes (Google Photorealistic 3D Tiles) ---------- */
let cleGoogle = '', g3d = null, g3dOffset = 0, g3dCalib = false;
async function lireCle() {
  const u = new URLSearchParams(location.search).get('gkey');
  if (u) { try { localStorage.setItem('paces_gkey', u); } catch (_) {} cleGoogle = u; }
  if (!cleGoogle) { try { cleGoogle = localStorage.getItem('paces_gkey') || ''; } catch (_) {} }
  if (!cleGoogle) { try { cleGoogle = (await fetch(BASE + 'config.json?v=' + V).then((r) => r.json())).googleKey || ''; } catch (_) {} }
  const c = $('#chk-g3d'); if (!c) return;
  c.disabled = !cleGoogle; c.parentElement.title = cleGoogle ? 'Bâtiments et terrain photoréalistes de Google' : 'Clé Google Maps requise';
  $('#g3d-note').hidden = !!cleGoogle;
}
function inverseMtm(x, y) {                                   // MTM8 -> lon/lat (Newton sur la projection directe)
  let [lo, la] = inverse(x, y);
  for (let k = 0; k < 6; k++) {
    const [fx, fy] = mtm8(lo, la), e = 1e-5, [ax, ay] = mtm8(lo + e, la), [bx, by] = mtm8(lo, la + e);
    const j11 = (ax - fx) / e, j12 = (bx - fx) / e, j21 = (ay - fy) / e, j22 = (by - fy) / e, det = j11 * j22 - j12 * j21, dx = x - fx, dy = y - fy;
    lo += (j22 * dx - j12 * dy) / det; la += (-j21 * dx + j11 * dy) / det;
  }
  return [lo, la];
}
function matriceGoogle() {                                    // ECEF (WGS84) -> repère de la scène (X est, Y haut, Z sud ; MTM8 centré)
  const [lo, la] = inverseMtm(CX, CY), phi = la * Math.PI / 180, lam = lo * Math.PI / 180;
  const a = 6378137, e2 = 6.69437999014e-3, sp = Math.sin(phi), cp = Math.cos(phi), sl = Math.sin(lam), cl = Math.cos(lam);
  const h0 = -32.0 + g3dOffset;                               // ondulation du géoïde (CGVD2013) ≈ -32 m à Montréal
  const N = a / Math.sqrt(1 - e2 * sp * sp), ox = (N + h0) * cp * cl, oy = (N + h0) * cp * sl, oz = (N * (1 - e2) + h0) * sp;
  const E = [-sl, cl, 0], U = [cp * cl, cp * sl, sp], No = [-sp * cl, -sp * sl, cp];
  const m = new THREE.Matrix4().set(
    E[0], E[1], E[2], -(E[0] * ox + E[1] * oy + E[2] * oz),
    U[0], U[1], U[2], -(U[0] * ox + U[1] * oy + U[2] * oz),
    -No[0], -No[1], -No[2], (No[0] * ox + No[1] * oy + No[2] * oz),
    0, 0, 0, 1);
  const [nx1, ny1] = mtm8(lo, la + 0.01), conv = Math.atan2(nx1 - CX, ny1 - CY);   // convergence des méridiens
  const r = new THREE.Matrix4().makeRotationY(-conv);
  const sc = new THREE.Matrix4().makeScale(1, etat.ex, 1), tr = new THREE.Matrix4().makeTranslation(0, etat.decol * etat.ex, 0);
  return tr.multiply(sc).multiply(r).multiply(m);
}
function placerGoogle() { if (g3d) { g3d.holder.matrix.copy(matriceGoogle()); g3d.holder.matrixWorldNeedsUpdate = true; } }
async function activerGoogle(on) {
  etat.g3d = on;
  if (on && !g3d) {
    if (!cleGoogle) return;
    status('Chargement des bâtiments photoréalistes…');
    try {
      const { TilesRenderer } = await import('https://esm.sh/3d-tiles-renderer@0.5.4?external=three');
      const { GoogleCloudAuthPlugin, TilesFadePlugin } = await import('https://esm.sh/3d-tiles-renderer@0.5.4/plugins?external=three');
      const tiles = new TilesRenderer();
      tiles.registerPlugin(new GoogleCloudAuthPlugin({ apiToken: cleGoogle, autoRefreshToken: true }));
      tiles.registerPlugin(new TilesFadePlugin());
      tiles.errorTarget = 12;
      tiles.setCamera(camera); tiles.setResolutionFromRenderer(camera, renderer);
      tiles.addEventListener('load-model', ({ scene: s }) => s.traverse((o) => { if (o.material) { o.material.clippingPlanes = planes; o.material.needsUpdate = true; } }));
      const holder = new THREE.Group(); holder.matrixAutoUpdate = false; holder.add(tiles.group); scene.add(holder);
      g3d = { tiles, holder };
      if (etat.ex !== 1) { const old = etat.ex; etat.ex = 1; $('#ex').value = 1; controls.target.y *= 1 / old; }
      setTimeout(calibrerGoogle, 9000);
    } catch (err) { console.error(err); status('Bâtiments Google indisponibles (clé ou réseau).'); setTimeout(() => status(''), 4000); $('#chk-g3d').checked = false; etat.g3d = false; return; }
    status('');
  }
  appliquer();
}
function calibrerGoogle() {                                   // aligne le sol Google sur le MNT LiDAR (médiane des écarts sur 25 points)
  if (!g3d || g3dCalib || !etat.g3d) return;
  const rc = new THREE.Raycaster(), d = [], t = controls.target;
  for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) {
    const X = t.x + i * 250, Z = t.z + j * 250, s = echant(mnt, X + CX, CY - Z); if (Number.isNaN(s)) continue;
    rc.set(new THREE.Vector3(X, 5000, Z), new THREE.Vector3(0, -1, 0));
    const hit = rc.intersectObject(g3d.tiles.group, true)[0]; if (hit) d.push((s * etat.ex + etat.decol * etat.ex - hit.point.y) / etat.ex);
  }
  if (d.length < 6) { setTimeout(calibrerGoogle, 5000); return; }
  d.sort((a, b) => a - b);
  const q = d.slice(0, Math.ceil(d.length / 2)), med = q[Math.floor(q.length / 2)];   // moitié basse : le sol plutôt que les toits
  if (Math.abs(med) < 60) { g3dOffset -= med; placerGoogle(); }
  g3dCalib = true;
}
function attributionsGoogle() {
  if (!g3d || !etat.g3d) return;
  const a = g3d.tiles.getAttributions ? g3d.tiles.getAttributions().map((x) => x.value).filter(Boolean) : [];
  $('#g3d-attrib').textContent = 'Google' + (a.length ? ' · ' + [...new Set(a)].join(' · ') : '');
}
setInterval(attributionsGoogle, 2000);


/* ---------- Niveau de détail : tuiles 10 m + relief ombré 2,5 m + imagerie fine, chargés près de la caméra ---------- */
const HR = { idx: null, tuiles: new Map(), enCours: 0, couvMaj: false };
const hiSurf = new THREE.Group(); surfGroup.add(hiSurf);
const hiRoc = new THREE.Group(); terrain.add(hiRoc);
const texLoader = new THREE.TextureLoader(); texLoader.setCrossOrigin('anonymous');
// géométrie d'une grille n x n ; xs(i), ys(j) : coordonnées MTM8 des sommets.
// Une « jupe » verticale (3 m) borde la tuile pour masquer les fentes entre tuiles de niveaux différents.
const JUPE = 3;
function indexGrille(g, n, exclure) {
  const idx = [];
  for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) {
    if (exclure && exclure(i, j)) continue;
    const a = j * n + i, b = a + 1, c = a + n, d = c + 1;
    if (!Number.isNaN(g[a] + g[b] + g[c])) idx.push(a, c, b);
    if (!Number.isNaN(g[b] + g[c] + g[d])) idx.push(b, c, d);
  }
  return idx;
}
function geomGrille(g, n, xs, ys) {
  const bord = [];
  for (let i = 0; i < n; i++) bord.push(i);                      // nord
  for (let j = 1; j < n; j++) bord.push(j * n + n - 1);          // est
  for (let i = n - 2; i >= 0; i--) bord.push((n - 1) * n + i);   // sud
  for (let j = n - 2; j >= 1; j--) bord.push(j * n);             // ouest
  const nb = n * n, tot = nb + bord.length, pos = new Float32Array(tot * 3);
  for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++, k++) { const v = g[k]; pos[k * 3] = sx(xs(i)); pos[k * 3 + 1] = Number.isNaN(v) ? 0 : v; pos[k * 3 + 2] = sz(ys(j)); }
  const jupe = [];
  bord.forEach((src, q) => { const k = nb + q; pos[k * 3] = pos[src * 3]; pos[k * 3 + 1] = pos[src * 3 + 1] - JUPE; pos[k * 3 + 2] = pos[src * 3 + 2]; });
  for (let q = 0; q < bord.length; q++) {
    const a = bord[q], b = bord[(q + 1) % bord.length], a2 = nb + q, b2 = nb + (q + 1) % bord.length;
    if (Number.isNaN(g[a] + g[b])) continue;
    jupe.push(a, a2, b, b, a2, b2);
  }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.userData = { g, n, nb, bord, jupe, xs, ys };
  geo.setIndex(new THREE.Uint32BufferAttribute(indexGrille(g, n).concat(jupe), 1)); geo.computeVertexNormals();
  return geo;
}
function etendre(arr, k, geo) {                                  // prolonge un attribut (couleurs) aux sommets de la jupe
  const { nb, bord } = geo.userData, o = new Float32Array((nb + bord.length) * k); o.set(arr.subarray(0, nb * k));
  bord.forEach((src, q) => { for (let c = 0; c < k; c++) o[(nb + q) * k + c] = arr[src * k + c]; });
  return o;
}
function reindexer(geo, exclure) { const u = geo.userData; geo.setIndex(new THREE.Uint32BufferAttribute(indexGrille(u.g, u.n, exclure).concat(u.jupe), 1)); }
function emprise(t) {                                         // emprise des sommets 10 m (= emprise du relief ombré)
  const p = HR.idx.pixel, i0 = t.ti * 256, j0 = t.tj * 256;
  return { xa: HR.idx.x0 + (i0 + 0.5) * p, xb: HR.idx.x0 + (i0 + 256.5) * p, yb: HR.idx.y1 - (j0 + 0.5) * p, ya: HR.idx.y1 - (j0 + 256.5) * p };
}
const txz = (z) => (lon) => (lon + 180) / 360 * 2 ** z;
const tyz = (z) => (lat) => { const r = lat * Math.PI / 180; return (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * 2 ** z; };
async function imagerieTuile(t) {                              // Esri World Imagery z16 recadrée sur la tuile
  const z = 16, em = emprise(t);
  const co = { no: inverseMtm(em.xa, em.yb), ne: inverseMtm(em.xb, em.yb), so: inverseMtm(em.xa, em.ya), se: inverseMtm(em.xb, em.ya) };
  const tx = txz(z), ty = tyz(z), L = [co.no, co.ne, co.so, co.se];
  const x0 = Math.floor(Math.min(...L.map((c) => tx(c[0])))), x1 = Math.floor(Math.max(...L.map((c) => tx(c[0])))), y0 = Math.floor(Math.min(...L.map((c) => ty(c[1])))), y1 = Math.floor(Math.max(...L.map((c) => ty(c[1]))));
  const W = (x1 - x0 + 1) * 256, H = (y1 - y0 + 1) * 256, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d');
  const jobs = []; for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) jobs.push([x, y]);
  await Promise.all(jobs.map(([x, y]) => new Promise((ok) => { const im = new Image(); im.crossOrigin = 'anonymous'; im.onload = () => { g.drawImage(im, (x - x0) * 256, (y - y0) * 256); ok(); }; im.onerror = ok;
    im.src = `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${z}/${y}/${x}`; })));
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  return { tex, z, co, x0, y0, W, H, em };
}
function uvPour(e, geo) {                                      // UV relief ombré + imagerie, calculés depuis les positions
  const p = geo.attributes.position.array, n = p.length / 3, em = emprise(e.t), uO = new Float32Array(n * 2);
  for (let k = 0; k < n; k++) { const x = p[k * 3] + CX, y = CY - p[k * 3 + 2]; uO[k * 2] = (x - em.xa) / (em.xb - em.xa); uO[k * 2 + 1] = 1 - (em.yb - y) / (em.yb - em.ya); }
  geo.userData.uvO = uO;
  if (!geo.attributes.uv) geo.setAttribute('uv', new THREE.BufferAttribute(uO.slice(), 2));
  if (e.img) {
    const im = e.img, co = im.co, tx = txz(im.z), ty = tyz(im.z), uI = new Float32Array(n * 2);
    for (let k = 0; k < n; k++) {
      const u = uO[k * 2], v = 1 - uO[k * 2 + 1];
      const lon = (co.no[0] * (1 - u) + co.ne[0] * u) * (1 - v) + (co.so[0] * (1 - u) + co.se[0] * u) * v, lat = (co.no[1] * (1 - u) + co.ne[1] * u) * (1 - v) + (co.so[1] * (1 - u) + co.se[1] * u) * v;
      uI[k * 2] = (tx(lon) - im.x0) * 256 / im.W; uI[k * 2 + 1] = 1 - (ty(lat) - im.y0) * 256 / im.H;
    }
    geo.userData.uvI = uI;
  }
}
function couleursEp(m, r, n) { const col = new Float32Array(n * 3); for (let k = 0; k < n; k++) { const ep = m[k] - r[k]; if (Number.isNaN(ep)) col[k * 3] = col[k * 3 + 1] = col[k * 3 + 2] = 0.86; else ramp(RAMP_EP, Math.max(ep, 0), col, k * 3); } return col; }
function couleursRoc(r, n) { const c = new Float32Array(n * 3); for (let k = 0; k < n; k++) if (!Number.isNaN(r[k])) ramp(RAMP_ROC, r[k], c, k * 3); return c; }
async function chargerHR(t) {
  const d = await window.Coupe.tuile10(t.n); if (!d || !HR.tuiles.has(t.n)) return;
  const e = HR.tuiles.get(t.n), i0 = t.ti * 256, j0 = t.tj * 256, p = HR.idx.pixel; e.t = t; e.d = d; e.lvl = 10;
  const xs = (i) => HR.idx.x0 + (i0 + i + 0.5) * p, ys = (j) => HR.idx.y1 - (j0 + j + 0.5) * p;
  const gs = geomGrille(d.m, 257, xs, ys); gs.setAttribute('color', new THREE.BufferAttribute(etendre(couleursEp(d.m, d.r, 257 * 257), 3, gs), 3)); uvPour(e, gs);
  e.g10 = gs;
  e.hs = await texLoader.loadAsync(window.Coupe.T10URL + t.n + '.jpg').catch(() => null);
  if (e.hs) { e.hs.colorSpace = THREE.SRGBColorSpace; e.hs.anisotropy = 8; }
  if (!HR.tuiles.has(t.n)) { gs.dispose(); return; }
  e.surf = new THREE.Mesh(gs, new THREE.MeshLambertMaterial({ map: e.hs || texOmbre, side: THREE.DoubleSide, clippingPlanes: planes }));
  hiSurf.add(e.surf);
  if (t.roc) {
    const gr = geomGrille(d.r, 257, xs, ys); gr.setAttribute('color', new THREE.BufferAttribute(etendre(couleursRoc(d.r, 257 * 257), 3, gr), 3)); e.r10 = gr;
    e.roc = new THREE.Mesh(gr, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide, clippingPlanes: planes }));
    hiRoc.add(e.roc);
  }
  e.pret = true; HR.couvMaj = true; habillerHR(e); recalerBati(); majVolumeSed();
}
// ---- niveau 5 m (MNT LiDAR 5 m ; roc interpolé en bicubique depuis le 10 m, toujours sous la surface)
const T5URL = (CFG.tuiles3d || '') + 't5/';
let I5 = null; fetch(BASE + 't5_index.json?v=' + V).then((r) => r.ok ? r.json() : null).then((j) => { if (j) { j.set = new Set(j.tuiles); I5 = j; } }).catch(() => {});
async function lireGz(url) {
  const r = await fetch(url); if (!r.ok) return null;
  if ('DecompressionStream' in window) return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  return null;
}
function bicubique(g, n, fi, fj) {                             // Catmull-Rom sur une grille n x n (repli bilinéaire si vide)
  const i = Math.floor(fi), j = Math.floor(fj), tx = fi - i, ty = fj - j;
  const cr = (p0, p1, p2, p3, t) => p1 + 0.5 * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0)));
  const v = (a, b) => g[Math.min(Math.max(b, 0), n - 1) * n + Math.min(Math.max(a, 0), n - 1)];
  const lignes = [];
  for (let m = -1; m <= 2; m++) { const r = [v(i - 1, j + m), v(i, j + m), v(i + 1, j + m), v(i + 2, j + m)]; if (Number.isNaN(r[0] + r[1] + r[2] + r[3])) lignes.push(NaN); else lignes.push(cr(r[0], r[1], r[2], r[3], tx)); }
  if (!Number.isNaN(lignes[0] + lignes[1] + lignes[2] + lignes[3])) return cr(lignes[0], lignes[1], lignes[2], lignes[3], ty);
  const a = v(i, j), b = v(i + 1, j), c = v(i, j + 1), d = v(i + 1, j + 1);
  if (!Number.isNaN(a + b + c + d)) return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty;
  return v(Math.round(fi), Math.round(fj));
}
async function passer5(e) {
  if (e.lvl === 5 || e.upEnCours || !I5 || !I5.set.has(e.t.n)) return;
  e.upEnCours = true;
  try {
    if (!e.d5) {
      const b = await lireGz(T5URL + e.t.n + '.i16.gz'); if (!b) return;
      const q = new Int16Array(b), N = I5.n, m = new Float32Array(N * N);
      for (let k = 0; k < N * N; k++) m[k] = q[k] === -32768 ? NaN : q[k] * 0.1;
      const r = new Float32Array(N * N);
      for (let j = 0, k = 0; j < N; j++) for (let i = 0; i < N; i++, k++) { const rv = bicubique(e.d.r, 257, (i - 0.5) / 2, (j - 0.5) / 2); r[k] = Number.isNaN(rv) || Number.isNaN(m[k]) ? rv : Math.min(rv, m[k]); }
      e.d5 = { m, r, N };
    }
    if (!HR.tuiles.has(e.t.n) || !e.surf) return;
    const N = e.d5.N, xa = I5.x0 + e.t.ti * I5.taille10 * I5.pixel10, yb = I5.y1 - e.t.tj * I5.taille10 * I5.pixel10;
    const xs = (i) => xa + (i + 0.5) * I5.pixel, ys = (j) => yb - (j + 0.5) * I5.pixel;
    const gs = geomGrille(e.d5.m, N, xs, ys); gs.setAttribute('color', new THREE.BufferAttribute(etendre(couleursEp(e.d5.m, e.d5.r, N * N), 3, gs), 3)); uvPour(e, gs);
    e.g5 = gs; e.surf.geometry = gs;
    if (e.roc) { const gr = geomGrille(e.d5.r, N, xs, ys); gr.setAttribute('color', new THREE.BufferAttribute(etendre(couleursRoc(e.d5.r, N * N), 3, gr), 3)); e.r5 = gr; e.roc.geometry = gr; if (e.sedBas) e.sedBas.geometry = gr; }
    masquerParent(e);
    e.lvl = 5; habillerHR(e); recalerBati(); if (PATCH.mesh) { PATCH.cle = ''; majPatch(); }
  } catch (err) { console.warn(err); } finally { e.upEnCours = false; }
}
function passer10(e) {
  if (e.lvl !== 5) return;
  e.surf.geometry = e.g10; if (e.roc && e.r10) { e.roc.geometry = e.r10; if (e.sedBas) e.sedBas.geometry = e.r10; } masquerParent(e);
  e.g5 && e.g5.dispose(); e.r5 && e.r5.dispose(); e.g5 = e.r5 = null; e.lvl = 10; habillerHR(e);
}

// ---- niveau 2 m : sous-tuiles de 640 m près de la caméra (MNT LiDAR 2 m ; roc bicubique depuis le 10 m)
const T2URL = (CFG.tuiles3d || '') + 't2/';
let I2 = null; fetch(BASE + 't2_index.json?v=' + V).then((r) => r.ok ? r.json() : null).then((j) => { if (j) { j.set = new Set(j.tuiles); I2 = j; } }).catch(() => {});
const HR2 = new Map();
function empriseSous(t, b, a) { const xs0 = I2.x0 + t.ti * I2.taille10 * I2.pixel10 + a * I2.longueur, ys1 = I2.y1 - t.tj * I2.taille10 * I2.pixel10 - b * I2.longueur; return { xs0, ys1 }; }
async function chargerSous(cle, e, b, a) {
  const s = HR2.get(cle);
  try {
    const buf = await lireGz(T2URL + cle + '.i16.gz'); if (!buf || HR2.get(cle) !== s || !e.surf) return;
    const q = new Int16Array(buf), N = I2.n, m = new Float32Array(N * N), r = new Float32Array(N * N), { xs0, ys1 } = empriseSous(e.t, b, a);
    for (let k = 0; k < N * N; k++) m[k] = q[k] === -32768 ? NaN : q[k] * 0.1;
    for (let j = 0, k = 0; j < N; j++) for (let i = 0; i < N; i++, k++) {
      const fi = (a * I2.longueur + (i + 0.5) * I2.pixel - 5) / 10, fj = (b * I2.longueur + (j + 0.5) * I2.pixel - 5) / 10;
      const rv = bicubique(e.d.r, 257, fi, fj); r[k] = Number.isNaN(rv) || Number.isNaN(m[k]) ? rv : Math.min(rv, m[k]);
    }
    const xs = (i) => xs0 + (i + 0.5) * I2.pixel, ys = (j) => ys1 - (j + 0.5) * I2.pixel;
    const gs = geomGrille(m, N, xs, ys); gs.setAttribute('color', new THREE.BufferAttribute(etendre(couleursEp(m, r, N * N), 3, gs), 3)); uvPour(e, gs);
    s.surf = new THREE.Mesh(gs, new THREE.MeshLambertMaterial({ side: THREE.DoubleSide, clippingPlanes: planes })); hiSurf.add(s.surf);
    if (e.roc) { const gr = geomGrille(r, N, xs, ys); gr.setAttribute('color', new THREE.BufferAttribute(etendre(couleursRoc(r, N * N), 3, gr), 3)); s.roc = new THREE.Mesh(gr, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide, clippingPlanes: planes })); hiRoc.add(s.roc); }
    s.d = { m, r, N, xs0, ys1 }; s.pret = true; habillerSous(s); majVolumeSed(); masquerParent(e); recalerBati(); if (PATCH.mesh) { PATCH.cle = ''; majPatch(); }
  } catch (err) { console.warn(err); }
}
function habillerSous(s) {
  if (!s.surf) return; const e = s.e, m = s.surf.material, geo = s.surf.geometry, uv = geo.attributes.uv;
  if (e.img && !geo.userData.uvI) uvPour(e, geo);
  if (etat.mode === 'imagerie' && e.img && geo.userData.uvI) { m.map = e.img.tex; m.vertexColors = false; uv.array.set(geo.userData.uvI); }
  else { m.map = e.hs || texOmbre; m.vertexColors = etat.mode === 'epaisseur'; uv.array.set(geo.userData.uvO); }
  uv.needsUpdate = true; m.transparent = etat.opac < 1; m.opacity = etat.opac; m.depthWrite = etat.opac >= 1; m.needsUpdate = true;
}
function libererSous(cle) {
  const s = HR2.get(cle); HR2.delete(cle); if (!s) return;
  if (s.sedBas) { hiSed.remove(s.sedBas); s.sedBas = null; }
  for (const k of ['surf', 'roc']) if (s[k]) { s[k].geometry.dispose(); s[k].material.dispose(); s[k].parent && s[k].parent.remove(s[k]); }
  if (s.e && s.e.surf) masquerParent(s.e);
}
function masquerParent(e) {                                      // cache, dans la tuile parente, les mailles couvertes par une sous-tuile 2 m chargée
  if (!e.surf) return;
  const zones = [];
  for (const s of HR2.values()) if (s.e === e && s.pret) zones.push([s.d.xs0 + I2.pixel / 2, s.d.ys1 - I2.longueur - I2.pixel / 2, s.d.xs0 + I2.longueur + I2.pixel / 2, s.d.ys1 - I2.pixel / 2]);
  for (const geo of [e.surf.geometry, e.roc && e.roc.geometry]) {
    if (!geo || !geo.userData.g) continue;
    if (!zones.length) { reindexer(geo); continue; }
    const { xs, ys } = geo.userData, dedans = (x, y) => zones.some((z) => x >= z[0] && x <= z[2] && y >= z[1] && y <= z[3]);
    reindexer(geo, (i, j) => dedans(xs(i), ys(j)) && dedans(xs(i + 1), ys(j)) && dedans(xs(i), ys(j + 1)) && dedans(xs(i + 1), ys(j + 1)));
  }
}
function majNiveau2(voulu) {
  if (!I2) return;
  const cam = camera.position, cand = [];
  for (const [dist, t] of voulu) {
    if (dist > 1500) break;
    const e = HR.tuiles.get(t.n); if (!e || !e.pret || !e.d) continue;
    for (let b = 0; b < 4; b++) for (let a = 0; a < 4; a++) {
      const cle = `${t.n}_${b}${a}`; if (!I2.set.has(cle)) continue;
      const { xs0, ys1 } = empriseSous(t, b, a), cx = sx(xs0 + I2.longueur / 2), cz = sz(ys1 - I2.longueur / 2), h = I2.longueur / 2;
      const dx = Math.max(Math.abs(cam.x - cx) - h, 0), dz = Math.max(Math.abs(cam.z - cz) - h, 0), dy = Math.max(cam.y - (hauteur('mnt', xs0 + h, ys1 - h) || 0) * etat.ex, 0);
      const d = Math.hypot(dx, dz, dy / Math.max(etat.ex, 1) * 1.5);
      if (d < 700) cand.push([d, cle, e, b, a]);
    }
  }
  cand.sort((p, q) => p[0] - q[0]);
  const garder = new Set(cand.slice(0, 12).map((c) => c[1]));
  for (const k of [...HR2.keys()]) if (!garder.has(k)) libererSous(k);
  for (const [, cle, e, b, a] of cand.slice(0, 12)) if (!HR2.has(cle)) { HR2.set(cle, { e }); chargerSous(cle, e, b, a); }
}

function habillerHR(e) {
  if (!e.surf) return;
  if (etat.mode === 'imagerie' && !e.img && !e.imgEnCours && e.t) {
    e.imgEnCours = true;
    imagerieTuile(e.t).then((im) => { if (!e.surf) { im.tex.dispose(); return; } e.img = im; for (const g of [e.g10, e.g5]) if (g) uvPour(e, g); habillerHR(e); for (const s2 of HR2.values()) if (s2.e === e && s2.surf) { uvPour(e, s2.surf.geometry); habillerSous(s2); } }).catch(() => {});
  }
  const m = e.surf.material, geo = e.surf.geometry, uv = geo.attributes.uv;
  if (etat.mode === 'imagerie' && e.img && geo.userData.uvI) { m.map = e.img.tex; m.vertexColors = false; uv.array.set(geo.userData.uvI); }
  else { m.map = e.hs || texOmbre; m.vertexColors = etat.mode === 'epaisseur'; uv.array.set(geo.userData.uvO); }
  uv.needsUpdate = true; m.transparent = etat.opac < 1; m.opacity = etat.opac; m.depthWrite = etat.opac >= 1; m.needsUpdate = true;
}
function libererHR(n) {
  const e = HR.tuiles.get(n); HR.tuiles.delete(n); if (!e) return;
  for (const [k, s2] of [...HR2]) if (s2.e === e) { s2.e = { surf: null }; libererSous(k); }
  for (const k of ['surf', 'roc']) if (e[k]) { e[k].material.dispose(); e[k].parent.remove(e[k]); }
  if (e.sedBas) { hiSed.remove(e.sedBas); e.sedBas = null; }
  for (const g of [e.g10, e.g5, e.r10, e.r5]) if (g) g.dispose(); e.surf = null;
  e.hs && e.hs.dispose(); e.img && e.img.tex.dispose(); HR.couvMaj = true;
}
let dernierLOD = 0;
function majLOD() {
  const now = performance.now(); if (!HR.idx || !surfMesh || now - dernierLOD < 400) return; dernierLOD = now;
  const cam = camera.position, T = HR.idx.taille * HR.idx.pixel, voulu = [];
  for (const t of HR.idx.tuiles) {
    const cxT = sx(HR.idx.x0 + (t.ti * 256 + 128) * HR.idx.pixel), czT = sz(HR.idx.y1 - (t.tj * 256 + 128) * HR.idx.pixel);
    const dx = Math.max(Math.abs(cam.x - cxT) - T / 2, 0), dz = Math.max(Math.abs(cam.z - czT) - T / 2, 0), dy = Math.max(cam.y - 60 * etat.ex, 0);
    const dist = Math.hypot(dx, dz, dy);
    if (dist < 6500) voulu.push([dist, t]);
  }
  voulu.sort((a, b) => a[0] - b[0]);
  const garder = new Set(voulu.slice(0, 30).map((v) => v[1].n));
  for (const n of [...HR.tuiles.keys()]) if (!garder.has(n)) libererHR(n);
  for (const [, t] of voulu.slice(0, 30)) if (!HR.tuiles.has(t.n)) { HR.tuiles.set(t.n, {}); chargerHR(t); }
  let n5 = 0;
  for (const [dist, t] of voulu) { const e = HR.tuiles.get(t.n); if (!e || !e.pret) continue;
    if (dist < 1800 && n5 < 9) { n5++; passer5(e); } else if (dist > 2800 || n5 >= 9) passer10(e); }
  majNiveau2(voulu);
  if (HR.couvMaj) { HR.couvMaj = false; couvrirBasse(); }
}
// on retire de la grille 40 m les mailles couvertes par une tuile 10 m chargée (évite la superposition)
function couvrirBasse() {
  const couv = (i, j) => { const x = gx(i), y = gy(j), t = window.Coupe.ech10 && tuileHR(x, y); return !!t; };
  const masque = new Uint8Array(nx * ny);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) if (couv(i, j)) masque[j * nx + i] = 1;
  for (const [mesh, g] of [[surfMesh, mnt], [rocMesh, roc]]) {
    const idx = [];
    for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
      const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1;
      if (masque[a] && masque[b] && masque[c] && masque[d]) continue;
      if (!Number.isNaN(g[a] + g[c] + g[b])) idx.push(a, c, b);
      if (!Number.isNaN(g[b] + g[c] + g[d])) idx.push(b, c, d);
    }
    mesh.geometry.setIndex(new THREE.Uint32BufferAttribute(idx, 1));
  }
}
function tuileHR(x, y) {                                       // tuile 10 m prête qui contient (x, y) ?
  const p = HR.idx.pixel, fi = (x - HR.idx.x0) / p - 0.5, fj = (HR.idx.y1 - y) / p - 0.5;
  const ti = Math.floor(fi / 256), tj = Math.floor(fj / 256), n = String(tj).padStart(2, '0') + '_' + String(ti).padStart(2, '0');
  const e = HR.tuiles.get(n); return e && e.pret ? e : null;
}
// hauteur la plus fine disponible (10 m si la tuile est chargée, sinon 40 m)
function hauteur(w, x, y) {
  if (I2 && HR2.size) for (const s2 of HR2.values()) { if (!s2.pret) continue; const d = s2.d, fi = (x - d.xs0) / I2.pixel - 0.5, fj = (d.ys1 - y) / I2.pixel - 0.5;
    if (fi >= 0 && fj >= 0 && fi <= d.N - 1 && fj <= d.N - 1) { const g = w === 'roc' ? d.r : d.m, N = d.N, i = Math.min(Math.floor(fi), N - 2), j = Math.min(Math.floor(fj), N - 2), tx = fi - i, ty = fj - j, k = j * N + i;
      const a = g[k], b = g[k + 1], c = g[k + N], e = g[k + N + 1]; if (!Number.isNaN(a + b + c + e)) return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + e * tx) * ty; } }
  if (HR.idx && I5) { const e = tuileHR(x, y); if (e && e.d5) {
    const xa = I5.x0 + e.t.ti * I5.taille10 * I5.pixel10, yb = I5.y1 - e.t.tj * I5.taille10 * I5.pixel10, N = e.d5.N;
    const fi = (x - xa) / I5.pixel - 0.5, fj = (yb - y) / I5.pixel - 0.5;
    if (fi >= 0 && fj >= 0 && fi <= N - 1 && fj <= N - 1) { const g = w === 'roc' ? e.d5.r : e.d5.m, i = Math.min(Math.floor(fi), N - 2), j = Math.min(Math.floor(fj), N - 2), tx = fi - i, ty = fj - j, k = j * N + i;
      const a = g[k], b = g[k + 1], c = g[k + N], d = g[k + N + 1]; if (!Number.isNaN(a + b + c + d)) return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty; } } }
  const v = window.Coupe && window.Coupe.ech10(w === 'roc' ? 'r' : 'm', x, y); return v === undefined ? echant(w === 'roc' ? roc : mnt, x, y) : v;
}
function recalerBati() {
  for (const m of tuiles.values()) if (m && m.userData.cent) {
    const { cent, base } = m.userData; let chg = false;
    for (let k = 0; k < base.length; k++) { const h = hauteur('mnt', cent[k * 2] + CX, CY - cent[k * 2 + 1]); if (!Number.isNaN(h) && Math.abs(h - base[k]) > 0.05) { base[k] = h; chg = true; } }
    if (chg) placerBati(m);
  }
}
window.Coupe && window.Coupe.index10().then((j) => { HR.idx = j; });


/* ---------- Imagerie très haute résolution autour du point regardé (Esri z18-z19, ~0,3-0,6 m/pixel) ---------- */
const PATCH = { mesh: null, cle: '', enCours: false, gen: 0 };
function choixPatch() {
  const d = camera.position.distanceTo(controls.target);
  if (d < 1800) return { z: 19, S: 1100, nv: 141 };
  if (d < 4500) return { z: 18, S: 2200, nv: 141 };
  return null;
}
async function majPatch() {
  if (!surfMesh || etat.mode !== 'imagerie' || !etat.surface || etat.g3d) { if (PATCH.mesh) PATCH.mesh.visible = false; return; }
  const c = choixPatch();
  if (!c) { if (PATCH.mesh) PATCH.mesh.visible = false; PATCH.cle = ''; return; }
  const tx0 = controls.target.x + CX, ty0 = CY - controls.target.z;
  const pas = c.S / 4, cxP = Math.round(tx0 / pas) * pas, cyP = Math.round(ty0 / pas) * pas, cle = `${c.z}/${cxP}/${cyP}`;
  if (cle === PATCH.cle) { if (PATCH.mesh) PATCH.mesh.visible = true; return; }
  if (PATCH.enCours) return;
  PATCH.enCours = true; const gen = ++PATCH.gen;
  try {
    const xa = cxP - c.S / 2, xb = cxP + c.S / 2, ya = cyP - c.S / 2, yb = cyP + c.S / 2, z = c.z;
    const co = { no: inverseMtm(xa, yb), ne: inverseMtm(xb, yb), so: inverseMtm(xa, ya), se: inverseMtm(xb, ya) };
    const txf = (lon) => (lon + 180) / 360 * 2 ** z, tyf = (lat) => { const r = lat * Math.PI / 180; return (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * 2 ** z; };
    const L = [co.no, co.ne, co.so, co.se];
    const x0 = Math.floor(Math.min(...L.map((q) => txf(q[0])))), x1 = Math.floor(Math.max(...L.map((q) => txf(q[0])))), y0 = Math.floor(Math.min(...L.map((q) => tyf(q[1])))), y1 = Math.floor(Math.max(...L.map((q) => tyf(q[1]))));
    const W = (x1 - x0 + 1) * 256, H = (y1 - y0 + 1) * 256, max = Math.min(renderer.capabilities.maxTextureSize, 8192);
    const f = Math.min(1, max / Math.max(W, H)), cv = document.createElement('canvas'); cv.width = Math.round(W * f); cv.height = Math.round(H * f); const g = cv.getContext('2d');
    const jobs = []; for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) jobs.push([x, y]);
    status('Imagerie haute résolution…');
    for (let k = 0; k < jobs.length; k += 24) {
      if (gen !== PATCH.gen) throw new Error('obsolète');
      await Promise.all(jobs.slice(k, k + 24).map(([x, y]) => new Promise((ok) => { const im = new Image(); im.crossOrigin = 'anonymous';
        im.onload = () => { g.drawImage(im, (x - x0) * 256 * f, (y - y0) * 256 * f, 256 * f + 0.5, 256 * f + 0.5); ok(); }; im.onerror = ok;
        im.src = `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${z}/${y}/${x}`; })));
    }
    const n = c.nv, pos = new Float32Array(n * n * 3), uv = new Float32Array(n * n * 2), base = new Float32Array(n * n), ok = new Uint8Array(n * n);
    for (let j = 0, k = 0; j < n; j++) for (let i = 0; i < n; i++, k++) {
      const u = i / (n - 1), v = j / (n - 1), x = xa + u * c.S, y = yb - v * c.S, h = hauteur('mnt', x, y);
      ok[k] = Number.isNaN(h) ? 0 : 1; base[k] = Number.isNaN(h) ? 0 : h;
      pos[k * 3] = sx(x); pos[k * 3 + 2] = sz(y);
      const lon = (co.no[0] * (1 - u) + co.ne[0] * u) * (1 - v) + (co.so[0] * (1 - u) + co.se[0] * u) * v, lat = (co.no[1] * (1 - u) + co.ne[1] * u) * (1 - v) + (co.so[1] * (1 - u) + co.se[1] * u) * v;
      uv[k * 2] = (txf(lon) - x0) * 256 / W; uv[k * 2 + 1] = 1 - (tyf(lat) - y0) * 256 / H;
    }
    const idx = [];
    for (let j = 0; j < n - 1; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i, b = a + 1, cc = a + n, d = cc + 1; if (ok[a] && ok[b] && ok[cc] && ok[d]) idx.push(a, cc, b, b, cc, d); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setIndex(new THREE.Uint32BufferAttribute(idx, 1));
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = renderer.capabilities.getMaxAnisotropy(); tex.generateMipmaps = true;
    const mesh = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map: tex, clippingPlanes: planes, transparent: etat.opac < 1, opacity: etat.opac }));
    mesh.userData.base = base; mesh.renderOrder = 1;
    if (gen !== PATCH.gen) { geo.dispose(); tex.dispose(); throw new Error('obsolète'); }
    if (PATCH.mesh) { surfGroup.remove(PATCH.mesh); PATCH.mesh.geometry.dispose(); PATCH.mesh.material.map.dispose(); PATCH.mesh.material.dispose(); }
    PATCH.mesh = mesh; PATCH.cle = cle; placerPatch(); geo.computeVertexNormals(); surfGroup.add(mesh);
  } catch (e) { if (String(e.message) !== 'obsolète') console.warn(e); }
  status(''); PATCH.enCours = false;
}
function placerPatch() {                                        // suit l'exagération ; légèrement au-dessus du sol pour éviter le scintillement
  const m = PATCH.mesh; if (!m) return;
  const p = m.geometry.attributes.position.array, b = m.userData.base, lift = 0.35 * etat.ex;
  for (let k = 0; k < b.length; k++) p[k * 3 + 1] = b[k] * etat.ex + lift;
  m.geometry.attributes.position.needsUpdate = true; m.geometry.computeBoundingSphere();
  m.material.opacity = etat.opac; m.material.transparent = etat.opac < 1; m.material.depthWrite = etat.opac >= 1;
  m.visible = etat.mode === 'imagerie' && etat.surface && !etat.g3d;
}
controls.addEventListener('end', () => setTimeout(majPatch, 150));
let tPatch = 0;


/* ---------- Volume des sédiments (pour « Soulever les sédiments ») ---------- */
const sedGroup = new THREE.Group(); surfGroup.add(sedGroup);          // suit le décollement de la surface ; échelle = exagération
const hiSed = new THREE.Group(); sedGroup.add(hiSed);
const matSedBas = new THREE.MeshLambertMaterial({ color: '#f4c14f', side: THREE.DoubleSide, clippingPlanes: planes });
let sedBasBas = null, sedParois = null;
function construireVolumeSed() {
  sedBasBas = new THREE.Mesh(rocMesh.geometry, matSedBas); sedGroup.add(sedBasBas);
  // parois : arêtes de la grille 40 m entre une maille complète (MNT + roc) et une maille vide
  const ok = (i, j) => i >= 0 && j >= 0 && i < nx && j < ny && !Number.isNaN(mnt[j * nx + i] + roc[j * nx + i]);
  const maille = (i, j) => ok(i, j) && ok(i + 1, j) && ok(i, j + 1) && ok(i + 1, j + 1);
  const P = [];
  const mur = (i0, j0, i1, j1) => {
    const a = j0 * nx + i0, b = j1 * nx + i1, xa = sx(gx(i0)), za = sz(gy(j0)), xb = sx(gx(i1)), zb = sz(gy(j1));
    P.push(xa, mnt[a], za, xa, roc[a], za, xb, mnt[b], zb, xb, mnt[b], zb, xa, roc[a], za, xb, roc[b], zb);
  };
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx - 1; i++) if (ok(i, j) && ok(i + 1, j) && maille(i, j - 1) !== maille(i, j)) mur(i, j, i + 1, j);
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx; i++) if (ok(i, j) && ok(i, j + 1) && maille(i - 1, j) !== maille(i, j)) mur(i, j, i, j + 1);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.computeVertexNormals();
  sedParois = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ color: '#e9b43c', side: THREE.DoubleSide, clippingPlanes: planes })); sedGroup.add(sedParois);
}
function majVolumeSed() {
  sedCurt.scale.y = etat.ex; sedCurt.visible = etat.surface && !etat.g3d;
  if (!sedBasBas) return;
  sedGroup.scale.y = etat.ex;
  sedGroup.visible = etat.surface && etat.decol > 0 && !etat.g3d;
  sedBasBas.position.y = -0.4;
  for (const e of HR.tuiles.values()) if (e.roc) {
    if (!e.sedBas) { e.sedBas = new THREE.Mesh(e.roc.geometry, matSedBas); hiSed.add(e.sedBas); }
    e.sedBas.geometry = e.roc.geometry;
  }
  for (const s2 of HR2.values()) if (s2.roc && !s2.sedBas) { s2.sedBas = new THREE.Mesh(s2.roc.geometry, matSedBas); hiSed.add(s2.sedBas); }
  matSedBas.opacity = etat.opac; matSedBas.transparent = etat.opac < 1;
}

/* ---------- Application des réglages ---------- */
function appliquer() {
  if (!surfMesh) return;                                     // grilles pas encore livrées
  if (!surfMesh) return;
  terrain.scale.y = etat.ex;
  surfMesh.scale.y = etat.ex; hiSurf.scale.y = etat.ex; surfMesh.position.y = -0.4 * etat.ex; rocMesh.position.y = -0.4;
  for (const e of HR.tuiles.values()) habillerHR(e);
  for (const s2 of HR2.values()) habillerSous(s2);
  surfGroup.position.y = etat.decol * etat.ex; majVolumeSed();
  const m = surfMesh.material, uv = surfMesh.geometry.attributes.uv;
  if (etat.mode === 'imagerie' && texImg) { m.map = texImg; m.vertexColors = false; uv.array.set(uvImg); }
  else if (etat.mode === 'epaisseur') { m.map = texOmbre; m.vertexColors = true; uv.array.set(uvOmbre); }
  else { m.map = texOmbre; m.vertexColors = false; uv.array.set(uvOmbre); }
  uv.needsUpdate = true;
  m.transparent = etat.opac < 1; m.opacity = etat.opac; m.depthWrite = etat.opac >= 1; m.needsUpdate = true;
  matBati.transparent = etat.opac < 1; matBati.opacity = etat.opac; matBati.needsUpdate = true;
  surfMesh.visible = etat.surface && !etat.g3d;
  if (g3d) { g3d.holder.visible = !!etat.g3d && etat.surface; placerGoogle(); }
  $('#g3d-attrib').hidden = !etat.g3d;
  rocMesh.visible = etat.roc; hiRoc.visible = etat.roc; hiSurf.visible = etat.surface && !etat.g3d;
  for (const t of tuiles.values()) if (t) { t.visible = etat.bati && etat.surface && !etat.g3d; placerBati(t); }
  majCoupe(); if (typeof majLigneTrace === 'function' && trace.pts.length) majLigneTrace();
  if (PATCH.mesh) placerPatch(); setTimeout(majPatch, 50);
  if (typeof trace !== 'undefined' && !trace.actif && trace.pts.length > 1 && rideauTrace.visible) rideauLe(trace.pts);
  $('#ex-val').textContent = '×' + etat.ex; $('#op-val').textContent = Math.round(etat.opac * 100) + ' %'; $('#de-val').textContent = etat.decol + ' m';
  $('#leg-ep-wrap').hidden = !(etat.mode === 'epaisseur' && etat.surface);
}

/* ---------- Toponymie : principales villes (étiquettes HTML posées sur le relief) ---------- */
// [nom, lon, lat, rang] : 1 = ville principale (toujours affichée), 2 = ville (< 70 km), 3 = village (< 30 km)
const VILLES = [
  ['Sherbrooke', -71.8929, 45.4042, 1], ['Saint-Georges', -70.6658, 46.1186, 1], ['Thetford Mines', -71.3050, 46.0917, 1],
  ['Magog', -72.1419, 45.2664, 1], ['Lac-Mégantic', -70.8853, 45.5775, 1], ['Granby', -72.7326, 45.4000, 1], ['Victoriaville', -71.9649, 46.0571, 1],
  ['Coaticook', -71.8050, 45.1336, 2], ['Val-des-Sources', -71.9367, 45.7703, 2], ['Windsor', -72.0058, 45.5667, 2], ['Richmond', -72.1500, 45.6667, 2],
  ['East Angus', -71.6647, 45.4833, 2], ['Cookshire-Eaton', -71.6333, 45.4167, 2], ['Beauceville', -70.7783, 46.2142, 2],
  ['Saint-Joseph-de-Beauce', -70.8789, 46.3000, 2], ['Disraeli', -71.3500, 45.9000, 2], ['Stanstead', -72.0947, 45.0094, 2],
  ['Waterloo', -72.5167, 45.3500, 2], ['Bromont', -72.6500, 45.3167, 2], ['Lac-Brome', -72.5167, 45.2167, 2], ['Cowansville', -72.7500, 45.2000, 2],
  ['Weedon', -71.4667, 45.7000, 3], ['Ayer\'s Cliff', -72.0333, 45.1667, 3], ['North Hatley', -71.9667, 45.2833, 3], ['Compton', -71.8167, 45.2333, 3],
  ['Sutton', -72.6167, 45.1000, 3], ['Valcourt', -72.3167, 45.5000, 3], ['Eastman', -72.3167, 45.3000, 3], ['Mansonville', -72.3833, 45.0500, 3],
  ['Scotstown', -71.2833, 45.5233, 3], ['La Patrie', -71.2500, 45.4000, 3], ['Woburn', -70.8667, 45.3833, 3], ['Bury', -71.5000, 45.4667, 3],
  ['Saint-Ludger', -70.6922, 45.7378, 3], ['Lac-Drolet', -70.8500, 45.7167, 3], ['Saint-Gédéon-de-Beauce', -70.6333, 45.8500, 3],
  ['Saint-Martin', -70.6544, 45.9614, 3], ['La Guadeloupe', -70.9333, 45.9500, 3], ['Saint-Éphrem-de-Beauce', -70.9500, 46.0667, 3],
  ['Saint-Victor', -70.9000, 46.1500, 3], ['East Broughton', -71.0833, 46.2167, 3], ['Saint-Prosper', -70.4833, 46.2167, 3],
  ['Danville', -72.0167, 45.7833, 3], ['Wotton', -71.8000, 45.7333, 3], ['Kingsey Falls', -72.0667, 45.8500, 3], ['Tring-Jonction', -70.9833, 46.2667, 3],
];
const TOPO = { el: null, items: [], v: new THREE.Vector3() };
function initToponymes() {
  const st = document.createElement('style');
  st.textContent = '#topo3d{position:absolute;inset:0;pointer-events:none;overflow:hidden;z-index:2}' +
    '#topo3d div{position:absolute;left:0;top:0;transform:translate(-50%,-100%);white-space:nowrap;font:600 12px Inter,system-ui,sans-serif;color:#13303a;' +
    'text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 2px #fff;padding-bottom:9px;will-change:transform}' +
    '#topo3d div::after{content:"";position:absolute;left:50%;bottom:0;width:7px;height:7px;margin-left:-3.5px;border-radius:50%;background:#e8542b;border:1.5px solid #fff;box-sizing:border-box}' +
    '#topo3d div.r1{font-size:15px;font-weight:700}#topo3d div.r3{font-size:11.5px;font-weight:500}';
  document.head.appendChild(st);
  TOPO.el = document.createElement('div'); TOPO.el.id = 'topo3d';
  if (getComputedStyle(box).position === 'static') box.style.position = 'relative';
  box.appendChild(TOPO.el);
  for (const [nom, lon, lat, r] of VILLES) {
    const [x, y] = mtm8(lon, lat);
    if (x < M.mtm8[0] || x > M.mtm8[2] || y < M.mtm8[1] || y > M.mtm8[3] || Number.isNaN(echant(mnt, x, y))) continue;
    const d = document.createElement('div'); d.className = 'r' + r; d.textContent = nom; d.style.display = 'none'; TOPO.el.appendChild(d);
    TOPO.items.push({ x, y, r, d, h: echant(mnt, x, y), t: 0 });
  }
}
function majToponymes() {
  if (!TOPO.el) return;
  const on = etat.topo !== false; TOPO.el.style.display = on ? '' : 'none'; if (!on) return;
  const w = box.clientWidth, h = box.clientHeight, now = performance.now(), cam = camera.position;
  for (const it of TOPO.items) {
    if (now - it.t > 1000) { const z = hauteur('mnt', it.x, it.y); if (Number.isFinite(z)) it.h = z; it.t = now + Math.random() * 300; }
    const X = sx(it.x), Y = (it.h + (etat.surface ? etat.decol : 0)) * etat.ex, Z = sz(it.y);
    const dist = Math.hypot(X - cam.x, Y - cam.y, Z - cam.z), lim = it.r === 1 ? 1e9 : it.r === 2 ? 70000 : 30000;
    TOPO.v.set(X, Y, Z).project(camera);
    const vis = dist < lim && TOPO.v.z < 1 && Math.abs(TOPO.v.x) < 1.05 && Math.abs(TOPO.v.y) < 1.05;
    it.d.style.display = vis ? '' : 'none';
    if (vis) it.d.style.transform = `translate(${((TOPO.v.x + 1) / 2 * w).toFixed(1)}px,${((1 - TOPO.v.y) / 2 * h).toFixed(1)}px) translate(-50%,-100%)`;
  }
}
function vueInitiale() {
  // Point de vue d'ouverture : assets/config.js (centre3d), sinon le centre des grilles
  const [x, y] = CFG.centre3d ? mtm8(CFG.centre3d[0], CFG.centre3d[1]) : [CX, CY];
  const z0 = Number.isFinite(echant(mnt, x, y)) ? echant(mnt, x, y) : 200;
  const L = Math.max(M.mtm8[2] - M.mtm8[0], M.mtm8[3] - M.mtm8[1]), k = Math.min(4, Math.max(1, L / 40000));
  controls.target.set(sx(x), z0 * etat.ex, sz(y));
  camera.position.set(sx(x) + 5200 * k, z0 * etat.ex + 5200 * k, sz(y) + 8200 * k);
  controls.update();
}

/* ---------- Lecture au pointeur ---------- */
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(); let tHover = 0;
// Intersection rayon / terrain (marche le long du rayon jusqu'au changement de côté, puis affinage)
function viser(clientX, clientY) {
  const r = renderer.domElement.getBoundingClientRect(); ndc.set(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const o = ray.ray.origin, d = ray.ray.direction, g = etat.surface ? mnt : roc, dy = etat.surface ? etat.decol * etat.ex : 0;
  const w = etat.surface ? 'mnt' : 'roc';
  const ecart = (t) => { const h = hauteur(w, o.x + d.x * t + CX, CY - (o.z + d.z * t)); return Number.isNaN(h) ? NaN : (o.y + d.y * t) - (h * etat.ex + dy); };
  let step = 25, prevT = 0, prevE = ecart(0);
  for (let t = step; t < 250000; t += step) {
    const e = ecart(t);
    if (!Number.isNaN(e) && !Number.isNaN(prevE) && Math.sign(e) !== Math.sign(prevE)) {
      let a = prevT, b = t; for (let k = 0; k < 14; k++) { const mt = (a + b) / 2, em = ecart(mt); if (Number.isNaN(em) || Math.sign(em) === Math.sign(prevE)) a = mt; else b = mt; }
      const p = new THREE.Vector3(o.x + d.x * b, o.y + d.y * b, o.z + d.z * b);
      return { p, mtm: [p.x + CX, CY - p.z] };
    }
    if (!Number.isNaN(e)) prevE = e;
    prevT = t; step = Math.max(25, t * 0.004);
  }
  return null;
}
// Pivot : marqueur orange au point de rotation
const pivot = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 14), new THREE.MeshBasicMaterial({ color: '#f23500', depthTest: false, transparent: true, opacity: 0.9 }));
pivot.renderOrder = 10; pivot.visible = false; scene.add(pivot);
// Molette enfoncée : rotation libre autour du point sous le curseur (sans recentrer la vue)
let orbite = null;
const AXE_Y = new THREE.Vector3(0, 1, 0), qA = new THREE.Quaternion(), qB = new THREE.Quaternion(), droite = new THREE.Vector3(), tmp = new THREE.Vector3();
renderer.domElement.addEventListener('pointerdown', (e) => {
  if (e.button !== 1 || !mnt) return;
  e.preventDefault(); e.stopImmediatePropagation();
  const h = viser(e.clientX, e.clientY);
  const c = h ? h.p : controls.target.clone();
  orbite = { x: e.clientX, y: e.clientY, c };
  controls.enabled = false;
  pivot.position.copy(c); pivot.scale.setScalar(camera.position.distanceTo(c) * 0.006); pivot.visible = true;
  renderer.domElement.setPointerCapture(e.pointerId);
}, { capture: true });
renderer.domElement.addEventListener('pointermove', (e) => {
  if (!orbite) return;
  const dx = e.clientX - orbite.x, dy = e.clientY - orbite.y; orbite.x = e.clientX; orbite.y = e.clientY;
  const az = -dx * 0.005, tilt = -dy * 0.005;
  // inclinaison bornée pour ne pas basculer par-dessus le zénith ni le nadir
  const off = tmp.subVectors(camera.position, controls.target), pol = Math.acos(THREE.MathUtils.clamp(off.y / off.length(), -1, 1));
  const t = THREE.MathUtils.clamp(tilt, 0.02 - pol, Math.PI - 0.02 - pol);
  droite.set(1, 0, 0).applyQuaternion(camera.quaternion); droite.y = 0; droite.normalize();
  qA.setFromAxisAngle(AXE_Y, az); qB.setFromAxisAngle(droite, t); qA.multiply(qB);
  for (const P of [camera.position, controls.target]) P.sub(orbite.c).applyQuaternion(qA).add(orbite.c);
  camera.lookAt(controls.target);
});
const finOrbite = (e) => { if (!orbite) return; orbite = null; controls.enabled = true; pivot.visible = false; try { renderer.domElement.releasePointerCapture(e.pointerId); } catch (_) {} majBatiments(); };
renderer.domElement.addEventListener('pointerup', finOrbite);
renderer.domElement.addEventListener('pointercancel', finOrbite);
renderer.domElement.addEventListener('mousedown', (e) => { if (e.button === 1) e.preventDefault(); }); // pas de défilement automatique du navigateur
renderer.domElement.addEventListener('auxclick', (e) => { if (e.button === 1) e.preventDefault(); });
renderer.domElement.addEventListener('pointermove', (e) => {
  const now = performance.now(); if (orbite || now - tHover < 80 || !mnt) return; tHover = now;
  const v = viser(e.clientX, e.clientY), hit = v && v.mtm;
  const el = $('#s3-info');
  if (!hit) { el.hidden = true; return; }
  const s = hauteur('mnt', ...hit), rc = hauteur('roc', ...hit);
  el.hidden = false;
  el.innerHTML = `<b>${PJ.nom || 'MTM'}</b> ${nf0.format(hit[0])} E · ${nf0.format(hit[1])} N<br>Surface : <b>${Number.isNaN(s) ? '—' : nf1.format(s) + ' m'}</b><br>` +
    (Number.isNaN(rc) ? '<span class="muted">Hors du modèle du roc</span>' : `Toit du roc : <b>${nf1.format(rc)} m</b><br>Épaisseur des sédiments : <b>${nf1.format(Math.max(s - rc, 0))} m</b>`);
});
renderer.domElement.addEventListener('pointerleave', () => { $('#s3-info').hidden = true; });


/* ---------- Outil « Tracer une coupe » (profil surface / sédiments / roc) ---------- */
const trace = { actif: false, pts: [], down: null };
const matTrace = new THREE.LineBasicMaterial({ color: '#f23500', depthTest: false, transparent: true });
const ligneTrace = new THREE.Line(new THREE.BufferGeometry(), matTrace); ligneTrace.renderOrder = 9; scene.add(ligneTrace);
const sommetsTrace = new THREE.Group(); scene.add(sommetsTrace);
const rideauTrace = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide }));
terrain.add(rideauTrace);
const curseurTrace = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), new THREE.MeshBasicMaterial({ color: '#f23500', depthTest: false }));
curseurTrace.renderOrder = 11; curseurTrace.visible = false; scene.add(curseurTrace);
const hauteurVue = (x, y) => { const h = hauteur(etat.surface ? 'mnt' : 'roc', x, y); return (Number.isNaN(h) ? 0 : h) * etat.ex + (etat.surface ? etat.decol * etat.ex : 0) + 4; };
function majLigneTrace(apercu) {
  const pts = apercu ? trace.pts.concat([apercu]) : trace.pts, P = [];
  for (let k = 0; k < pts.length - 1; k++) {
    const [x0, y0] = pts[k], [x1, y1] = pts[k + 1], n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / pix));
    for (let i = 0; i <= n; i++) { const x = x0 + (x1 - x0) * i / n, y = y0 + (y1 - y0) * i / n; P.push(sx(x), hauteurVue(x, y), sz(y)); }
  }
  ligneTrace.geometry.dispose(); ligneTrace.geometry = new THREE.BufferGeometry();
  ligneTrace.geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3));
  while (sommetsTrace.children.length) sommetsTrace.remove(sommetsTrace.children[0]);
  const r = camera.position.distanceTo(controls.target) * 0.005;
  trace.pts.forEach(([x, y]) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 14, 10), new THREE.MeshBasicMaterial({ color: '#ffffff', depthTest: false })); m.renderOrder = 10; m.position.set(sx(x), hauteurVue(x, y), sz(y)); sommetsTrace.add(m); });
}
function rideauLe(pts) {
  const ech = [];
  for (let k = 0; k < pts.length - 1; k++) {
    const [x0, y0] = pts[k], [x1, y1] = pts[k + 1], n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / (pix / 2)));
    for (let i = (k ? 1 : 0); i <= n; i++) {
      const x = x0 + (x1 - x0) * i / n, y = y0 + (y1 - y0) * i / n, s = hauteur('mnt', x, y), r = hauteur('roc', x, y);
      ech.push(Number.isNaN(s + r) ? null : [sx(x), sz(y), s, r]);
    }
  }
  poserRideau(rideauTrace, ech);
}
function demarrerTrace() {
  if (trace.actif) { annulerTrace(); return; }
  trace.actif = true; trace.pts = []; majLigneTrace(); cacherRideau(rideauTrace); window.Coupe && window.Coupe.fermer();
  renderer.domElement.style.cursor = 'crosshair'; document.querySelectorAll('.btn-coupe').forEach((b) => { b.classList.add('on'); b.textContent = 'Tracé en cours…'; });
  window.Coupe.aideTrace(true, terminerTrace, annulerTrace);
}
function finModeTrace() { trace.actif = false; renderer.domElement.style.cursor = ''; document.querySelectorAll('.btn-coupe').forEach((b) => { b.classList.remove('on'); b.textContent = 'Tracer une coupe'; }); window.Coupe.aideTrace(false); }
function annulerTrace() { finModeTrace(); trace.pts = []; majLigneTrace(); cacherRideau(rideauTrace); curseurTrace.visible = false; }
async function terminerTrace() {
  while (trace.pts.length > 2) { const a = trace.pts[trace.pts.length - 1], b = trace.pts[trace.pts.length - 2]; if (Math.hypot(a[0] - b[0], a[1] - b[1]) < 15) trace.pts.pop(); else break; }
  if (trace.pts.length < 2) { annulerTrace(); return; }
  finModeTrace(); majLigneTrace(); rideauLe(trace.pts);
  const P = await window.Coupe.profilHR(trace.pts, 10);
  P.forages = forgesPresDe(trace.pts);
  window.Coupe.ouvrir(P, {
    onSurvol: (h) => { if (!h) { curseurTrace.visible = false; return; } curseurTrace.position.set(sx(h.x), hauteurVue(h.x, h.y), sz(h.y)); curseurTrace.scale.setScalar(camera.position.distanceTo(curseurTrace.position) * 0.008); curseurTrace.visible = true; },
    onFermer: () => { trace.pts = []; majLigneTrace(); cacherRideau(rideauTrace); curseurTrace.visible = false; },
  });
}
renderer.domElement.addEventListener('pointerdown', (e) => { if (trace.actif && e.button === 0) trace.down = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener('pointerup', (e) => {
  if (!trace.actif || e.button !== 0 || !trace.down) return;
  const moved = Math.hypot(e.clientX - trace.down[0], e.clientY - trace.down[1]); trace.down = null;
  if (moved > 5) return;                                    // c'était un déplacement de la vue
  const h = viser(e.clientX, e.clientY); if (!h) return;
  trace.pts.push(h.mtm); majLigneTrace();
});
renderer.domElement.addEventListener('pointermove', (e) => {
  if (!trace.actif || !trace.pts.length || orbite) return;
  const h = viser(e.clientX, e.clientY); if (h) majLigneTrace(h.mtm);
});
renderer.domElement.addEventListener('dblclick', (e) => { if (trace.actif) { e.preventDefault(); terminerTrace(); } });
addEventListener('keydown', (e) => {
  if (!trace.actif) return;
  if (e.key === 'Enter') terminerTrace(); else if (e.key === 'Escape') annulerTrace(); else if (e.key === 'Backspace') { trace.pts.pop(); majLigneTrace(); }
});


function lier0(sel, ev, f) { const el = document.querySelector(sel); if (el) el.addEventListener(ev, f); }
/* ---------- Forages en 3D : cylindres sous la surface, colorés selon la légende CGC (data/3d/forages_3d.json) ---------- */
const FOR = { d: null, F: [], meshes: [], on: {}, r: 120, coupe: true, dist: 300 };
const forGrp = new THREE.Group(); terrain.add(forGrp);
const geoCyl = new THREE.CylinderGeometry(1, 1, 1, 10, 1).translate(0, -0.5, 0);        // du haut (y = 0) au bas (y = -1)
const matFor = new THREE.MeshLambertMaterial({ clippingPlanes: planes });
const BAS = new THREE.Vector3(0, -1, 0);
const DEF_ON = { paces_consultants: true, paces_mrn: true, shilts_cgc: true, sigeom: true, sih: false, these_theses: true, these_hydro: true, these_mtq: true, usa: false };
function dirForage(f) {                                          // direction du trou (repère de la scène : X est, Y haut, Z sud)
  if (f.az == null || f.pl == null) return BAS;
  const a = f.az * Math.PI / 180, p = f.pl * Math.PI / 180;
  return new THREE.Vector3(Math.sin(a) * Math.cos(p), -Math.sin(p), -Math.cos(a) * Math.cos(p)).normalize();
}
async function chargerForages() {
  const r = await fetch(BASE + 'forages_3d.json?v=' + V).catch(() => null);
  if (!r || !r.ok) { $('#for-sources').innerHTML = '<p class="note">Forages non disponibles.</p>'; return; }
  const d = await r.json(); FOR.d = d;
  d.cols = d.codes.map((c) => new THREE.Color(c[1]));
  FOR.F = [];
  for (const f of d.f) {
    const [x, y] = mtm8(f[1], f[2]), z = echant(mnt, x, y);
    if (!Number.isFinite(z)) continue;
    FOR.F.push({ s: f[0], x, y, z, prof: f[3], az: f[4], pl: f[5], ref: f[6], segs: f[7] });
  }
  d.sources.forEach((s) => { FOR.on[s.id] = DEF_ON[s.id] !== false; });
  construireForages(); uiForages();
}
function construireForages() {
  for (const m of FOR.meshes) { forGrp.remove(m); m.dispose(); }
  FOR.meshes = [];
  const d = FOR.d, M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), sc = new THREE.Vector3();
  d.sources.forEach((s, si) => {
    const liste = FOR.F.filter((f) => f.s === si); let n = 0; liste.forEach((f) => { n += f.segs.length / 3; });
    if (!n) return;
    const mesh = new THREE.InstancedMesh(geoCyl, matFor, n), ids = new Int32Array(n * 2); let k = 0;
    liste.forEach((f) => {
      const dir = dirForage(f); q.setFromUnitVectors(BAS, dir);
      const fi = FOR.F.indexOf(f);
      for (let j = 0; j < f.segs.length; j += 3) {
        const a = f.segs[j], b = f.segs[j + 1];
        p.set(sx(f.x) + dir.x * a, f.z + dir.y * a, sz(f.y) + dir.z * a); sc.set(FOR.r / 2, Math.max(b - a, 0.3), FOR.r / 2);
        mesh.setMatrixAt(k, M4.compose(p, q, sc)); mesh.setColorAt(k, d.cols[f.segs[j + 2]]); ids[k * 2] = fi; ids[k * 2 + 1] = j / 3; k++;
      }
    });
    mesh.instanceMatrix.needsUpdate = true; mesh.instanceColor.needsUpdate = true; mesh.computeBoundingSphere();
    mesh.userData = { src: s.id, ids }; mesh.visible = !!FOR.on[s.id]; mesh.frustumCulled = false;
    forGrp.add(mesh); FOR.meshes.push(mesh);
  });
}
function uiForages() {
  const d = FOR.d, nf = new Intl.NumberFormat('fr-CA');
  $('#for-sources').innerHTML = d.sources.map((s) => `<label class="fsrc3"><input type="checkbox" data-s="${s.id}" ${FOR.on[s.id] ? 'checked' : ''}><i style="background:${s.couleur}"></i>${s.nom}<small>${nf.format(s.n)}</small></label>`).join('');
  $('#for-sources').querySelectorAll('input').forEach((el) => el.addEventListener('change', () => {
    FOR.on[el.dataset.s] = el.checked; FOR.meshes.forEach((m) => { if (m.userData.src === el.dataset.s) m.visible = el.checked; });
  }));
  const vus = new Map(); for (const c of d.codes) if (c[0] !== '?' && c[0] !== 'Vd') { const cle = c[3] || c[2]; if (!vus.has(cle)) vus.set(cle, c); }
  $('#for-leg').innerHTML = [...vus.values()].map((c) => `<span><i style="background:${c[1]}"></i>${c[3] ? '<b>' + c[3] + '</b>&nbsp;' : ''}${c[3] === 'R' ? 'Roc' : c[2]}</span>`).join('');
}
function profForage(f, k) { const s = f.segs; return [s[k * 3], s[k * 3 + 1], FOR.d.codes[s[k * 3 + 2]]]; }
function ficheForage3d(fi, si) {
  const f = FOR.F[fi], s = FOR.d.sources[f.s], el = $('#for-pop'), n = f.segs.length / 3, sin = f.pl != null ? Math.sin(f.pl * Math.PI / 180) : 1;
  let rows = '';
  for (let k = 0; k < n; k++) {
    const [a, b, c] = profForage(f, k);
    rows += `<tr${k === si ? ' style="background:#fff3e8"' : ''}><td style="white-space:nowrap"><i style="background:${c[1]}"></i>${nf1.format(a)}–${nf1.format(b)} m</td><td><b>${c[2]}</b>${c[3] ? ' <span style="color:#5b7279">(' + c[3] + ')</span>' : ''}</td></tr>`;
  }
  el.innerHTML = `<div class="h"><b>${f.ref || 'Forage'}</b><small>${s.nom}</small><button type="button" aria-label="Fermer">✕</button></div>
    <table>${rows}</table><table style="margin-top:0">
    <tr><td>Altitude du collet (MNT)</td><td><b>${nf1.format(f.z)} m</b></td></tr>
    <tr><td>Longueur décrite</td><td><b>${nf1.format(f.prof)} m</b></td></tr>
    ${f.az != null ? `<tr><td>Azimut / plongée</td><td><b>${nf0.format(f.az)}° / ${nf0.format(f.pl)}°</b></td></tr><tr><td>Profondeur verticale du fond</td><td><b>${nf1.format(f.prof * sin)} m</b></td></tr>` : ''}
    <tr><td>Roc (toit du modèle)</td><td><b>${Number.isNaN(hauteur('roc', f.x, f.y)) ? '—' : nf1.format(hauteur('roc', f.x, f.y)) + ' m'}</b></td></tr></table>
    <p class="note" style="margin:4px 10px 10px">Profondeurs le long du trou. La fiche complète et les sources sont dans l'atlas 2D (onglet Forages).</p>`;
  el.hidden = false; el.querySelector('button').onclick = () => { el.hidden = true; };
}
const rayFor = new THREE.Raycaster();
let downFor = null;
renderer.domElement.addEventListener('pointerdown', (e) => { if (e.button === 0) downFor = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener('pointerup', (e) => {
  if (e.button !== 0 || !downFor || trace.actif || !FOR.meshes.length) return;
  const moved = Math.hypot(e.clientX - downFor[0], e.clientY - downFor[1]); downFor = null; if (moved > 5) return;
  const r = renderer.domElement.getBoundingClientRect(); ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  rayFor.setFromCamera(ndc, camera);
  const vis = FOR.meshes.filter((m) => m.visible); if (!vis.length) return;
  const h = rayFor.intersectObjects(vis, false)[0]; if (!h) return;
  const ids = h.object.userData.ids; ficheForage3d(ids[h.instanceId * 2], ids[h.instanceId * 2 + 1]);
});
// Forages à proximité d'une ligne de coupe (pour coupe.js)
function forgesPresDe(pts) {
  if (!FOR.d || !FOR.coupe) return null;
  const segL = []; let D = 0;
  for (let k = 0; k < pts.length - 1; k++) { const [x0, y0] = pts[k], [x1, y1] = pts[k + 1], L = Math.hypot(x1 - x0, y1 - y0); segL.push([x0, y0, x1, y1, L, D]); D += L; }
  const out = [];
  for (const f of FOR.F) {
    if (!FOR.on[FOR.d.sources[f.s].id]) continue;
    let best = null;
    for (const [x0, y0, x1, y1, L, D0] of segL) {
      if (!L) continue;
      const t = Math.max(0, Math.min(1, ((f.x - x0) * (x1 - x0) + (f.y - y0) * (y1 - y0)) / (L * L)));
      const dd = Math.hypot(f.x - (x0 + t * (x1 - x0)), f.y - (y0 + t * (y1 - y0)));
      if (!best || dd < best.dist) best = { dist: dd, d: D0 + t * L };
    }
    if (!best || best.dist > FOR.dist) continue;
    const sin = f.pl != null ? Math.sin(f.pl * Math.PI / 180) : 1, s = FOR.d.sources[f.s], segs = [];
    for (let k = 0; k < f.segs.length / 3; k++) { const [a, b, c] = profForage(f, k); segs.push({ a: a * sin, b: b * sin, col: c[1], lib: c[2], u: c[3] }); }
    out.push({ d: best.d, dist: best.dist, z: hauteur('mnt', f.x, f.y) || f.z, ref: f.ref, src: s.nom, couleur: s.couleur, segs });
  }
  out.sort((a, b) => a.dist - b.dist);
  return { liste: out.slice(0, 600), dist: FOR.dist };
}
lier0('#for-r', 'input', (e) => { FOR.r = +e.target.value; $('#for-r-val').textContent = FOR.r + ' m'; clearTimeout(FOR.tr); FOR.tr = setTimeout(() => FOR.d && construireForages(), 120); });
lier0('#for-dist', 'input', (e) => { FOR.dist = +e.target.value; $('#for-dist-val').textContent = FOR.dist + ' m'; });
lier0('#for-coupe', 'change', (e) => { FOR.coupe = e.target.checked; });
lier0('#for-voir', 'click', () => { etat.opac = 0.35; $('#op').value = 35; appliquer(); });
lier0('#btn-coupe2', 'click', () => demarrerTrace());
document.querySelectorAll('.tabs3 button').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('.tabs3 button').forEach((x) => x.classList.toggle('on', x === b));
  $('#t-modele').hidden = b.dataset.t !== 't-modele'; $('#t-forages').hidden = b.dataset.t !== 't-forages';
}));


/* ---------- Boutons rapides : enlever la surface / enlever les sédiments (réversibles) ---------- */
const TXT = { surf: ['Enlever la surface', 'Remettre la surface'], sed: ['Enlever les sédiments', 'Remettre les sédiments'] };
let rapide = null;                                               // { quoi, avant: {...} }
function etatBouton(id, quoi, on) { const b = $(id); b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); b.textContent = TXT[quoi][on ? 1 : 0]; }
function restaurerRapide() {
  if (!rapide) return;
  const a = rapide.avant;
  etat.surface = a.surface; etat.roc = a.roc; etat.bati = a.bati; etat.mode = a.mode;
  $('#chk-surf').checked = a.surface; $('#chk-roc').checked = a.roc; $('#chk-bati').checked = a.bati; $('#mode').value = a.mode;
  if (a.g3d) { etat.g3d = true; $('#chk-g3d').checked = true; }
  etatBouton('#btn-surf', 'surf', false); etatBouton('#btn-sed', 'sed', false); rapide = null;
}
function basculerRapide(quoi) {
  const deja = rapide && rapide.quoi === quoi;
  restaurerRapide();
  if (!deja) {
    rapide = { quoi, avant: { surface: etat.surface, roc: etat.roc, bati: etat.bati, mode: etat.mode, g3d: !!etat.g3d } };
    etat.g3d = false; $('#chk-g3d').checked = false;
    etat.bati = false; $('#chk-bati').checked = false; etat.roc = true; $('#chk-roc').checked = true;
    if (quoi === 'surf') { etat.surface = true; etat.mode = 'epaisseur'; $('#chk-surf').checked = true; $('#mode').value = 'epaisseur'; }
    else { etat.surface = false; $('#chk-surf').checked = false; }
    etatBouton(quoi === 'surf' ? '#btn-surf' : '#btn-sed', quoi, true);
  }
  appliquer();
  if (etat.bati) { dernierCentre = null; majBatiments(); }
}
/* ---------- Interface ---------- */
const lier = (sel, ev, f) => $(sel).addEventListener(ev, f);
lier('#ex', 'input', (e) => { const old = etat.ex; etat.ex = +e.target.value; controls.target.y *= etat.ex / old; appliquer(); });
lier('#mode', 'change', (e) => { etat.mode = e.target.value; appliquer(); });
lier('#chk-surf', 'change', (e) => { etat.surface = e.target.checked; if (rapide && rapide.quoi === 'sed' && etat.surface) { rapide = null; etatBouton('#btn-sed', 'sed', false); } appliquer(); });
lier('#chk-g3d', 'change', (e) => activerGoogle(e.target.checked));
lier('#chk-topo', 'change', (e) => { etat.topo = e.target.checked; });
lier('#chk-bati', 'change', (e) => { etat.bati = e.target.checked; appliquer(); if (etat.bati) { dernierCentre = null; majBatiments(); } });
lier('#chk-roc', 'change', (e) => { etat.roc = e.target.checked; appliquer(); });
lier('#op', 'input', (e) => { etat.opac = +e.target.value / 100; appliquer(); });
lier('#de', 'input', (e) => { etat.decol = +e.target.value; appliquer(); });
lier('#slice', 'change', (e) => choisirSlice(e.target.value));
lier('#sl-rot', 'input', (e) => { slice.az = +e.target.value; majSliceUI(); majCoupeBientot(); });
lier('#sl-off', 'input', (e) => { slice.off = +e.target.value; majSliceUI(); majCoupeBientot(); });
lier('#sl-ep', 'input', (e) => { slice.ep = +e.target.value; majSliceUI(); majCoupeBientot(); });
lier('#sl-inv', 'change', (e) => { slice.inv = e.target.checked; majCoupe(); });
lier('#sl-h', 'input', (e) => { slice.h = +e.target.value; majSliceUI(); majCoupeBientot(); });
lier('#sl-ici', 'click', () => { placerSliceVue(slice.az); majSliceUI(); majCoupe(); });
lier('#reset', 'click', vueInitiale);
lier('#collapse3', 'click', () => document.body.classList.toggle('s3-repli'));
lier('#btn-coupe', 'click', demarrerTrace);
lier('#btn-sed', 'click', () => basculerRapide('sed'));
lier('#btn-surf', 'click', () => basculerRapide('surf'));
controls.addEventListener('end', () => majBatiments());
window.scene3d = { camera, controls, etat, appliquer, mtm8, sx, sz, slice, choisirSlice, FOR, forgesPresDe, ficheForage3d };

resize();
renderer.setAnimationLoop(() => { controls.update(); majLOD(); if (performance.now() - tPatch > 1500) { tPatch = performance.now(); majPatch(); } if (g3d && etat.g3d) { camera.updateMatrixWorld(); g3d.tiles.setResolutionFromRenderer(camera, renderer); g3d.tiles.update(); } renderer.render(scene, camera); majToponymes(); });
lireCle();
charger().catch((e) => { console.error(e); status('Impossible de charger les données 3D.'); });
