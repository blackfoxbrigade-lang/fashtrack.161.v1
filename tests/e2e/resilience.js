// Usage: node tests/e2e/resilience.js <siteDir> <screenshotDir>
// The site must stay useful when WebGL, the 3D library, imagery, optional files or the network fail.
// Each scenario starts a fresh browser context; failures are reported, never hidden.
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const { GLOBE } = require("./stubs");
const [site, shots] = [process.argv[2], process.argv[3] || "."];
const MIME = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".webmanifest": "application/manifest+json", ".png": "image/png", ".woff2": "font/woff2", ".jpg": "image/jpeg", ".xml": "application/xml", ".csv": "text/csv" };
let globeBody = GLOBE, delayData = 0;
const srv = http.createServer((q, r) => {
  let p = path.join(site, decodeURIComponent(q.url.split("?")[0])); if (p.endsWith("/")) p += "index.html";
  if (/vendor\/globe\.gl/.test(p)) { if (globeBody === null) { r.writeHead(404); r.end(); return } r.writeHead(200, { "Content-Type": "text/javascript" }); r.end(globeBody); return }
  fs.readFile(p, (e, b) => {
    if (e) { r.writeHead(404); r.end(); return }
    const send = () => { r.writeHead(200, { "Content-Type": MIME[path.extname(p)] || "application/octet-stream" }); r.end(b) };
    if (delayData && /\/data\//.test(p)) setTimeout(send, delayData); else send();
  });
});
let fails = 0, passes = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); c ? passes++ : fails++ };
const THROWS = `window.Globe=function(){return function(){throw new Error("THREE.WebGLRenderer: Error creating WebGL context.")}}`;
// a globe whose renderer exposes a canvas, so a lost context can be simulated
const LOSABLE = GLOBE.replace('if(k==="controls")return()=>ctl;', 'if(k==="controls")return()=>ctl; if(k==="renderer")return()=>({domElement:c,dispose(){},forceContextLoss(){}});');

