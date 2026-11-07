'use strict';
// ranch-kit code-light.js — the purple "update waiting" light, the same in every app.
// Peter, 6 Nov 2026: "standardize the purple dot among apps? I like the way Nightstand does it", then:
//   pulsing with a glow  = a newer page: click to refresh
//   solid (no pulse)     = a server update that can't go in until jobs pause: click shows an itemized list (as Darkroom)
//   solid core + pulsing glow = both: click refreshes the page; the server part stays solid until it restarts
//   "I never want generic messages": tooltips and the list name each change.
// Spec: ~/Ranch/app-wrangler/specs/purple-light.md. Server half: python/code_light.py (or the same JSON from any server).
//
// Status answer (GET statusUrl): {code_waiting, code_changes:[str], code_tip?, page_hash, page_log:[{id,text}]}.
// Page side, after the top bar exists:
//   <script src="/static/_kit/code-light.js"></script>      (code-light.css is loaded from next to it)
//   RanchCodeLight.start({ into: '.tools' });             // or put <button id="codeLight"></button> where you want it
// Options: statusUrl ('/api/status'), into (selector to prepend the button to if #codeLight is missing),
//   every (ms, 30000), beforeReload (async fn, e.g. save a draft), skip (fn → true while offline), fetchOpts,
//   onStatus (fn(s) with the whole status answer), codeTip (heading for the server list; the answer's code_tip beats it).
(function () {
  const CSS_URL = (document.currentScript && document.currentScript.src || '/static/_kit/code-light.js').replace(/\.js(\?.*)?$/, '.css');
  const MAX_TIP = 8;

  function start(o = {}) {
    const opt = Object.assign({ statusUrl: '/api/status', into: null, every: 30000, beforeReload: null, skip: null,
      onStatus: null, codeTip: null, fetchOpts: {} }, o);
    if (!document.getElementById('rk-code-light-css')) {
      const s = document.createElement('link'); s.id = 'rk-code-light-css'; s.rel = 'stylesheet'; s.href = CSS_URL; document.head.appendChild(s);
    }
    let b = document.getElementById('codeLight');
    if (!b) {
      b = document.createElement('button'); b.id = 'codeLight'; b.type = 'button';
      const host = opt.into && document.querySelector(opt.into);
      (host || document.body).prepend(b);
    }
    b.classList.add('rk-code-light'); b.hidden = true;
    if (!b.querySelector('.rk-dot')) { b.textContent = ''; const d = document.createElement('span'); d.className = 'rk-dot'; b.appendChild(d); }
    if (!b.dataset.u) b.dataset.u = 'top:update-light';
    const box = document.createElement('div'); box.className = 'rk-code-list'; box.hidden = true; box.setAttribute('role', 'dialog');
    document.body.appendChild(box);

    let firstHash = null, seen = null, last = { page: [], code: [], newPage: false, waiting: false, heading: '' };
    const tipList = (arr) => arr.slice(0, MAX_TIP).map(t => '• ' + t).concat(arr.length > MAX_TIP ? [`…and ${arr.length - MAX_TIP} more`] : []);

    function heading(s) {
      return s.code_tip || opt.codeTip || 'Waiting for the server to restart at its next safe moment (after running jobs):';
    }
    function render(s) {
      if (firstHash === null) { firstHash = s.page_hash || ''; seen = new Set((s.page_log || []).map(x => x.id)); }
      const newPage = !!s.page_hash && s.page_hash !== firstHash;
      let page = (s.page_log || []).filter(x => !seen.has(x.id)).map(x => x.text);
      if (newPage && !page.length) page = ['A page file changed with no commit or note saying what it does'];
      let code = s.code_waiting ? (s.code_changes || []) : [];
      if (s.code_waiting && !code.length) code = ['A server change with no commit or note saying what it does'];
      last = { page, code, newPage, waiting: !!s.code_waiting, heading: heading(s) };
      b.hidden = !(newPage || s.code_waiting);
      b.classList.toggle('rk-page', newPage);
      b.classList.toggle('rk-code', !!s.code_waiting);
      const parts = [];
      if (newPage) parts.push('Click to refresh the page for:', ...tipList(page));
      if (s.code_waiting) parts.push((newPage ? '\n' : '') + last.heading, ...tipList(code), ...(newPage ? [] : ['(click for the full list)']));
      b.title = parts.join('\n');
      b.setAttribute('aria-label', newPage ? 'Refresh for a newer page' : 'Server update waiting: show the list');
      if (b.hidden || newPage) box.hidden = true; else if (!box.hidden) fill();
    }
    function fill() {
      box.textContent = '';
      const h = document.createElement('b'); h.textContent = last.heading; box.appendChild(h);
      const ul = document.createElement('ul');
      for (const t of last.code) { const li = document.createElement('li'); li.textContent = t; ul.appendChild(li); }
      box.appendChild(ul);
      const m = document.createElement('span'); m.className = 'rk-meta'; m.textContent = 'Click anywhere to close.'; box.appendChild(m);
    }
    function place() {
      const r = b.getBoundingClientRect(), w = Math.min(420, innerWidth - 32);
      box.style.top = Math.round(r.bottom + 8) + 'px';
      box.style.left = Math.round(Math.max(16, Math.min(r.left, innerWidth - w - 16))) + 'px';
    }
    async function poll() {
      if (opt.skip && opt.skip()) return;
      try {
        const r = await fetch(opt.statusUrl, Object.assign({ cache: 'no-store', credentials: 'same-origin' }, opt.fetchOpts));
        if (!r.ok) return;
        const s = await r.json();
        render(s);
        if (opt.onStatus) { try { opt.onStatus(s); } catch (e) { console.error(e); } }
      } catch (e) { /* offline or restarting: leave the light as it is */ }
    }
    b.addEventListener('click', async (e) => {
      e.stopPropagation();
      if (last.newPage) { try { if (opt.beforeReload) await opt.beforeReload(); } finally { location.reload(); } return; }
      if (!box.hidden) { box.hidden = true; return; }
      fill(); place(); box.hidden = false; poll();  // open at once from the last answer; render() refreshes it (DN, 6 Nov 2026)
    });
    document.addEventListener('click', (e) => { if (!box.hidden && !box.contains(e.target)) box.hidden = true; });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') box.hidden = true; });
    poll();
    setInterval(poll, opt.every);
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') poll(); });
    return { poll, el: b };
  }
  window.RanchCodeLight = { start };
})();
