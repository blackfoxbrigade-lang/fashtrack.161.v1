// Starts every download the first screen needs before app.js runs, so they arrive in parallel:
// the release manifest, the data files it lists, the world borders and (only if the 3D view will be used) the globe library.
(function () {
  const E = window.__early = { files: {} };
  const T = u => fetch(u, { cache: "no-cache" }).then(r => r.ok ? r.text() : null).catch(() => null);
  E.rel = T("data/release.json?t=" + Date.now());          // never a stale copy from the CDN
  ["data/countries.json", "data/events.json", "data/places.json", "data/meta.json", "data/entities.json", "data/activity.json",
   "data/social.json", "data/corrections.json", "data/coverage.json", "imagery/meta.json", "site.json", "geo/world.json"].forEach(u => { E.files[u] = T(u) });
  let pref = {};
  try { pref = JSON.parse(localStorage.getItem("wwam.prefs") || "{}") } catch (e) { }
  const gl = () => { try { const c = document.createElement("canvas"), x = c.getContext("webgl2") || c.getContext("webgl"); if (!x) return false; const l = x.getExtension("WEBGL_lose_context"); if (l) l.loseContext(); return true } catch (e) { return false } };
  const lowMem = navigator.deviceMemory && navigator.deviceMemory < 2;
  E.webgl = gl();
  if (pref.mode === "3d" || ((!pref.mode || pref.mode === "auto") && E.webgl && !lowMem)) {
    E.globe = new Promise((ok, no) => { const s = document.createElement("script"); s.src = "vendor/globe.gl-2.46.2.min.js"; s.async = true;
      s.onload = () => typeof window.Globe === "function" ? ok() : no(new Error("globe library did not initialise")); s.onerror = () => no(new Error("globe library failed to download"));
      document.head.appendChild(s) });
    E.globe.catch(() => { });
  }
})();
