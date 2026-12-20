// Smoke-test the DEPLOYED site with the real CDN libraries and WebGL (software rendering).
// Usage: node tests/e2e/live.js <url> <screenshotDir>
const { chromium } = require("playwright");
const [url, shots] = [process.argv[2], process.argv[3] || "."];
let fails = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
(async () => {
  const br = await chromium.launch({ args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const pg = await br.newPage({ viewport: { width: 1440, height: 900 } }); const errs = []; pg.setDefaultTimeout(120000);
  pg.on("pageerror", e => errs.push(e.message)); pg.on("response", r => { if (r.status() >= 400) errs.push(r.status() + " " + r.url()); }); pg.on("console", m => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) errs.push(m.text()); });
  await pg.goto(url, { waitUntil: "networkidle", timeout: 90000 });
  await pg.waitForSelector("#bar.ok, #bar.stale, #bar.delayed", { timeout: 60000 });
  console.log("bar:", await pg.locator("#bar").innerText());
  // the map renderer starts after the data (the app no longer waits for the globe), so wait for it before checking
  await pg.waitForFunction(() => window.__wwam && window.__wwam.state().MODE, null, { timeout: 60000 }).catch(() => { });
  const mode0 = await pg.evaluate(() => window.__wwam && window.__wwam.state().MODE);
  if (mode0 === "3d") await pg.waitForSelector("#gl canvas", { timeout: 30000 }).catch(() => { });
  console.log("renderer:", mode0, (await pg.locator("#mapnote").textContent()) || "");
  ok(await pg.locator("#gl canvas").count() > 0, "globe WebGL canvas created");
  ok(await pg.locator("#lbtn").isVisible() && await pg.locator("#legend").isVisible(), "map controls visible");
  const t0 = Date.now(); await pg.evaluate(() => 1); console.log("main-thread response ms:", Date.now() - t0);
  await pg.waitForTimeout(12000);   // imagery + day/night texture
  const t1 = Date.now(); console.log("imagery note:", await pg.evaluate(() => document.querySelector("#imgnote").textContent), "(" + (Date.now() - t1) + " ms)");
  const perf = await pg.evaluate(() => {
    const nav = performance.getEntriesByType("navigation")[0], res = performance.getEntriesByType("resource");
    const kb = f => Math.round(res.filter(f).reduce((a, r) => a + (r.transferSize || r.encodedBodySize || 0), 0) / 1024);
    return { dom_ready_ms: Math.round(nav.domContentLoadedEventEnd), load_ms: Math.round(nav.loadEventEnd), data_ready_ms: window.__perf && window.__perf.data_ms,
      imagery_ms: window.__perf && window.__perf.imagery_ms, daynight_paint_ms: window.__perf && window.__perf.paint_ms,
      kb_total: kb(() => true), kb_data: kb(r => r.name.includes("/data/")), kb_imagery: kb(r => r.name.includes("/imagery/")), kb_libs: kb(r => r.name.includes("/vendor/")), kb_fonts: kb(r => r.name.includes("/fonts/")), kb_geo: kb(r => r.name.includes("/geo/")), third_party_hosts: [...new Set(res.map(r => new URL(r.name).host).filter(h => h !== location.host))] };
  });
  console.log("perf:", JSON.stringify(perf));
  // performance budget for a first visit on a desktop with the 3D globe (cache empty); see docs/OPTIMIZATION_ROADMAP.md
  ok(perf.kb_total <= 1800, `first-visit transfer within budget (${perf.kb_total} KB of 1800 KB; imagery ${perf.kb_imagery} KB)`);
  ok(perf.data_ready_ms == null || perf.data_ready_ms <= 3000, `data ready within 3 s (${perf.data_ready_ms} ms)`);
  ok(perf.third_party_hosts.every(h => /gibs\.earthdata\.nasa\.gov$/.test(h)), "no third-party requests except NASA imagery tiles: " + perf.third_party_hosts.join(", "));
  ok(await pg.evaluate(() => window.__wwam.state().MODE) === "3d", "3D globe chosen where WebGL works");
  // a second day/night update should reuse the texture (no JPEG re-encode)
  await pg.evaluate(() => { const c = document.querySelector("#cn"); c.checked = false; c.dispatchEvent(new Event("change")); c.checked = true; c.dispatchEvent(new Event("change")); });
  await pg.waitForTimeout(500);
  const p2 = await pg.evaluate(() => ({ mode: window.__perf.paint_mode, ms: window.__perf.paint_ms }));
  console.log("repaint:", JSON.stringify(p2));
  ok(p2.mode === "texture", "day/night repaint updates the texture in place");
  await pg.waitForTimeout(4000);
  await pg.screenshot({ path: shots + "/live-repaint.png", timeout: 120000 });
  ok(await pg.locator("#bar .live-dot").count() === 1, "live indicator shown");
  const n = await pg.evaluate(() => fetch("data/countries.json").then(r => r.json()).then(j => Object.keys(j.countries).length));
  ok(n >= 80, "countries.json has " + n + " countries");
  await pg.screenshot({ path: shots + "/live-home.png", timeout: 120000 });
  const top = await pg.evaluate(() => fetch("data/countries.json").then(r => r.json()).then(j => Object.entries(j.countries).sort((a, b) => b[1].score - a[1].score).slice(0, 12).map(([k, v]) => k + " " + v.score + " " + v.confidence).join(", ")));
  console.log("top 12:", top);
  // real globe, real boundaries: zoom into the US, then to New York City
  await pg.evaluate(() => window.__wwam.pov(39, -98, .6)); await pg.waitForTimeout(6000);
  const z1 = await pg.evaluate(() => ({ ...window.__wwam.state(), chip: document.querySelector("#zoomlvl").textContent }));
  console.log("zoom US:", JSON.stringify(z1));
  ok(z1.FOCUS === "USA" && /United States/.test(z1.chip), "zooming into the US focuses it");
  await pg.screenshot({ path: shots + "/live-zoom-usa.png", timeout: 120000 });
  await pg.evaluate(() => window.__wwam.pov(40.73, -73.99, .06, 1500)); await pg.waitForTimeout(12000);
  const z2 = await pg.evaluate(() => ({ ...window.__wwam.state(), chip: document.querySelector("#zoomlvl").textContent }));
  console.log("zoom NYC:", JSON.stringify(z2));
  ok(z2.LEVEL === "city" && /New York|New Jersey/.test(z2.chip), "city level over the New York area; chip: " + z2.chip);
  await pg.screenshot({ path: shots + "/live-zoom-nyc.png", timeout: 120000 });
  await pg.evaluate(() => window.__wwam.pov(25, 20, 2.4)); await pg.waitForTimeout(1500);
  await pg.evaluate(() => { location.hash = "#/c/RUS" }); await pg.waitForTimeout(3000);
  await pg.screenshot({ path: shots + "/live-country.png" });
  await pg.evaluate(() => { location.hash = "#/news" }); await pg.waitForTimeout(800);
  console.log("stories:", await pg.locator(".story").count());
  await pg.screenshot({ path: shots + "/live-news.png" });
  await pg.evaluate(() => { location.hash = "#/rankings" }); await pg.waitForTimeout(800);
  await pg.screenshot({ path: shots + "/live-rankings.png" });
  await pg.evaluate(() => { location.hash = "#/data" }); await pg.waitForTimeout(800);
  console.log("pipeline status:", (await pg.evaluate(() => document.querySelector("#health").textContent)).replace(/\n/g, " | ").slice(0, 1500));
  try {
  const m = await br.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true }); m.setDefaultTimeout(120000);
  await m.goto(url, { waitUntil: "load", timeout: 90000 }); await m.waitForTimeout(10000);
  await m.screenshot({ path: shots + "/live-mobile.png" });
  } catch (e) { ok(false, "mobile step: " + e.message.split("\n")[0]) }
  // the same deployed data in the 2D and table views
  await pg.evaluate(() => { location.hash = "#/map" }); await pg.click('#vm button[data-m="2d"]'); await pg.waitForTimeout(2500);
  ok(await pg.locator("#gl svg.flat path").count() >= 170, "2D view draws the real borders");
  await pg.screenshot({ path: shots + "/live-2d.png", timeout: 120000 });
  await pg.click('#vm button[data-m="table"]'); await pg.waitForTimeout(800);
  ok(await pg.locator("#gl .tview tbody tr").count() >= 80, "table view lists the scored countries");
  await pg.screenshot({ path: shots + "/live-table.png", timeout: 120000 });
  await pg.click('#vm button[data-m="3d"]'); await pg.waitForTimeout(1500);
  ok(errs.length === 0, "no page errors" + (errs.length ? ": " + [...new Set(errs)].join(" | ").slice(0, 800) : ""));
  await br.close(); console.log(fails ? fails + " FAILED" : "ALL PASSED"); process.exit(fails ? 1 : 0);
})();
