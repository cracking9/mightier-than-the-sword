// Peter's wrapper for Mightier than the Sword: ⚙ Settings (Update, backups, open a save file, Hide from Alt-Tab,
// Request a change), automatic save backups to the Mac, the purple out-of-date light, usage records.
// Every action here has a JSON endpoint (GET /api).
(() => {
  'use strict';
  const SAVE_RE = /^mtts/;
  const ua = navigator.userAgent;
  const DEVICE = /iPad/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) ? 'iPad'
    : /iPhone/.test(ua) ? 'iPhone' : /Macintosh/.test(ua) ? 'Mac' : 'browser';
  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

  const api = async (path, body, method) => {
    const r = await fetch(path, body === undefined ? { cache: 'no-store' } : {
      method: method || 'POST', cache: 'no-store', keepalive: JSON.stringify(body).length < 60000,
      headers: { 'Content-Type': 'application/json', 'X-Peter-UI': '1' }, body: JSON.stringify(body),
    });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) {
      const e = new Error(data.error || `HTTP ${r.status}`);
      e.endpoint = `${body === undefined ? 'GET' : method || 'POST'} ${path}`; e.status = r.status;
      throw e;
    }
    return data;
  };
  let lastClick = '';
  const usage = (name) => { lastClick = name; return api('/api/usage', { name }).catch(() => {}); };

  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});

  // ---------- toast ----------
  const toast = document.createElement('div');
  toast.id = 'peter-toast'; toast.hidden = true; toast.setAttribute('role', 'status');
  let toastTimer;
  const say = (text, ms = 4000) => {
    toast.textContent = text; toast.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(() => { toast.hidden = true; }, ms);
  };

  // ---------- errors: they stay until closed, and a tap sends them to the MS chat (Peter's rule, 4 Nov 2026) ----------
  const errBox = document.createElement('div');
  errBox.id = 'peter-errors'; errBox.setAttribute('role', 'alert');
  const errors = [];                 // newest last: {message, details, count, el}
  const QUEUE = 'peter-error-queue';
  const details = (err, extra) => ({
    last_click: lastClick, endpoint: err?.endpoint || '', status: err?.status || '',
    page: location.pathname + location.hash, device: DEVICE === 'Mac' && /Mightier/.test(ua) ? 'Mac window app' : DEVICE,
    stack: String(err?.stack || '').slice(0, 2000), happened: new Date().toISOString(), ...extra,
  });
  // A sent error is no longer an error: it turns green and may fade.
  const markSent = (x) => {
    if (x.el.classList.contains('sent')) return;
    x.el.classList.add('sent'); x.el.querySelector('.hint').textContent = 'Sent to MS ✓';
    setTimeout(() => closeError(x), 4000);
  };
  const queued = () => { try { const q = JSON.parse(localStorage.getItem(QUEUE) || '[]'); return Array.isArray(q) ? q : []; } catch { return []; } };
  const setQueued = (q) => { try { q.length ? localStorage.setItem(QUEUE, JSON.stringify(q.slice(-20))) : localStorage.removeItem(QUEUE); } catch { /* private window */ } };
  let flushing = false;
  const flushQueue = async () => {
    if (flushing) return;
    flushing = true;
    try {
      while (true) {
        const q = queued();
        if (!q.length) return;
        const report = q[0];
        try { await api('/api/errors/report', report); } catch { return; }
        errors.filter((x) => x.message === report.message).forEach(markSent);   // a queued error still on screen
        // A failed send may have appended a report while this request was in flight.
        // Read storage again so acknowledging this report cannot discard that newer one.
        const latest = queued();
        if (JSON.stringify(latest[0]) === JSON.stringify(report)) latest.shift();
        setQueued(latest);
      }
    } finally { flushing = false; }
  };
  const renderErrors = () => {
    const shown = errors.slice(-3);
    errBox.replaceChildren(...shown.map((x) => x.el));
    if (errors.length > 3) {
      const more = document.createElement('div');
      more.className = 'more'; more.textContent = `+${errors.length - 3} more`;
      errBox.prepend(more);
    }
  };
  const closeError = (x) => { const i = errors.indexOf(x); if (i >= 0) errors.splice(i, 1); renderErrors(); };
  // Sends one error; the error turns into a quiet "Sent ✓" line, or stays up (and is queued) if the Mac can't be reached.
  const sendError = async (message, info, onSent) => {
    const report = { message, details: info };
    try { await api('/api/errors/report', report); onSent(true); }
    catch { const q = queued(); q.push(report); setQueued(q); onSent(false); }
  };
  const sayError = (message, err, extra) => {
    const same = errors.find((x) => x.message === message);
    if (same) { same.count++; same.el.querySelector('.count').textContent = ` ×${same.count}`; return; }
    const x = { message, details: details(err, extra), count: 1, el: document.createElement('div') };
    x.el.className = 'err'; x.el.tabIndex = 0; x.el.setAttribute('role', 'button');
    x.el.addEventListener('keydown', (e) => { if ((e.key === 'Enter' || e.key === ' ') && e.target === x.el) { e.preventDefault(); x.el.click(); } });
    x.el.innerHTML = `<button type="button" class="x" aria-label="Close">×</button><span class="msg">${esc(message)}<span class="count"></span></span><span class="hint">Tap to send to MS</span>`;
    x.el.addEventListener('click', (e) => {
      if (e.target.closest('.x')) { closeError(x); return; }
      if (x.el.classList.contains('sent')) return;
      sendError(message, x.details, (ok) => {
        if (!ok) { x.el.querySelector('.hint').textContent = 'The Mac is not answering: it will be sent when it is back'; return; }
        markSent(x);
      });
    });
    errors.push(x); renderErrors();
  };
  // Error lines inside the ⚙ menu stay too, and a tap on one sends it the same way.
  const inlineError = (el, message, err) => {
    el.hidden = false; el.textContent = message; el.classList.remove('sent');
    el.dataset.hint = 'Tap to send to MS'; el._details = details(err);
  };
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && errors.length && (!menu || menu.hidden)) { e.preventDefault(); closeError(errors[errors.length - 1]); }
  });
  addEventListener('online', flushQueue);
  setInterval(flushQueue, 60000);
  setTimeout(flushQueue, 5000);

  // ---------- automatic backups to the Mac ----------
  const sent = {};
  let backupError = '';
  const backup = () => {
    for (let i = 0; i < localStorage.length; i++) {
      const key = localStorage.key(i);
      if (!SAVE_RE.test(key)) continue;
      const data = localStorage.getItem(key);
      if (!data || sent[key] === data) continue;
      api('/api/saves', { device: DEVICE, key, data }).then(() => { sent[key] = data; backupError = ''; }).catch((e) => {
        // The Mac asleep or out of reach (TypeError) is normal; a refusal is said once, not every 20 s.
        if (e instanceof TypeError || e.message === backupError) return;
        backupError = e.message; sayError(`The save couldn't be copied to the Mac: ${e.message}`, e);
      });
    }
  };
  setInterval(backup, 20000);
  setTimeout(backup, 3000);
  addEventListener('pagehide', backup);
  document.addEventListener('visibilitychange', () => { if (document.hidden) backup(); });

  const putSave = (data, how) => {
    if (window.mttsCheckSave) window.mttsCheckSave(data);     // the game's own check: shape, cards, rules
    else if (JSON.parse(data)?.game?.edition !== 'chapters-sheet-1') throw new Error('This is not a save from this edition of the game.');
    localStorage.setItem('mtts-chapters-1', data);
    sessionStorage.setItem('peter-after-reload', `${how}. Tap “Load local story” to carry on.`);
    location.reload();
  };

  // ---------- ⚙ and its menu ----------
  const gear = document.createElement('button');
  gear.id = 'peter-gear'; gear.type = 'button'; gear.title = 'Settings'; gear.setAttribute('aria-label', 'Settings');
  gear.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M12 2.8l1.6 2.4 2.8-.8.6 2.9 2.8.8-.8 2.8L21.2 12l-2.4 1.6.8 2.8-2.8.8-.6 2.9-2.8-.8L12 21.2l-1.6-2.4-2.8.8-.6-2.9-2.8-.8.8-2.8L2.8 12l2.4-1.6-.8-2.8 2.8-.8.6-2.9 2.8.8L12 2.8z"/></svg>';
  const menu = document.createElement('div');
  menu.id = 'peter-menu'; menu.hidden = true; menu.setAttribute('role', 'dialog'); menu.setAttribute('aria-label', 'Settings');
  menu.innerHTML = `
    <h3>Version</h3>
    <div class="muted" id="pm-version">…</div>
    <div class="muted" id="pm-offline"></div>
    <div class="row"><button type="button" class="primary" id="pm-update">Update <kbd>↵</kbd></button>
      <span class="muted" id="pm-step"></span></div>
    <div class="error" id="pm-update-error" hidden></div>
    <h3>Saved games</h3>
    <div class="muted">Your game saves itself every move and is copied to the Mac.</div>
    <ul id="pm-saves"></ul>
    <div class="drop row" id="pm-drop"><button type="button" id="pm-open">Open save file…</button>
      <span class="muted">or drop one here</span><input type="file" id="pm-file" accept=".json,application/json" hidden></div>
    <div class="error" id="pm-open-error" hidden></div>
    <h3>Mac</h3>
    <label class="toggle"><input type="checkbox" id="pm-alttab"> Hide from Alt-Tab</label>
    <h3>Request a change</h3>
    <textarea id="pm-request" data-ranch-drop-images placeholder="What should change? Enter sends. Paste or drop pictures."></textarea>
    <div class="row"><button type="button" id="pm-send">Send</button><span class="muted" id="pm-sent"></span></div>
    <div class="error" id="pm-send-error" hidden></div>`;
  // The ⚙ sits in a small fixed cluster with the kit's Mailroom tray and Requests buttons (UI-UX "Inbox, Requests and
  // click records": always on the main page, standard icons; AW audit 18 Nov 2026). The game owns the page layout, so the
  // kit top bar is mounted off-screen and only its two buttons are moved into the cluster; they keep the bar's panels.
  const tools = document.createElement('div');
  tools.id = 'peter-tools';
  tools.append(gear);
  document.body.append(tools, menu, toast, errBox);
  (async () => {
    try {
      await window.RanchKit.load('topbar');
      const hold = document.createElement('div'); hold.hidden = true; document.body.append(hold);
      hold.id = 'peter-topbar-hold';
      const bar = window.RanchTopbar.mount({
        app: 'Mightier than the Sword', into: '#peter-topbar-hold', usage,
        requests: { count: false, send: '/api/requests', header: 'X-Peter-UI' },
        mailroom: { url: location.hostname.endsWith('.ts.net') ? 'https://mailroom.tailc02ac4.ts.net/?embed=1' : 'http://127.0.0.1:42070/?embed=1' },
      });
      for (const n of ['mailroom', 'requests']) {
        const b = bar.el.querySelector(`[data-u="top:${n}"]`);
        if (b) tools.insertBefore(b, gear);
      }
      const countOpen = () => api('/api/requests').then((l) => bar.setRequests((l || []).filter((r) => !r.done).length)).catch(() => {});
      countOpen(); setInterval(countOpen, 45000);
    } catch (e) { console.warn('kit top bar buttons did not load', e); }
  })();

  const after = sessionStorage.getItem('peter-after-reload');
  if (after) { sessionStorage.removeItem('peter-after-reload'); say(after, 7000); }

  let status = null;
  let poll = null;
  const fmt = (iso) => iso ? new Date(iso).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' }) : '';

  const renderStatus = () => {
    if (!status) return;
    const b = status.build, u = status.update || {}, j = status.job;
    const running = j && j.state === 'running';
    const behind = u.behind > 0 ? ` · ${u.behind} new change${u.behind > 1 ? 's' : ''} from the designers` :
      u.behind === 0 ? ' · up to date' : '';
    $('#pm-version').textContent = b ? `Built ${fmt(b.built_at)} (${b.commit})${behind}` : 'Building…';
    const btn = $('#pm-update');
    btn.style.visibility = '';
    btn.innerHTML = running ? (j.stop ? 'Stopping…' : 'Stop updating') : 'Update <kbd>↵</kbd>';
    btn.classList.toggle('primary', !running);
    $('#pm-step').textContent = running ? j.step : (j && j.state === 'done' && j.note) || '';
    const err = $('#pm-update-error');
    err.hidden = !(j && j.state === 'failed' && j.kind === 'update');
    if (!err.hidden && err.textContent !== `Update failed: ${j.error}`) inlineError(err, `Update failed: ${j.error}`, { endpoint: 'job update', stack: j.error });
    $('#pm-alttab').checked = !!status.settings?.hide_from_alttab;
    if (running && !poll) poll = setInterval(refresh, 1500);
    if (!running && poll) { clearInterval(poll); poll = null; }
  };
  const refresh = async () => {
    try { status = await api('/api/status'); renderStatus(); } catch {
      $('#pm-version').textContent = 'The Mac is not answering.';
      $('#pm-update').style.visibility = 'hidden';            // nothing to update from: hide it, keep its place
    }
  };
  const renderSaves = async () => {
    const ul = $('#pm-saves');
    try {
      const saves = (await api('/api/saves')).slice(0, 8);
      ul.innerHTML = saves.length ? saves.map((s) => `<li><span>${esc(fmt(s.at))}<br><span class="muted">${esc(s.device)}${
        s.summary ? ' · ' + esc(s.summary) : ''}</span></span><button type="button" data-id="${esc(s.id)}">Restore</button></li>`).join('')
        : '<li class="muted">No copies on the Mac yet.</li>';
    } catch { ul.innerHTML = '<li class="muted">The Mac is not answering.</li>'; }
  };

  // Is this version stored for play with no network? (sw.js stores every file of a version on install.)
  const PETER_JS = document.currentScript?.src || [...document.scripts].find((s) => /\/peter\/peter\.js/.test(s.src))?.src || '';
  const offlineReady = async () => {
    if (!('serviceWorker' in navigator) || !window.caches) return 'Offline play: not available in this browser.';
    try {
      const ok = (await caches.match('/', { ignoreSearch: true })) && PETER_JS && (await caches.match(PETER_JS));
      return ok ? 'Ready to play offline on this device.' : 'Not ready for offline yet: keep it open a few seconds while the Mac answers.';
    } catch { return 'Offline play: couldn\'t check.'; }
  };
  const openMenu = () => {
    menu.hidden = false; usage('settings:open');
    offlineReady().then((t) => { $('#pm-offline').textContent = t; });
    refresh(); renderSaves();
    api('/api/update/check').then((u) => { if (status) { status.update = u; renderStatus(); } }).catch(() => {});
  };
  const closeMenu = () => { menu.hidden = true; };
  gear.addEventListener('click', (e) => {
    menu.hidden ? openMenu() : closeMenu();
  });
  document.addEventListener('keydown', (e) => {
    if (menu.hidden) return;
    if (e.key === 'Escape') { e.preventDefault(); closeMenu(); }
    // Enter does the default (green) action, Update, unless focus is in the request box or on another control (AW UI rule, 27 Oct 2026).
    const t = document.activeElement;
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && !(t && t.matches('textarea, input, button, select, a'))) {
      const btn = $('#pm-update');
      if (btn.classList.contains('primary') && !btn.disabled) { e.preventDefault(); btn.click(); }
    }
  });
  document.addEventListener('pointerdown', (e) => {
    if (!menu.hidden && !menu.contains(e.target) && !gear.contains(e.target)) closeMenu();
  });

  $('#pm-update').addEventListener('click', async () => {
    const j = status?.job;
    try {
      if (j && j.state === 'running') await api(`/api/jobs/${j.id}/stop`, {});
      else await api('/api/update', {});
    } catch (e) { sayError(`Couldn't update: ${e.message}`, e); }
    refresh();
  });
  $('#pm-saves').addEventListener('click', async (e) => {
    const id = e.target.dataset?.id;
    if (!id) return;
    usage('settings:restore backup');
    try { const s = await api(`/api/saves/${id}`); putSave(s.data, `Restored the game from ${fmt(s.at)}`); }
    catch (err) { sayError(`Couldn't restore: ${err.message}`, err); }
  });
  const openFile = async (file) => {
    try { usage('settings:open save file'); putSave(await file.text(), `Opened ${file.name}`); }
    catch (err) { inlineError($('#pm-open-error'), `Couldn't open it: ${err.message}`, err); }
  };
  $('#pm-open').addEventListener('click', () => $('#pm-file').click());
  $('#pm-file').addEventListener('change', (e) => { if (e.target.files[0]) openFile(e.target.files[0]); });
  menu.addEventListener('dragover', (e) => { e.preventDefault(); menu.classList.add('dragging'); });
  menu.addEventListener('dragleave', () => menu.classList.remove('dragging'));
  menu.addEventListener('drop', (e) => {
    e.preventDefault(); menu.classList.remove('dragging');
    if (e.dataTransfer.files[0]) openFile(e.dataTransfer.files[0]);
  });
  $('#pm-alttab').addEventListener('change', async (e) => {
    try { await api('/api/settings', { hide_from_alttab: e.target.checked }, 'PATCH'); }
    catch (err) { e.target.checked = !e.target.checked; sayError(`Couldn't change Hide from Alt-Tab: ${err.message}`, err); }
  });
  const send = async () => {
    const box = $('#pm-request');
    const pics = box.ranchDropImages ? await box.ranchDropImages.payload() : [];
    if (!box.value.trim() && !pics.length) return;
    try {
      await api('/api/requests', { text: box.value, page: document.title, pictures: pics });
      box.value = ''; if (box.ranchDropImages) box.ranchDropImages.clear(); $('#pm-send-error').hidden = true; closeMenu(); say('Sent to the Mightier than the Sword chat.');
    } catch (err) { inlineError($('#pm-send-error'), `Request not sent: ${err.message}`, err); }
  };
  $('#pm-send').addEventListener('click', send);
  menu.addEventListener('click', (e) => {
    const el = e.target.closest('.error');
    if (!el || el.classList.contains('sent')) return;
    sendError(el.textContent, el._details || details(), (ok) => {
      el.dataset.hint = ok ? 'Sent to MS ✓' : 'The Mac is not answering: it will be sent when it is back';
      if (ok) el.classList.add('sent');
    });
  });
  $('#pm-request').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); }
  });

  // ---------- purple light (ranch-kit code-light.js): pulsing = newer page, solid = server update waiting ----------
  // Started by the live kit (/_kit/kit.js) after this script; it saves the story to the Mac before reloading.
  if (window.RANCH_KIT?.codeLight) window.RANCH_KIT.codeLight.beforeReload = backup;

  // ---------- usage: which game buttons get pressed ----------
  document.addEventListener('click', (e) => {
    const b = e.target.closest?.('#root button');
    if (b) usage('game:' + (b.textContent || b.title || '?').trim().replace(/\s+/g, ' ').slice(0, 40));
  }, true);
})();
