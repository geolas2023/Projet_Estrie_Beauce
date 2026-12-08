/* Salle de lecture : affiche les diapositives décrites dans data/salle/diapos.json
   Format : { "titre": "...", "source": "...", "diapos": [ { "titre", "texte": [paragraphes ou "• puce"], "image": "fichier.webp", "medias": [...], "notes" } ] } */
(function () {
  const BASE = 'data/salle/';
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const box = document.getElementById('diapos'), toc = document.getElementById('toc');
  const lb = document.getElementById('lb');
  lb.addEventListener('click', () => lb.classList.remove('on'));
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') lb.classList.remove('on'); });

  const texte = (lignes) => {
    let h = '', ul = false;
    for (const l of lignes || []) {
      const puce = /^[•\-–]\s*/.test(l);
      if (puce && !ul) { h += '<ul>'; ul = true; }
      if (!puce && ul) { h += '</ul>'; ul = false; }
      h += puce ? `<li>${esc(l.replace(/^[•\-–]\s*/, ''))}</li>` : `<p>${esc(l)}</p>`;
    }
    return h + (ul ? '</ul>' : '');
  };
  const media = (m) => /\.(mp4|webm|mov)$/i.test(m)
    ? `<video src="${BASE + esc(m)}" controls preload="metadata" playsinline></video>`
    : `<img src="${BASE + esc(m)}" alt="" loading="lazy">`;

  fetch(BASE + 'diapos.json?v=' + Date.now().toString().slice(0, -5)).then((r) => r.json()).then((d) => {
    const ds = d.diapos || [];
    if (!ds.length) { box.innerHTML = '<div class="placeholder"><strong>Contenu à venir</strong>Les documents seront ajoutés ici.</div>'; return; }
    box.innerHTML = ds.map((s, i) => {
      const id = 'd' + (i + 1);
      const img = s.image ? `<div class="slide-img"><img src="${BASE + esc(s.image)}" alt="Diapositive ${i + 1}${s.titre ? ' — ' + esc(s.titre) : ''}" loading="${i < 2 ? 'eager' : 'lazy'}"></div>` : '';
      const ms = (s.medias || []);
      const med = ms.length ? `<div class="media n${Math.min(ms.length, 4)}">${ms.map(media).join('')}</div>` : '';
      const notes = s.notes ? `<details><summary>Notes du présentateur</summary>${texte(s.notes)}</details>` : '';
      const plein = s.titre || (s.texte && s.texte.length) || notes;
      const txt = `<div class="txt${plein ? '' : ' mince'}"><div class="num">DIAPOSITIVE ${i + 1}</div>${s.titre ? `<h2>${esc(s.titre)}</h2>` : ''}${texte(s.texte)}${notes}</div>`;
      return `<article class="diapo" id="${id}">${img}${txt}${med}</article>`;
    }).join('');
    toc.insertAdjacentHTML('beforeend', ds.map((s, i) => `<a href="#d${i + 1}"><span>${i + 1}</span>${esc(s.titre || 'Diapositive ' + (i + 1))}</a>`).join(''));
    box.addEventListener('click', (e) => {
      const im = e.target.closest('img'); if (!im) return;
      lb.querySelector('img').src = im.src; lb.classList.add('on');
    });
    const liens = [...toc.querySelectorAll('a')];
    const io = new IntersectionObserver((es) => es.forEach((e) => {
      if (!e.isIntersecting) return;
      liens.forEach((a) => a.classList.toggle('on', a.getAttribute('href') === '#' + e.target.id));
    }), { rootMargin: '-30% 0px -60% 0px' });
    box.querySelectorAll('.diapo').forEach((el) => io.observe(el));

    // ---- Mode diaporama (comme PowerPoint) : Entrée / Espace / → / clic = suivante ; ← / Retour arrière = précédente ; Échap = quitter
    const show = document.getElementById('show'), stage = document.getElementById('show-stage'), num = document.getElementById('show-num');
    const btn = document.getElementById('btn-show');
    let cur = 0, minuterie = null;
    const rendre = () => {
      const s = ds[cur];
      const cap = `${s.titre ? `<h3>${esc(s.titre)}</h3>` : ''}${texte(s.texte)}`;
      stage.innerHTML = s.image
        ? `<div class="show-slide"><img src="${BASE + esc(s.image)}" alt="Diapositive ${cur + 1}"><div class="show-cap">${cap}</div></div>`
        : `<div class="show-texte"><div class="num">Diapositive ${cur + 1}</div>${s.titre ? `<h2>${esc(s.titre)}</h2>` : ''}${texte(s.texte)}</div>`;
      num.textContent = `${cur + 1} / ${ds.length}`;
      // précharger la suivante
      const n = ds[cur + 1]; if (n && n.image) { const im = new Image(); im.src = BASE + n.image; }
    };
    const aller = (i) => { cur = Math.max(0, Math.min(ds.length - 1, i)); rendre(); };
    const ouvrir = (i) => {
      cur = i || 0; show.classList.add('on'); show.setAttribute('aria-hidden', 'false'); document.body.style.overflow = 'hidden'; rendre(); show.focus();
      if (document.documentElement.requestFullscreen && !document.fullscreenElement) document.documentElement.requestFullscreen().catch(() => {});
    };
    const fermer = () => {
      show.classList.remove('on'); show.setAttribute('aria-hidden', 'true'); document.body.style.overflow = '';
      if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(() => {});
      const el = document.getElementById('d' + (cur + 1)); if (el) el.scrollIntoView({ block: 'start' });
    };
    btn.disabled = false;
    btn.addEventListener('click', () => {
      // démarre à la diapositive affichée dans la page, ou à la première
      const on = toc.querySelector('a.on'); ouvrir(on ? Math.max(0, liens.indexOf(on)) : 0);
    });
    stage.addEventListener('click', (e) => { if (e.target.closest('a')) return; aller(cur + 1); });
    show.querySelector('.show-bar').addEventListener('click', (e) => {
      const a = e.target.closest('button'); if (!a) return;
      const act = a.dataset.a;
      if (act === 'prev') aller(cur - 1);
      else if (act === 'next') aller(cur + 1);
      else if (act === 'txt') show.classList.toggle('avec-txt');
      else if (act === 'fs') { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(() => {}); }
      else if (act === 'quit') fermer();
    });
    show.addEventListener('mousemove', () => { show.classList.add('souris'); clearTimeout(minuterie); minuterie = setTimeout(() => show.classList.remove('souris'), 1800); });
    document.addEventListener('keydown', (e) => {
      if (!show.classList.contains('on')) return;
      const k = e.key;
      if (['Enter', ' ', 'ArrowRight', 'ArrowDown', 'PageDown', 'n', 'N'].includes(k)) { e.preventDefault(); aller(cur + 1); }
      else if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace', 'p', 'P'].includes(k)) { e.preventDefault(); aller(cur - 1); }
      else if (k === 'Home') { e.preventDefault(); aller(0); }
      else if (k === 'End') { e.preventDefault(); aller(ds.length - 1); }
      else if (k === 'Escape') { e.preventDefault(); fermer(); }
      else if (k === 'c' || k === 'C') show.classList.toggle('avec-txt');
      else if (k === 'f' || k === 'F') { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(() => {}); }
    });
    // Échap en plein écran : le navigateur quitte d'abord le plein écran ; on garde le diaporama ouvert
    // Lien direct : salle-de-lecture.html#diaporama ouvre le mode diaporama
    if (location.hash === '#diaporama') ouvrir(0);
  }).catch(() => { box.innerHTML = '<div class="placeholder"><strong>Contenu à venir</strong>Les documents seront ajoutés ici.</div>'; });
})();
