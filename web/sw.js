/* Service worker: offline app shell and the last verified data release.
   Every cache name starts with "wwam:<scope path>:" so this site never touches caches of other apps on the same
   origin (all GitHub Pages projects of an account share one origin). Bump VERSION to refresh the shell. */
const VERSION = "v19";
const SCOPE = new URL(self.registration.scope).pathname;
const PFX = "wwam:" + SCOPE + ":";
const C = { shell: PFX + "shell-" + VERSION, data: PFX + "data", geo: PFX + "geo", img: PFX + "img" };
const LIMIT = { data: 40, geo: 80, img: 4 };           // entries per cache: storage stays bounded
const SHELL = ["./", "index.html", "early.js", "modules/evidence.js", "app.js", "modules/views.js", "modules/globe3d.js", "modules/network.js", "modules/research.js", "i18n/fr.json", "i18n/es.json", "i18n/de.json", "i18n/pt.json", "i18n/it.json", "i18n/pl.json", "i18n/uk.json", "i18n/ru.json", "i18n/ar.json", "i18n/hi.json", "i18n/zh.json", "manifest.webmanifest", "site.json", "icons/icon-192.png", "geo/world.json",
  "fonts/public-sans-latin-400-normal.woff2", "fonts/public-sans-latin-600-normal.woff2", "fonts/newsreader-latin-500-normal.woff2", "fonts/newsreader-latin-700-normal.woff2"];
const LEGACY = /^wwam-v\d+$/;                          // caches this site created before v10

self.addEventListener("install", e => { e.waitUntil(caches.open(C.shell).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())) });
self.addEventListener("activate", e => {
  const keep = new Set(Object.values(C));
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => (k.startsWith(PFX) && !keep.has(k)) || LEGACY.test(k)).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("message", e => {
  if (e.data && e.data.type === "clear") e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith(PFX)).map(k => caches.delete(k)))));
});

async function trim(name, max) { const c = await caches.open(name), ks = await c.keys(); for (let i = 0; i < ks.length - max; i++) await c.delete(ks[i]) }
const okToStore = res => res && res.ok && res.status === 200 && res.type !== "opaque";
const bare = req => { const u = new URL(req.url); u.search = ""; return u.href };   // ?r=<release> and ?t= variants share one entry

// network first; store only good responses; fall back to the stored copy
async function networkFirst(req, cache, key, max) {
  try {
    const res = await fetch(req);
    if (okToStore(res)) { const c = await caches.open(cache); await c.put(key, res.clone()); if (max) trim(cache, max) }
    else if (!res.ok) { const hit = await caches.match(key); if (hit) return hit }     // never replace good data with an error page
    return res;
  } catch (err) {
    const hit = await caches.match(key); if (hit) return hit;
    throw err;
  }
}
async function cacheFirst(req, cache, max) {
  const hit = await caches.match(req); if (hit) return hit;
  const res = await fetch(req);
  if (okToStore(res)) { const c = await caches.open(cache); await c.put(req, res.clone()); if (max) trim(cache, max) }
  return res;
}

// stored copy now, refreshed in the background (boundaries and place lists change rarely)
function staleWhileRevalidate(e, req, cache, max) {
  const net = fetch(req).then(async res => { if (okToStore(res)) { const c = await caches.open(cache); await c.put(req, res.clone()); if (max) await trim(cache, max) } return res });
  return caches.match(req).then(hit => { if (hit) { e.waitUntil(net.catch(() => { })); return hit } return net });
}

self.addEventListener("fetch", e => {
  const r = e.request; if (r.method !== "GET") return;
  const u = new URL(r.url);
  if (u.origin !== location.origin || !u.pathname.startsWith(SCOPE)) return;        // other sites and other apps: untouched
  const p = u.pathname.slice(SCOPE.length);
  if (r.mode === "navigate" && p !== "" && p !== "index.html") return;            // opening a download (CSV, ZIP, feed): plain network, never stored as the page
  if (r.mode === "navigate") {
    // the page itself, including the bare directory URL the installed app starts from
    e.respondWith(networkFirst(r, C.shell, new URL("index.html", self.registration.scope).href).catch(() => caches.match(new URL("./", self.registration.scope).href)));
  } else if (p.startsWith("data/") || p === "imagery/meta.json" || p === "site.json") {
    e.respondWith(networkFirst(r, C.data, bare(r), LIMIT.data));
  } else if (p.startsWith("imagery/")) {
    e.respondWith(networkFirst(r, C.img, bare(r), LIMIT.img));
  } else if (p.startsWith("vendor/") || p.startsWith("fonts/")) {
    e.respondWith(cacheFirst(r, C.shell));                                           // versioned file names: never change
  } else if (p.startsWith("geo/")) {
    e.respondWith(p === "geo/world.json" ? networkFirst(r, C.shell, bare(r)) : staleWhileRevalidate(e, r, C.geo, LIMIT.geo));
  } else if (/\.(html|js|json|webmanifest|png)$/.test(p)) {
    e.respondWith(networkFirst(r, C.shell, bare(r)));
  }
});
