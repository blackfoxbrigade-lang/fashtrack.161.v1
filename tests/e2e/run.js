// Usage: node tests/e2e/run.js <siteDir> <screenshotDir>
// Serves siteDir, stubs the CDN libraries, drives the UI in headless Chromium and reports PASS/FAIL.
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const { GLOBE } = require("./stubs");
const [site, shots] = [process.argv[2], process.argv[3] || "."];
const MIME = { ".css": "text/css", ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".csv": "text/csv", ".xml": "application/xml", ".webmanifest": "application/manifest+json", ".png": "image/png" };
const srv = http.createServer((q, r) => {
  let p = path.join(site, decodeURIComponent(q.url.split("?")[0])); if (p.endsWith("/")) p += "index.html";
  fs.readFile(p, (e, b) => {
    if (/vendor\/globe\.gl/.test(p)) { r.writeHead(200, { "Content-Type": "text/javascript" }); r.end(GLOBE); return; }   // WebGL library replaced by a recording stub
    if (e) { r.writeHead(404); r.end(); return; }
    // the CDN libraries are replaced by stubs here, so their integrity hashes cannot match: strip them (test server only;
    // tests/e2e/live.js checks the real site with integrity enforced)
    if (p.endsWith(".html")) b = Buffer.from(b.toString().replace(/ integrity="[^"]*"/g, ""));
    r.writeHead(200, { "Content-Type": MIME[path.extname(p)] || "application/octet-stream" }); r.end(b);
  });
});
let fails = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
// Serve a modified but internally consistent release: changed files plus a manifest whose checksums match them.
// (A changed file without a matching manifest is rejected by the app, which is tested separately.)
const crypto = require("crypto"), sha = b => crypto.createHash("sha256").update(b).digest("hex");
let relN = 0;
async function release(page, mods) {
  const bodies = {}, n = ++relN;
  for (const [u, f] of Object.entries(mods)) { let j0 = {}; try { j0 = JSON.parse(fs.readFileSync(path.join(site, u), "utf8")) } catch (e) { } bodies[u] = JSON.stringify(f(j0)) }
  const relRe = /data\/release\.json/, res = Object.keys(bodies).map(u => new RegExp(u.replace(/[./]/g, "\\$&") + "(\\?|$)"));
  await page.route(relRe, r => { const m = JSON.parse(fs.readFileSync(path.join(site, "data/release.json"), "utf8")); m.release_id += "-test" + n;
    for (const u in bodies) m.datasets[u] = Object.assign({}, m.datasets[u] || { required: false }, { sha256: sha(bodies[u]), bytes: Buffer.byteLength(bodies[u]) });
    r.fulfill({ contentType: "application/json", body: JSON.stringify(m) }) });
  for (const [i, u] of Object.keys(bodies).entries()) await page.route(res[i], r => r.fulfill({ contentType: "application/json", body: bodies[u] }));
  return async () => { await page.unroute(relRe); for (const re of res) await page.unroute(re) };
}
(async () => {
  await new Promise(r => srv.listen(0, r)); const base = "http://localhost:" + srv.address().port + "/";
  const br = await chromium.launch();
  const ctx = await br.newContext({ viewport: { width: 1360, height: 860 }, deviceScaleFactor: 1, serviceWorkers: "block" });
  await ctx.route(/^https?:\/\/(?!localhost)/, r => r.abort());   // the site must not need any other host to work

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
  const nWorld = await pg.evaluate(() => (window.__globe.calls.polygonsData || [[]])[0].length);
  ok(nWorld >= 170, "country polygons from the self-hosted geo/world.json, Antarctica excluded (" + nWorld + ")");
  await pg.screenshot({ path: shots + "/desktop-home.png" });

  await hash("#/c/PAK");
  let t = await txt("#panel");
  ok(/Pakistan/.test(t) && /Things to watch/.test(t), "country panel via hash route");
  await pg.click('.tabs button[data-t="Explain"]'); await pg.waitForFunction(() => /Indicator/.test(document.querySelector("#panel").textContent), null, { timeout: 5000 }); t = await txt("#panel");
  ok(/How this score is built/.test(t) && /Methodology/.test(t) && /Indicator/.test(t), "Explain tab shows the score breakdown");
  await hash("#/c/PAK/Events"); await pg.waitForFunction(() => /in the last 30 days/.test(document.querySelector("#panel").textContent), null, { timeout: 5000 }).catch(() => null);
  ok(/stor(y|ies) in the last 30 days/.test(await txt("#panel")) && (await pg.locator("#panel .ev").count()) >= 1, "a country's Events tab loads its last 30 days of stories");
  await hash("#/c/PAK/Brief"); await pg.waitForFunction(() => /briefing, \d{4}-/.test(document.querySelector("#panel").textContent), null, { timeout: 6000 }).catch(() => null);
  { const t = await txt("#panel"); ok(/Pakistan: briefing, \d{4}-\d{2}-\d{2}/.test(t) && /Risk score \d+/.test(t) && /Last 30 days: \d+ \(\d+ corroborated\)/.test(t) && /Most significant reports/.test(t) && /Institution watch/.test(t) && /Limits/.test(t) && /Cite this/i.test(t) && (await pg.locator("#panel .cbrief a[href^='#/ev/']").count()) >= 1, "country brief: score, developments, top reports linked to evidence, limits and citation"); }
  await hash("#/c/PAK/Explain"); await pg.waitForFunction(() => /How this score is built/.test(document.querySelector("#panel").textContent), null, { timeout: 5000 }).catch(() => null);
  ok(/How this score is built/.test(await txt("#panel")) && /aria-selected="true"[^>]*>Explain|Explain/.test(await pg.locator('.tabs button[aria-selected="true"]').innerText()), "a #/c/ISO3/Explain link opens the Explain tab");
  ok(/Evidence behind this score/.test(t) && /Source diversity/.test(t) && /not blended into one confidence figure/.test(t), "Explain tab shows separately measured evidence dimensions");
  ok(/Observed since|Change/.test(t) || /Observed since/.test(await txt("#panel .score")), "trend text states the real observation period");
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
  ok(/Evidence \(30 days\)/.test(await txt("#rt")) && /reporting, /.test(await txt("#rt")), "rankings show the evidence behind each score");
  await pg.click('#rtabs button:has-text("Past dates")'); await pg.waitForTimeout(600);
  { const pt = await txt("#rt"); ok(/Score on \d{4}-\d{2}-\d{2}/.test(pt) && /Score now/.test(pt) && (await pg.locator("#hday option").count()) >= 1 && /Nothing is recalculated/.test(await txt("#rmeta")), "rankings show scores as published on an archived day");
    await pg.click("#hmap"); await pg.waitForTimeout(500); ok(/Change since \d{4}-\d{2}-\d{2}/.test(await txt("#legend")), "the map can show the change since an archived day");
    await pg.evaluate(() => { const p = JSON.parse(localStorage.getItem("wwam.prefs") || "{}"); p.overlay = "score"; localStorage.setItem("wwam.prefs", JSON.stringify(p)) }); await pg.evaluate(() => { const s = document.querySelector("#ovsel"); s.value = "score"; s.dispatchEvent(new Event("change")) }); await hash("#/rankings"); await pg.click('#rtabs button:has-text("Countries")'); }
  ok((await pg.locator("#rt tr.r").count()) === 2, "rankings: 2 country rows");
  await pg.waitForSelector("#rreg", { timeout: 5000 }).catch(() => null);
  await pg.selectOption("#rreg", "Asia").catch(() => null); await pg.waitForTimeout(150);
  ok((await pg.locator("#rt tr.r").count()) === 2 && /Pakistan/.test(await txt("#rt")), "rankings: region filter keeps Asian countries (Pakistan, Türkiye)");
  await pg.selectOption("#rreg", "Europe").catch(() => null); await pg.waitForTimeout(150);
  ok((await pg.locator("#rt tr.r").count()) === 0, "rankings: region filter excludes countries outside the region");
  await pg.selectOption("#rreg", "").catch(() => null); await pg.waitForTimeout(100);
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

  { const un = await release(pg, { "data/languages.json": j => ({ ...j, scored: ["en"], gate: { fr: { kept: 44, corroborated: 20, related_subject: 9, rate: 0.455, accidental_rate: 0.045, net_rate: 0.41 } }, states: { fr: { state: "eligible", days: 3 } } }) });
    await pg.evaluate(() => window.__wwam && window.__wwam.reload && window.__wwam.reload()); await pg.reload(); await pg.waitForSelector("#bar.ok, #bar.stale"); await hash("#/data"); await pg.waitForTimeout(300);
    const dt = await txt("#data"); ok(/Languages/.test(dt) && /French/.test(dt) && /eligible/.test(dt) && /41%/.test(dt) && /Same topic only/.test(dt), "data page shows language eligibility with accidental and net corroboration");
    await un(); await pg.reload(); await pg.waitForSelector("#bar.ok, #bar.stale") }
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

  // hostile data must render inert (no manifest, so the unverified fallback path is exercised too)
  await pg.route(/data\/release\.json/, r => r.fulfill({ status: 404, body: "" }));
  await pg.route("**/data/events.json", r => r.fulfill({ contentType: "application/json", body: JSON.stringify({ generated: "2026-12-18T00:00:00+00:00", events: [{ id: "x", ts: Math.floor(Date.now() / 1000), iso3: ["PAK"], places: [], type: "press", sev: 2, title: "<img src=x onerror=window.__xss=1> journalists", url: "javascript:window.__xss=1", source: "<b>evil</b>", n_src: 1, ideo: [] }] }) }));
  await pg.goto("about:blank"); await pg.goto(base + "#/news"); await pg.waitForSelector(".story");
  ok(/img src=x/.test(await txt(".story h4")), "hostile headline shown as literal text");
  ok(!(await pg.evaluate(() => window.__xss)) && (await pg.locator(".story img").count()) === 0, "markup in headline is escaped");
  ok((await pg.getAttribute(".story h4 a", "href")) === "#", "javascript: URL neutralised");
  await pg.unroute("**/data/events.json"); await pg.unroute(/data\/release\.json/);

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
  ok((await lastPolys()) === nWorld && /World/.test(await txt("#zoomlvl")), "zooming out removes province layer");
  // search covers every province and large city
  await hash("#/map"); await pg.fill("#q", "faisal"); await pg.waitForTimeout(600);
  ok(/Faisalabad/.test(await txt("#res")), "search finds a city from the global place index");
  await pg.fill("#q", "");

  // per-country Atom feed linked from the country panel
  await hash("#/c/PAK"); await pg.waitForTimeout(300);
  const feedHref = await pg.getAttribute('#panel a[href^="feeds/"]', "href");
  ok(feedHref === "feeds/PAK.xml" && (await pg.request.get(base + feedHref)).ok(), "country Atom feed linked and served");

  // live refresh: a new pipeline run appears without a reload and without moving the camera
  await pg.goto("about:blank"); await pg.goto(base + "#/c/PAK"); await pg.waitForSelector("#bar.ok, #bar.stale"); await pg.waitForTimeout(300);
  ok(await pg.locator("#bar .live-dot").count() === 1, "live indicator shown");
  const povBefore = await pg.evaluate(() => (window.__globe.calls.pointOfView || []).length);
  const undo1 = await release(pg, { "data/meta.json": j => ({ ...j, generated: "2099-01-01T00:00:00+00:00" }),
    "data/events.json": j => { j.events.unshift({ ...j.events[0], id: "fresh1", title: "Brand new story about journalists detained in Lahore, Pakistan" }); return j } });
  await pg.evaluate(() => document.dispatchEvent(new Event("visibilitychange"))); await pg.waitForTimeout(1200);
  ok(/1 new story/.test(await txt("#toast")), "refresh announces new stories: " + (await txt("#toast")));
  ok(/Pakistan/.test(await txt("#panel h2")), "refresh keeps the open panel");
  ok((await pg.evaluate(() => (window.__globe.calls.pointOfView || []).length)) === povBefore, "refresh does not move the camera");
  await undo1();
  // a changed file that does not match the manifest is never applied: the last complete release stays
  await pg.route(/data\/events\.json/, r => r.fulfill({ contentType: "application/json", body: JSON.stringify({ generated: "2099-01-01T00:00:00+00:00", events: [] }) }));
  await pg.route(/data\/release\.json/, r => { const m = JSON.parse(fs.readFileSync(path.join(site, "data/release.json"), "utf8")); m.release_id += "-mixed"; r.fulfill({ contentType: "application/json", body: JSON.stringify(m) }) });
  const nEv = await pg.evaluate(() => document.querySelectorAll("#panel .ev").length);
  await pg.evaluate(() => document.dispatchEvent(new Event("visibilitychange"))); await pg.waitForTimeout(1200);
  ok(/could not be verified/.test(await txt("#bar")) && (await pg.locator("#bar #retry").count()) === 1, "unverifiable update is refused with a visible notice and retry: " + (await txt("#bar")).slice(0, 80));
  ok((await pg.evaluate(() => window.__wwam && document.querySelectorAll("#panel .ev").length)) === nEv, "last complete release still shown after a refused update");
  await pg.unroute(/data\/events\.json/); await pg.unroute(/data\/release\.json/);

  // social pulse renders from aggregate series
  const t0 = Math.floor(Date.now() / 1000);
  const undo2 = await release(pg, { "data/social.json": () => ({ generated: "x", samples: 2, posts_total: 5000, series: { far_right: [[t0 - 10800, 1.2], [t0, 2.4]], populism: [[t0 - 10800, 0.5], [t0, 0.4]] } }) });
  await pg.goto("about:blank"); await pg.goto(base); await pg.waitForSelector("#bar.ok, #bar.stale");
  ok((await pg.locator(".srow").count()) === 2 && /Far right/.test(await txt("#panel")), "social pulse rows render");
  await undo2();

  // stale data warning
  const old = new Date(Date.now() - 30 * 3600e3).toISOString();
  const undo3 = await release(pg, { "data/countries.json": j => ({ ...j, generated: old }) });
  await pg.goto("about:blank"); await pg.goto(base); await pg.waitForSelector("#bar.stale"); ok(/hours old/.test(await txt("#bar")), "stale-data banner after 30 h");
  await undo3();

  // missing data
  const pg2 = await ctx.newPage(); await pg2.route(/\/data\/[^/]+\.json/, r => r.fulfill({ status: 404, body: "" }));
  await pg2.goto(base); await pg2.waitForSelector("#bar.stale"); ok(/No data found/.test(await pg2.locator("#bar").innerText()), "no-data state is explained, no crash");
  await pg2.close();

  // compare, advanced news filters, corrections
  await pg.goto("about:blank"); await pg.goto(base + "#/compare/PAK,TUR"); await pg.waitForSelector("#bar.ok, #bar.stale"); await pg.waitForTimeout(800);
  ok((await pg.locator("#cmpt tr").count()) >= 15 && /Pakistan/.test(await txt("#cmpt")) && /Turkey/.test(await txt("#cmpt")), "compare table shows both countries measure by measure");
  ok((await pg.locator("#cmphist svg").count()) === 1 && /archived day/.test(await txt("#cmphist")), "compare view draws the archive history");
  await pg.screenshot({ path: shots + "/desktop-compare.png" });
  await hash("#/news"); await pg.fill("#newsq", "country:Turkey"); await pg.waitForTimeout(200);
  const where = await pg.$$eval(".story .meta", m => m.map(x => x.textContent));
  ok(where.length >= 1 && where.every(w => /Turkey/.test(w)), "news filter country:Turkey (" + where.length + " stories)");
  await pg.fill("#newsq", "indicator:elections after:2000-01-01"); await pg.waitForTimeout(200);
  ok((await pg.locator(".story .tag").allTextContents()).every(t => t === "Elections") && /stories shown/.test(await txt("#newscount")), "news filter indicator + date, with result count");
  await pg.fill("#newsq", "evidence:corroborated"); await pg.waitForTimeout(200);
  const nCor = await pg.locator(".story").count(), evsTxt = await pg.locator(".story .evs").allTextContents();
  ok(nCor >= 1 && evsTxt.every(t => /Independently corroborated/.test(t)), "news filter evidence:corroborated (" + nCor + " stories)");
  await pg.click("#nsave"); await pg.waitForTimeout(150); ok(/evidence:corroborated/.test(await txt("#nsaved")), "a search can be saved in this browser");
  await pg.waitForTimeout(500); ok(/#\/news\/evidence%3Acorroborated$/.test(pg.url()), "the address keeps the news filter so it can be shared");
  { const [dl] = await Promise.all([pg.waitForEvent("download"), pg.click("#ncsv")]); const csv = fs.readFileSync(await dl.path(), "utf8");
    ok(/^"id","date_utc","countries","indicator","evidence"/.test(csv) && csv.trim().split("\n").length === nCor + 1, "filtered news downloads as CSV with evidence links"); }
  // evidence explorer: permanent event URL, contribution, limitations, citation
  await pg.locator(".story a.up", { hasText: "evidence" }).first().click(); await pg.waitForTimeout(400);
  let et = await txt("#panel");
  ok(/#\/ev\/\d{4}-\d{2}\/[\w-]+$/.test(pg.url()) && /Reporting/.test(et) && /Independent outlets/.test(et) && /Contribution to the score/.test(et) && /Weight/.test(et) && /no person has reviewed this event/.test(et), "event page shows reporting, score contribution and limitations at a permanent URL");
  await pg.click(".cite summary"); ok(/@misc\{wwam_ev_/.test(await txt(".cite")) && /APA/.test(await txt(".cite")), "event page offers citations (APA ... BibTeX)");
  await pg.route(/data\/archive\/events\/2026-01\/a\.json/, r => r.fulfill({ contentType: "application/json", body: JSON.stringify({ month: "2026-01", events: { arch0001: { id: "arch0001", ts: 1767225600, iso3: ["TUR"], type: "courts", sev: 2, title: "Archived fixture headline", url: "https://example.org/a", source: "example.org", n_src: 1, evidence: "single_report", last_published: "2026-01-14T00:00:00+00:00" } } }) }));
  await hash("#/ev/2026-01/arch0001"); await pg.waitForTimeout(400); et = await txt("#panel");
  ok(/Archived record/.test(et) && /Archived fixture headline/.test(et) && /Single report/.test(et), "archived events open from the monthly event archive");
  await hash("#/ev/2026-01/nosuchevent"); await pg.waitForTimeout(400); ok(/Event not found/.test(await txt("#panel")), "unknown event id says not found");
  await hash("#/news/region%3A%22Southern%20Asia%22"); await pg.waitForTimeout(400);
  ok((await pg.locator(".story").count()) >= 1 && (await pg.$$eval(".story .meta", m => m.every(x => /Pakistan/.test(x.textContent)))), "news region: filter (UN sub-region in quotes)");
  await hash("#/c/PAK"); await pg.waitForTimeout(400);
  ok(/Southern Asia/.test(await txt("#panel .lvl")), "country page names its UN sub-region");
  ok(/Institution watch, 30 days/.test(await txt("#panel")) && /Electoral bodies 1/.test(await txt("#panel")), "country page shows the institution watch");
  await hash("#/news/country%3APakistan"); await pg.waitForFunction(() => /in the last 30 days/.test((document.querySelector("#newscount") || {}).textContent || ""), null, { timeout: 5000 }).catch(() => null);
  ok(/stories about Pakistan in the last 30 days shown/.test(await txt("#newscount")), "news for one country uses its 30-day story file");
  await hash("#/news/institution%3Aelectoral"); await pg.waitForTimeout(400);
  ok((await pg.locator(".story").count()) === 1 && /Electoral commission chief/i.test(await txt(".story")), "news institution: filter");
  await hash("#/news/country%3ATurkey"); await pg.waitForTimeout(300); ok((await pg.inputValue("#newsq")) === "country:Turkey" && (await pg.$$eval(".story .meta", m => m.every(x => /Turkey/.test(x.textContent)))), "a shared news link restores its filter");
  // daily briefing
  await hash("#/briefing"); await pg.waitForTimeout(500); const bt = await txt("#briefing");
  ok(/The last 7 days/.test(bt) && /independently corroborated/.test(bt), "briefing includes the seven-day summary");
  ok(/By region/.test(bt) && /Asia/.test(bt) && /Oceania/.test(bt), "briefing has the by-region section");
  ok(/This month so far/.test(bt) && /developments in \d+ countries/.test(bt), "briefing has the month-to-date section");
  ok(await pg.locator("#briefing").isVisible() && /New developments, last 24 hours/.test(bt) && /Reporting gaps/.test(bt) && /No sentence is written by a model/.test(bt) && (await pg.locator("#brbody .ev").count()) >= 1, "daily briefing page renders from structured records");
  // since your last visit (stored only in this browser)
  await pg.evaluate(() => fetch("data/countries.json").then(r => r.json()).then(j => localStorage.setItem("wwam.visit", JSON.stringify({ at: Math.floor(Date.now() / 1000) - 7 * 86400, s: Object.fromEntries(Object.entries(j.countries).map(([k, v]) => [k, v.score - 4])) }))));
  { const p2 = await ctx.newPage(); await p2.goto(base + "#/map"); await p2.waitForSelector("#bar.ok, #bar.stale"); await p2.waitForTimeout(300);   // a new visit (the open tab saves its own snapshot when hidden)
    const t2 = await p2.locator("#panel").innerText();
    ok(/Since your last visit/.test(t2) && /changed score/.test(t2), "home shows what changed since the last visit");
    await p2.click("#sinceok"); await p2.waitForTimeout(200); ok(!/Since your last visit/.test(await p2.locator("#panel").innerText()), "mark as read hides the since-last-visit section");
    await p2.close() }
  await hash("#/data"); await pg.waitForTimeout(200); ok(/Stored in your browser/.test(await txt("#data")), "data page explains local storage");
  { const z = await pg.evaluate(() => fetch("data/wwam-release.zip").then(async r => ({ ok: r.ok, sig: new Uint8Array(await r.arrayBuffer()).slice(0, 2).join(",") })));
    ok(/wwam-release\.zip/.test(await txt("#dl")) && z.ok && z.sig === "80,75", "data page offers the whole release as a ZIP (research package)"); }
  await pg.waitForSelector("#extcmp table", { timeout: 5000 }).catch(() => null);
  ok(/External comparison/.test(await txt("#data")) && /Overall risk score\s+0\.90/.test(await txt("#extcmp")) && /never an input/.test(await txt("#extcmp")), "data page shows the external comparison statistics");
  await pg.uncheck("#histon"); ok(await pg.evaluate(() => localStorage.getItem("wwam.visit") === null && localStorage.getItem("wwam.nohist") === "1"), "turning visit history off deletes it");
  await pg.check("#histon");
  await hash("#/news"); await pg.fill("#newsq", ""); await hash("#/legislation"); await pg.waitForTimeout(500);
  ok(/C-999/.test(await txt("#lgt")) && /Emergency powers/.test(await txt("#lgt")) && /never scored|nothing here is scored/i.test(await txt("#legislation")), "legislation page lists tracked bills with stage and subject");
  { const lt = await txt("#lgt"); ok(/Bill 998/.test(lt) && /Ontario/.test(lt) && /Procedural record: closure, time allocation/.test(lt) && /Steps \(3\)/.test(lt) && /Legislative Assembly of Ontario/.test(await txt("#lgstat")), "Ontario bills show the procedural record and their steps");
    ok(/Bill 997/.test(lt) && /Alberta/.test(lt) && /First reading to Royal Assent: 1 day/.test(lt) && /Comes into force: on October 28, 2026/.test(lt), "Alberta bills show days to Royal Assent and coming into force"); }
  await hash("#/map"); await pg.fill("#q", "streets"); await pg.waitForTimeout(800);
  ok(/Bill 998: Example Streets Act/.test(await txt("#res")) && /Bill · Ontario/.test(await txt("#res")), "global search finds tracked bills");
  await pg.click('#res button:has-text("Bill 998")'); await pg.waitForTimeout(900);
  { const lt = await txt("#lgt"); ok(/#\/legislation\//.test(pg.url()) && /Bill 998/.test(lt) && !/Bill 997/.test(lt), "a bill search result opens the legislation page filtered to it"); }
  await hash("#/legislation/in%3Aontario"); await pg.waitForTimeout(600);
  { const lt = await txt("#lgt"); ok(/Bill 998/.test(lt) && !/Bill 997/.test(lt) && !/C-999/.test(lt) && (await pg.inputValue("#lgq")) === "in:ontario", "legislation search in: (shared link restores it)"); }
  await pg.fill("#lgq", "stage:enacted"); await pg.waitForTimeout(600);
  { const lt = await txt("#lgt"); ok(/Bill 998/.test(lt) && /Bill 997/.test(lt) && !/C-999/.test(lt) && /#\/legislation\/stage%3Aenacted/.test(pg.url()), "legislation search stage: and the address updates"); }
  await pg.fill("#lgq", ""); await pg.waitForTimeout(500);
  // French interface: labels translated, headlines and names left as published; switching back restores English
  await pg.evaluate(() => { const p = JSON.parse(localStorage.getItem("wwam.prefs") || "{}"); p.ui = "fr"; localStorage.setItem("wwam.prefs", JSON.stringify(p)) });
  await pg.reload(); await pg.waitForFunction(() => document.documentElement.lang === "fr" && /Carte/.test(document.querySelector(".mainnav").textContent), null, { timeout: 10000 }).catch(() => null);
  await hash("#/news"); await pg.waitForTimeout(600);
  { const nav = await txt(".mainnav"), title = await pg.title(), head = await pg.evaluate(() => D.ev[0].title), news = await txt("#news");
    ok(/Carte/.test(nav) && /Actualités/.test(nav) && /Transparence/.test(nav) && /Actualités du jour/.test(title) && news.includes(head) && await pg.evaluate(() => document.documentElement.lang) === "fr",
       "French interface: navigation and page titles translated, html lang set"); }
  await hash("#/c/PAK"); await pg.waitForTimeout(500);
  ok(/Aperçu/.test(await txt("#panel")) && /Pakistan/.test(await txt("#panel")), "French interface: country panel labels translated, names kept");
  for (const [code,label] of [["de","Karte"],["es","Mapa"]]) {
    await pg.selectOption("#uilang",code);
    await pg.waitForFunction(x=>document.documentElement.lang===x.code && document.querySelector(".mainnav").textContent.includes(x.label),{code,label},{timeout:15000});
    await hash("#/news");
    await pg.waitForFunction(()=>document.querySelector("#news").textContent.includes(D.ev[0].title));
    ok(true,"Original headlines in "+code);
  }
  await pg.selectOption("#uilang","en"); await pg.waitForFunction(() => document.documentElement.lang === "en", null, { timeout: 10000 }).catch(() => null);
  ok(/Map/.test(await txt(".mainnav")) && !/Carte/.test(await txt(".mainnav")), "French interface: switching back restores English");
  // document library: bills and official-source reports, searchable, with permanent identifiers
  await hash("#/documents"); await pg.waitForFunction(() => /documents/.test((document.querySelector("#doccount") || {}).textContent || ""), null, { timeout: 8000 }).catch(() => null);
  { const t = await txt("#docbody"); ok(/Example Emergency Powers Act/.test(t) && /bill:CA-federal:/.test(t), "document library lists bills with permanent identifiers");
    await pg.fill("#docq", "zzzz-no-match"); await pg.waitForTimeout(200); ok(/^0 of/.test(await txt("#doccount")), "document library search filters"); }
  // transparency dashboard: release integrity, health, reporting by region, languages
  await hash("#/transparency"); await pg.waitForFunction(() => /Reporting by region/.test((document.querySelector("#trbody") || {}).textContent || ""), null, { timeout: 8000 }).catch(() => null);
  { const t = await txt("#trbody"); ok(/Manifest valid/.test(t) && /Publication health/.test(t) && /Asia/.test(t) && /AI-labelled/.test(t), "transparency dashboard shows release integrity, health and reporting by region"); }
  // score sensitivity explorer: reproduces the published score, then recalculates under a condition (shareable)
  await hash("#/c/PAK/Sensitivity"); await pg.waitForFunction(() => /reproduced exactly/.test((document.querySelector("#sensbox") || {}).textContent || ""), null, { timeout: 8000 }).catch(() => null);
  { const t = await txt("#sensbox"); ok(/(\d+) of \1 published scores are reproduced exactly/.test(t) && /Published\s*\d+/.test(t) && /Experimental recalculation/.test(t), "sensitivity explorer reproduces the published scores");
    await pg.check('#sensbox input[data-o="corr"]'); await pg.waitForTimeout(300);
    ok(/#\/c\/PAK\/Sensitivity\/corr/.test(pg.url()) && /Recalculated\s*\d+/.test(await txt("#sensbox")), "sensitivity explorer recalculates under a condition, with a shareable address"); }
  // network map (fictional fixture network)
  await hash("#/network"); await pg.waitForFunction(() => typeof N3 !== "undefined" && N3.proj && N3.proj.size >= 5, null, { timeout: 8000 }).catch(() => null);
  ok(await pg.locator("#network").isVisible() && await pg.locator("#net3d").isVisible() && await pg.evaluate(() => N3.proj.size) >= 5 && /Example Security Pact/.test(await txt("#netside")) && /average score/.test(await txt("#netside")), "network map: 3D bloc overview with nodes and a bloc list");
  ok(await pg.evaluate(() => NET.nodes.every(n => Array.isArray(n.xyz) && n.xyz.length === 3)), "network map: every node has a precomputed 3D position");
  { await pg.focus("#net3dwrap"); const y0 = await pg.evaluate(() => N3.cam.yaw); await pg.keyboard.press("ArrowRight"); await pg.keyboard.press("+");
    ok(await pg.evaluate(() => N3.cam.yaw) !== y0 && await pg.evaluate(() => N3.auto) === false, "network map: keyboard turns and zooms the 3D map"); }
  await hash("#/network/TUR"); await pg.waitForTimeout(600);
  { const t = await txt("#netside"); ok(/Türkiye|Turkey/.test(t) && /Example Security Pact/.test(t) && /Example Economic Union/.test(t) && /Example Strategies LLC/.test(t) && /for Embassy of Example \(2012–2013, 2019–present\)/.test(t) && /2012–2013, 2019–present/.test(t), "network map: a government's blocs and registered firms, with dates and principals"); }
  await hash("#/network/PAK"); await pg.waitForTimeout(500);
  ok(/hidden by the filters/.test(await txt("#netside")) && !/Example Strategies/.test(await txt("#netside")), "network map: ended connections hidden by default");
  await pg.check("#netended"); await pg.waitForTimeout(300);
  ok(/Example Strategies LLC/.test(await txt("#netside")) && /2015–2017 \(ended\)/.test(await txt("#netside")), "network map: ended connections shown on request, marked as ended");
  await pg.uncheck("#netended"); await pg.waitForTimeout(900);
  { const p = await pg.evaluate(() => { N3.auto = false; return net3dScreen("Q900001") }); if (p) await pg.mouse.click(p[0], p[1]); await pg.waitForTimeout(500);
    ok(p && /#\/network\/Q900001/.test(pg.url()) && /Pakistan/.test(await txt("#netside")), "network map: selecting a node in 3D focuses it (shareable address)"); }
  await pg.click('.netmode button[data-m="flat"]'); await pg.waitForSelector("#netsvg .nd", { timeout: 4000 }).catch(() => null);
  ok(await pg.locator("#netsvg").isVisible() && !(await pg.locator("#net3d").isVisible()) && (await pg.locator("#netsvg .nd").count()) >= 3, "network map: flat drawing on request");
  await hash("#/network/TUR"); await pg.waitForTimeout(400);
  await pg.click('#netsvg .nd[aria-label^="Example Security Pact"]'); await pg.waitForTimeout(500);
  ok(/#\/network\/Q900001/.test(pg.url()) && /Pakistan/.test(await txt("#netside")), "network map: selecting a node in the flat drawing focuses it");
  await pg.click('.netmode button[data-m="3d"]'); await pg.waitForTimeout(300);
  // relationship periods over time: in 2016 the fixture firm acted for Pakistan (2015–2017) but not for Turkey (2012–2013, 2019–)
  await hash("#/network/fara:9001"); await pg.waitForTimeout(500);
  await pg.evaluate(() => { const s = document.querySelector("#nety"); s.value = 2016; s.dispatchEvent(new Event("input")) }); await pg.waitForTimeout(500);
  { const t = await txt("#netside"); ok(/Pakistan/.test(t) && !/Türkiye|Turkey/.test(t) && /in 2016/.test(await pg.evaluate(() => document.querySelector("#net3dcap").textContent)), "network map: as-of year shows only relationships active that year"); }
  await pg.evaluate(() => { const s = document.querySelector("#nety"); s.value = 2012; s.dispatchEvent(new Event("input")) }); await pg.waitForTimeout(400);
  ok(/Türkiye|Turkey/.test(await txt("#netside")) && !/Pakistan/.test(await txt("#netside")), "network map: an interrupted relationship is active in its first period");
  await pg.evaluate(() => { const s = document.querySelector("#nety"); s.value = s.max; s.dispatchEvent(new Event("input")); s.dispatchEvent(new Event("change")) }); await pg.waitForTimeout(300);
  { const [dl] = await Promise.all([pg.waitForEvent("download", { timeout: 5000 }).catch(() => null), pg.click("#netimg")]);
    ok(dl && /^wwam-network-.*\.png$/.test(dl.suggestedFilename()), "network map: saves a captioned image of the view"); }
  // overlays and the local watchlist
  await hash("#/map"); await pg.click("#lbtn"); await pg.selectOption("#ovsel", "coverage"); await pg.waitForTimeout(300);
  ok(/Reporting coverage/.test(await txt("#legend")) && /No score/.test(await txt("#legend")), "overlay switch updates the legend (reporting coverage)");
  await pg.selectOption("#ovsel", "institutions"); await pg.waitForTimeout(200);
  ok(/Institution watch, 30 days/.test(await txt("#legend")) && /4\+/.test(await txt("#legend")), "institution watch map layer");
  // map playback over archived days (three days served for this check; the fixture build has one)
  { // Read the generated month, then rebase the three simulated playback days together.
    const readFixture = url => JSON.parse(require("fs").readFileSync(require("path").join(site, url), "utf8"));
    const index = readFixture("data/archive.json");
    const month = index.months.find(entry => entry.days.includes(index.last));
    const snap = readFixture(month.url).days[index.last];
    const mk = (d, k) => ({ ...snap, date: d, countries: Object.fromEntries(Object.entries(snap.countries).map(([c, v]) => [c, [Math.min(100, v[0] + k), ...v.slice(1)]])) });
    const days = { "2026-12-01": mk("2026-12-01", 30), "2026-12-02": mk("2026-12-02", 10), "2026-12-03": mk("2026-12-03", 0) };
    await pg.route(/data\/archive\.json/, r => r.fulfill({ contentType: "application/json", body: JSON.stringify({ months: [{ month: "2026-12", url: "data/archive/2026-12.json" }] }) }));
    await pg.route(/data\/archive\/2026-12\.json/, r => r.fulfill({ contentType: "application/json", body: JSON.stringify({ month: "2026-12", days }) }));
    await pg.evaluate(() => { ARCH = null; HIST = null });
    await pg.selectOption("#ovsel", "past"); await pg.waitForTimeout(400);
    ok(await pg.locator("#tline").isVisible() && /2026-12-01 · day 1 of 3 archived/.test(await txt("#tlab")) && /Scores on 2026-12-01, as published/.test(await txt("#legend")), "past-day layer shows the timeline at the first archived day");
    await pg.click("#tplay"); await pg.waitForTimeout(2900);
    ok(/day 3 of 3/.test(await txt("#tlab")) && (await pg.getAttribute("#tplay", "aria-pressed")) === "false", "playback steps through every archived day and stops at the last");
    await pg.fill("#tday", "1"); await pg.waitForTimeout(300);
    ok(/2026-12-02 · day 2 of 3/.test(await txt("#tlab")), "the slider selects an archived day");
    await pg.unroute(/data\/archive\.json/); await pg.unroute(/data\/archive\/2026-12\.json/); await pg.evaluate(() => { ARCH = null; HIST = null });
    await pg.selectOption("#ovsel", "score"); await pg.waitForTimeout(200);
    ok(!(await pg.locator("#tline").isVisible()), "the timeline hides for layers that do not use the archive"); }
  await pg.click("#lbtn");
  await hash("#/c/PAK"); await pg.click("button.star"); await hash("#/map"); await pg.waitForTimeout(300);
  ok(/Your watchlist/.test(await txt("#panel")) && /Pakistan/.test(await txt("#panel")), "watchlist: a starred country appears on the overview");
  await hash("#/c/PAK"); await pg.click("button.star");
  await hash("#/review"); await pg.waitForTimeout(400);
  ok(/Nothing here is published/.test(await txt("#review")) && ((await pg.locator("#revlist .story").count()) === 0 || (await pg.locator('#revlist a[href*="labels=profile-approval"]').count()) >= 1), "review queue explains approval and links to the prefilled issue");
  await hash("#/corrections"); t = await txt("#corrpage");
  ok(/Corrections log/.test(t) && /Human review/.test(t) && /(private channel has not been set up|Private)/.test(t), "corrections page explains the process and the log");
  await hash("#/c/PAK"); await pg.click('.tabs button[data-t="Explain"]'); await pg.waitForFunction(() => /Coverage behind this score/.test(document.querySelector("#panel").textContent), null, { timeout: 5000 }); await pg.waitForTimeout(300);
  ok(/coverage-balanced estimate/i.test(await txt("#panel")) && /Coverage behind this score/.test(await txt("#panel")), "Explain tab shows coverage and the experimental estimate");

  // mobile
  const m = await br.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, serviceWorkers: "block" });
  await m.route(/^https?:\/\/(?!localhost)/, r => r.abort());
  const mp = await m.newPage(); await mp.goto(base + "#/c/PAK"); await mp.waitForSelector("#bar.ok, #bar.stale"); await mp.waitForTimeout(300);
  ok(await mp.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), "mobile: no horizontal overflow (map view)");
  ok(await mp.evaluate(() => document.querySelector("#q").getBoundingClientRect().right <= window.innerWidth), "mobile: search box inside viewport");
  await mp.screenshot({ path: shots + "/mobile-country.png" });
  for (const h of ["#/rankings", "#/news", "#/data", "#/method", "#/compare", "#/corrections", "#/legislation"]) { await mp.evaluate(h => { location.hash = h }, h); await mp.waitForTimeout(150); ok(await mp.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1), "mobile: no horizontal overflow " + h); }
  await mp.evaluate(() => { location.hash = "#/rankings" }); await mp.waitForTimeout(150); await mp.screenshot({ path: shots + "/mobile-rankings.png" });

  // Research desk: use the actual fixture manifest and a controlled matching country feed.
  const desk = await br.newPage({serviceWorkers:"block",viewport:{width:360,height:800}});
  desk.setDefaultTimeout(6000);
  desk.on("pageerror", e=>errs.push(e.message));
  const snapshot = JSON.parse(fs.readFileSync(path.join(site,"data/release.json"),"utf8"));
  await desk.route("**/data/events/countries/*.json", r=>{
    const id = r.request().url().split("/").pop().split(".")[0];
    return r.fulfill({json:{generated:snapshot.generated,iso3:id,events:[
      {id:"one",title:"<b>Press</b>",source:"Example",ts:1700000000,type:"press",iso3:["CAN","DEU"],url:"https://example.org/report"}
    ]}});
  });
  const deskCountries=JSON.parse(fs.readFileSync(path.join(site,"data/countries.json"),"utf8"));
  deskCountries.countries.CAN={name:"Canada"};
  deskCountries.countries.DEU={name:"Germany"};
  const countryFixture=JSON.stringify(deskCountries);
  await desk.route("**/data/countries.json",r=>r.fulfill({body:countryFixture}));
  const edition = JSON.stringify({source:"Synthetic test",fetched:1700000000,sha256:"test",column:"Electoral democracy",countries:
    Object.fromEntries(Object.keys(deskCountries.countries).map(k=>[k,{"2000":0,"2002":1}]))});
  const turnoutFixture=JSON.stringify({source:"Test",sha256:"abc",url:"https://example.org/turnout",countries:{CAN:{2000:0,2002:101},DEU:{2002:75}}});
  await desk.route("**/data/archive_registered.json",r=>r.fulfill({body:turnoutFixture}));
  const regimesFixture=JSON.stringify({fetched:1700000000,countries:{CAN:{2000:0,2001:1,2003:3},DEU:{2001:3,2002:1},CHL:{1972:2,1973:0}}});
  await desk.route("**/data/archive_regime.json",r=>r.fulfill({body:regimesFixture}));
  const reviewFixture=JSON.stringify({items:[{id:"test",title:"Example headline",verdict:"courts"},{id:"test2",title:"Ｅxample HEADLINE！",verdict:"press"}]});
  await desk.route("**/data/review_sample.json",r=>r.fulfill({body:reviewFixture}));
  const partiesFixture=JSON.stringify({url:"https://example.org/data",sha256:"fixture",fetched:1700000000,
    rows:[["CAN","2001-01-01","1","Demo","D","Demo","parliament","12","0","0","10"],
      ["CAN","2002-01-01","1","Demo","D","Demo","parliament","13","50","5","10"],
      ["CAN","2002-01-01","11","Other","O","Other","parliament","13","50","5","10"]]});
  await desk.route("**/data/archive_parties.json",r=>r.fulfill({body:partiesFixture}));
  const graphFixture=JSON.stringify({fetched:1700000000,nodes:[{id:"f",type:"firm",name:"Example firm",registration:"123"},{id:"one",type:"bloc",name:"Example group",source_url:"https://example.org/group"}],edges:["CAN","DEU"].flatMap(source=>[{source,target:"one",type:"member_of"},{source:"f",target:source,type:"foreign_agent",registration:"123",periods:[{since:"2020"}]}])});
  const lawFixture=JSON.stringify({fetched:"2026-12-22T00:00+00:00",jurisdictions:[{id:"CA-test",name:"Example legislature",stale:true}],bills:[{id:"example",jurisdiction:"CA-test",number:"A123",title:"Example bill",url:"https://example.org/bill"}]});
  await desk.route("**/data/network.json",r=>r.fulfill({body:graphFixture}));
  await desk.route("**/data/legislation.json",r=>r.fulfill({body:lawFixture}));
  await desk.route("**/data/release.json",r=>r.fulfill({json:{...snapshot,datasets:{...snapshot.datasets,"data/archive_registered.json":{sha256:sha(turnoutFixture)},"data/review_sample.json":{sha256:sha(reviewFixture)},"data/archive_parties.json":{sha256:sha(partiesFixture)},"data/archive_regime.json":{sha256:sha(regimesFixture)},"data/countries.json":{sha256:sha(countryFixture)},"data/network.json":{sha256:sha(graphFixture)},"data/legislation.json":{sha256:sha(lawFixture)},"data/archive_expression.json":{sha256:sha(edition)},"data/archive_annual.json":{sha256:sha(edition)}}}}));
  await desk.route("**/data/archive_annual.json",r=>r.fulfill({body:edition,contentType:"application/json"}));
  await desk.route("**/data/archive_expression.json",r=>r.fulfill({body:edition,contentType:"application/json"}));
  await desk.goto(base+"desk.html");
  await desk.waitForSelector(".annual td");
  ok(await desk.evaluate(()=>{
    const ids=Array.from(document.querySelectorAll("[id]"),e=>e.id);
    return ids.length===new Set(ids).size;
  }),"desk: unique element IDs");
  ok(await desk.locator(".annual tbody tr").count()===3 && await desk.locator(".annual tbody tr").nth(1).locator("td").first().textContent()==="—","desk: missing annual observation stays blank");
  ok((await desk.innerText("#coverage")).includes("2 of 3") && await desk.locator(".trend path").first().getAttribute("d").then(d=>!d.includes("L")),"desk: no interpolation across gaps");
  ok((await desk.textContent("#turns")).includes("0 comparable intervals"),"desk: never rank changes across a missing year");
  await desk.waitForSelector("#shiftA option",{state:"attached"});
  ok((await desk.innerText("#shiftCount")).startsWith("3 transitions"),"transitions skip missing years");
  await desk.selectOption("#shiftMetric","annual");
  await desk.selectOption("#shiftSpan","1");
  await desk.click("#studyShifts");
  await desk.waitForSelector("#shiftView .pivot");
  ok((await desk.innerText("#shiftView")).includes("years observed"),"transition completeness");
  ok(await desk.locator("#shiftView tbody tr").count()===3 && (await desk.innerText("#shiftView")).includes("0.000"),"relative window preserves zero");
  ok((await desk.innerText("#shiftView")).includes("−1 to 0: —"),"no change computed with missing endpoint");
  await desk.selectOption("#shiftB","CHL");
  await desk.selectOption("#shiftFocus","press");
  await desk.click("#studyShifts");
  await desk.waitForSelector("#shiftView .caseSources .record",{state:"attached"});
  ok(await desk.locator("#shiftView .caseSources .record").count()===1 && (await desk.textContent("#shiftView")).includes("Junta orders"),"Chile censorship evidence is scoped by category and date");
  await desk.selectOption("#shiftFocus","law");
  ok(await desk.isDisabled("#shiftExport"),"new focus clears stale export");
  await desk.click("#studyShifts");
  await desk.waitForSelector("#shiftView .caseSources .record",{state:"attached"});
  ok(await desk.locator("#shiftView .caseSources .record").count()===2,"both Chilean decrees included");
  await desk.selectOption("#shiftA","DEU");
  await desk.selectOption("#shiftDirection","loss");
  ok(await desk.isDisabled("#shiftExport") && await desk.inputValue("#shiftA")==="DEU","direction clears stale results");
  await desk.fill("#shiftFrom","2003");
  ok(await desk.isDisabled("#studyShifts"),"no matching cases");
  await desk.selectOption("#indicator","expression");
  await desk.waitForSelector("#exportAnnual");
  ok((await desk.innerText("#definition")).includes("discuss politics"),"desk: switch historical series");
  await desk.click("#cross summary");
  await desk.click("#compareAll");
  await desk.waitForSelector("#crossResults button");
  ok(await desk.locator("#crossResults tbody tr").count()===15 && (await desk.innerText("#crossResults")).includes("missing years · 1"),"desk: all indicators show missing years");
  const [annualFile]=await Promise.all([desk.waitForEvent("download"),desk.click("#exportAnnual")]);
  const csvRows=fs.readFileSync(await annualFile.path(),"utf8").split("\r\n");
  ok(csvRows.length===4 && csvRows[1].startsWith("2000,0,") && csvRows[2].startsWith("2001,,"),"desk: annual CSV preserves zeros and missing observations");
  await desk.waitForSelector("article button");
  ok(await desk.locator("article").count()===1 && await desk.locator("article b").count()===0,"desk: literal headlines and event deduplication");
  ok(await desk.locator("#hours span").count()===24,"desk: full UTC window");
  ok(await desk.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),"desk: mobile layout");
  await desk.locator("#evidence summary").first().click();
  await desk.waitForSelector("#groups .record");
  ok((await desk.innerText("#groups")).includes("1 list both countries"),"desk: shared institution records");
  await desk.waitForSelector("#periods p",{state:"attached"});
  await desk.selectOption("#recordKind","Transition");
  const transitionList=await desk.innerText("#recordList");
  ok(await desk.locator("#recordList .record").count()===2 && transitionList.includes("Closed autocracy → Electoral autocracy") && transitionList.includes("Liberal democracy → Electoral autocracy") && !transitionList.includes("Electoral autocracy → Liberal democracy"),"desk: no transition across missing years");
  await desk.selectOption("#hub","CAN");
  await desk.fill("#firmYear","2019");
  await desk.press("#firmYear","Tab");
  ok(await desk.locator("#branches summary").count()===0,"network: exclude future registrations");
  await desk.fill("#firmYear","");
  await desk.press("#firmYear","Tab");
  await desk.click("#branches summary");
  await desk.getByRole("button",{name:"Explore Germany"}).click();
  ok(await desk.inputValue("#hub")==="DEU","network: navigate through a registered firm");
  await desk.waitForSelector("#custodyGrid td");
  const [censusCsv]=await Promise.all([desk.waitForEvent("download"),desk.click("#custodyCsv")]);
  const censusRows=fs.readFileSync(await censusCsv.path(),"utf8").trim().split("\r\n");
  ok(censusRows.length>=143&&censusRows.filter(row=>row.includes("Occupied Palestinian Territories")).length===3,"combined counts kept separate");
  await desk.selectOption("#custodyFrom","2016");
  await desk.selectOption("#custodyUntil","2016");
  const [singleYear]=await Promise.all([desk.waitForEvent("download"),desk.click("#custodyCsv")]);
  const period=fs.readFileSync(await singleYear.path(),"utf8").trim().split("\r\n").slice(1);
  ok(period.length===32&&period.every(r=>r.includes('"2016","2016"')),"2016 census export includes one grouped count");
  await desk.selectOption("#custodyFrom","2020");
  ok(await desk.inputValue("#custodyUntil")==="2020","date range stays ordered");
  await desk.click("#custodyReset");
  await desk.check("#custodyChanges");
  ok(await desk.locator("#combinedCensus").count()===0,"combined geography excluded from revision filters");
  ok(await desk.locator("#custodyGrid tbody tr").count()===1 && (await desk.innerText("#custodyGrid")).includes("29 / 30"),"CPJ revisions retained");
  await desk.selectOption("#custodyCode","CHN");
  ok(await desk.isDisabled("#custodyDownload"),"no revision matches");
  await desk.uncheck("#custodyChanges");
  ok(await desk.locator("#custodySources details").count()===13,"thirteen China observations");
  await desk.selectOption("#custodyPeer","MMR");
  ok((await desk.innerText("#custodyGrid")).includes("43 (Δ -7)") && (await desk.innerText("#custodyGrid")).includes("42 (Δ +16)"),"paired census changes");
  await desk.selectOption("#custodyPeer","");
  await desk.selectOption("#custodyCode","USA");
  ok((await desk.locator("#custodyGrid tbody td").allTextContents()).includes("0"),"explicit zero preserved");
  await desk.selectOption("#custodyCode","CHN");
  await desk.click("#turnout > summary");
  await desk.waitForSelector("#voteRows .record");
  ok(await desk.locator("#voteRows .record").count()===2 && (await desk.innerText("#voteRows")).includes("Registered 0%"),"turnout retains zero");
  await desk.check("#voteBoth");
  await desk.waitForFunction(()=>document.querySelectorAll("#voteRows .record").length===1);
  ok((await desk.innerText("#voteRows")).includes("check source"),"turnout flags high percentages");
  await desk.fill("#voteFrom","2003");
  await desk.waitForFunction(()=>document.querySelector("#voteStatus").textContent.startsWith("0 election"));
  ok(await desk.isDisabled("#voteDownload"),"turnout empty range prevents export");
  await desk.click("#turnout > summary");
  await desk.click("#dossier summary");
  const [chronFile]=await Promise.all([desk.waitForEvent("download"),desk.getByRole("button",{name:/Download CAN cited chronology/}).click()]);
  const [risFile]=await Promise.all([desk.waitForEvent("download"),desk.getByRole("button",{name:/Download CAN sources.*ris/}).click()]);
  const [bibFile]=await Promise.all([desk.waitForEvent("download"),desk.getByRole("button",{name:/Download CAN sources.*bib/}).click()]);
  const bibText=fs.readFileSync(await bibFile.path(),"utf8");
  ok(bibText.includes("@misc{wwamCAN1,")&&bibText.includes("url = {https://"),"BibTeX export");
  const risText=fs.readFileSync(await risFile.path(),"utf8");
  ok(risText.includes("TY  - ELEC")&&risText.includes("UR  - https://")&&risText.includes("ER  -"),"RIS source export");
  const chronText=fs.readFileSync(await chronFile.path(),"utf8");
  ok(chronText.includes("WWAM release")&&chronText.includes("[1] https://"),"cited chronology export");
  await desk.getByRole("button",{name:/^CAN · Party result/}).click();
  ok(await desk.inputValue("#dossierCountry")==="CAN" && await desk.locator("#recordList .record").count()===8,"country dossier opens exact timeline");
  await desk.selectOption("#dossierCountry","");
  await desk.click("#dossier summary");
  await desk.selectOption("#recordKind","History");
  await desk.fill("#recordQuery","Enabling Act");
  await desk.waitForSelector("#recordList .record");
  ok(await desk.locator("#recordList .record").count()===1,"timeline: selected history and search");
  await desk.click("#recordList .institutional summary");
  await desk.waitForSelector("#recordList .institutional button");
  ok((await desk.innerText("#recordList .institutional")).includes("1933 · —"),"institutional context: preserve absent observations");
  await desk.click("#recordList .record > button:last-child");
  ok(await desk.inputValue("#since")==="1928" && await desk.inputValue("#until")==="1938","timeline: set comparison window");
  await desk.selectOption("#recordScope","all");
  await desk.click("#registry summary");
  await desk.fill("#partyFind","BRA-UNIAO");
  await desk.waitForSelector("#partyHits button");
  ok(await desk.locator("#partyHits button").count()===1,"registry groups duplicate sources");
  await desk.fill("#partyFind","BRA-FED");
  await desk.click("#partyHits button");
  ok((await desk.innerText("#partyProfile")).includes("Conflicting seats"),"registry preserves seat disagreement");
  await desk.click("#registry summary");
  await desk.click("#validation summary");
  await desk.click("#startSample");
  await desk.waitForSelector("#relevant");
  ok(!(await desk.innerText("#reviewCard")).includes("courts"),"blind headline review");
  ok((await desk.innerText("#repeatHint")).includes("2 similar"),"Unicode headline overlap");
  await desk.click("#relevant");
  await desk.click("#undoLabel");
  ok(await desk.innerText("#reviewHeadline")==="Example headline","review undo");
  await desk.click("#validation summary");
  await desk.click("#sequence > summary");
  await desk.waitForSelector("#seqResults summary");
  ok(await desk.locator("#seqResults summary").count()===2,"timing search includes Sudan and Myanmar");
  await desk.uncheck("#seqSame");
  ok(await desk.locator("#seqResults summary").count()===1,"exclude same day");
  await desk.selectOption("#seqSecond","Resistance");
  ok((await desk.innerText("#seqCount")).includes("excluded without exact dates") && await desk.isDisabled("#seqExport"),"partial dates excluded");
  await desk.selectOption("#seqFirst","Emergency");
  await desk.selectOption("#seqSecond","Emergency");
  await desk.fill("#seqDays","30");
  ok(await desk.locator("#seqResults summary").count()===2,"emergency records group corroborating sources");
  await desk.click("#sequence > summary");
  await desk.click("#relationPaths > summary");
  const oldSize=desk.viewportSize();
  await desk.setViewportSize({width:360,height:780});
  await desk.selectOption("#pathRoot","United Nations");
  ok((await desk.innerText("#pathRows")).includes("Kofi Annan"),"UN leadership links");
  await desk.selectOption("#linkMinimum","hosts");
  ok(!(await desk.innerText("#pathRows")).includes("Kofi Annan"),"single host excluded");
  await desk.selectOption("#linkMinimum","2");
  ok(!(await desk.innerText("#pathRows")).includes("single link"),"filter single-link relationships");
  await desk.selectOption("#linkMinimum","1");
  await desk.selectOption("#pathRoot","Paul von Hindenburg");
  await desk.selectOption("#pathRoot","Adolf Hitler");
  await desk.press("#linkTime","Home");
  ok((await desk.innerText("#linkYear"))==="1919" && !(await desk.innerText("#pathRows")).includes("1933"),"cutoff hides future links");
  await desk.click("#linkLatest");
  ok(await desk.locator("#linkChart").evaluate(el=>el.scrollWidth<=el.clientWidth+1),"mobile graph fits");
  ok((await desk.innerText("#networkEvidence")).includes("distinct source links"),"network evidence summary");
  await desk.locator("#linkChart button").first().click();
  ok(await desk.locator("#pathRows details[open]").count()>0,"branch opens citation");
  await desk.setViewportSize(oldSize);
  await desk.selectOption("#pathRoot","British Broadcasting Corporation");
  ok((await desk.innerText("#pathRows")).includes("BBC Studios Limited"),"control traverses two steps");
  await desk.selectOption("#pathDepth","1");
  ok(!(await desk.innerText("#pathRows")).includes("BBC Studios Limited"),"direct links only");
  await desk.selectOption("#pathRoot","Paul von Hindenburg");
  ok((await desk.innerText("#pathRows")).includes("sources 2"),"same decree has two sources");
  await desk.click("#relationPaths > summary");
  await desk.click("#officeHistory > summary");
  await desk.locator("#roleList summary").first().click();
  ok(await desk.locator('#roleList .record a[href]:not([href="https://ask.un.org/faq/14625"])').count()===13,"role histories link to sources");
  ok(await desk.locator('#roleList .record a[href="https://ask.un.org/faq/14625"]').count()===9,"nine UN office histories link to the UN register");
  await desk.click("#officeHistory > summary");
  await desk.click("#contests > summary");
  await desk.selectOption("#contestCountry","BRA");
  ok((await desk.innerText("#contestBody")).includes("Conflicting seats"),"election explorer preserves conflicts");
  await desk.selectOption("#contestCountry","CAN");
  await desk.selectOption("#contestPick","CAN-2025-04-28");
  ok(await desk.locator("#contestBody summary").count()===5,"Canadian returns grouped by party");
  await desk.locator("#contestBody summary").first().click();
  await desk.getByRole("button",{name:"View party profile"}).first().click();
  await desk.waitForSelector("#partyProfile h3");
  await desk.click("#registry > summary");
  await desk.click("#contests > summary");
  await desk.click("#audit summary");
  await desk.selectOption("#edgeType","Conflict");
  ok(await desk.locator("#checksList summary").count()===0,"comparison respects active filters");
  await desk.selectOption("#recordKind","");
  await desk.fill("#recordQuery","");
  await desk.waitForSelector("#checksList summary");
  ok((await desk.innerText("#checksList")).includes("81"),"seat disagreement retained");
  await desk.selectOption("#edgeType","Payment");
  ok(await desk.locator("#checksList summary").count()>=4,"named payments");
  await desk.selectOption("#edgeType","Cross-border disclosure");
  ok(await desk.locator("#checksList summary").count()===2,"separate FARA periods");
  await desk.selectOption("#edgeType","Control");
  await desk.locator("#checksList summary").filter({hasText:"BBC Studios Limited"}).click();
  ok((await desk.innerText("#checksList")).includes("BBC Studios Limited"),"registry control tree");
  await desk.click("#audit > summary");
  await desk.selectOption("#recordKind","History");
  await desk.fill("#recordQuery","Sharpeville");
  ok(await desk.locator("#recordList .record").count()===1,"timeline: global movement search");
  await desk.selectOption("#recordKind","Party result");
  await desk.fill("#recordQuery","Demo (D)");
  await desk.getByRole("button",{name:"Party history",exact:true}).first().click();
  ok(await desk.locator("#recordList .record").count()===2,"party graph: exact IDs across years");
  await desk.getByRole("button",{name:"Other results in this election"}).first().click();
  ok((await desk.innerText("#recordList")).includes("Other (O)"),"party graph: election pivot");
  await desk.selectOption("#recordKind","Finance");
  await desk.fill("#recordQuery","DNC");
  await desk.click("#playback summary");
  await desk.locator("#visual button").first().click();
  ok(await desk.locator("#linked .record").count()>0,"year opens evidence");
  await desk.click("#playback summary");
  ok(await desk.locator("#recordList .record").count()===3,"finance: three committee cycles");
  await desk.fill("#early","2023");
  await desk.press("#early","Tab");
  ok(await desk.locator("#recordList .record").count()===1,"finance: inclusive period filter");
  await desk.locator("#write summary").last().click();
  await desk.fill("#caseName","Campaign study");
  await desk.click("#bookmark");
  await desk.fill("#working","local notes");
  await desk.selectOption("#left","CAN");
  await desk.locator("#evidence summary").last().click();
  await desk.waitForSelector("#bills .record");
  ok((await desk.innerText("#bills")).includes("Stale source"),"desk: stale jurisdiction warning");
  await desk.fill("#billQuery","absent");
  ok(await desk.locator("#bills .record").count()===0,"desk: filter legislation");
  await desk.fill("#billQuery","a123");
  await desk.click("#bills button");
  await desk.click("article button");
  await desk.click("#matrix button");
  await desk.fill("#body","Research draft");
  for(const [code,title] of Object.entries({"pt":"Área de pesquisa","it":"Area di ricerca","pl":"Warsztat badawczy","uk":"Дослідницький простір","ru":"Исследовательская панель","ar":"مكتب البحث","hi":"शोध डेस्क","zh":"研究工作台"})){
    await desk.selectOption("#uilang",code);
    ok(await desk.innerText("h1")===title && await desk.evaluate(()=>document.documentElement.dir)===(code==="ar"?"rtl":"ltr"),"desk locale "+code);
  }
  await desk.locator("#write summary").first().click();
  await desk.fill("#comments","Check this source");
  const outbound=[];
  const recordRequest=()=>outbound.push(true);
  await desk.context().setOffline(true);
  desk.on("request",recordRequest);
  const [returnFile]=await Promise.all([desk.waitForEvent("download"),desk.click("#sealFeedback")]);
  const sealedPath=await returnFile.path(), envelope=JSON.parse(fs.readFileSync(sealedPath,"utf8"));
  const responseKey=await desk.inputValue("#feedbackKey");
  ok(Object.keys(envelope).sort().join(",")==="data,format,iv"&&envelope.format==="wwam-protected-feedback-1","minimal encrypted feedback envelope");
  const payload=Buffer.from(envelope.data,"base64");
  const reader=crypto.createDecipheriv("aes-256-gcm",Buffer.from(responseKey,"base64"),Buffer.from(envelope.iv,"base64"));
  reader.setAuthTag(payload.subarray(-16));
  const feedbackData=JSON.parse(Buffer.concat([reader.update(payload.subarray(0,-16)),reader.final()]).toString());
  ok(feedbackData.comments==="Check this source"&&Object.keys(feedbackData).sort().join(",")==="comments,decision,digest,format","Node independently reads browser feedback without manuscript or byline");
  await desk.click("#sealFeedback");
  ok(await desk.inputValue("#feedbackKey")===responseKey,"feedback key preserved");
  await desk.click("#clearFeedbackKey");
  await desk.fill("#feedbackKey",crypto.randomBytes(32).toString("base64"));
  await desk.setInputFiles("#readFeedback",sealedPath);
  await desk.waitForFunction(()=>document.querySelector("#feedback").textContent.includes("wrong feedback key"));
  await desk.fill("#feedbackKey",responseKey);
  await desk.setInputFiles("#readFeedback",sealedPath);
  await desk.waitForFunction(()=>document.querySelector("#feedback").textContent.includes("encrypted · Revise · Check this source"));
  const reverseIv=crypto.randomBytes(12);
  const writer=crypto.createCipheriv("aes-256-gcm",Buffer.from(responseKey,"base64"),reverseIv);
  const wire=Buffer.concat([writer.update(JSON.stringify({...feedbackData,comments:"Révision reçue"}),"utf8"),writer.final(),writer.getAuthTag()]);
  await desk.setInputFiles("#readFeedback",{name:"feedback.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify({
    format:"wwam-protected-feedback-1",iv:reverseIv.toString("base64"),data:wire.toString("base64")
  }))});
  await desk.waitForFunction(()=>document.querySelector("#feedback").textContent.includes("Révision reçue"));
  ok(true,"browser reads Node feedback with multilingual text");
  await desk.fill("#body","Different draft");
  ok((await desk.innerText("#feedback")).includes("Manuscript changed"),"stale feedback cleared after edit");
  await desk.setInputFiles("#readFeedback",sealedPath);
  await desk.waitForFunction(()=>document.querySelector("#feedback").textContent.includes("different manuscript"));
  await desk.fill("#body","Research draft");
  await desk.click("#clearFeedbackKey");
  desk.off("request",recordRequest);
  await desk.context().setOffline(false);
  ok(!outbound.length,"offline feedback exchange makes no page requests");
  await desk.locator("#write summary").filter({hasText:"Plain text export"}).click();
  const [responseFile]=await Promise.all([desk.waitForEvent("download"),desk.click("#giveFeedback")]);
  await desk.setInputFiles("#readFeedback",await responseFile.path());
  await desk.waitForFunction(()=>document.querySelector("#feedback").textContent.includes("Check this source"));
  await desk.fill("#body","Revised");
  await desk.setInputFiles("#readFeedback",await responseFile.path());
  await desk.waitForFunction(()=>document.querySelector("#feedback").textContent.includes("different manuscript"));
  await desk.fill("#body","Research draft");
  await desk.fill("#body","contact@example.org");
  await desk.click("#review");
  ok((await desk.innerText("#checks")).includes("email addresses"),"review privacy warning");
  await desk.fill("#body","Research draft");
  await desk.click("#review");
  ok((await desk.innerText("#checks")).includes("Add numbered citations"),"desk review flags absent citations");
  await desk.selectOption("#uilang","es");
  ok(await desk.innerText("h1")==="Mesa de investigación" && await desk.inputValue("#body")==="Research draft","desk language preserves draft");
  await desk.selectOption("#uilang","en");
  const [vault]=await Promise.all([desk.waitForEvent("download"),desk.click("#lockWorkspace")]);
  const vaultPath=await vault.path(),vaultKey=await desk.inputValue("#workspaceKey");
  const vaultPacket=JSON.parse(fs.readFileSync(vaultPath,"utf8"));
  ok(vaultPacket.format==="wwam-workspace-1"&&Object.keys(vaultPacket).sort().join(",")==="data,format,iv","workspace file contains only encrypted envelope");
  await desk.click("#lockWorkspace");
  ok(vaultKey.length===44&&await desk.inputValue("#workspaceKey")===vaultKey,"workspace key preserved");
  await desk.fill("#working","Keep this draft");
  await desk.fill("#workspaceKey",crypto.randomBytes(32).toString("base64"));
  await desk.setInputFiles("#file",vaultPath);
  await desk.waitForFunction(()=>document.querySelector("#notice").textContent.includes("Unable to restore"));
  ok(await desk.inputValue("#working")==="Keep this draft","failed unlock preserves unsaved notes");
  await desk.fill("#workspaceKey",vaultKey);
  desk.once("dialog",d=>d.accept());
  await desk.setInputFiles("#file",vaultPath);
  await desk.waitForFunction(()=>document.querySelector("#working").value==="local notes");
  ok((await desk.textContent("#bookmarks")).includes("Campaign study")&&await desk.inputValue("#body")==="Research draft","encrypted workspace recovery");
  await desk.click("#forgetWorkspaceKey");
  ok(!await desk.inputValue("#workspaceKey"),"workspace key cleared");
  const [file] = await Promise.all([desk.waitForEvent("download"),desk.click("#backup")]);
  const draftPath=await file.path(), draft=JSON.parse(fs.readFileSync(draftPath,"utf8"));
  ok(draft.refs.length===3 && draft.refs[0].includes("A123") && draft.body==="Research draft","desk: local draft and citations");
  await desk.fill("#working","changed");
  await desk.fill("#body","Review https://example.org/?token=private");
  await desk.click("#protect");
  ok((await desk.innerText("#notice")).includes("private links")&&!await desk.inputValue("#reviewKey"),"review check before encryption");
  await desk.fill("#body","Research draft");
  const [protectedFile]=await Promise.all([desk.waitForEvent("download"),desk.click("#protect")]);
  const protectedPath=await protectedFile.path();
  const secret=await desk.inputValue("#reviewKey");
  await desk.fill("#reviewKey","invalid");
  await desk.setInputFiles("#file",protectedPath);
  await desk.waitForFunction(()=>document.querySelector("#notice").textContent.includes("Unable to restore"));
  await desk.fill("#reviewKey",secret);
  await desk.fill("#body","Test");
  desk.once("dialog",d=>d.accept());
  await desk.setInputFiles("#file",protectedPath);
  await desk.waitForFunction(()=>document.querySelector("#body").value==="Research draft");
  await desk.click("#clearKey");
  await desk.fill("#body","Changed");
  desk.once("dialog",d=>d.accept());
  await desk.setInputFiles("#file",draftPath);
  await desk.waitForFunction(()=>document.querySelector("#body").value==="Research draft");
  ok((await desk.textContent("#bookmarks")).includes("Campaign study"),"saved investigation restored");
  ok(await desk.inputValue("#working")==="local notes" && await desk.inputValue("#early")==="2023","desk: editable draft restored");
  await desk.setViewportSize({width:1280,height:900});
  if(await desk.locator("#day option").count()>1) {
    await desk.selectOption("#day",{index:1});
    await desk.waitForSelector("#matrix td");
    ok((await desk.textContent("#stamp")).includes(await desk.inputValue("#day")),"desk: dated snapshot loads");
  }
  await desk.screenshot({path:shots+"/research-desk.png",fullPage:true});
  await desk.close();
  const corrupt=await br.newPage({serviceWorkers:"block"});
  await corrupt.route("**/data/health.json",r=>r.fulfill({json:{}}));
  await corrupt.goto(base+"desk.html");
  await corrupt.getByText(/Unable to verify this release/).waitFor({timeout:6000});
  ok(await corrupt.locator("#left").isDisabled(),"desk: reject mixed releases");
  await corrupt.close();

  ok(errs.length === 0, "no page or console errors" + (errs.length ? ": " + [...new Set(errs)].join(" | ") : ""));
  await br.close(); srv.close(); console.log(fails ? fails + " FAILED" : "ALL PASSED"); process.exit(fails ? 1 : 0);
})();
