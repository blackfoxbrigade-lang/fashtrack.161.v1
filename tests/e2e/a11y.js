// Usage: node tests/e2e/a11y.js <siteDir> [axe.min.js path]
// Automated WCAG 2.2 A/AA checks with axe-core on every view and map mode. Fails on serious or critical violations;
// moderate and minor ones are listed. Automated checks catch only part of WCAG: see docs/ACCESSIBILITY.md for the manual list.
const http = require("http"), fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const { GLOBE } = require("./stubs");
const site = process.argv[2], axePath = process.argv[3] || require.resolve("axe-core/axe.min.js");
const MIME = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".woff2": "font/woff2", ".png": "image/png", ".webmanifest": "application/manifest+json" };
const srv = http.createServer((q, r) => {
  let p = path.join(site, decodeURIComponent(q.url.split("?")[0])); if (p.endsWith("/")) p += "index.html";
  if (/vendor\/globe\.gl/.test(p)) { r.writeHead(200, { "Content-Type": "text/javascript" }); r.end(GLOBE); return }
  fs.readFile(p, (e, b) => { if (e) { r.writeHead(404); r.end(); return } r.writeHead(200, { "Content-Type": MIME[path.extname(p)] || "application/octet-stream" }); r.end(b) });
});
(async () => {
  await new Promise(r => srv.listen(0, r)); const base = "http://localhost:" + srv.address().port + "/";
  const br = await chromium.launch(), axe = fs.readFileSync(axePath, "utf8");
  let serious = 0; const report = [];
  for (let [label, hash, setup, theme] of [["map (3D)", "#/map", null, "light"], ["map (2D)", "#/map", "2d", "light"], ["map (table)", "#/map", "table", "light"],
    ["country", "#/c/PAK", null, "light"], ["rankings", "#/rankings", null, "light"], ["news", "#/news", null, "light"], ["compare", "#/compare/PAK,TUR", null, "light"],
    ["data", "#/data", null, "light"], ["legislation", "#/legislation", null, "light"], ["network map", "#/network/TUR", null, "light"], ["transparency", "#/transparency", null, "light"], ["documents", "#/documents", null, "light"], ["sensitivity", "#/c/PAK/Sensitivity", null, "light"], ["review queue", "#/review", null, "light"], ["method", "#/method", null, "light"], ["corrections", "#/corrections", null, "light"], ["briefing", "#/briefing", null, "light"], ["event evidence", "#/ev/__FIRST__", null, "light"], ["rankings (dark)", "#/rankings", null, "dark"]]) {
    const ctx = await br.newContext({ viewport: { width: 1280, height: 800 }, serviceWorkers: "block", colorScheme: theme, bypassCSP: true });   // only so axe can be injected
    await ctx.route(/^https?:\/\/(?!localhost)/, r => r.abort());
    if (setup) await ctx.addInitScript(m => localStorage.setItem("wwam.prefs", JSON.stringify({ mode: m })), setup);
    const pg = await ctx.newPage(); if (hash.includes("__FIRST__")) hash = hash.replace("__FIRST__", JSON.parse(fs.readFileSync(path.join(site, "data/events.json"), "utf8")).events[0].id); await pg.goto(base + hash); await pg.waitForSelector("#bar.ok, #bar.stale, #bar.delayed"); await pg.waitForTimeout(900);
    await pg.addScriptTag({ content: axe });
    const res = await pg.evaluate(() => axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] }, resultTypes: ["violations"] }));
    for (const v of res.violations) {
      const bad = v.impact === "serious" || v.impact === "critical"; if (bad) serious++;
      report.push(`${bad ? "FAIL" : "note"} ${label}: [${v.impact}] ${v.id} (${v.nodes.length}): ${v.help} — e.g. ${v.nodes[0].target.join(" ")}`);
    }
    if (!res.violations.length) report.push(`PASS ${label}: no automated WCAG A/AA violations`);
    await ctx.close();
  }
  console.log(report.join("\n")); await br.close(); srv.close();
  console.log(serious ? serious + " serious/critical violation types" : "no serious or critical violations");
  process.exit(serious ? 1 : 0);
})();
