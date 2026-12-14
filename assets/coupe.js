/* PACES Estrie-Beauce (gabarit PACES CMM) — Outil « Coupe géologique » : on trace une ligne, on obtient la coupe surface / sédiments / roc.
   Utilisé par l'atlas 2D (MapLibre) et par la page 3D. Données : data/3d (grilles Int16, projection MTM définie dans assets/config.js ou data/3d/meta.json). */
(function () {
  const BASE = 'data/3d/';
  const V = window.ATLAS_V || '1';
  const nf0 = new Intl.NumberFormat('fr-CA', { maximumFractionDigits: 0 });
  const nf1 = new Intl.NumberFormat('fr-CA', { maximumFractionDigits: 1, minimumFractionDigits: 1 });
  const nf2 = new Intl.NumberFormat('fr-CA', { maximumFractionDigits: 2, minimumFractionDigits: 1 });
  const C = { sed: '#f4c14f', sedTrait: '#b8860b', roc: '#c9b49c', rocTrait: '#7a5c45', surf: '#12323c', vide: '#eef2f3' };

  /* ---------- Projection MTM (fuseau dans assets/config.js ; data/3d/meta.json « proj » a priorité) ---------- */
  const PJ = (window.ATLAS_CONFIG && window.ATLAS_CONFIG.projection) || { lon0: -70.5, k0: 0.9999, x0: 304800 };
  const A = 6378137.0, F = 1 / 298.257222101, E2 = F * (2 - F), EP2 = E2 / (1 - E2);
  let K0 = PJ.k0 || 0.9999, LON0 = PJ.lon0 * Math.PI / 180, FE = PJ.x0 || 304800.0;
  const fixerProjection = (p) => { if (!p) return; if (p.lon0 != null) LON0 = p.lon0 * Math.PI / 180; if (p.k0) K0 = p.k0; if (p.x0) FE = p.x0; };
  function mtm8(lon, lat) {
    const phi = lat * Math.PI / 180, lam = lon * Math.PI / 180, s = Math.sin(phi), c = Math.cos(phi);
    const N = A / Math.sqrt(1 - E2 * s * s), T = Math.tan(phi) ** 2, Cc = EP2 * c * c, Aa = (lam - LON0) * c;
    const M = A * ((1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256) * phi - (3 * E2 / 8 + 3 * E2 ** 2 / 32 + 45 * E2 ** 3 / 1024) * Math.sin(2 * phi)
      + (15 * E2 ** 2 / 256 + 45 * E2 ** 3 / 1024) * Math.sin(4 * phi) - (35 * E2 ** 3 / 3072) * Math.sin(6 * phi));
    return [FE + K0 * N * (Aa + (1 - T + Cc) * Aa ** 3 / 6 + (5 - 18 * T + T * T + 72 * Cc - 58 * EP2) * Aa ** 5 / 120),
      K0 * (M + N * Math.tan(phi) * (Aa * Aa / 2 + (5 - T + 9 * Cc + 4 * Cc * Cc) * Aa ** 4 / 24 + (61 - 58 * T + T * T + 600 * Cc - 330 * EP2) * Aa ** 6 / 720))];
  }

  /* ---------- Grilles ---------- */
  let G = null, chargement = null;
  function grilles() {
    if (G) return Promise.resolve(G);
    if (chargement) return chargement;
    chargement = (async () => {
      const M = await fetch(BASE + 'meta.json?v=' + V).then((r) => { if (!r.ok) throw new Error('meta.json absent'); return r.json(); });
      M.mtm8 = M.mtm8 || M.bornes; fixerProjection(M.proj);
      const lire = async (f) => {
        const q = new Int16Array(await fetch(BASE + f + '?v=' + V).then((r) => r.arrayBuffer())), o = new Float32Array(q.length);
        for (let k = 0; k < q.length; k++) o[k] = q[k] === M.nodata ? NaN : q[k] * M.echelle; return o;
      };
      const [mnt, roc] = await Promise.all([lire('mnt_40m.i16'), lire('roc_40m.i16')]);
      G = { M, mnt, roc, X0: M.mtm8[0], Y1: M.mtm8[3], pix: M.pixel, nx: M.nx, ny: M.ny };
      return G;
    })();
    return chargement;
  }
  function echant(g, x, y) {
    const { X0, Y1, pix, nx, ny } = G;
    const fi = (x - X0) / pix - 0.5, fj = (Y1 - y) / pix - 0.5, i = Math.floor(fi), j = Math.floor(fj);
    if (i < 0 || j < 0 || i >= nx - 1 || j >= ny - 1) return NaN;
    const ti = fi - i, tj = fj - j, k = j * nx + i, a = g[k], b = g[k + 1], c = g[k + nx], d = g[k + nx + 1];
    if (Number.isNaN(a + b + c + d)) return g[(tj < 0.5 ? j : j + 1) * nx + (ti < 0.5 ? i : i + 1)];
    return (a * (1 - ti) + b * ti) * (1 - tj) + (c * (1 - ti) + d * ti) * tj;
  }


  /* ---------- Tuiles 10 m (MNT + roc), chargées à la demande ---------- */
  const T10URL = ((window.ATLAS_CONFIG && window.ATLAS_CONFIG.tuiles3d) || '') + 't10/';
  let I10p = null, I10 = null; const t10p = new Map(), t10 = new Map();
  function index10() {
    if (!I10p) I10p = fetch(BASE + 't10_index.json?v=' + V).then((r) => r.json()).then((j) => { j.noms = new Set(j.tuiles.map((t) => t.n)); I10 = j; return j; }).catch(() => null);
    return I10p;
  }
  const nomT = (tj, ti) => String(tj).padStart(2, '0') + '_' + String(ti).padStart(2, '0');
  function tuileDe(x, y) {                                     // -> [nom, li, lj] (coordonnées locales dans la tuile)
    if (!I10) return null;
    const fi = (x - I10.x0) / I10.pixel - 0.5, fj = (I10.y1 - y) / I10.pixel - 0.5, T = I10.taille;
    if (fi < 0 || fj < 0) return null;
    let ti = Math.floor(fi / T), tj = Math.floor(fj / T);
    const n = nomT(tj, ti); if (!I10.noms.has(n)) return null;
    return [n, fi - ti * T, fj - tj * T];
  }
  function tuile10(n) {
    if (!t10p.has(n)) t10p.set(n, fetch(T10URL + n + '.i16').then((r) => r.ok ? r.arrayBuffer() : null).then((b) => {
      if (!b) return null; const q = new Int16Array(b), N = 257 * 257, m = new Float32Array(N), r = new Float32Array(N);
      for (let k = 0; k < N; k++) { m[k] = q[k] === -32768 ? NaN : q[k] * 0.1; r[k] = q[N + k] === -32768 ? NaN : q[N + k] * 0.1; }
      const d = { m, r }; t10.set(n, d); return d;
    }).catch(() => null));
    return t10p.get(n);
  }
  function ech10(w, x, y) {                                    // undefined = tuile non chargée ; NaN = pas de donnée
    const t = tuileDe(x, y); if (!t) return undefined;
    const d = t10.get(t[0]); if (!d) return undefined;
    const g = w === 'r' ? d.r : d.m, i = Math.min(Math.floor(t[1]), 255), j = Math.min(Math.floor(t[2]), 255), ti = t[1] - i, tj = t[2] - j, k = j * 257 + i;
    const a = g[k], b = g[k + 1], c = g[k + 257], e = g[k + 258];
    if (Number.isNaN(a + b + c + e)) return g[(tj < 0.5 ? j : j + 1) * 257 + (ti < 0.5 ? i : i + 1)];
    return (a * (1 - ti) + b * ti) * (1 - tj) + (c * (1 - ti) + e * ti) * tj;
  }
  async function profilHR(pts, pas) {                          // profil à 10 m : charge les tuiles traversées
    await grilles(); await index10();
    if (I10) {
      const noms = new Set();
      for (let k = 0; k < pts.length - 1; k++) { const [x0, y0] = pts[k], [x1, y1] = pts[k + 1], n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 200) + 1;
        for (let i = 0; i <= n; i++) { const t = tuileDe(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n); if (t) noms.add(t[0]); } }
      await Promise.all([...noms].map(tuile10));
    }
    return profil(pts, pas || 10);
  }

  /* ---------- Profil : points [x, y] en MTM8 (+ lon/lat facultatifs) ---------- */
  function profil(pts, pas) {
    pas = pas || 20;
    const out = { d: [], x: [], y: [], s: [], r: [], sommets: [0] };
    let D = 0;
    for (let k = 0; k < pts.length - 1; k++) {
      const [x0, y0] = pts[k], [x1, y1] = pts[k + 1], L = Math.hypot(x1 - x0, y1 - y0), n = Math.max(1, Math.ceil(L / pas));
      for (let i = (k === 0 ? 0 : 1); i <= n; i++) {
        const t = i / n, x = x0 + (x1 - x0) * t, y = y0 + (y1 - y0) * t;
        out.d.push(D + L * t); out.x.push(x); out.y.push(y);
        const s10 = ech10('m', x, y), r10 = ech10('r', x, y);
        const s = s10 === undefined ? echant(G.mnt, x, y) : s10, r = r10 === undefined ? echant(G.roc, x, y) : r10;
        out.s.push(s); out.r.push(Number.isNaN(r) || Number.isNaN(s) ? NaN : Math.min(r, s));
      }
      D += L; out.sommets.push(D);
    }
    out.L = D;
    return out;
  }

  /* ---------- Panneau ---------- */
  let panneau, cv, ctx, infoEl, legEl, P = null, opts = {}, survol = -1;
  const css = `
  .coupe-panel{position:fixed;left:var(--coupe-left,14px);right:14px;bottom:14px;height:var(--coupe-h,300px);background:#fff;border-radius:16px;
    box-shadow:0 14px 34px rgba(0,40,52,.22),0 2px 6px rgba(0,40,52,.1);z-index:30;display:flex;flex-direction:column;font-family:Inter,system-ui,sans-serif;color:#12323c;overflow:hidden}
  .coupe-panel[hidden]{display:none}
  .coupe-top{display:flex;align-items:center;gap:10px;padding:8px 12px 6px 16px;border-bottom:1px solid #e2e9eb}
  .coupe-top h3{margin:0;font-size:14px;font-weight:800;letter-spacing:-.01em}
  .coupe-top .stat{font-size:12px;color:#5b7279}
  .coupe-top .sp{flex:1}
  .coupe-top button{border:0;background:#e6eff1;color:#004558;font-weight:700;font-size:12px;padding:5px 10px;border-radius:8px;cursor:pointer}
  .coupe-top button:hover{background:#d6e6e9}
  .coupe-top .x{background:none;font-size:18px;padding:2px 6px;color:#5b7279}
  .coupe-main{flex:1;display:flex;min-height:0}
  .coupe-main canvas{flex:1;min-width:0;display:block;cursor:crosshair}
  .coupe-leg{width:190px;border-left:1px solid #e2e9eb;padding:8px 12px;overflow:auto;font-size:12px}
  .coupe-leg h4{margin:0 0 6px;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#5b7279}
  .coupe-leg div{display:flex;align-items:center;gap:7px;margin:3px 0;line-height:1.25}
  .coupe-leg i{width:16px;height:12px;border-radius:3px;flex:none;border:1px solid rgba(0,0,0,.15)}
  .coupe-info{position:absolute;pointer-events:none;background:rgba(18,50,60,.94);color:#fff;font-size:12px;line-height:1.5;padding:6px 10px;border-radius:8px;white-space:nowrap}
  .coupe-aide{position:fixed;left:50%;transform:translateX(-50%);top:74px;z-index:31;background:#12323c;color:#fff;font:600 13px Inter,system-ui,sans-serif;padding:8px 14px;border-radius:20px;box-shadow:0 6px 18px rgba(0,0,0,.25)}
  .coupe-aide[hidden]{display:none}
  .coupe-aide button{margin-left:10px;border:0;border-radius:12px;padding:3px 10px;font:700 12px Inter,sans-serif;cursor:pointer;background:#f23500;color:#fff}
  .coupe-aide button.sec{background:rgba(255,255,255,.18)}
  @media(max-width:760px){.coupe-leg{display:none}.coupe-panel{left:8px;right:8px}}`;
  function construire() {
    if (panneau) return;
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    panneau = document.createElement('section'); panneau.className = 'coupe-panel'; panneau.hidden = true;
    panneau.innerHTML = `<div class="coupe-top"><h3>Coupe géologique</h3><span class="stat" id="coupe-stat"></span><span class="sp"></span>
      <button id="coupe-png">Image PNG</button><button id="coupe-csv">CSV</button><button class="x" id="coupe-x" title="Fermer">✕</button></div>
      <div class="coupe-main"><canvas></canvas><div class="coupe-leg"></div></div><div class="coupe-info" hidden></div>`;
    document.body.appendChild(panneau);
    cv = panneau.querySelector('canvas'); ctx = cv.getContext('2d'); infoEl = panneau.querySelector('.coupe-info'); legEl = panneau.querySelector('.coupe-leg');
    panneau.querySelector('#coupe-x').onclick = () => { fermer(); opts.onFermer && opts.onFermer(); };
    panneau.querySelector('#coupe-png').onclick = exporterPNG;
    panneau.querySelector('#coupe-csv').onclick = exporterCSV;
    cv.addEventListener('mousemove', (e) => { const r = cv.getBoundingClientRect(); survoler(e.clientX - r.left, e.clientY - r.top); });
    cv.addEventListener('mouseleave', () => { survol = -1; infoEl.hidden = true; dessiner(); opts.onSurvol && opts.onSurvol(null); });
    addEventListener('resize', () => { if (!panneau.hidden) dessiner(); });
  }
  let geom = null;
  function dessiner() {
    if (!P) return;
    const dpr = Math.min(devicePixelRatio || 1, 2), W = cv.clientWidth, H = cv.clientHeight;
    cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const m = { l: 58, r: 16, t: 14, b: 40 };
    const vals = P.s.concat(P.r).filter((v) => !Number.isNaN(v));
    if (!vals.length) { ctx.fillStyle = '#5b7279'; ctx.font = '14px Inter, sans-serif'; ctx.fillText('Ligne hors du territoire couvert par les données.', m.l, H / 2); return; }
    const FL = (P.forages && P.forages.liste) || [];
    FL.forEach((f) => { if (f.segs.length && Number.isFinite(f.z)) vals.push(f.z - f.segs[f.segs.length - 1].b); });
    let zmin = Math.min(...vals), zmax = Math.max(...vals);
    const rocMin = Math.min(...P.r.filter((v) => !Number.isNaN(v)).concat([zmin]));
    zmin = Math.floor((rocMin - Math.max(10, (zmax - rocMin) * 0.25)) / 5) * 5; zmax = Math.ceil((zmax + Math.max(5, (zmax - zmin) * 0.08)) / 5) * 5;
    const X = (d) => m.l + d / P.L * (W - m.l - m.r), Y = (z) => H - m.b - (z - zmin) / (zmax - zmin) * (H - m.t - m.b);
    geom = { m, X, Y, W, H, zmin, zmax };
    // fond
    ctx.fillStyle = '#f7fafb'; ctx.fillRect(m.l, m.t, W - m.l - m.r, H - m.t - m.b);
    // grille et axes
    ctx.strokeStyle = '#e2e9eb'; ctx.lineWidth = 1; ctx.fillStyle = '#5b7279'; ctx.font = '11px Inter, sans-serif';
    const pasZ = pasJoli((zmax - zmin) / 5), pasD = pasJoli(P.L / 8);
    ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    for (let z = Math.ceil(zmin / pasZ) * pasZ; z <= zmax; z += pasZ) { const y = Y(z); ctx.beginPath(); ctx.moveTo(m.l, y); ctx.lineTo(W - m.r, y); ctx.stroke(); ctx.fillText(nf0.format(z), m.l - 6, y); }
    ctx.textAlign = 'center'; ctx.textBaseline = 'top';
    for (let d = 0; d <= P.L + 1e-6; d += pasD) { const x = X(d); ctx.beginPath(); ctx.moveTo(x, m.t); ctx.lineTo(x, H - m.b); ctx.stroke(); ctx.fillText(pasD < 1000 ? nf0.format(d) + ' m' : nf2.format(d / 1000).replace(/,0+$/, '') + ' km', x, H - m.b + 5); }
    ctx.save(); ctx.translate(14, (m.t + H - m.b) / 2); ctx.rotate(-Math.PI / 2); ctx.textAlign = 'center'; ctx.fillText('Altitude (m)', 0, 0); ctx.restore();
    ctx.textAlign = 'center'; ctx.fillText('Distance le long de la coupe', (m.l + W - m.r) / 2, H - 15);
    // segments continus
    const segs = []; let cur = null;
    for (let i = 0; i < P.d.length; i++) { const ok = !Number.isNaN(P.s[i]) && !Number.isNaN(P.r[i]); if (ok) { if (!cur) segs.push(cur = []); cur.push(i); } else cur = null; }
    ctx.save(); ctx.beginPath(); ctx.rect(m.l, m.t, W - m.l - m.r, H - m.t - m.b); ctx.clip();
    for (const sg of segs) {
      // roc
      ctx.beginPath(); ctx.moveTo(X(P.d[sg[0]]), Y(zmin)); sg.forEach((i) => ctx.lineTo(X(P.d[i]), Y(P.r[i]))); ctx.lineTo(X(P.d[sg[sg.length - 1]]), Y(zmin)); ctx.closePath();
      ctx.fillStyle = C.roc; ctx.fill();
      // motif roc (croix légères)
      // sédiments
      ctx.beginPath(); sg.forEach((i, k) => k ? ctx.lineTo(X(P.d[i]), Y(P.s[i])) : ctx.moveTo(X(P.d[i]), Y(P.s[i])));
      for (let k = sg.length - 1; k >= 0; k--) ctx.lineTo(X(P.d[sg[k]]), Y(P.r[sg[k]]));
      ctx.closePath(); ctx.fillStyle = C.sed; ctx.fill();
      // toit du roc
      ctx.beginPath(); sg.forEach((i, k) => k ? ctx.lineTo(X(P.d[i]), Y(P.r[i])) : ctx.moveTo(X(P.d[i]), Y(P.r[i]))); ctx.strokeStyle = C.rocTrait; ctx.lineWidth = 1.4; ctx.stroke();
    }
    // bande de géologie de surface (unités du Quaternaire)
    if (P.unites) {
      for (let i = 0; i < P.d.length - 1; i++) {
        const u = P.unites[i]; if (!u || Number.isNaN(P.s[i]) || Number.isNaN(P.s[i + 1])) continue;
        ctx.beginPath(); ctx.moveTo(X(P.d[i]), Y(P.s[i])); ctx.lineTo(X(P.d[i + 1]), Y(P.s[i + 1])); ctx.strokeStyle = u.col; ctx.lineWidth = 7; ctx.lineCap = 'butt'; ctx.stroke();
      }
    }
    // surface
    ctx.beginPath(); let down = false;
    for (let i = 0; i < P.d.length; i++) { const s = P.s[i]; if (Number.isNaN(s)) { down = false; continue; } if (down) ctx.lineTo(X(P.d[i]), Y(s)); else { ctx.moveTo(X(P.d[i]), Y(s)); down = true; } }
    ctx.strokeStyle = C.surf; ctx.lineWidth = 1.6; ctx.stroke();
    // forages projetés sur la coupe (couleurs de la légende CGC)
    geom.for = [];
    if (FL.length) {
      const w = Math.max(5, Math.min(11, (W - m.l - m.r) / Math.max(FL.length, 1) * 0.6));
      FL.slice().reverse().forEach((f) => {
        const x = X(f.d); geom.for.push({ x, f });
        ctx.globalAlpha = Math.max(0.45, 1 - f.dist / (P.forages.dist * 1.6));
        f.segs.forEach((g) => { const y0 = Y(f.z - g.a), y1 = Y(f.z - g.b); ctx.fillStyle = g.col; ctx.fillRect(x - w / 2, y0, w, Math.max(1, y1 - y0)); });
        const yb = Y(f.z - f.segs[f.segs.length - 1].b); ctx.strokeStyle = '#12323c'; ctx.lineWidth = 0.8; ctx.strokeRect(x - w / 2, Y(f.z), w, yb - Y(f.z));
        ctx.fillStyle = f.couleur; ctx.beginPath(); ctx.arc(x, Y(f.z) - 4, 3, 0, Math.PI * 2); ctx.fill();
        ctx.globalAlpha = 1;
      });
    }
    // sommets de la ligne
    ctx.setLineDash([3, 4]); ctx.strokeStyle = 'rgba(242,53,0,.55)'; ctx.lineWidth = 1;
    P.sommets.slice(1, -1).forEach((d) => { ctx.beginPath(); ctx.moveTo(X(d), m.t); ctx.lineTo(X(d), H - m.b); ctx.stroke(); });
    ctx.setLineDash([]);
    // survol
    if (survol >= 0) { const x = X(P.d[survol]); ctx.strokeStyle = '#f23500'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(x, m.t); ctx.lineTo(x, H - m.b); ctx.stroke(); }
    ctx.restore();
    // cadre + exagération
    ctx.strokeStyle = '#b3c5c7'; ctx.strokeRect(m.l, m.t, W - m.l - m.r, H - m.t - m.b);
    const ve = (P.L / (W - m.l - m.r)) / ((zmax - zmin) / (H - m.t - m.b));
    ctx.fillStyle = '#5b7279'; ctx.textAlign = 'right'; ctx.textBaseline = 'top'; ctx.font = '11px Inter, sans-serif';
    ctx.fillText('Exagération verticale ≈ ×' + nf0.format(ve), W - m.r - 6, m.t + 5);
    // extrémités
    ctx.textAlign = 'left'; ctx.fillStyle = '#f23500'; ctx.font = '700 12px Inter, sans-serif'; ctx.fillText('A', m.l + 5, m.t + 4); ctx.textAlign = 'right'; ctx.fillText("A'", W - m.r - 6, m.t + 20);
  }
  function pasJoli(v) { const p = 10 ** Math.floor(Math.log10(v)), n = v / p; return (n < 1.5 ? 1 : n < 3.5 ? 2 : n < 7.5 ? 5 : 10) * p; }
  function survoler(px, py) {
    if (!P || !geom) return;
    const { m, W } = geom; const d = (px - m.l) / (W - m.l - m.r) * P.L;
    if (d < 0 || d > P.L) { survol = -1; infoEl.hidden = true; dessiner(); return; }
    const pf = geom.for && geom.for.reduce((b, o) => (Math.abs(o.x - px) < 7 && (!b || Math.abs(o.x - px) < Math.abs(b.x - px)) ? o : b), null);
    if (pf) {
      const f = pf.f, zf = geom.zmax - (py - geom.m.t) / (geom.H - geom.m.t - geom.m.b) * (geom.zmax - geom.zmin), pr0 = f.z - zf;
      const g = f.segs.find((x) => pr0 >= x.a && pr0 <= x.b);
      infoEl.innerHTML = `<b>${f.ref || 'Forage'}</b> · ${f.src}<br>À ${nf0.format(f.dist)} m de la ligne · collet ${nf1.format(f.z)} m<br>` +
        f.segs.map((x) => `<span style="display:inline-block;width:10px;height:10px;background:${x.col};margin-right:5px;border:1px solid #fff"></span>${nf1.format(x.a)}–${nf1.format(x.b)} m : ${x.lib}${x.u ? ' (' + x.u + ')' : ''}${x === g ? ' ◀' : ''}`).join('<br>');
      infoEl.hidden = false; survol = -1; dessiner();
      const pr = panneau.getBoundingClientRect(), cr = cv.getBoundingClientRect();
      let left = cr.left - pr.left + px + 14; if (left + 260 > pr.width - 200) left = cr.left - pr.left + px - 280;
      infoEl.style.left = left + 'px'; infoEl.style.top = (cr.top - pr.top + 10) + 'px'; return;
    }
    let i = 0; while (i < P.d.length - 1 && P.d[i] < d) i++;
    survol = i; dessiner();
    const s = P.s[i], r = P.r[i], u = P.unites && P.unites[i];
    infoEl.innerHTML = `Distance : <b>${P.d[i] < 1000 ? nf0.format(P.d[i]) + ' m' : nf2.format(P.d[i] / 1000) + ' km'}</b><br>Surface : <b>${Number.isNaN(s) ? '—' : nf1.format(s) + ' m'}</b><br>` +
      (Number.isNaN(r) ? '<i>Hors du modèle du roc</i>' : `Toit du roc : <b>${nf1.format(r)} m</b><br>Sédiments : <b>${nf1.format(Math.max(s - r, 0))} m</b>`) +
      (u ? `<br>Unité en surface : <b>${u.code}</b>` : '');
    infoEl.hidden = false;
    const pr = panneau.getBoundingClientRect(), cr = cv.getBoundingClientRect();
    let left = cr.left - pr.left + px + 14; if (left + 220 > pr.width - 200) left = cr.left - pr.left + px - 200;
    infoEl.style.left = left + 'px'; infoEl.style.top = (cr.top - pr.top + 10) + 'px';
    opts.onSurvol && opts.onSurvol({ x: P.x[i], y: P.y[i], lon: P.lon && P.lon[i], lat: P.lat && P.lat[i], s, r });
  }
  function legende() {
    let h = `<h4>Légende</h4><div><i style="background:${C.sed}"></i>Sédiments meubles</div><div><i style="background:${C.roc}"></i>Roc</div>
      <div><i style="background:${C.surf};height:3px"></i>Surface du sol (LiDAR)</div>`;
    if (P.unites) {
      const vus = new Map(); P.unites.forEach((u) => { if (u && !vus.has(u.code)) vus.set(u.code, u); });
      if (vus.size) h += `<h4 style="margin-top:10px">Unités en surface</h4>` + [...vus.values()].map((u) => `<div><i style="background:${u.col}"></i>${u.code}</div>`).join('');
    }
    const FL = (P.forages && P.forages.liste) || [];
    if (P.forages) {
      h += `<h4 style="margin-top:10px">Forages (≤ ${nf0.format(P.forages.dist)} m)</h4>` + (FL.length ? `<div>${FL.length} forage${FL.length > 1 ? 's' : ''} projeté${FL.length > 1 ? 's' : ''}</div>` : '<div>Aucun forage assez proche</div>');
      const us = new Map(); FL.forEach((f) => f.segs.forEach((g) => { const k = g.u || g.lib; if (!us.has(k)) us.set(k, g); }));
      h += [...us.values()].map((g) => `<div><i style="background:${g.col}"></i>${g.u ? g.u + ' · ' : ''}${g.u === 'R' ? 'Roc' : g.lib}</div>`).join('');
    }
    legEl.innerHTML = h;
  }
  function stat() {
    const ep = P.s.map((s, i) => s - P.r[i]).filter((v) => !Number.isNaN(v));
    const t = `Longueur ${P.L < 1000 ? nf0.format(P.L) + ' m' : nf2.format(P.L / 1000) + ' km'}` +
      (ep.length ? ` · sédiments : moy. ${nf1.format(ep.reduce((a, b) => a + b, 0) / ep.length)} m, max ${nf1.format(Math.max(...ep))} m` : ' · hors du modèle du roc');
    panneau.querySelector('#coupe-stat').textContent = t;
  }
  function exporterPNG() {
    const a = document.createElement('a'); a.download = 'coupe_PACES_Estrie_Beauce.png';
    const tmp = document.createElement('canvas'); tmp.width = cv.width; tmp.height = cv.height; const g = tmp.getContext('2d');
    g.fillStyle = '#fff'; g.fillRect(0, 0, tmp.width, tmp.height); g.drawImage(cv, 0, 0); a.href = tmp.toDataURL('image/png'); a.click();
  }
  function exporterCSV() {
    let t = 'distance_m;x_mtm;y_mtm;surface_m;toit_roc_m;epaisseur_sediments_m' + (P.unites ? ';unite_surface' : '') + '\n';
    for (let i = 0; i < P.d.length; i++) {
      const f = (v) => Number.isNaN(v) ? '' : v.toFixed(2).replace('.', ',');
      t += [P.d[i].toFixed(1).replace('.', ','), P.x[i].toFixed(1).replace('.', ','), P.y[i].toFixed(1).replace('.', ','), f(P.s[i]), f(P.r[i]), f(P.s[i] - P.r[i])].join(';') + (P.unites ? ';' + ((P.unites[i] && P.unites[i].code) || '') : '') + '\n';
    }
    const a = document.createElement('a'); a.download = 'coupe_PACES_Estrie_Beauce.csv'; a.href = URL.createObjectURL(new Blob(['﻿' + t], { type: 'text/csv' })); a.click();
  }
  function ouvrir(p, o) { construire(); P = p; opts = o || {}; survol = -1; panneau.hidden = false; legende(); stat(); requestAnimationFrame(dessiner); }
  function fermer() { if (panneau) panneau.hidden = true; P = null; }

  /* ---------- Bandeau d'aide pendant le tracé ---------- */
  let aide;
  function aideTrace(visible, onFin, onAnnul) {
    if (!aide) { aide = document.createElement('div'); aide.className = 'coupe-aide'; document.body.appendChild(aide); construire(); }
    aide.hidden = !visible; if (!visible) return;
    aide.innerHTML = `Cliquez pour placer les points de la coupe · double-clic ou Entrée pour terminer <button>Terminer</button><button class="sec">Annuler</button>`;
    const [b1, b2] = aide.querySelectorAll('button'); b1.onclick = onFin; b2.onclick = onAnnul;
  }

  window.Coupe = { mtm8, grilles, profil, profilHR, index10, tuile10, ech10, T10URL, ouvrir, fermer, aideTrace, echant: (w, x, y) => echant(G[w], x, y), couleurs: C };

  /* ---------- Forages projetés sur la coupe de la carte 2D (data/3d/forages_3d.json, mêmes données que la 3D) ---------- */
  const FOR_DIST = 300;                                          // distance maximale à la ligne de coupe (m)
  const FOR_MAP = { sih: 'sih_puits' };                          // id de la source 3D -> id de la couche de la carte
  let FOR2 = null;
  const chargerForages2D = () => FOR2 || (FOR2 = fetch(BASE + 'forages_3d.json?v=' + V).then((r) => (r.ok ? r.json() : null)).then((d) => {
    if (!d) return null;
    d.pts = d.f.map((f) => { const [x, y] = mtm8(f[1], f[2]); return { s: f[0], x, y, pl: f[5], ref: f[6], segs: f[7] }; });
    return d;
  }).catch(() => null));
  function forageVisible(map, sid) {                             // suit les cases à cocher de l'onglet Forages
    const A = window.atlasForages; if (!A) return true;
    const ids = A.couches[FOR_MAP[sid] || sid]; if (!ids) return false;
    return ids.some((id) => map.getLayer(id) && map.getLayoutProperty(id, 'visibility') !== 'none');
  }
  async function foragesPres(map, mt, P) {
    const d = await chargerForages2D(); if (!d) return null;
    const on = d.sources.map((s) => forageVisible(map, s.id));
    const segL = []; let D = 0;
    for (let k = 0; k < mt.length - 1; k++) { const [x0, y0] = mt[k], [x1, y1] = mt[k + 1], L = Math.hypot(x1 - x0, y1 - y0); segL.push([x0, y0, x1, y1, L, D]); D += L; }
    const xs = mt.map((p) => p[0]), ys = mt.map((p) => p[1]);
    const bx = [Math.min(...xs) - FOR_DIST, Math.max(...xs) + FOR_DIST, Math.min(...ys) - FOR_DIST, Math.max(...ys) + FOR_DIST];
    const surf = (dd) => { let lo = 0, hi = P.d.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (P.d[m] <= dd) lo = m; else hi = m; }
      const a = P.s[lo], b = P.s[hi]; if (Number.isNaN(a)) return b; if (Number.isNaN(b)) return a; const t = (dd - P.d[lo]) / ((P.d[hi] - P.d[lo]) || 1); return a + (b - a) * t; };
    const out = [];
    for (const f of d.pts) {
      if (!on[f.s] || f.x < bx[0] || f.x > bx[1] || f.y < bx[2] || f.y > bx[3]) continue;
      let best = null;
      for (const [x0, y0, x1, y1, L, D0] of segL) {
        if (!L) continue;
        const t = Math.max(0, Math.min(1, ((f.x - x0) * (x1 - x0) + (f.y - y0) * (y1 - y0)) / (L * L)));
        const dd = Math.hypot(f.x - (x0 + t * (x1 - x0)), f.y - (y0 + t * (y1 - y0)));
        if (!best || dd < best.dist) best = { dist: dd, d: D0 + t * L };
      }
      if (!best || best.dist > FOR_DIST) continue;
      const z = surf(best.d); if (!Number.isFinite(z)) continue;
      const sin = f.pl != null ? Math.sin(f.pl * Math.PI / 180) : 1, s = d.sources[f.s], segs = [];
      for (let k = 0; k < f.segs.length; k += 3) { const c = d.codes[f.segs[k + 2]] || ['?', '#cfd8dc', 'Non codé', '']; segs.push({ a: f.segs[k] * sin, b: f.segs[k + 1] * sin, col: c[1], lib: c[2], u: c[3] }); }
      out.push({ d: best.d, dist: best.dist, z, ref: f.ref, src: s.nom, couleur: s.couleur, segs });
    }
    out.sort((a, b) => a.dist - b.dist);
    return { liste: out.slice(0, 600), dist: FOR_DIST };
  }

  /* ---------- Intégration à l'atlas 2D (MapLibre) ---------- */
  function atlas(map) {
    let actif = false, pts = [], btn, leg = null;
    const vide = { type: 'FeatureCollection', features: [] };
    const assurerCouches = () => {
      if (map.getSource('coupe')) return;
      map.addSource('coupe', { type: 'geojson', data: vide });
      map.addSource('coupe-pt', { type: 'geojson', data: vide });
      map.addLayer({ id: 'coupe-ligne-halo', type: 'line', source: 'coupe', filter: ['==', ['geometry-type'], 'LineString'], paint: { 'line-color': '#fff', 'line-width': 6, 'line-opacity': 0.85 } });
      map.addLayer({ id: 'coupe-ligne', type: 'line', source: 'coupe', filter: ['==', ['get', 'type'], 'ligne'], paint: { 'line-color': '#f23500', 'line-width': 3 } });
      map.addLayer({ id: 'coupe-apercu', type: 'line', source: 'coupe', filter: ['==', ['get', 'type'], 'apercu'], paint: { 'line-color': '#f23500', 'line-width': 2.5, 'line-dasharray': [2, 2] } });
      map.addLayer({ id: 'coupe-sommets', type: 'circle', source: 'coupe', filter: ['==', ['geometry-type'], 'Point'],
        paint: { 'circle-radius': 5, 'circle-color': '#fff', 'circle-stroke-color': '#f23500', 'circle-stroke-width': 2.5 } });
      map.addLayer({ id: 'coupe-etiq', type: 'symbol', source: 'coupe', filter: ['has', 'etiq'],
        layout: { 'text-field': ['get', 'etiq'], 'text-font': ['Open Sans Bold'], 'text-size': 14, 'text-offset': [0, -1.2], 'text-allow-overlap': true },
        paint: { 'text-color': '#f23500', 'text-halo-color': '#fff', 'text-halo-width': 2 } });
      map.addLayer({ id: 'coupe-curseur', type: 'circle', source: 'coupe-pt', paint: { 'circle-radius': 7, 'circle-color': '#f23500', 'circle-stroke-color': '#fff', 'circle-stroke-width': 2 } });
    };
    const majTrace = (souris) => {
      assurerCouches();
      const f = [];
      if (pts.length > 1) f.push({ type: 'Feature', properties: { type: 'ligne' }, geometry: { type: 'LineString', coordinates: pts } });
      if (souris && pts.length) f.push({ type: 'Feature', properties: { type: 'apercu' }, geometry: { type: 'LineString', coordinates: [pts[pts.length - 1], souris] } });
      pts.forEach((p, i) => f.push({ type: 'Feature', properties: i === 0 ? { etiq: 'A' } : (i === pts.length - 1 && !actif ? { etiq: "A'" } : {}), geometry: { type: 'Point', coordinates: p } }));
      map.getSource('coupe').setData({ type: 'FeatureCollection', features: f });
    };
    const surClic = (e) => { if (!actif) return; pts.push([e.lngLat.lng, e.lngLat.lat]); majTrace(); };
    const surMove = (e) => { if (actif && pts.length) majTrace([e.lngLat.lng, e.lngLat.lat]); };
    const surDbl = (e) => { if (!actif) return; e.preventDefault(); terminer(); };
    const surTouche = (e) => { if (!actif) return; if (e.key === 'Enter') terminer(); if (e.key === 'Escape') annuler(); if (e.key === 'Backspace') { pts.pop(); majTrace(); } };
    function demarrer() {
      if (actif) { annuler(); return; }
      actif = true; window.coupeActive = true; pts = []; fermer(); assurerCouches(); majTrace();
      map.doubleClickZoom.disable(); map.getCanvas().style.cursor = 'crosshair'; btn.classList.add('on');
      aideTrace(true, terminer, annuler); grilles();
    }
    function finTrace() { actif = false; setTimeout(() => { window.coupeActive = false; }, 50); map.getCanvas().style.cursor = ''; btn.classList.remove('on'); aideTrace(false); setTimeout(() => map.doubleClickZoom.enable(), 300); }
    function annuler() { finTrace(); pts = []; majTrace(); }
    async function terminer() {
      // double-clic : retirer le point en double
      while (pts.length > 2) { const a = pts[pts.length - 1], b = pts[pts.length - 2]; if (Math.abs(a[0] - b[0]) < 1e-6 && Math.abs(a[1] - b[1]) < 1e-6) pts.pop(); else break; }
      if (pts.length < 2) { annuler(); return; }
      finTrace(); majTrace();
      try { await grilles(); } catch (err) {
        const m = document.createElement('div');
        m.style.cssText = 'position:fixed;left:50%;top:18px;transform:translateX(-50%);background:#12323c;color:#fff;padding:8px 16px;border-radius:20px;font:13px Inter,system-ui,sans-serif;z-index:9999';
        m.textContent = 'Coupe indisponible : les grilles 3D (data/3d/) ne sont pas encore déposées.';
        document.body.appendChild(m); setTimeout(() => m.remove(), 5000); pts = []; majTrace(); return;
      }
      const mt = pts.map(([lo, la]) => mtm8(lo, la)), P = await profilHR(mt, 10);
      // lon/lat de chaque échantillon (interpolation le long des segments)
      P.lon = []; P.lat = [];
      let k = 0;
      for (let i = 0; i < P.d.length; i++) {
        while (k < P.sommets.length - 2 && P.d[i] > P.sommets[k + 1]) k++;
        const t = (P.d[i] - P.sommets[k]) / ((P.sommets[k + 1] - P.sommets[k]) || 1);
        P.lon.push(pts[k][0] + (pts[k + 1][0] - pts[k][0]) * t); P.lat.push(pts[k][1] + (pts[k + 1][1] - pts[k][1]) * t);
      }
      // unités du Quaternaire en surface (couche affichée de l'atlas)
      if (map.getLayer('quat-fill')) {
        if (!leg) leg = await fetch('data/legende.json?v=' + V).then((r) => r.json()).then((L) => { const o = {}; L.forEach((c) => c.values.forEach((v) => { o[v] = `rgb(${c.rgb.join(',')})`; })); return o; }).catch(() => ({}));
        const b = map.getBounds(), vis = P.lon.every((lo, i) => b.contains([lo, P.lat[i]]));
        if (!vis) { map.fitBounds(pts.reduce((bb, p) => bb.extend(p), new maplibregl.LngLatBounds(pts[0], pts[0])), { padding: 80, duration: 0 }); }
        P.unites = P.lon.map((lo, i) => {
          const f = map.queryRenderedFeatures(map.project([lo, P.lat[i]]), { layers: ['quat-fill'] })[0];
          const code = f && f.properties.CODE_CGC; return code ? { code, col: leg[code] || '#ccc' } : null;
        });
      }
      P.forages = await foragesPres(map, mt, P);
      ouvrir(P, {
        onSurvol: (h) => { if (map.getSource('coupe-pt')) map.getSource('coupe-pt').setData(h && h.lon ? { type: 'Feature', geometry: { type: 'Point', coordinates: [h.lon, h.lat] } } : vide); },
        onFermer: () => { pts = []; majTrace(); map.getSource('coupe-pt') && map.getSource('coupe-pt').setData(vide); },
      });
    }
    // bouton dans la barre d'outils de la carte
    class Ctrl {
      onAdd() {
        const d = document.createElement('div'); d.className = 'maplibregl-ctrl maplibregl-ctrl-group';
        btn = document.createElement('button'); btn.type = 'button'; btn.className = 'coupe-btn'; btn.title = 'Tracer une coupe géologique (surface, sédiments, roc)';
        btn.innerHTML = '<svg viewBox="0 0 24 24" width="20" height="20"><path d="M3 17l5-6 4 3 4-7 5 5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M3 21h18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
        btn.onclick = demarrer; d.appendChild(btn); return d;
      }
      onRemove() {}
    }
    const st = document.createElement('style');
    st.textContent = '.coupe-btn{display:flex!important;align-items:center;justify-content:center;color:#12323c}.coupe-btn.on{background:#f23500!important;color:#fff}';
    document.head.appendChild(st);
    map.addControl(new Ctrl(), 'top-right');
    map.on('click', surClic); map.on('mousemove', surMove); map.on('dblclick', surDbl); addEventListener('keydown', surTouche);
    const relancer = () => { if (map.getSource('coupe')) return; if (pts.length) majTrace(); };
    map.on('styledata', relancer);
  }
  window.Coupe.atlas = atlas;
  const m = window.atlasMap;
  if (m) { if (m.loaded()) atlas(m); else m.once('load', () => atlas(m)); }
})();
