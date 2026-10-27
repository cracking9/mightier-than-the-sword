// Peter's wrapper for Mightier than the Sword: ⚙ Settings (Update, backups, open a save file, Hide from Alt-Tab,
// Request a change), automatic save backups to the Mac, the purple out-of-date light, usage records.
// Every action here has a JSON endpoint (GET /api).
(() => {
  const SAVE_RE = /^mtts/;
  const PAGE = new URL(document.currentScript.src).searchParams.get('v') || '';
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
    if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
    return data;
  };
  const usage = (name) => api('/api/usage', { name }).catch(() => {});

  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});

  // ---------- toast ----------
  const toast = document.createElement('div');
  toast.id = 'peter-toast'; toast.hidden = true; toast.setAttribute('role', 'status');
  let toastTimer;
  const say = (text, ms = 4000) => {
    toast.textContent = text; toast.hidden = false;
    clearTimeout(toastTimer); toastTimer = setTimeout(() => { toast.hidden = true; }, ms);
  };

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
        backupError = e.message; say(`The save couldn't be copied to the Mac: ${e.message}`, 7000);
      });
    }
  };
  setInterval(backup, 20000);
  setTimeout(backup, 3000);
  addEventListener('pagehide', backup);
  document.addEventListener('visibilitychange', () => { if (document.hidden) backup(); });

  const putSave = (data, how) => {
    if (window.mttsCheckSave) window.mttsCheckSave(data);     // the game's own check: shape, cards, rules
    else if (JSON.parse(data)?.game?.edition !== 'chapters-1') throw new Error('This is not a save from this edition of the game.');
    localStorage.setItem('mtts-chapters-1', data);
    sessionStorage.setItem('peter-after-reload', `${how}. Tap “Load local story” to carry on.`);
    location.reload();
  };

  // ---------- ⚙ and its menu ----------
  const gear = document.createElement('button');
  gear.id = 'peter-gear'; gear.type = 'button'; gear.title = 'Settings'; gear.setAttribute('aria-label', 'Settings');
  gear.innerHTML = '⚙<span id="peter-dot" hidden title="A newer version is ready: tap to reload"></span>';
  const menu = document.createElement('div');
  menu.id = 'peter-menu'; menu.hidden = true; menu.setAttribute('role', 'dialog'); menu.setAttribute('aria-label', 'Settings');
  menu.innerHTML = `
    <h3>Version</h3>
    <div class="muted" id="pm-version">…</div>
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
    <textarea id="pm-request" placeholder="What should change? Enter sends."></textarea>
    <div class="row"><button type="button" id="pm-send">Send</button><span class="muted" id="pm-sent"></span></div>`;
  document.body.append(gear, menu, toast);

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
    btn.innerHTML = running ? (j.stop ? 'Stopping…' : 'Stop updating') : 'Update <kbd>↵</kbd>';
    btn.classList.toggle('primary', !running);
    $('#pm-step').textContent = running ? j.step : (j && j.state === 'done' && j.note) || '';
    const err = $('#pm-update-error');
    err.hidden = !(j && j.state === 'failed' && j.kind === 'update');
    if (!err.hidden) err.textContent = `Update failed: ${j.error}`;
    $('#pm-alttab').checked = !!status.settings?.hide_from_alttab;
    if (running && !poll) poll = setInterval(refresh, 1500);
    if (!running && poll) { clearInterval(poll); poll = null; }
  };
  const refresh = async () => {
    try { status = await api('/api/status'); renderStatus(); } catch { $('#pm-version').textContent = 'The Mac is not answering.'; }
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

  const openMenu = () => {
    menu.hidden = false; usage('settings:open');
    refresh(); renderSaves();
    api('/api/update/check').then((u) => { if (status) { status.update = u; renderStatus(); } }).catch(() => {});
  };
  const closeMenu = () => { menu.hidden = true; };
  gear.addEventListener('click', (e) => {
    if (e.target.id === 'peter-dot') { usage('settings:reload for new version'); location.reload(); return; }
    menu.hidden ? openMenu() : closeMenu();
  });
  document.addEventListener('keydown', (e) => {
    if (menu.hidden) return;
    if (e.key === 'Escape') closeMenu();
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
    } catch (e) { $('#pm-update-error').hidden = false; $('#pm-update-error').textContent = e.message; }
    refresh();
  });
  $('#pm-saves').addEventListener('click', async (e) => {
    const id = e.target.dataset?.id;
    if (!id) return;
    usage('settings:restore backup');
    try { const s = await api(`/api/saves/${id}`); putSave(s.data, `Restored the game from ${fmt(s.at)}`); }
    catch (err) { say(`Couldn't restore: ${err.message}`); }
  });
  const openFile = async (file) => {
    const errBox = $('#pm-open-error');
    try { usage('settings:open save file'); putSave(await file.text(), `Opened ${file.name}`); }
    catch (err) { errBox.hidden = false; errBox.textContent = `Couldn't open it: ${err.message}`; }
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
    catch (err) { e.target.checked = !e.target.checked; say(`Couldn't change it: ${err.message}`); }
  });
  const send = async () => {
    const box = $('#pm-request');
    if (!box.value.trim()) return;
    try {
      await api('/api/requests', { text: box.value, page: document.title });
      box.value = ''; closeMenu(); say('Sent to the Mightier than the Sword chat.');
    } catch (err) { $('#pm-sent').textContent = `Not sent: ${err.message}`; }
  };
  $('#pm-send').addEventListener('click', send);
  $('#pm-request').addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); }
  });

  // ---------- purple light: a newer page is ready ----------
  const checkHealth = async () => {
    try {
      const h = await api('/api/health');
      $('#peter-dot').hidden = !(h.page_hash && PAGE && h.page_hash !== PAGE);
    } catch { /* Mac asleep: keep playing from the cache */ }
  };
  setInterval(checkHealth, 30000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) checkHealth(); });

  // ---------- usage: which game buttons get pressed ----------
  document.addEventListener('click', (e) => {
    const b = e.target.closest?.('#root button');
    if (b) usage('game:' + (b.textContent || b.title || '?').trim().replace(/\s+/g, ' ').slice(0, 40));
  }, true);
})();
