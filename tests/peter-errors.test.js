import { describe, it, expect, vi } from 'vitest';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

// Run the actual wrapper with in-memory DOM/storage and a fake transport; no server or live saves.
const source = readFileSync(new URL('../peter/web/peter.js', import.meta.url), 'utf8');
function wrapper(fetch) {
  const elements = new Map();
  const element = () => ({
    hidden: false, style: {}, textContent: '', dataset: {}, value: '', children: [], listeners: {},
    classList: { contains: () => false, add() {}, remove() {}, toggle() {} },
    setAttribute() {}, addEventListener(name, fn) { this.listeners[name] = fn; },
    append() {}, prepend() {}, replaceChildren(...children) { this.children = children; },
    querySelector() { return element(); },
  });
  const get = (key) => {
    if (!elements.has(key)) elements.set(key, element());
    return elements.get(key);
  };
  const storage = () => {
    const data = new Map();
    return { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => data.set(k, v), removeItem: (k) => data.delete(k) };
  };
  const localStorage = storage(), events = {}, intervals = [], created = [];
  const document = {
    currentScript: { src: 'http://example.invalid/peter.js' },
    createElement: () => { const el = element(); created.push(el); return el; }, querySelector: get, body: { append() {} },
    addEventListener() {},
  };
  runInNewContext(source, {
    window: {}, document, URL, navigator: { userAgent: 'test', maxTouchPoints: 0 },
    location: { pathname: '/', hash: '' }, localStorage, sessionStorage: storage(), fetch,
    addEventListener: (name, fn) => { events[name] = fn; },
    setInterval: (fn, ms) => { intervals.push({ fn, ms }); }, setTimeout() {}, clearTimeout() {}, clearInterval() {},
  });
  return { localStorage, events, intervals, get, created };
}
const ok = (data = {}) => ({ ok: true, json: async () => data });
const queueKey = 'peter-error-queue';

describe('wrapper error reports', () => {
  it('preserves an offline report appended while an earlier report is replaying', async () => {
    let release;
    const sent = [];
    const w = wrapper(async (path, options) => {
      const report = JSON.parse(options.body);
      sent.push(report.message);
      if (sent.length === 1) await new Promise((resolve) => { release = resolve; });
      return ok();
    });
    w.localStorage.setItem(queueKey, JSON.stringify([{ message: 'first' }]));
    const flushing = w.events.online();
    w.localStorage.setItem(queueKey, JSON.stringify([{ message: 'first' }, { message: 'second' }]));
    // A periodic replay overlapping the online replay must not send the first report twice.
    await w.intervals.find((x) => x.ms === 60000).fn();
    expect(sent).toEqual(['first']);
    release();
    await flushing;
    expect(sent).toEqual(['first', 'second']);
    expect(w.localStorage.getItem(queueKey)).toBeNull();
  });

  it('keeps the failed report for a later replay', async () => {
    let online = false;
    const w = wrapper(async () => { if (!online) throw new Error('offline'); return ok(); });
    const q = JSON.stringify([{ message: 'retry me' }]);
    w.localStorage.setItem(queueKey, q);
    await w.events.online();
    expect(w.localStorage.getItem(queueKey)).toBe(q);
    online = true;
    await w.events.online();
    expect(w.localStorage.getItem(queueKey)).toBeNull();
  });

  it('ignores a stored queue with the wrong JSON shape', async () => {
    const w = wrapper(async () => { throw new Error('should not send'); });
    w.localStorage.setItem(queueKey, 'null');
    await expect(w.events.online()).resolves.toBeUndefined();
  });

  it('keeps an Update refusal visible after the automatic status refresh', async () => {
    const w = wrapper(async (path) => path === '/api/update'
      ? { ok: false, status: 409, json: async () => ({ error: 'Already running' }) }
      : ok({ settings: {} }));
    await w.get('#pm-update').listeners.click();
    await vi.waitFor(() => expect(w.get('#pm-update-error').hidden).toBe(true));
    const errorBox = w.created.find((el) => el.id === 'peter-errors');
    expect(errorBox.children).toHaveLength(1);
    expect(errorBox.children[0].innerHTML).toContain("Couldn&#39;t update: Already running");
  });
});
