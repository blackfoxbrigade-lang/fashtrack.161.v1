// Usage: node tests/e2e/run.js <siteDir> <screenshotDir>
// Serves siteDir, stubs the CDN libraries, drives the UI in headless Chromium and reports PASS/FAIL.
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const { D3, DATAMAPS, GLOBE } = require("./stubs");
const [site, shots] = [process.argv[2], process.argv[3] || "."];
const MIME = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".csv": "text/csv", ".xml": "application/xml", ".webmanifest": "application/manifest+json", ".png": "image/png" };
const srv = http.createServer((q, r) => {
  let p = path.join(site, decodeURIComponent(q.url.split("?")[0])); if (p.endsWith("/")) p += "index.html";
  fs.readFile(p, (e, b) => {
    if (e) { r.writeHead(404); r.end(); return; }
    // the CDN libraries are replaced by stubs here, so their integrity hashes cannot match: strip them (test server only;
    // tests/e2e/live.js checks the real site with integrity enforced)
    if (p.endsWith(".html")) b = Buffer.from(b.toString().replace(/ integrity="[^"]*"/g, ""));
    r.writeHead(200, { "Content-Type": MIME[path.extname(p)] || "application/octet-stream" }); r.end(b);
  });
});
let fails = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
(async () => {
  await new Promise(r => srv.listen(0, r)); const base = "http://localhost:" + srv.address().port + "/";
  const br = await chromium.launch();
  const ctx = await br.newContext({ viewport: { width: 1360, height: 860 }, deviceScaleFactor: 1, serviceWorkers: "block" });
  await ctx.route(/^https?:\/\/(?!localhost)/, r => {
    const u = r.request().url();
    if (/d3(\.min)?\.js/.test(u)) return r.fulfill({ contentType: "text/javascript", body: D3 });
    if (/datamaps/.test(u)) return r.fulfill({ contentType: "text/javascript", body: DATAMAPS });
    if (/globe\.gl/.test(u)) return r.fulfill({ contentType: "text/javascript", body: GLOBE });
    return r.abort();
  });
  const pg = await ctx.newPage(), errs = [];
  pg.on("pageerror", e => errs.push(e.message)); pg.on("console", m => { if (m.type() === "error" && !/Failed to load resource|net::ERR/.test(m.text())) errs.push(m.text()); });
  const txt = s => pg.locator(s).innerText();
  const hash = async h => { await pg.evaluate(h => { location.hash = h }, h); await pg.waitForTimeout(150); };

  await pg.goto(base); await pg.waitForSelector("#bar.ok, #bar.stale");
  ok(/countries/.test(await txt("#bar")), "status bar shows counts: " + (await txt("#bar")).slice(0, 70));
  ok((await txt("#panel")).includes("Global overview"), "home panel renders");
  ok((await pg.locator(".tile").count()) === 4, "four overview tiles");
  ok((await pg.locator("#panel svg rect").count()) >= 1, "activity chart on home panel");
  ok((await pg.evaluate(() => document.querySelector("#gl").dataset.globeStub)) === "1", "globe stub attached");
  ok(await pg.locator("#lbtn").isVisible() && await pg.locator("#legend").isVisible() && (await pg.locator("#imgnote").count()) === 1, "map controls survive globe start-up");
  ok((await pg.evaluate(() => (window.__globe.calls.polygonsData || [[]])[0].length)) === 5, "5 country polygons (Antarctica excluded)");
  await pg.screenshot({ path: shots + "/desktop-home.png" });

  await hash("#/c/PAK");
  let t = await txt("#panel");
  ok(/Pakistan/.test(t) && /How this score is built/.test(t) && /Things to watch/.test(t), "country panel via hash route");
  ok(await pg.locator(".bc a").first().isVisible(), "breadcrumb has a link home");
  await pg.click('.tabs button[data-t="Places"]');
  ok(/Punjab/.test(await txt("#panel")) && /Lahore/.test(await txt("#panel")), "Places tab lists province and city");
  await pg.screenshot({ path: shots + "/desktop-country-places.png" });
  await pg.click('.tabs button[data-t="Events"]'); ok((await pg.locator(".ev").count()) >= 2, "Events tab lists stories");
  await pg.click('.tabs button[data-t="Profiles"]'); ok(/No reviewed profiles/.test(await txt("#panel")), "empty Profiles tab explains review rule");

  const lahoreId = await pg.evaluate(() => fetch("data/places.json").then(r => r.json()).then(j => j.places.find(p => p.name === "Lahore").id));
  await hash("#/p/" + encodeURIComponent(lahoreId)); t = await txt("#panel");
  ok(/Lahore/.test(t) && /Local pressure/.test(t) && /no expert baseline/.test(t), "city panel shows local-pressure caveat");
  ok(/Pakistan scores/.test(t), "city panel links to country score");
  ok((await pg.locator('.bc a[href="#/p/a%3APAK.PUNJAB"], .bc a[href^="#/p/"]').count()) >= 1, "city breadcrumb links to province");
  await pg.screenshot({ path: shots + "/desktop-city.png" });

  await hash("#/e/example-defence-league"); t = await txt("#panel");
  ok(/Example Defence League/.test(t) && /not a finding of guilt/.test(t) && /Reviewed by Test Reviewer/.test(t), "profile panel: disclaimer + reviewer line");
  ok(/Correction contact not configured/.test(t) || (await pg.locator('#panel a:has-text("Report a correction")').getAttribute("href") || "").startsWith("https://github.com/"), "correction link present or clearly unconfigured");
  await pg.screenshot({ path: shots + "/desktop-entity.png" });

  await hash("#/rankings"); ok(await pg.locator("#rank").isVisible() && !(await pg.locator("#map").isVisible()), "rankings view visible, map view hidden");
  ok((await pg.locator("#rt tr.r").count()) === 2, "rankings: 2 country rows");
  await pg.click('#rtabs button:has-text("Provinces")'); ok((await pg.locator("#rt tr.r").count()) === 2, "rankings: places tab");
  await pg.click('#rtabs button:has-text("Groups")'); ok((await pg.locator("#rt tr.r").count()) === 1, "rankings: profiles tab");
  await pg.click('#rtabs button:has-text("Countries")'); await pg.click('#rt tr.r >> nth=0');
  await pg.waitForTimeout(150); ok(/#\/c\//.test(await pg.evaluate(() => location.hash)), "clicking a ranking row routes to the country");
  await hash("#/rankings"); await pg.screenshot({ path: shots + "/desktop-rankings.png" });

  await hash("#/news"); ok((await pg.locator("#newsact rect").count()) >= 1, "activity chart on news page"); ok(await pg.locator("#news").isVisible() && !(await pg.locator("#rank").isVisible()), "news view visible only"); ok((await pg.locator(".story").count()) >= 3, "news lists stories");
  await pg.selectOption("#nso", "top"); ok((await pg.locator(".story").count()) >= 3, "news: most-reported sort");
  await pg.fill("#newsq", "Lahore"); ok((await pg.locator(".story").count()) >= 1 && (await pg.locator(".story").count()) < 7, "news: text filter");
  ok((await pg.locator('.story a[rel~="noopener"]').count()) === (await pg.locator(".story h4 a").count()), "story links carry noopener");
  await pg.screenshot({ path: shots + "/desktop-news.png" });

  await hash("#/data"); ok(await pg.locator("#data").isVisible(), "data view visible"); ok((await pg.locator("#dl a").count()) >= 8, "data page lists downloads");
  const hrefs = await pg.$$eval("#dl a", a => a.map(x => x.getAttribute("href")));
  const bad = []; for (const h of hrefs) { const r = await pg.request.get(base + h); if (!r.ok()) bad.push(h); }
  ok(bad.length === 0, "every download link resolves" + (bad.length ? " (missing: " + bad.join(", ") + ")" : ""));
  await hash("#/method"); ok(await pg.locator("#method").isVisible(), "method view visible"); ok((await txt("#corr")).length > 20, "method page renders corrections block");

  await hash("#/map"); ok(await pg.locator("#map").isVisible() && !(await pg.locator("#data").isVisible()), "returning to map hides other views"); await pg.fill("#q", "lah"); ok((await pg.locator("#res button").count()) >= 1, "search finds city");
  await pg.keyboard.press("ArrowDown"); await pg.keyboard.press("Enter"); await pg.waitForTimeout(200);
  ok(/#\/p\//.test(await pg.evaluate(() => location.hash)), "search result opens place");
  await pg.fill("#q", "pak"); ok((await pg.locator("#res button").count()) >= 1, "search finds country");
  await hash("#/c/ZZZ"); ok((await txt("#panel")).includes("Global overview"), "unknown route falls back home");

  // hostile data must render inert
  await pg.route("**/data/events.json", r => r.fulfill({ contentType: "application/json", body: JSON.stringify({ generated: "2026-12-18T00:00:00+00:00", events: [{ id: "x", ts: Math.floor(Date.now() / 1000), iso3: ["PAK"], places: [], type: "press", sev: 2, title: "<img src=x onerror=window.__xss=1> journalists", url: "javascript:window.__xss=1", source: "<b>evil</b>", n_src: 1, ideo: [] }] }) }));
  await pg.goto("about:blank"); await pg.goto(base + "#/news"); await pg.waitForSelector(".story");
  ok(/img src=x/.test(await txt(".story h4")), "hostile headline shown as literal text");
  ok(!(await pg.evaluate(() => window.__xss)) && (await pg.locator(".story img").count()) === 0, "markup in headline is escaped");
  ok((await pg.getAttribute(".story h4 a", "href")) === "#", "javascript: URL neutralised");
  await pg.unroute("**/data/events.json");

  // zoom levels: country -> province -> city, driven through the globe's zoom callback
  await pg.goto("about:blank"); await pg.goto(base + "#/map"); await pg.waitForSelector("#bar.ok, #bar.stale"); await pg.waitForTimeout(1200);
  const zoom = (lat, lng, altitude) => pg.evaluate(a => { window.__globe.pov = a; window.__globe.calls.onZoom[0](a) }, { lat, lng, altitude });
  const lastPolys = () => pg.evaluate(() => { const c = window.__globe.calls.polygonsData; return c[c.length - 1].length });
  const lastPts = () => pg.evaluate(() => { const c = window.__globe.calls.pointsData; return c[c.length - 1] });
  await zoom(31.5, 72, 1.0); await pg.waitForTimeout(700);
  ok(/Country/.test(await txt("#zoomlvl")) && /Pakistan/.test(await txt("#zoomlvl")), "zoom chip: country level: " + await txt("#zoomlvl"));
  await zoom(31.5, 74.3, .45); await pg.waitForTimeout(700);
  ok((await lastPolys()) > 5, "province boundaries added when zoomed into a country (" + (await lastPolys()) + " polygons)");
  ok(/State \/ province/.test(await txt("#zoomlvl")) && /Punjab/.test(await txt("#zoomlvl")), "zoom chip names the province under view: " + await txt("#zoomlvl"));
  await zoom(31.55, 74.34, .1); await pg.waitForTimeout(700);
  const pts = await lastPts();
  ok(pts.filter(p => p.pressure == null).length >= 5, "unscored cities shown at city level (" + pts.length + " points)");
  ok(/City/.test(await txt("#zoomlvl")), "zoom chip: city level: " + await txt("#zoomlvl"));
  const tileCalls = await pg.evaluate(() => (window.__globe.calls.globeTileEngineUrl || []).length);
  ok(tileCalls >= 1, "sharp satellite tiles requested when zoomed in");
  // unscored places open with a useful panel
  const town = pts.find(p => p.pressure == null);
  await hash("#/p/PAK/" + encodeURIComponent(town.id)); await pg.waitForTimeout(400);
  ok((await txt("#panel h2")) === town.name && /No local score yet/.test(await txt("#panel")) && /Pakistan scores|not scored/.test(await txt("#panel")), "unscored city panel: " + town.name);
  await hash("#/p/" + encodeURIComponent("a:PAK.04")); await pg.waitForTimeout(400);
  ok(/Punjab/.test(await txt("#panel h2")) && /Cities and towns/.test(await txt("#panel")), "province panel lists its cities");
  await zoom(25, 20, 2.4); await pg.waitForTimeout(700);
  ok((await lastPolys()) === 5 && /World/.test(await txt("#zoomlvl")), "zooming out removes province layer");
  // search covers every province and large city
  await hash("#/map"); await pg.fill("#q", "faisal"); await pg.waitForTimeout(600);
  ok(/Faisalabad/.test(await txt("#res")), "search finds a city from the global place index");
  await pg.fill("#q", "");

  // per-country Atom feed linked from the country panel
  await hash("#/c/PAK"); await pg.waitForTimeout(300);
  const feedHref = await pg.getAttribute('#panel a[href^="feeds/"]', "href");
  ok(feedHref === "feeds/PAK.xml" && (await pg.request.get(base + feedHref)).ok(), "country Atom feed linked and served");

  // labelling page: keyboard labels, verdict shown after choosing, stats, export
  const lp = await ctx.newPage(); const lerr = [];
  lp.on("pageerror", e => lerr.push(e.message));
  await lp.goto(base + "label.html"); await lp.waitForSelector(".hl a");
  const first = await lp.locator(".hl").innerText();
  ok(!(await lp.locator("#v").innerText()), "pipeline verdict hidden before labelling");
  await lp.keyboard.press("2"); await lp.waitForTimeout(150);
  ok(/Pipeline said/.test(await lp.locator("#v").innerText()), "verdict revealed after labelling");
  await lp.waitForTimeout(600);
  ok((await lp.locator(".hl").innerText()) !== first, "next headline shown");
  await lp.keyboard.press("7"); await lp.waitForTimeout(700);
  ok(/2 labelled/.test(await lp.locator("#count").innerText()), "label count: " + await lp.locator("#count").innerText());
  ok(/%|–/.test(await lp.locator("#P").innerText()), "precision computed");
  const [dl] = await Promise.all([lp.waitForEvent("download"), lp.click("#dl")]);
  const txtOut = fs.readFileSync(await dl.path(), "utf8");
  ok(/^# type\|headline/.test(txtOut) && txtOut.trim().split("\n").filter(l => !l.startsWith("#")).length === 2 && /^press\|/m.test(txtOut), "labels export in test format");
  ok(lerr.length === 0, "label page has no errors" + (lerr.length ? ": " + lerr.join(" | ") : ""));
  await lp.close();

  // live refresh: a new pipeline run appears without a reload and without moving the camera
  await pg.goto("about:blank"); await pg.goto(base + "#/c/PAK"); await pg.waitForSelector("#bar.ok, #bar.stale"); await pg.waitForTimeout(300);
  ok(await pg.locator("#bar .live-dot").count() === 1, "live indicator shown");
  const povBefore = await pg.evaluate(() => (window.__globe.calls.pointOfView || []).length);
  await pg.route("**/data/meta.json", async r => { const j = await (await r.fetch()).json(); j.generated = "2099-01-01T00:00:00+00:00"; r.fulfill({ contentType: "application/json", body: JSON.stringify(j) }); });
  await pg.route("**/data/events.json", async r => { const j = await (await r.fetch()).json(); j.events.unshift({ ...j.events[0], id: "fresh1", title: "Brand new story about journalists detained in Lahore, Pakistan" }); r.fulfill({ contentType: "application/json", body: JSON.stringify(j) }); });
  await pg.evaluate(() => document.dispatchEvent(new Event("visibilitychange"))); await pg.waitForTimeout(800);
  ok(/1 new story/.test(await txt("#toast")), "refresh announces new stories: " + (await txt("#toast")));
  ok(/Pakistan/.test(await txt("#panel h2")), "refresh keeps the open panel");
  ok((await pg.evaluate(() => (window.__globe.calls.pointOfView || []).length)) === povBefore, "refresh does not move the camera");
  await pg.unroute("**/data/meta.json"); await pg.unroute("**/data/events.json");

  // social pulse renders from aggregate series
  const t0 = Math.floor(Date.now() / 1000);
  await pg.route("**/data/social.json", r => r.fulfill({ contentType: "application/json", body: JSON.stringify({ generated: "x", samples: 2, posts_total: 5000, series: { far_right: [[t0 - 10800, 1.2], [t0, 2.4]], populism: [[t0 - 10800, 0.5], [t0, 0.4]] } }) }));
  await pg.goto("about:blank"); await pg.goto(base); await pg.waitForSelector("#bar.ok, #bar.stale");
  ok((await pg.locator(".srow").count()) === 2 && /Far right/.test(await txt("#panel")), "social pulse rows render");
  await pg.unroute("**/data/social.json");

  // stale data warning
  const old = new Date(Date.now() - 30 * 3600e3).toISOString();
  await pg.route("**/data/countries.json", async r => { const j = await (await r.fetch()).json(); j.generated = old; r.fulfill({ contentType: "application/json", body: JSON.stringify(j) }); });
  await pg.goto("about:blank"); await pg.goto(base); await pg.waitForSelector("#bar.stale"); ok(/hours old/.test(await txt("#bar")), "stale-data banner after 30 h");

  // missing data
  const pg2 = await ctx.newPage(); await pg2.route("**/data/*.json", r => r.fulfill({ status: 404, body: "" }));
  await pg2.goto(base); await pg2.waitForSelector("#bar.stale"); ok(/No data found/.test(await pg2.locator("#bar").innerText()), "no-data state is explained, no crash");
  await pg2.close();

  // mobile
  const m = await br.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, serviceWorkers: "block" });
  await m.route(/^https?:\/\/(?!localhost)/, r => { const u = r.request().url(); const b = /d3/.test(u) ? D3 : /datamaps/.test(u) ? DATAMAPS : /globe\.gl/.test(u) ? GLOBE : null; return b ? r.fulfill({ contentType: "text/javascript", body: b }) : r.abort(); });
  const mp = await m.newPage(); await mp.goto(base + "#/c/PAK"); await mp.waitForSelector("#bar.ok, #bar.stale"); await mp.waitForTimeout(300);
  ok(await mp.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), "mobile: no horizontal overflow (map view)");
  ok(await mp.evaluate(() => document.querySelector("#q").getBoundingClientRect().right <= window.innerWidth), "mobile: search box inside viewport");
  await mp.screenshot({ path: shots + "/mobile-country.png" });
  for (const h of ["#/rankings", "#/news", "#/data", "#/method"]) { await mp.evaluate(h => { location.hash = h }, h); await mp.waitForTimeout(150); ok(await mp.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), "mobile: no horizontal overflow " + h); }
  await mp.evaluate(() => { location.hash = "#/rankings" }); await mp.waitForTimeout(150); await mp.screenshot({ path: shots + "/mobile-rankings.png" });

  ok(errs.length === 0, "no page or console errors" + (errs.length ? ": " + [...new Set(errs)].join(" | ") : ""));
  await br.close(); srv.close(); console.log(fails ? fails + " FAILED" : "ALL PASSED"); process.exit(fails ? 1 : 0);
})();