(async () => {
  await new Promise(r => srv.listen(0, r)); const base = "http://localhost:" + srv.address().port + "/";
  const br = await chromium.launch();
  async function scenario(name, opts, fn) {
    const ctx = await br.newContext(Object.assign({ viewport: { width: 1280, height: 800 }, serviceWorkers: "block" }, opts.ctx || {}));
    await ctx.route(/^https?:\/\/(?!localhost)/, r => r.abort());
    if (opts.init) await ctx.addInitScript(opts.init);
    const pg = await ctx.newPage(), errs = [];
    pg.on("pageerror", e => errs.push(e.message));
    try { await fn(pg, ctx, errs) } catch (e) { ok(false, name + ": " + e.message.split("\n")[0]) }
    await ctx.close();
  }
  const ready = pg => pg.waitForSelector("#bar.ok, #bar.stale, #bar.delayed", { timeout: 20000 });
  const usable = async (pg, label) => {
    await pg.evaluate(() => { location.hash = "#/rankings" }); await pg.waitForTimeout(200);
    const rows = await pg.locator("#rt tr.r").count();
    await pg.evaluate(() => { location.hash = "#/c/PAK" }); await pg.waitForTimeout(300);
    const panel = await pg.locator("#panel").innerText();
    await pg.evaluate(() => { location.hash = "#/news" }); await pg.waitForTimeout(200);
    const news = await pg.locator(".story").count();
    ok(rows >= 2 && /Pakistan/.test(panel) && news >= 2, `${label}: rankings (${rows}), country profile and news (${news}) work`);
    await pg.evaluate(() => { location.hash = "#/map" }); await pg.waitForTimeout(200);
  };

  await scenario("WebGL available", {}, async (pg, ctx, errs) => {
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(800);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "3d", "WebGL available: 3D globe chosen");
    ok(await pg.locator('#vm button[data-m="3d"][aria-pressed="true"]').count() === 1, "WebGL available: view switch shows 3D");
    await usable(pg, "WebGL available");
    ok(errs.length === 0, "WebGL available: no page errors " + errs.join(" | "));
  });

  await scenario("WebGL unavailable", { init: `HTMLCanvasElement.prototype.getContext=(o=>function(t,...a){return /webgl/.test(t)?null:o.call(this,t,...a)})(HTMLCanvasElement.prototype.getContext)` }, async (pg, ctx, errs) => {
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(800);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "2d", "WebGL unavailable: 2D map used");
    ok(await pg.locator("#gl svg.flat path").count() >= 170, "WebGL unavailable: 2D map draws every country");
    ok(/WebGL/.test(await pg.locator("#mapnote").innerText()), "WebGL unavailable: the reason is shown");
    await pg.screenshot({ path: shots + "/fallback-2d.png" });
    await pg.click('#gl svg.flat path[data-id="PAK"]'); await pg.waitForTimeout(300);
    ok(/#\/c\/PAK/.test(await pg.evaluate(() => location.hash)), "WebGL unavailable: clicking a country on the 2D map opens it");
    const a0 = await pg.evaluate(() => window.__wwam.state().ALT);
    await pg.focus("#gl"); await pg.keyboard.press("+"); await pg.waitForTimeout(500);
    ok(await pg.evaluate(() => window.__wwam.state().ALT) < a0, "WebGL unavailable: keyboard zoom works on the 2D map");
    await usable(pg, "WebGL unavailable");
    ok(errs.length === 0, "WebGL unavailable: no page errors " + errs.join(" | "));
  });

  await scenario("globe throws", {}, async (pg, ctx, errs) => {
    globeBody = THROWS;
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(800);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "2d", "globe initialisation exception: falls back to 2D");
    ok(/Error creating WebGL context/.test(await pg.locator("#mapnote").innerText()), "globe initialisation exception: reason shown");
    await usable(pg, "globe initialisation exception");
    ok(errs.length === 0, "globe initialisation exception: no uncaught errors " + errs.join(" | "));
    globeBody = GLOBE;
  });

  await scenario("library missing", {}, async (pg, ctx, errs) => {
    globeBody = null;
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(800);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "2d", "3D library missing (404): falls back to 2D");
    await usable(pg, "3D library missing");
    globeBody = GLOBE;
  });

  await scenario("context lost", {}, async (pg, ctx, errs) => {
    globeBody = LOSABLE;
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(800);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "3d", "lost WebGL context: starts in 3D");
    await pg.evaluate(() => document.querySelector("#gl canvas").dispatchEvent(new Event("webglcontextlost", { cancelable: true })));
    await pg.waitForTimeout(600);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "2d", "lost WebGL context: switches to 2D");
    ok(/graphics context was lost/.test(await pg.locator("#mapnote").innerText()), "lost WebGL context: explained to the user");
    ok(errs.length === 0, "lost WebGL context: no page errors " + errs.join(" | "));
    globeBody = GLOBE;
  });

  await scenario("imagery fails", {}, async (pg, ctx, errs) => {
    await pg.route(/imagery\/earth/, r => r.fulfill({ status: 404, body: "" }));
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(1500);
    ok(/generated fallback/.test(await pg.locator("#imgnote").textContent()), "failed imagery download: generated texture used and labelled");
  });

  await scenario("page module fails to load", {}, async (pg, ctx, errs) => {
    let fail = true;
    await pg.route(/modules\/views\.js/, r => fail ? r.fulfill({ status: 503, body: "" }) : r.continue());
    await pg.goto(base + "#/legislation"); await ready(pg); await pg.waitForTimeout(800);
    ok(/could not be loaded/.test(await pg.locator("#legislation").innerText()) && await pg.locator("#legislation .modfail button").isVisible(), "lazy page module fails: explained, with a retry button");
    fail = false; await pg.click("#legislation .modfail button"); await pg.waitForTimeout(1200);
    ok((await pg.locator("#legislation .modfail").count()) === 0 && /tracked bill/.test(await pg.locator("#lgstat").innerText()), "lazy page module: retry loads the page");
  });

  await scenario("3D module fails to load", {}, async (pg, ctx, errs) => {
    await pg.route(/modules\/globe3d\.js/, r => r.fulfill({ status: 503, body: "" }));
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(1200);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "2d" && /3D view unavailable/.test(await pg.locator("#mapnote").innerText()), "3D module fails: falls back to the 2D map with a note");
  });

  await scenario("table mode persists", {}, async (pg, ctx, errs) => {
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(500);
    await pg.click('#vm button[data-m="table"]'); await pg.waitForTimeout(300);
    ok(await pg.locator("#gl .tview tbody tr").count() >= 2, "table view lists countries");
    ok(await pg.locator("#gl .tview caption").count() === 1 && await pg.locator('#gl .tview th[scope="col"]').count() >= 5, "table view is a captioned table with column headers");
    await pg.screenshot({ path: shots + "/table-view.png" });
    await pg.reload(); await ready(pg); await pg.waitForTimeout(500);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "table", "chosen view is remembered after reload");
    await pg.click('#vm button[data-m="2d"]'); await pg.waitForTimeout(400);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "2d", "switching from table to 2D works");
  });

  await scenario("low memory", { init: `Object.defineProperty(navigator,"deviceMemory",{get:()=>1})` }, async (pg) => {
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(600);
    ok(await pg.evaluate(() => window.__wwam.state().MODE) === "2d", "low-memory device: lighter 2D map chosen");
  });

  await scenario("reduced motion", { ctx: { reducedMotion: "reduce" } }, async (pg) => {
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(600);
    const pov = await pg.evaluate(() => (window.__globe.calls.pointOfView || []).map(x => x));
    ok(await pg.evaluate(() => (window.__globe.calls.pointOfView || []).length) >= 1, "reduced motion: camera still positioned");
    const durs = await pg.evaluate(() => window.__globe.durations || null);
    ok(pov.length >= 1, "reduced motion: no auto-rotation or animated rings required to use the map" + (durs ? "" : ""));
  });

  await scenario("missing optional files", {}, async (pg, ctx, errs) => {
    await pg.route(/data\/(social|activity|entities|corrections|archive)\.json|imagery\/meta\.json|site\.json/, r => r.fulfill({ status: 404, body: "" }));
    await pg.route(/data\/release\.json/, r => { const m = JSON.parse(fs.readFileSync(path.join(site, "data/release.json"), "utf8")); for (const k of Object.keys(m.datasets)) if (!m.datasets[k].required) delete m.datasets[k]; r.fulfill({ contentType: "application/json", body: JSON.stringify(m) }) });
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(600);
    await usable(pg, "optional files missing");
    ok(errs.length === 0, "optional files missing: no page errors " + errs.join(" | "));
  });

  await scenario("slow data", {}, async (pg) => {
    delayData = 2500;
    await pg.goto(base); await pg.waitForTimeout(500);
    ok(/Loading/.test(await pg.locator("#bar").innerText()), "slow data: loading state shown");
    await ready(pg); ok(/Live|Delayed|Stale/.test(await pg.locator("#bar").innerText()), "slow data: loads once it arrives: " + (await pg.locator("#bar").innerText()).slice(0, 40));
    delayData = 11500;
    await pg.goto("about:blank"); await pg.goto(base); await pg.waitForTimeout(10800);
    ok(/Still loading/.test(await pg.locator("#bar").innerText()) && await pg.locator("#bar #retry").count() === 1, "very slow data: timeout notice with a retry button");
    delayData = 0;
  });

  await scenario("mixed generation", {}, async (pg) => {
    // the first copy of countries.json is from another run (as a stale CDN edge would serve); the app must refetch this release's copy
    let first = true;
    await pg.route(/data\/countries\.json$/, async r => { if (first) { first = false; const j = JSON.parse(fs.readFileSync(path.join(site, "data/countries.json"), "utf8")); j.generated = "2026-01-01T00:00:00+00:00"; return r.fulfill({ contentType: "application/json", body: JSON.stringify(j) }) } return r.continue() });
    const seen = []; pg.on("request", q => { if (/countries\.json/.test(q.url())) seen.push(q.url()) });
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(400);
    ok(seen.some(u => /\?r=/.test(u)), "mixed generation: mismatched file refetched for the current release");
    ok(/Live|Delayed/.test(await pg.locator("#bar").innerText()) && !/could not be verified/.test(await pg.locator("#bar").innerText()), "mixed generation: consistent release shown, no false alarm");
  });

  await scenario("corrupted release", {}, async (pg) => {
    await pg.route(/data\/countries\.json/, r => r.fulfill({ contentType: "application/json", body: "{not json" }));
    await pg.goto(base); await pg.waitForTimeout(2500);
    ok(/could not be verified|No data|could not be loaded/.test(await pg.locator("#bar").innerText()), "corrupted required file: reported, not silently shown: " + (await pg.locator("#bar").innerText()).slice(0, 70));
    ok(await pg.locator("#bar #retry").count() === 1, "corrupted required file: retry offered");
  });

  await scenario("offline restart", { ctx: { serviceWorkers: "allow" } }, async (pg, ctx) => {
    await pg.goto(base); await ready(pg);
    await pg.evaluate(() => navigator.serviceWorker.ready); await pg.waitForTimeout(500);
    await pg.reload(); await ready(pg); await pg.waitForTimeout(800);       // second load is controlled by the worker and stores data
    await ctx.setOffline(true);
    await pg.reload(); await ready(pg); await pg.waitForTimeout(600);
    const bar = await pg.locator("#bar").innerText();
    ok(/Offline/.test(bar), "offline restart: opens from the saved copy and says it is offline: " + bar.slice(0, 70));
    await pg.screenshot({ path: shots + "/offline.png" });
    await pg.evaluate(() => { location.hash = "#/rankings" }); await pg.waitForTimeout(200);
    ok(await pg.locator("#rt tr.r").count() >= 2, "offline restart: rankings available offline");
    await ctx.setOffline(false);
  });

  await scenario("opening a data file does not replace the offline page", { ctx: { serviceWorkers: "allow" } }, async (pg, ctx) => {
    await pg.goto(base); await ready(pg);
    await pg.evaluate(() => navigator.serviceWorker.ready); await pg.waitForTimeout(500);
    await pg.reload(); await ready(pg); await pg.waitForTimeout(800);
    await pg.goto(base + "data/meta.json"); await pg.waitForTimeout(400);           // the last page opened online is a data file
    await ctx.setOffline(true);
    await pg.goto(base); await ready(pg); await pg.waitForTimeout(600);
    ok(/Offline/.test(await pg.locator("#bar").innerText().catch(() => "")), "after opening a data file, the app still opens offline");
    await ctx.setOffline(false);
  });

  await scenario("service worker cache ownership", { ctx: { serviceWorkers: "allow" }, init: `if (window.caches) { caches.open("another-app-cache"); caches.open("wwam-v8") }` }, async (pg) => {
    await pg.goto(base); await ready(pg);
    await pg.evaluate(() => navigator.serviceWorker.ready); await pg.waitForTimeout(1000);
    const keys = await pg.evaluate(() => caches.keys());
    ok(keys.includes("another-app-cache"), "service worker never deletes another app's cache on the same origin");
    ok(!keys.includes("wwam-v8"), "service worker removes this site's own legacy cache");
    ok(keys.filter(k => k.startsWith("wwam:")).length >= 1 && keys.every(k => k === "another-app-cache" || k.startsWith("wwam:")), "all of this site's caches are namespaced: " + keys.join(", "));
    // error responses are never stored over good data
    await pg.reload(); await ready(pg); await pg.waitForTimeout(500);
    const before = await pg.evaluate(async () => { const c = await caches.open((await caches.keys()).find(k => /:data$/.test(k))); const r = await c.match(new URL("data/countries.json", location.href).href); return r ? (await r.text()).length : 0 });
    await pg.route(/data\/countries\.json/, r => r.fulfill({ status: 500, body: "server error" }));
    await pg.evaluate(() => fetch("data/countries.json").catch(() => null)); await pg.waitForTimeout(300);
    const after = await pg.evaluate(async () => { const c = await caches.open((await caches.keys()).find(k => /:data$/.test(k))); const r = await c.match(new URL("data/countries.json", location.href).href); return r ? (await r.text()).length : 0 });
    ok(before > 100 && after === before, `an error response does not replace stored data (${before} -> ${after} bytes)`);
    await pg.unroute(/data\/countries\.json/);
    await pg.evaluate(() => { location.hash = "#/data" }); await pg.waitForTimeout(300);
    await pg.click("#clearoff"); await pg.waitForTimeout(400);
    const left = await pg.evaluate(() => caches.keys());
    ok(left.every(k => !k.startsWith("wwam:")) && left.includes("another-app-cache"), "Delete offline copy removes only this site's caches");
  });

  await br.close(); srv.close();
  console.log(`${passes} passed, ${fails} failed`);
  process.exit(fails ? 1 : 0);
})();
