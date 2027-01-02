// Keeps the app's own files on the phone so it opens fast. __BUILD__ changes with every version, which replaces the old files.
const C = "qdata-__BUILD__";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;              // Alpaca and everything else: never stored
  const net = () => fetch(e.request, { cache: "no-cache" }).then(r => { if (r.ok) { const c = r.clone(); caches.open(C).then(x => x.put(e.request, c)); } return r; });
  if (/\/(companies|globe-infra)\.json$/.test(u.pathname)) { e.respondWith(net().catch(() => caches.match(e.request))); return; }          // new twice a day
  e.respondWith(e.request.mode === "navigate" ? net().catch(() => caches.match(e.request, { ignoreSearch: true }))   // the page itself: newest first
    : caches.open(C).then(c => c.match(e.request)).then(r => r || net()));
});
