// Usage: node tests/e2e/engines.js <siteDir> [chromium,firefox,webkit]
// Cross-engine smoke test (known limitation L15): the core views in Firefox (Gecko) and Safari's engine (WebKit),
// with the WebGL globe stubbed as in run.js. Reports PASS/FAIL per engine and check; exits 1 on any failure.
const http = require("http"), fs = require("fs"), path = require("path");
const pw = require("playwright");
const { GLOBE } = require("./stubs");
const site = process.argv[2], engines = (process.argv[3] || "firefox,webkit").split(",");
const MIME = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".csv": "text/csv", ".xml": "application/xml",
  ".webmanifest": "application/manifest+json", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".svg": "image/svg+xml", ".woff2": "font/woff2" };
const srv = http.createServer((q, r) => {
  let p = path.join(site, decodeURIComponent(q.url.split("?")[0])); if (p.endsWith("/")) p += "index.html";
  fs.readFile(p, (e, b) => {
    if (/vendor\/globe\.gl/.test(p)) { r.writeHead(200, { "Content-Type": "text/javascript" }); r.end(GLOBE); return; }
    if (e) { r.writeHead(404); r.end(); return; }
    r.writeHead(200, { "Content-Type": MIME[path.extname(p)] || "application/octet-stream" }); r.end(b);
  });
}).listen(8799);
setTimeout(() => { console.log("FAIL timed out after 4 minutes"); process.exit(1) }, 4 * 60 * 1000).unref();
let fails = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
(async () => {
  for (const name of engines) {
    const br = await pw[name].launch(); const pg = await br.newPage({ viewport: { width: 1280, height: 860 } });
    const errs = []; pg.on("pageerror", e => errs.push(e.message));
    const url = "http://localhost:8799/", hash = async h => { await pg.evaluate(x => { location.hash = x }, h); await pg.waitForTimeout(700) };
    const txt = async s => (await pg.locator(s).first().textContent().catch(() => "")) || "";
    await pg.goto(url + "#/map"); await pg.waitForFunction(() => typeof D !== "undefined" && D.gen, null, { timeout: 15000 }).catch(() => null);
    ok(await pg.evaluate(() => typeof D !== "undefined" && Object.keys(D.c).length > 0), `${name}: data loads and verifies`);
    await hash("#/c/PAK"); ok(/Pakistan/.test(await txt("#panel")) && await pg.locator(".gauge").count() > 0, `${name}: country panel with pressure scale`);
    await hash("#/news"); ok(await pg.locator(".story").count() > 0, `${name}: news page`);
    await hash("#/rankings"); ok(await pg.locator("table tr").count() > 2, `${name}: rankings table`);
    await hash("#/network"); await pg.waitForFunction(() => typeof N3 !== "undefined" && N3.proj && N3.proj.size > 0, null, { timeout: 8000 }).catch(() => null);
    ok(await pg.evaluate(() => typeof N3 !== "undefined" && !!N3.proj && N3.proj.size > 0), `${name}: 3D network renders`);
    await hash("#/c/PAK/Sensitivity"); await pg.waitForFunction(() => /reproduced exactly/.test((document.querySelector("#sensbox") || {}).textContent || ""), null, { timeout: 8000 }).catch(() => null);
    ok(/reproduced exactly/.test(await txt("#sensbox")), `${name}: sensitivity explorer`);
    await hash("#/briefing"); ok(/briefing/i.test(await txt("#briefing")), `${name}: daily briefing`);
    ok(errs.length === 0, `${name}: no page errors${errs.length ? " (" + errs.slice(0, 2).join(" | ") + ")" : ""}`);
    await br.close();
  }
  srv.close(); console.log(fails ? `${fails} FAILED` : "ALL PASSED"); process.exit(fails ? 1 : 0);
})();
