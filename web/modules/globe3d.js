/* WWAM 3D globe renderer (globe.gl / WebGL). Loaded only when the 3D view is used, after app.js; classic script that
   shares app.js's global scope (no build step). makeGlobe(el) returns the same renderer API as makeFlat and makeTable. */
/* ---------- renderer 1: 3D globe (globe.gl / WebGL) ---------- */
async function makeGlobe(el) {
  await loadGlobeLib();
  if (!webglOK()) throw new Error("3D graphics (WebGL) are not available in this browser");
  let H = null, TILES = false, wasClose = false, paintT = null, dead = false, fullRes = null;
  const TIP = t => `<div style="font:13px Public Sans,sans-serif;background:#07131aee;color:#e6edf0;padding:4px 8px;border-radius:4px;max-width:260px">${t}</div>`;
  const g = Globe()(el).backgroundColor("rgba(0,0,0,0)").atmosphereColor("#7fb7c9").atmosphereAltitude(.2)
    .polygonCapColor(d => {
      if (d.__adm) { const p = PL[d.id], a = ALT < .2 ? "38" : "a8"; return p ? col(p.pressure) + (H === d ? "e0" : a) : H === d ? "rgba(93,182,214,.3)" : "rgba(255,255,255,.03)" }
      // up close, country fills are drawn as coarse flat facets that cut across the map: outlines only below country altitude
      if (ALT < 1.0) return H === d && d.id !== FOCUS ? "rgba(93,182,214,.12)" : "rgba(0,0,0,0)";
      const f = fillFor(d.id); return S.co && f ? f + (H === d ? "e0" : "a0") : H === d ? "rgba(93,182,214,.3)" : "rgba(0,0,0,0)" })
    .polygonSideColor(() => "rgba(0,0,0,0)")
    .polygonStrokeColor(d => d.__adm ? "rgba(255,255,255,.6)" : S.cb ? "rgba(255,255,255,.4)" : "rgba(0,0,0,0)")
    .polygonAltitude(d => d.__adm ? .007 : ALT < 1.0 ? .002 : D.c[d.id] ? .006 : .003)   // states sit above country caps when zoomed in
    .polygonCapCurvatureResolution(d => d.__adm ? 1 : 5)
    .polygonLabel(d => {
      if (d.__adm) { const p = PL[d.id]; return TIP(`<b>${esc(d.properties.n)}</b><br>${p ? "Local pressure " + p.pressure + " (" + lab(p.pressure) + "), " + p.events + " reports" : "No local score yet"}<br><span style="opacity:.7">Click for details</span>`) }
      return TIP(`<b>${esc(d.properties.name)}</b>: ${esc(ovText(d.id))}`) })
    .onPolygonHover(d => { H = d; g.polygonCapColor(g.polygonCapColor()) })
    .onPolygonClick(d => { location.hash = d.__adm ? placeHref(d.id, d.__c) : "#/c/" + d.id })
    .pointLat("lat").pointLng("lng").pointColor(d => d.pressure != null ? col(d.pressure) : "rgba(230,237,240,.75)")
    .pointAltitude(d => d.pressure != null ? .012 + d.pressure / 1400 : .004)
    .pointRadius(d => d.pressure != null ? (d.kind === "city" ? .28 : .42) * Math.min(1, ALT * 1.6 + .25) + d.pressure / 300 * Math.min(1, ALT + .3) : Math.max(.025, Math.min(.18, Math.sqrt(d.pop) / 9000)) * Math.min(1, ALT * 3 + .2))
    .pointResolution(8)
    .pointLabel(d => TIP(`<b>${esc(d.name)}</b>, ${esc(d.country)}<br>${d.pressure != null ? "Local pressure " + d.pressure + " (" + lab(d.pressure) + ")" : "No local score yet" + (d.pop ? " · pop. " + fmtPop(d.pop) : "")}`))
    .onPointClick(d => { location.hash = placeHref(d.id, d.c3) })
    .labelLat(d => d.la).labelLng(d => d.lo).labelText(d => d.t).labelSize(d => d.s).labelDotRadius(0).labelAltitude(.012).labelColor(d => d.col || "#fff").labelResolution(2)
    .onLabelClick(d => { location.hash = d.h })
    .ringLat(d => d.la).ringLng(d => d.lo).ringColor(() => t => `rgba(217,83,79,${1 - t})`).ringMaxRadius(5).ringPropagationSpeed(2).ringRepeatPeriod(1600);
  g.globeMaterial().color.set("#0b2230");
  g.polygonsData(LAND);
  g.onZoom(moved);
  const ct = g.controls(); ct.autoRotateSpeed = .25;
  const setRot = () => { ct.autoRotate = $("#cr").checked && !RM() && ALT >= 1.4 };
  setRot();
  el.onpointerdown = () => { ct.autoRotate = false; $("#cr").checked = false };
  // a lost graphics context (driver reset, memory pressure) must not leave a dead canvas: fall back to 2D
  const r = typeof g.renderer === "function" ? g.renderer() : null, canvas = r && r.domElement;
  const onLost = e => { e.preventDefault(); if (!dead) setMode("2d", "The 3D view stopped because the graphics context was lost. Showing the 2D map.", true) };
  if (canvas && canvas.addEventListener) canvas.addEventListener("webglcontextlost", onLost);
  const onVis = () => { try { document.hidden ? g.pauseAnimation() : g.resumeAnimation() } catch (e) { } };
  document.addEventListener("visibilitychange", onVis);
  // imagery: real NASA mosaic if available, generated texture otherwise; live day/night shading
  const light = PREF.light || saveData(), SMALL = matchMedia("(max-width: 820px)").matches || lowMemory() || light;
  const W = SMALL ? 2048 : 4096, HT = W / 2, MW = 360, MH = 180;
  const cv = document.createElement("canvas"); cv.width = W; cv.height = HT;
  const bcv = document.createElement("canvas"); bcv.width = W; bcv.height = HT;
  const mcv = document.createElement("canvas"); mcv.width = MW; mcv.height = MH;
  let base = false;
  const ss = (a, b, x) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x) };
  function sun() { const t = Date.now() / 86400000 + 2440587.5 - 2451545, r = Math.PI / 180, L = 280.46 + .9856474 * t, gm = (357.528 + .9856003 * t) * r, lam = (L + 1.915 * Math.sin(gm) + .02 * Math.sin(2 * gm)) * r, ep = (23.439 - 4e-7 * t) * r; const dec = Math.asin(Math.sin(ep) * Math.sin(lam)), ra = Math.atan2(Math.cos(ep) * Math.sin(lam), Math.cos(lam)) / r, gst = 280.46061837 + 360.98564736629 * t; return { dec, lng: (((ra - gst) % 360) + 540) % 360 - 180 } }
  const TEX = () => { try { const m = g.globeMaterial().map; return m && m.image ? m : null } catch (e) { return null } };
  function paint() {
    if (!base || dead) return; const t0 = performance.now(), c = cv.getContext("2d");
    c.drawImage(bcv, 0, 0);
    if (S.cn && !light) {
      // 64,800 mask pixels instead of 8 million image pixels; the browser scales the mask smoothly
      const s = sun(), r = Math.PI / 180, sd = Math.sin(s.dec), cd = Math.cos(s.dec), m = mcv.getContext("2d"), o = m.createImageData(MW, MH), d = o.data;
      for (let y = 0; y < MH; y++) { const la = (90 - (y + .5) / MH * 180) * r, a = Math.sin(la) * sd, b = Math.cos(la) * cd; for (let x = 0; x < MW; x++) { const f = ss(-.1, .1, a + b * Math.cos(((x + .5) / MW * 360 - 180 - s.lng) * r)), i = (y * MW + x) * 4; d[i] = 3; d[i + 1] = 9; d[i + 2] = 22; d[i + 3] = (1 - f) * 220 } }
      m.putImageData(o, 0, 0); c.imageSmoothingEnabled = true; c.drawImage(mcv, 0, 0, W, HT);
    }
    const tex = TEX();       // after the first upload, update the existing texture in place
    if (tex) { tex.image = cv; tex.needsUpdate = true } else g.globeImageUrl(cv.toDataURL("image/jpeg", .9));
    PERF.paint_ms = Math.round(performance.now() - t0); PERF.paint_mode = tex ? "texture" : "dataurl";
  }
  function generated(note) {
    const c = cv.getContext("2d"), gr = c.createLinearGradient(0, 0, 0, HT); gr.addColorStop(0, "#0f3a55"); gr.addColorStop(.5, "#0a3a5e"); gr.addColorStop(1, "#0f3a55"); c.fillStyle = gr; c.fillRect(0, 0, W, HT); c.fillStyle = "#4b6b45";
    LAND.forEach(f => { c.beginPath(); (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).forEach(po => po.forEach(r => r.forEach((p, i) => { const x = (p[0] + 180) / 360 * W, y = (90 - p[1]) / 180 * HT; i ? c.lineTo(x, y) : c.moveTo(x, y) }))); c.fill("evenodd") });
    bcv.getContext("2d").drawImage(cv, 0, 0); base = true; paint(); $("#imgnote").textContent = note;
  }
  function imagery() {
    if (light) { generated("Lightweight mode: simple land and sea texture, no satellite imagery."); return }
    // small image first (fast first paint), then full resolution on large screens; canvas size never changes
    const d = D.img && D.img.date, credit = (d ? "Imagery: NASA VIIRS daily mosaic, " + d : "Imagery: NASA Blue Marble (daily mosaic unavailable)") + ". Credit: NASA EOSDIS GIBS.";
    const v = Math.floor(Date.now() / 3.6e6);
    // WebP when the pipeline produced it (JPEG if it fails to load); the 4K image only once someone zooms in
    const ext = D.img && D.img.webp ? "webp" : "jpg";
    const get = (name, fmt) => { const im = new Image(); im.crossOrigin = "anonymous";
      im.onload = () => { if (dead) return; bcv.getContext("2d").drawImage(im, 0, 0, W, HT); base = true; if (!PERF.imagery_ms) PERF.imagery_ms = Math.round(performance.now() - PERF.t_img); PERF.imagery_file = name + "." + fmt; paint(); $("#imgnote").textContent = credit };
      im.onerror = () => { if (fmt === "webp") return get(name, "jpg"); if (!base && LAND.length) generated("Imagery: generated fallback (satellite imagery could not be downloaded)") };
      im.src = `imagery/${name}.${fmt}?${v}` };
    PERF.t_img = performance.now();
    get("earth-2k", ext);
    fullRes = SMALL ? null : () => get("earth", ext);
  }
  // sharp imagery when zoomed in: NASA GIBS tiles (VIIRS, ~250-375 m per pixel), no key needed
  function tiles(on) {
    on = on && !light;
    if (on === TILES || typeof g.globeTileEngineUrl !== "function") return;
    TILES = on; api.tiles = on;
    const layer = (D.img && /VIIRS/.test(D.img.layer || "")) ? D.img.layer : "VIIRS_NOAA21_CorrectedReflectance_TrueColor";
    const day = (D.img && D.img.date) || new Date(Date.now() - 864e5).toISOString().slice(0, 10);
    if (on) g.globeTileEngineMaxLevel(9).globeTileEngineUrl((x, y, l) => `https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/${layer}/default/${day}/GoogleMapsCompatible_Level9/${l}/${y}/${x}.jpg`);
    else g.globeTileEngineUrl(null);
    $("#imgnote").dataset.tiles = on ? "1" : "";
  }
  const api = {
    kind: "3d", tiles: false,
    render() {
      const close = ALT < 1.0; if (close !== wasClose) { wasClose = close; g.polygonCapColor(g.polygonCapColor()).polygonAltitude(g.polygonAltitude()) }
      const { adm, pts, labels } = layerData();
      g.polygonsData(adm.length ? LAND.concat(adm) : LAND).pointsData(pts).labelsData(labels);
      g.ringsData(LEVEL === "world" && !RM() ? scored().filter(c => CEN[c.id] && c.adjustment >= 6).map(c => ({ la: CEN[c.id][1], lo: CEN[c.id][0] })) : []);
      tiles(ALT < .45 && S.ct); setRot();
      if (fullRes && ALT < 1.3) { const f = fullRes; fullRes = null; f() }      // sharper base image when zoomed in
    },
    recolor() { g.polygonCapColor(g.polygonCapColor()).polygonStrokeColor(g.polygonStrokeColor()) },
    fit() { g.width(el.clientWidth).height(el.clientHeight) },
    fly(lat, lng, altitude, ms) {
      if (altitude < 1.4) { ct.autoRotate = false; const c = $("#cr"); if (c) c.checked = false }   // otherwise the place drifts out of view
      g.pointOfView({ lat, lng, altitude }, ms); setTimeout(() => { if (dead) return; const p = g.pointOfView(); POV = p; ALT = p.altitude; updateLevel() }, (ms || 0) + 80);
    },
    imagery, paint: () => paint(), setRot,
    destroy() {
      dead = true; clearInterval(paintT); ro.disconnect(); el.onpointerdown = null; document.removeEventListener("visibilitychange", onVis);
      if (canvas && canvas.removeEventListener) canvas.removeEventListener("webglcontextlost", onLost);
      try { if (g._destructor) g._destructor() } catch (e) { }
      try { if (r && r.dispose) r.dispose(); if (r && r.forceContextLoss) r.forceContextLoss() } catch (e) { }
      el.innerHTML = ""; el.removeAttribute("data-globe-stub");
    }
  };
  const ro = new ResizeObserver(() => { if (!dead) api.fit() }); ro.observe(el); api.fit();
  imagery();
  paintT = setInterval(() => { if (base && !document.hidden) paint() }, 3e5);
  return api;
}
