// Mightier than the Sword: plays offline on the iPad. On install it stores every file of this version (the list comes
// from the server), so the game opens with no network at all after one visit (Peter, 9 Nov 2026: "play it offline on my
// iPad"). Online it is network first, giving up after 3 s (the Mac asleep, or Tailscale up but unreachable) and using
// the stored copy. Saves stay in the iPad's own storage and are copied to the Mac when it answers again.
const CACHE = 'mtts-__VERSION__';
const FILES = __PRECACHE__;
const WAIT_MS = 3000;

self.addEventListener('install', (e) => {
  // Each file on its own, so one missing file doesn't stop the rest from being stored.
  e.waitUntil(caches.open(CACHE).then((c) => Promise.all(FILES.map((u) =>
    fetch(u, { cache: 'no-store' }).then((r) => r.ok && c.put(u, r)).catch(() => {})))));
  self.skipWaiting();
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k.startsWith('mtts-') && k !== CACHE).map((k) => caches.delete(k)))));
  self.clients.claim();
});

const stored = (req, url) => caches.open(CACHE)
  .then((c) => c.match(req, { ignoreSearch: url.pathname === '/' }).then((r) => r || (req.mode === 'navigate' ? c.match('/') : undefined)))
  .then((r) => r || caches.match(req, { ignoreSearch: url.pathname === '/' }));

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api/')) return;
  e.respondWith((async () => {
    const net = fetch(e.request).then((r) => {
      if (r.ok) { const copy = r.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy)); }
      return r;
    });
    const late = new Promise((res) => setTimeout(res, WAIT_MS));
    try {
      const r = await Promise.race([net, late]);
      if (r) return r;
      return (await stored(e.request, url)) || await net;    // slow network: the stored copy, else keep waiting
    } catch {
      const r = await stored(e.request, url);
      if (r) return r;
      throw new Error('offline and not stored');
    }
  })());
});
