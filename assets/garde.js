// Accès restreint temporaire : la page demande un mot de passe ; un appareil autorisé est mémorisé.
// Même mot de passe que l'atlas PACES CMM (un appareil déjà autorisé sur geolas2023.github.io l'est aussi ici).
// Pour ouvrir le site au public : retirer la ligne <script src="assets/garde.js"> des trois pages HTML (et robots.txt).
(function () {
  var H = '3ee9aa8a6644ef7e3a9441957ec8b9372ebf135e0a9c10d708fd3e6542496d57', CLE = 'paces_acces';
  var ok = false; try { ok = localStorage.getItem(CLE) === H; } catch (e) {}
  if (ok) return;
  var st = document.createElement('style'); st.id = 'garde-css';
  st.textContent = 'html.garde body>*:not(#garde){display:none!important}#garde{position:fixed;inset:0;z-index:99999;display:flex;align-items:center;justify-content:center;background:#0f3b4a;font:15px system-ui,sans-serif;color:#fff}#garde form{background:#fff;color:#123;padding:28px 30px;border-radius:14px;width:min(340px,90vw);box-shadow:0 10px 40px rgba(0,0,0,.3)}#garde h1{font-size:18px;margin:0 0 6px}#garde p{margin:0 0 14px;color:#567;font-size:13px}#garde input{width:100%;box-sizing:border-box;padding:10px;font:inherit;border:1px solid #bcd;border-radius:8px}#garde button{margin-top:12px;width:100%;padding:10px;border:0;border-radius:8px;background:#e8542b;color:#fff;font:600 15px system-ui;cursor:pointer}#garde .err{color:#c0392b;font-size:13px;margin-top:8px;min-height:1em}';
  document.documentElement.classList.add('garde'); document.head.appendChild(st);
  async function h(t) { var b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('PACES-CMM:' + t)); return Array.from(new Uint8Array(b)).map(function (x) { return x.toString(16).padStart(2, '0'); }).join(''); }
  function monter() {
    var d = document.createElement('div'); d.id = 'garde';
    d.innerHTML = '<form><h1>Géologie du Quaternaire — ' + ((window.ATLAS_CONFIG && window.ATLAS_CONFIG.sigle) || 'PACES') + '</h1><p>Accès restreint pour le moment.</p><input type="password" autocomplete="current-password" placeholder="Mot de passe" autofocus><button type="submit">Entrer</button><div class="err"></div></form>';
    document.body.appendChild(d);
    d.querySelector('form').addEventListener('submit', async function (e) {
      e.preventDefault(); var v = d.querySelector('input').value;
      if (await h(v) === H) { try { localStorage.setItem(CLE, H); } catch (x) {} d.remove(); document.documentElement.classList.remove('garde'); st.remove(); window.dispatchEvent(new Event('resize')); }
      else { d.querySelector('.err').textContent = 'Mot de passe incorrect.'; }
    });
  }
  if (document.body) monter(); else document.addEventListener('DOMContentLoaded', monter);
})();
