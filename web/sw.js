/* Service worker: offline app shell, network-first data. Bump VERSION to force clients to refresh the shell. */
const VERSION = "wwam-v8";
const SHELL = ["./", "index.html", "early.js", "app.js", "manifest.webmanifest", "site.json", "icons/icon-192.png"];
self.addEventListener("install", e => { e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())) });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim())) });
self.addEventListener("fetch", e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== "GET") return;
  const sameOrigin = u.origin === location.origin;
  const isData = sameOrigin && (u.pathname.includes("/data/") || u.pathname.includes("/imagery/"));
  if (isData || sameOrigin && /\.(html|js|json)$/.test(u.pathname)) {          // network first, cache fallback
    e.respondWith(fetch(r).then(res => { const copy = res.clone(); caches.open(VERSION).then(c => c.put(r, copy)); return res }).catch(() => caches.match(r)));
  } else if (u.hostname.endsWith("jsdelivr.net") || u.hostname.endsWith("gstatic.com") || u.hostname.endsWith("googleapis.com")) {   // libraries and fonts: cache first
    e.respondWith(caches.match(r).then(hit => hit || fetch(r).then(res => { const copy = res.clone(); caches.open(VERSION).then(c => c.put(r, copy)); return res })));
  }
});
