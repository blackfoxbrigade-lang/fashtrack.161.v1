/* WWAM pages opened less often (data, corrections, compare, legislation, profile review). Loaded on first use, after
   app.js; classic script that shares app.js's global scope (no build step). go() in app.js calls these through LAZY. */
/* ---------- data page ---------- */
function dataPage() {
  const files = [["data/wwam-release.zip", "Everything in this release as one ZIP: all datasets, the daily archives, schemas, and a README with checksums and citation (research package)"], ["data/countries.csv", "Country scores and indicators"], ["data/places.csv", "Provinces and cities, local pressure"], ["data/events.csv", "Recent classified stories (headline and link)"],
    ["data/countries.json", "Country scores, trends and evidence dimensions"], ["data/explain.json", "Full score breakdowns: indicators, recency, limits, reasons for changes"], ["data/places.json", "Provinces and cities"], ["data/places.geojson", "Provinces and cities as GeoJSON points (for GIS tools)"], ["data/events.json", "Stories"], ["data/entities.json", "Reviewed group and public-figure profiles"],
    ["data/activity.json", "Stories per day and category, 30 days"], ...(D.soc ? [["data/social.json", "Bluesky mention rates (aggregate)"]] : []), ...(D.cov ? [["data/coverage.json", "Coverage per country: headlines, outlets, concentration"]] : []),
    ["data/meta.json", "Run statistics and source health"], ["data/validation_external.json", "Rank agreement with Freedom House (statistics only)"], ["data/sources.json", "Source registry: licence, coverage, access terms and live health of every source"], ["data/archive.json", "Daily archive index (score snapshots in data/archive/YYYY-MM.json; event records in data/archive/events/YYYY-MM/<first character of id>.json; briefings in data/archive/briefings/)"], ["data/experimental.json", "Experimental coverage-bias models (not used in scores)"], ["schemas/countries.schema.json", "JSON Schemas for the datasets (also events, places, release, briefing, legislation, languages)"], ["data/release.json", "Release manifest: versions and checksums of every file above"], ["data/corrections.json", "Corrections log"], ["data/legislation.json", "Legislation monitor: tracked bills and stages (descriptive)"], ["data/languages.json", "Languages: which are scored, and the automated evidence for each"], ["data/briefing.json", "Today's daily briefing (earlier days in data/archive/briefings/)"], ["feeds/briefing.xml", "Atom feed of daily briefings"], ["#/review", "Profile review queue: organisation drafts awaiting the owner's approval"],
    ["feed.xml", "Atom feed of significant recent stories"], ["geo/world.json", "Country borders"], ["geo/adm1/index.json", "State/province boundaries (per-country files)"], ["geo/places/_index.json", "Provinces and cities of 100,000+ (search index)"]];
  $("#dl").innerHTML = files.map(f => `<a href="${esc(f[0])}"><span>${esc(f[0])}</span><span class="meta">${esc(f[1])}</span></a>`).join("");
  const rel = REL.cur, src = D.meta ? D.meta.sources : [];
  const st = s => s.quarantined ? "<span class='err'>paused</span>" : !s.ok ? "<span class='err'>failed</span>" : s.not_modified ? "unchanged" : "ok";
  const n = k => src.filter(k).length;
  const relHtml = rel ? `<p>Release <code>${esc(rel.release_id)}</code> · methodology ${esc(rel.methodology_version)} (${esc(rel.methodology_fingerprint)}) · classifier ${esc(rel.classifier_version)} · sources ${esc(rel.source_config_version)} · validation ${esc(rel.validation && rel.validation.status)}${REL.incomplete ? " · <span class='err'>latest update failed verification</span>" : ""}. Cite as: World Wide Authoritarianism Monitor, release ${esc(rel.release_id)}, methodology ${esc(rel.methodology_version)}, ${esc(location.href.split("#")[0])}data/release.json, retrieved ${new Date().toISOString().slice(0, 10)}.</p>` : "<p>No release manifest found.</p>";
  const H = D.health, hm = H && H.measures || {};
  const healthHtml = H ? `<p><b>Publication health: ${esc(H.state[0] + H.state.slice(1).toLowerCase())}</b> <span class="meta">(experimental thresholds; CRITICAL keeps the last good release live)</span></p>
    <ul class="meta">${(H.reasons.length ? H.reasons : ["All measured signals within their normal range."]).map(r => `<li>${esc(r)}</li>`).join("")}${(H.notes || []).map(r => `<li>${esc(r)}</li>`).join("")}${(H.language_mismatches || []).map(m => `<li>${esc(m.feed)}: headlines are in ${esc(m.detected)} (${Math.round(m.share * 100)}% of ${m.titles}), not ${esc(m.configured)} as configured; read as ${esc(m.detected)}.</li>`).join("")}</ul>
    <p class="meta">Countries scored ${hm.countries ? hm.countries.scored + " of " + hm.countries.expected : "n/a"} · feeds answered ${hm.feeds ? hm.feeds.answered + " of " + hm.feeds.normally_responsive + " normally responsive (" + hm.feeds.configured + " configured)" : "n/a"} · items ${hm.volume ? hm.volume.items + (hm.volume.expected ? " (recent median " + Math.round(hm.volume.expected) + ")" : " (volume baseline still calibrating)") : "n/a"} · GDELT ${esc(hm.gdelt || "n/a")}${hm.regions && hm.regions.missing.length ? " · no recent stories from " + esc(hm.regions.missing.join(", ")) : ""}</p>` : "";
  $("#health").innerHTML = healthHtml + relHtml + (D.meta ? `<p>Last run ${esc(D.meta.generated)} (${D.meta.seconds}s). Baseline year ${esc(D.meta.baseline && D.meta.baseline.year)}, gazetteer ${esc(D.meta.gazetteer)} places.
    ${src.length} sources: ${n(s => s.ok && !s.not_modified)} delivered, ${n(s => s.not_modified)} unchanged since the last run, ${n(s => !s.ok && !s.quarantined)} failed, ${n(s => s.quarantined)} paused after repeated failures.</p>` +
    (src.length ? `<table>${src.slice().sort((a, b) => (a.ok - b.ok) || a.name.localeCompare(b.name)).map(s => `<tr><td>${esc(s.name)}</td><td>${st(s)}</td><td>${s.count}</td><td class="meta">${esc(s.error || "")}</td></tr>`).join("")}</table>` : "") : "No pipeline status available.") +
    `<div id="extcmp"></div>` + langHtml() + localHtml() + `<h3>Offline copy</h3><p class="meta">This site can keep a copy of the latest verified release on your device so it opens without a connection. <button type="button" id="clearoff" class="share" style="position:static">Delete offline copy</button> <span id="clearmsg"></span></p>`;
  localWire();
  j("data/validation_external.json" + (REL.cur ? "?r=" + encodeURIComponent(REL.cur.release_id) : "")).then(x => { if ($("#extcmp")) $("#extcmp").innerHTML = extHtml(x) }).catch(() => { });
  $("#clearoff").onclick = async () => {
    let n = 0; try { for (const k of await caches.keys()) if (k.startsWith("wwam:" + new URL("./", location.href).pathname)) { await caches.delete(k); n++ } } catch (e) { }
    $("#clearmsg").textContent = n ? "Deleted. A fresh copy is saved the next time you visit online." : "No offline copy was stored.";
  };
}

function extHtml(x) {
  if (!x || !x.overall_score) return "";
  const r = (lbl, c) => c ? `<tr><th scope="row">${esc(lbl)}</th><td>${c.rho.toFixed(2)}</td><td>${c.ci95[0].toFixed(2)} to ${c.ci95[1].toFixed(2)}</td><td>${c.n}</td></tr>` : "";
  return `<h3>External comparison</h3><p class="meta">How WWAM's country rankings agree with ${esc(x.reference)} (computed ${esc(String(x.computed).slice(0, 10))}). Rank correlation from −1 to 1; 1 means the same order. A validity check only: Freedom House data is never an input, and its values are not republished here. WWAM's structural baseline comes from V-Dem, so high agreement mostly shows two expert surveys agreeing; the event adjustment measures recent actions and is not expected to follow yearly scores closely.</p>
  <div style="overflow-x:auto"><table><caption class="sr">Rank agreement with Freedom House</caption><tr><th scope="col">WWAM measure</th><th scope="col">Rank correlation</th><th scope="col">Approximate 95% range</th><th scope="col">Countries</th></tr>
  ${r("Overall risk score", x.overall_score)}${r("Structural baseline (V-Dem)", x.structural_baseline)}${r("Recent event adjustment", x.event_adjustment)}</table></div>
  ${(x.largest_rank_differences || []).length ? `<p class="meta">Largest differences in rank (percentile points; a difference is a prompt to look, not an error on either side): ${x.largest_rank_differences.map(d => `<a class="up" href="#/c/${esc(d.iso3)}">${esc(d.name)}</a> (${d.percentile_gap > 0 ? "WWAM higher risk" : "WWAM lower risk"}, ${Math.abs(d.percentile_gap).toFixed(0)})`).join(", ")}.</p>` : ""}`;
}

function langHtml() {
  const L = D.lang; if (!L || !L.gate) return "";
  const NM = { fr: "French", es: "Spanish", pt: "Portuguese", de: "German", ar: "Arabic", ru: "Russian", tr: "Turkish", fa: "Persian", zh: "Chinese" }, st = L.states || {};
  const rows = Object.entries(L.gate).sort((a, b) => b[1].kept - a[1].kept).map(([k, g]) => `<tr><th scope="row">${esc(NM[k] || k)}</th><td>${esc(((st[k] || {}).state || "collecting").replace("_", " "))}</td><td>${g.kept}</td><td>${g.corroborated}</td><td>${g.related_subject}</td><td>${g.accidental_rate == null ? "n/a" : Math.round(g.accidental_rate * 100) + "%"}</td><td>${g.net_rate == null ? (g.control && g.control.state === "incomplete" ? `<span title="${g.control.pairs} control pairs; ${Math.round(g.control.exposure * 100)}% of the possible ones">control incomplete</span>` : "n/a") : Math.round(g.net_rate * 100) + "%"}</td></tr>`).join("");
  return `<h3>Languages</h3><p class="meta">English and ${L.scored.length - 1} other language${L.scored.length === 2 ? "" : "s"} count toward scores. A non-English story counts as corroborated only when an independent story in another language reports the same incident (same country within 3 days, sharing a place, a number or names; one story can corroborate only one other). Stories on the same topic alone are listed but never counted. The accidental rate is how often matches still appear when dates are shifted by 10 to 24 days either way (ten controls, only where the collected period allows); it is subtracted. Until enough history exists the control is incomplete and no net rate is given. <a class="up" href="https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/blob/main/docs/LANGUAGES.md" target="_blank" rel="noopener noreferrer">How languages qualify</a></p>
  <div style="overflow-x:auto"><table><caption class="sr">Language eligibility, last 30 days</caption><tr><th scope="col">Language</th><th scope="col">State</th><th scope="col">Kept stories</th><th scope="col">Corroborated</th><th scope="col">Same topic only</th><th scope="col">Accidental</th><th scope="col">Net</th></tr>${rows}</table></div>`;
}

/* ---------- corrections ---------- */
function corrPage() {
  const issue = issueUrl(), pc = privateChannel(), list = (D.corr && D.corr.corrections) || [];
  $("#corrpage").innerHTML = `<h2>Corrections</h2>
  <p>Errors are corrected openly. Scores, stories and profiles can all be challenged.</p>
  <h3>How to ask for a correction</h3><ul>
  ${issue ? `<li><b>Public:</b> <a class="up" href="${esc(issue)}" target="_blank" rel="noopener noreferrer">open a "Correction or right of reply" issue on GitHub</a>. Anyone can see it.</li>` : ""}
  <li><b>Private:</b> ${pc ? `<a class="up" href="${esc(pc.href)}">${esc(pc.label)}</a>.` : "a private channel has not been set up yet. Until one is, please use the public route and leave out anything you do not want published."}</li></ul>
  <h3>What happens next</h3><ul>
  <li><b>Human review.</b> A maintainer reads every request. Automated systems never decide a correction, and a later automated run cannot undo one.</li>
  <li><b>Evidence.</b> Point to primary documents or reporting. Links are checked; nothing you send is published without your consent.</li>
  <li><b>Right of reply.</b> Organisations and public figures with a profile may respond; responses appear beside the profile.</li>
  <li><b>Corrections</b> fix an error and are listed below with the date and what changed. <b>Retractions</b> remove material that should not have been published and are listed too.</li>
  <li><b>Disputes</b> about interpretation, rather than fact, are recorded as disputed instead of being silently changed.</li>
  <li>Target times: acknowledgement within 7 days, decision within 30.</li></ul>
  <h3>Corrections log</h3>${list.length ? `<table><tr><th>Date</th><th>What</th><th>Change</th></tr>${list.map(c => `<tr><td>${esc(c.date)}</td><td>${esc(c.scope || "")}</td><td>${esc(c.summary || "")}${c.link ? ` <a class="up" href="${safe(c.link)}" target="_blank" rel="noopener noreferrer">details</a>` : ""}</td></tr>`).join("")}</table>` : `<p class="meta">No corrections have been issued yet. Every change to the code and published profiles is also visible in the project's public history.</p>`}`;
}

function cmpPage() {
  const ids = Object.keys(D.c).sort((a, b) => cname(a).localeCompare(cname(b)));
  if (!CMP.length) CMP = scored().sort((a, b) => b.score - a.score).slice(0, 2).map(c => c.id);
  $("#cmplist").innerHTML = ids.map(i => `<option value="${esc(cname(i))}">`).join("");
  $("#cmpsel").innerHTML = CMP.map((c, k) => `<button type="button" data-c="${esc(c)}" aria-label="Remove ${esc(cname(c))}"><span style="display:inline-block;width:14px;border-top:3px ${PAL[k][1] ? "dashed" : "solid"} ${PAL[k][0]};vertical-align:middle;margin-right:6px"></span>${esc(cname(c))} ✕</button>`).join("");
  $$("#cmpsel button").forEach(b => b.onclick = () => { CMP = CMP.filter(x => x !== b.dataset.c); setCmpHash() });
  $("#cmpadd").onchange = e => { const v = e.target.value.trim().toLowerCase(), id = ids.find(i => cname(i).toLowerCase() === v); e.target.value = ""; if (id && !CMP.includes(id) && CMP.length < 5) { CMP.push(id); setCmpHash() } };
  const rows = [["Overall score", c => c.score], ["Level", c => lab(c.score)], ["Expert baseline", c => c.has_baseline ? c.baseline : "none (neutral prior)"], ["Event adjustment", c => "+" + c.adjustment],
    ...Object.keys(COMP).map(k => [COMP[k], c => c.components[k]]), ["Change, 7 days", c => c.changes && c.changes["7d"] != null ? sign(c.changes["7d"]) : "n/a"],
    ["Change, 30 days", c => c.changes && c.changes["30d"] != null ? sign(c.changes["30d"]) : "n/a"], ["Change, 12 weeks", c => c.changes && c.changes["84d"] != null ? sign(c.changes["84d"]) : "n/a"],
    ["Events, 30 days", c => c.events30], ["Independent outlets, 30 days", c => c.sources30], ["Reporting coverage", (c, id) => (D.cov && D.cov.countries[id] || {}).confidence || "n/a"],
    ...[["Source diversity", "source_diversity"], ["Corroboration", "corroboration"], ["Classification basis", "classification_basis"], ["Geographic basis", "geographic_basis"], ["History", "historical_completeness"]]
      .map(([l, k]) => [l, c => (c.explain && c.explain.dimensions && c.explain.dimensions[k]) || "n/a"]),
    ["Headlines collected", (c, id) => (D.cov && D.cov.countries[id] || {}).headlines ?? "n/a"], ["Largest single-outlet share", (c, id) => { const v = D.cov && D.cov.countries[id]; return v ? Math.round(v.top_outlet_share * 100) + "%" : "n/a" }]];
  const cs = CMP.map(id => [id, D.c[id]]).filter(x => x[1]);
  $("#cmpt").innerHTML = cs.length ? `<caption class="sr">Comparison of ${cs.map(x => esc(cname(x[0]))).join(", ")}</caption><tr><th scope="col">Measure</th>${cs.map(([id]) => `<th scope="col"><a href="#/c/${esc(id)}">${esc(cname(id))}</a></th>`).join("")}</tr>` + rows.map(([l, f]) => `<tr><th scope="row">${l}</th>${cs.map(([id, c]) => `<td>${esc(f(c, id))}</td>`).join("")}</tr>`).join("") : `<tr><td class="meta">Add countries to compare.</td></tr>`;
  const warn = [], conf = cs.map(([id]) => (D.cov && D.cov.countries[id] || {}).confidence || "none");
  if (cs.some(([, c]) => !c.has_baseline)) warn.push("At least one country has no expert baseline, so its score rests on recent reports alone.");
  if (new Set(conf).size > 1 && conf.some(x => x === "low" || x === "none")) warn.push("Coverage differs a lot between these countries: differences in event adjustment may reflect how much reporting reaches WWAM rather than events.");
  if (cs.some(([, c]) => !chg(c))) warn.push("Trend comparisons need at least 7 days of comparable observations.");
  $("#cmpwarn").innerHTML = warn.length ? `<div class="note"><b>Read with care.</b> ${warn.map(esc).join(" ")}</div>` : "";
  const copy = $("#cmpcopy"), result = $("#cmpresult");
  result.textContent = "";
  copy.disabled = cs.length < 2;
  copy.onclick = async () => {
    const url = new URL(location.pathname, location.origin);
    url.hash = "/compare/" + cs.map(([id]) => id).join(",");
    const handler = copy.onclick;
    try {
      await navigator.clipboard.writeText(url.href);
      if (copy.onclick === handler) result.textContent = "Copied";
    } catch {
      if (copy.onclick === handler) result.textContent = url.href;
    }
  };
  $("#cmpcsv").onclick = () => { const csv = [["measure", ...cs.map(([id]) => id)].join(","), ...rows.map(([l, f]) => [l, ...cs.map(([id, c]) => f(c, id))].map(v => `"${String(v).replace(/"/g, '""')}"`).join(","))].join("\n");
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" })); a.download = "wwam-compare-" + cs.map(x => x[0]).join("-") + ".csv"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000) };
  loadArchive().then(({ idx, days }) => {
    const ds = Object.keys(days).sort(), el = $("#cmphist"); if (!el) return;
    if (!ds.length) { el.textContent = "No archived days yet."; return }
    const W = 620, Hh = 180, pad = 30, x = i => pad + (ds.length < 2 ? (W - 2 * pad) / 2 : i * (W - 2 * pad) / (ds.length - 1)), y = v => Hh - 20 - v * (Hh - 40) / 100;
    const lines = cs.map(([id], k) => { const pts = ds.map((d, i) => { const r = days[d].countries[id]; return r ? `${x(i).toFixed(1)},${y(r[0]).toFixed(1)}` : null });
      const seg = [], cur = []; pts.forEach(p => { if (p) cur.push(p); else if (cur.length) { seg.push(cur.splice(0)) } }); if (cur.length) seg.push(cur);
      return seg.map(sg => sg.length > 1 ? `<polyline fill="none" stroke="${PAL[k][0]}" stroke-width="2.2" stroke-dasharray="${PAL[k][1]}" points="${sg.join(" ")}"/>` : `<circle cx="${sg[0].split(",")[0]}" cy="${sg[0].split(",")[1]}" r="3.5" fill="${PAL[k][0]}"><title>${esc(cname(id))}</title></circle>`).join("") }).join("");
    const grid = [0, 25, 50, 75, 100].map(v => `<line x1="${pad}" x2="${W - pad}" y1="${y(v)}" y2="${y(v)}" stroke="currentColor" opacity=".12"/><text x="4" y="${y(v) + 3}" font-size="9" fill="currentColor" opacity=".6">${v}</text>`).join("");
    el.innerHTML = `<svg viewBox="0 0 ${W} ${Hh}" width="100%" role="img" aria-label="Daily scores for ${cs.map(x => esc(cname(x[0]))).join(", ")} from ${ds[0]} to ${ds[ds.length - 1]}">${grid}${lines}<text x="${pad}" y="${Hh - 4}" font-size="9" fill="currentColor" opacity=".6">${ds[0]}</text><text x="${W - pad}" y="${Hh - 4}" font-size="9" fill="currentColor" opacity=".6" text-anchor="end">${ds[ds.length - 1]}</text></svg>
      <p class="meta">${ds.length} archived day${ds.length === 1 ? "" : "s"} since ${esc(idx && idx.first)}. Days without a snapshot are gaps, never filled in. Scores made with different methodology versions are not comparable across the change. <a class="up" href="data/archive.json">Download the archive</a></p>`;
  });
}
function setCmpHash() { const h = "#/compare/" + CMP.join(","); if (location.hash !== h) location.hash = h; else cmpPage() }

/* ---------- legislation monitor (descriptive, never scored) ---------- */
let LG = null, lgc = "", lgs = "", lgq = "";
async function lgPage() {
  if (!LG) LG = await j("data/legislation.json" + (REL.cur ? "?r=" + encodeURIComponent(REL.cur.release_id) : "")).catch(() => ({ bills: [], jurisdictions: [] }));
  const cats = LG.categories || {}, stages = LG.stages || {};
  $("#lgstat").innerHTML = (LG.jurisdictions || []).map(jx => `${esc(jx.name)}: ${jx.bills} tracked ${jx.bills === 1 ? "bill" : "bills"} · source <a class="up" href="${safe(jx.source_url || "https://www.parl.ca/legisinfo/")}" target="_blank" rel="noopener noreferrer">${esc(jx.source)}</a>${jx.ok ? "" : ` · <span class="err">last update failed; showing the previous copy</span>`}`).join("<br>") + (LG.fetched ? ` · checked ${esc(LG.fetched.replace("T", " "))} UTC` : "") || "No legislation data yet.";
  $("#lgcat").innerHTML = `<option value="">All subjects</option>` + Object.entries(cats).map(([k, v]) => `<option value="${esc(k)}" ${k === lgc ? "selected" : ""}>${esc(v)}</option>`).join("");
  $("#lgstage").innerHTML = `<option value="">All stages</option>` + Object.entries(stages).map(([k, v]) => `<option value="${esc(k)}" ${k === lgs ? "selected" : ""}>${esc(v)}</option>`).join("");
  if (LGQ != null) { lgq = LGQ; LGQ = null }          // from a shared link, #/legislation/<search>
  $("#lgq").value = lgq;
  $("#lgcat").onchange = e => { lgc = e.target.value; lgPage() }; $("#lgstage").onchange = e => { lgs = e.target.value; lgPage() }; let lt; $("#lgq").oninput = e => { lgq = e.target.value; draw2(); clearTimeout(lt); lt = setTimeout(() => { if (/^#\/legislation(\/|$)/.test(location.hash)) history.replaceState(null, "", "#/legislation" + (lgq.trim() ? "/" + encodeURIComponent(lgq.trim()) : "")) }, 400) };
  draw2();
  function draw2() {
    // search terms: free text, plus stage: (e.g. enacted, committee), in: (legislature name or code, e.g. in:ontario, in:NS), after:/before: (latest step)
    const f = { text: [] };
    for (const tok of lgq.toLowerCase().match(/\w+:"[^"]+"|\S+/g) || []) { const m = tok.match(/^(stage|in|jurisdiction|after|before):(.+)$/); if (m) f[m[1] === "jurisdiction" ? "in" : m[1]] = m[2].replace(/^"|"$/g, ""); else f.text.push(tok) }
    const jn = b => (BJ[b.jurisdiction] || b.jurisdiction).toLowerCase(), stg = b => (b.stage + " " + (stages[b.stage] || "")).toLowerCase();
    const rows = (LG.bills || []).filter(b => (!lgc || b.categories.includes(lgc)) && (!lgs || b.stage === lgs)
      && f.text.every(t => (b.number + " " + b.title + " " + b.long_title).toLowerCase().includes(t))
      && (!f.stage || stg(b).includes(f.stage.replace(/ /g, "_")) || stg(b).includes(f.stage))
      && (!f.in || jn(b).startsWith(f.in) || b.jurisdiction.toLowerCase() === f.in || b.jurisdiction.toLowerCase() === "ca-" + f.in)
      && (!f.after || (b.latest || "") >= f.after) && (!f.before || (b.latest || "") <= f.before));
    const cnt = {}; (LG.bills || []).forEach(b => cnt[b.stage] = (cnt[b.stage] || 0) + 1);
    $("#lgsum").innerHTML = Object.entries(stages).filter(([k]) => cnt[k]).map(([k, v]) => `<span class="tag">${esc(v.split(" (")[0])}: ${cnt[k]}</span>`).join(" ");
    $("#lgt").innerHTML = `<caption class="sr">Tracked bills</caption><tr><th scope="col">Bill</th><th scope="col">Title</th><th scope="col">Stage</th><th scope="col">Subjects</th><th scope="col">Introduced</th><th scope="col">Latest step</th></tr>` +
      (rows.map(b => `<tr><td><a class="up" href="${safe(b.url)}" target="_blank" rel="noopener noreferrer">${esc(b.number)}</a><br><span class="meta">${esc(b.session)}</span></td><td>${esc(b.title)}${b.title !== b.long_title ? `<br><span class="meta">${esc(b.long_title.slice(0, 160))}</span>` : ""}<br><span class="meta">${esc(BJ[b.jurisdiction] || b.jurisdiction)}${b.type ? " · " + esc(b.type) : ""}${b.sponsor ? " · sponsor " + esc(b.sponsor) : ""}</span>${(b.procedure || []).length ? `<br><span class="meta">Procedural record: ${b.procedure.map(esc).join(", ")}</span>` : ""}${b.days_to_assent != null ? `<br><span class="meta">First reading to Royal Assent: ${b.days_to_assent} day${b.days_to_assent === 1 ? "" : "s"}</span>` : ""}${b.in_force ? `<br><span class="meta">Comes into force: ${esc(b.in_force)}</span>` : ""}${b.chapter ? `<br><span class="meta">Statute: ${esc(b.chapter)} (coming into force not tracked)</span>` : ""}${(b.events || []).length ? `<details><summary class="meta">Steps (${b.events.length})</summary><ul class="meta">${b.events.slice().reverse().map(x => `<li>${esc(x.date)}: ${esc(x.stage)} · ${x.record ? `<a class="up" href="${safe(x.record)}" target="_blank" rel="noopener noreferrer">${esc(x.event)}</a>` : esc(x.event)}${x.outcome ? " (" + esc(x.outcome) + ")" : ""}${x.committee && x.committee !== "-" ? " · " + esc(x.committee) : ""}</li>`).join("")}</ul></details>` : ""}</td><td><b>${esc((stages[b.stage] || b.stage).split(" (")[0])}</b><br><span class="meta">${esc(b.status || "")}</span></td><td>${b.categories.map(c => `<span class="tag">${esc(cats[c] || c)}</span>`).join(" ")}</td><td>${esc(b.dates.introduced || "")}</td><td>${esc(b.latest || "")}</td></tr>`).join("") || `<tr><td colspan="6" class="meta">No bills match.</td></tr>`);
  }
}

/* ---------- profile review queue: drafts are published only after the owner's approval on GitHub ---------- */
async function revPage() {
  const r = await j("data/review_candidates.json" + (REL.cur ? "?r=" + encodeURIComponent(REL.cur.release_id) : "")).catch(() => ({ candidates: [] }));
  const repo = (D.site && D.site.repo_url) || "";
  $("#revlist").innerHTML = (r.candidates || []).map(c => {
    const body = `I have checked the sources below and confirm this is an organisation (not a private person) and that the profile is supported by them.\n\nChecklist:\n- [x] Sources are reliable and describe the organisation's public conduct\n- [x] No private details\n- [x] Ideology tags (if any) are descriptive and supported by the sources\n\nEdit the JSON if needed (summary, aliases, ideology tags, claims with sources), then submit. A workflow validates it and publishes it.\n\n\`\`\`json\n${JSON.stringify(c.draft, null, 2)}\n\`\`\`\n\nHeadlines:\n${c.headlines.map(h => "- " + h.title + " (" + h.url + ")").join("\n")}`;
    const href = /^https:\/\/github\.com\//.test(repo) ? `${repo}/issues/new?labels=profile-approval&title=${encodeURIComponent("Approve profile: " + c.name + " (" + c.iso3 + ")")}&body=${encodeURIComponent(body)}` : "";
    return `<div class="story"><span class="tag">${esc(c.draft.type)}</span> <span class="meta">${esc(c.country)} · ${c.n_events} reports from ${c.n_domains} outlets in 14 days</span><h4>${esc(c.name)}</h4>
      <ul>${c.headlines.map(h => `<li class="hl"><a href="${safe(h.url)}" target="_blank" rel="noopener noreferrer">${esc(h.title)}</a> <span class="meta">${esc(h.source)}</span></li>`).join("")}</ul>
      ${href ? `<a class="up" href="${esc(href)}" target="_blank" rel="noopener noreferrer">Review and approve on GitHub (owner only)</a>` : ""}</div>`;
  }).join("") || `<p class="meta">No organisations are waiting for review. Candidates appear when a name recurs in 3+ reports from 2+ outlets within 14 days.</p>`;
}

/* ---------- transparency dashboard (directive 13.9) ---------- */
async function trPage() {
  const el = $("#trbody"); if (!el) return;
  const pct = (a, b) => b ? Math.round(100 * a / b) + "%" : "n/a", H = D.health || {}, M = H.measures || {}, A = D.about || {}, meta = D.meta || {}, cnt = meta.counts || {};
  const cs = Object.entries(D.c), regs = await regP();
  // reporting by region and silent high-risk countries (coverage, not risk)
  const byReg = {};
  for (const [id, c] of cs) { const r = (regs.countries[id] || ["Other"])[0]; const x = byReg[r] = byReg[r] || { n: 0, ev: 0, silent: 0, silentHigh: 0 }; x.n++; x.ev += c.events30 || 0; if (!c.events30) { x.silent++; if (c.score >= 65) x.silentHigh++ } }
  const regRows = Object.entries(byReg).sort((a, b) => b[1].ev - a[1].ev).map(([r, x]) => `<tr><th scope="row">${esc(r)}</th><td>${x.n}</td><td>${x.ev}</td><td>${x.silent}</td><td>${x.silentHigh}</td></tr>`).join("");
  const top = cs.slice().sort((a, b) => (b[1].events30 || 0) - (a[1].events30 || 0)), totEv = cs.reduce((a, [, c]) => a + (c.events30 || 0), 0);
  const share5 = top.slice(0, 5).reduce((a, [, c]) => a + (c.events30 || 0), 0);
  // languages and classification basis of the published stories
  const L = D.lang && D.lang.gate || {}, langRows = Object.entries(L).sort((a, b) => b[1].kept - a[1].kept).map(([k, g]) => `<tr><th scope="row">${esc(k)}</th><td>${g.kept}</td><td>${g.corroborated}</td><td>${g.net_rate == null ? (g.control && g.control.state === "incomplete" ? "control incomplete" : "n/a") : Math.round(g.net_rate * 100) + "%"}</td></tr>`).join("");
  const ev = D.ev || [], basis = {}, evs = {};
  ev.forEach(e => { basis[e.basis || "rules"] = (basis[e.basis || "rules"] || 0) + 1; evs[e.evidence || "?"] = (evs[e.evidence || "?"] || 0) + 1 });
  const g = (D.cov && D.cov.global) || {}, geo = (D.cov && D.cov.geo_agreement) || null;
  // run history: collection volume and feeds answering, so coverage changes can be told apart from political change
  const hist = (H.history || []).filter(h => h.raw_items != null);
  const line = (vals, color, label) => { if (vals.length < 2) return `<span class="meta">not enough runs yet</span>`; const mx = Math.max(...vals, 1), w = 320, h = 60;
    const pts = vals.map((v, i) => `${(i / (vals.length - 1) * w).toFixed(1)},${(h - v / mx * (h - 4) - 2).toFixed(1)}`).join(" ");
    return `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${esc(label)}: from ${vals[0]} to ${vals[vals.length - 1]} over ${vals.length} runs"><polyline points="${pts}" fill="none" stroke="${color}" stroke-width="2"/></svg>` };
  el.innerHTML = `
  <h3>Latest release</h3><p>Release <b>${esc(REL.cur ? REL.cur.release_id : "unknown")}</b>, generated ${esc(D.gen ? new Date(D.gen * 1000).toISOString().slice(0, 16).replace("T", " ") + " UTC" : "n/a")} (${D.gen ? esc(ago(D.gen)) : "n/a"}).
    ${REL.cur && REL.cur.validation ? `Manifest ${esc(REL.cur.validation.status)}; ${Object.keys(REL.cur.datasets || {}).length} datasets, each checked against its SHA-256 in this browser before display.` : ""}
    Application ${esc(A.application_version || "n/a")}${A.commit ? `, commit <code>${esc(A.commit.slice(0, 12))}</code>` : ""}; methodology ${esc((REL.cur || {}).methodology_version || "n/a")} (fingerprint ${esc((REL.cur || {}).methodology_fingerprint || "n/a")}); classifier ${esc((REL.cur || {}).classifier_version || "n/a")}; geography ${esc((REL.cur || {}).geography_version || "n/a")}; sources ${esc((REL.cur || {}).source_config_version || "n/a")}.</p>
  <h3>Publication health</h3><p><b>${esc(H.state ? H.state[0] + H.state.slice(1).toLowerCase() : "not reported")}</b>${(H.reasons || []).length ? ": " + esc(H.reasons.join("; ")) : ""}. Feeds answering ${M.feeds ? `${M.feeds.answered} of ${M.feeds.normally_responsive} normally responsive (${M.feeds.configured} configured)` : "n/a"}; GDELT ${esc(M.gdelt || "n/a")}.</p>
  <div class="trcharts"><div><span class="meta">Items collected per run</span>${line(hist.map(h => h.raw_items), "#5ea9c9", "Items collected per run")}</div><div><span class="meta">Feeds answering per run</span>${line(hist.map(h => h.answered || 0), "#e39a3b", "Feeds answering per run")}</div></div>
  <h3>Reporting by region, 30 days</h3><p class="meta">Countries, reported developments, countries with none, and of those, countries with a high structural score (65 or more). The five most-reported countries account for ${pct(share5, totEv)} of all developments.</p>
  <table class="tbl"><thead><tr><th scope="col">Region</th><th scope="col">Countries</th><th scope="col">Developments</th><th scope="col">With none</th><th scope="col">High-risk with none</th></tr></thead><tbody>${regRows}</tbody></table>
  <h3>Languages</h3><table class="tbl"><thead><tr><th scope="col">Language</th><th scope="col">Kept stories</th><th scope="col">Corroborated in another language</th><th scope="col">Net corroboration</th></tr></thead><tbody>${langRows || `<tr><td colspan="4" class="meta">No non-English stories yet.</td></tr>`}</tbody></table>
  <p class="meta">Scored languages: ${esc(((D.lang || {}).scored || ["en"]).join(", "))}. Collected: ${esc((A.collection_languages || []).join(", "))}.</p>
  <h3>Classification and evidence, published stories</h3><p>${ev.length} stories: ${Object.entries(basis).map(([k, n]) => `${n} classified by ${esc(k)}`).join(", ")}; ${Object.entries(evs).map(([k, n]) => `${n} ${esc((typeof EVS !== "undefined" && EVS[k]) || k).toLowerCase()}`).join(", ")}.
    The AI pass judged ${cnt.nli_judged ?? "n/a"} headlines in the last run and kept ${cnt.nli_kept ?? "n/a"}. Syndicated share of articles: ${cnt.syndicated_share != null ? Math.round(cnt.syndicated_share * 100) + "%" : "n/a"}. Headlines resolved to a country: ${cnt.headlines_resolved_share != null ? Math.round(cnt.headlines_resolved_share * 100) + "%" : "n/a"}.
    Accuracy figures come from AI-labelled test sets, never from human labels (see Method).</p>
  <h3>Corrections and history</h3><p>${((D.corr || {}).corrections || []).length} corrections logged. Observed ${A.observation_period ? `${A.observation_period.archived_days} archived days (${esc(A.observation_period.first_day || "")} to ${esc(A.observation_period.last_day || "")}); live collection since ${esc(A.observation_period.live_collection_since || "")}` : "n/a"}. Changes over 7 days need 7 archived days, over 30 days 30, over 12 weeks 84; until then they are shown as unavailable.</p>
  <h3>Network and legislatures</h3><p>${A.network ? `${A.network.blocs} blocs; ${A.network.firms} registered firms published; ${A.network.firms_held_for_review} registrations held for lack of organisational evidence.` : ""} ${A.legislatures_monitored ?? ""} legislatures monitored. Municipal coverage: ${esc(A.municipal_coverage || "none")}.</p>${A.office_holders ? `<p>Office-holders recognised in headlines (to tell which government acts): ${A.office_holders.count}, from ${esc(A.office_holders.source)}, refreshed daily (<a href="data/leaders.json">list</a>; ${esc(A.office_holders.status || "")}).</p>` : ""}
  <p class="meta">Known limitations: <a class="up" href="https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/blob/main/docs/KNOWN_LIMITATIONS.md" target="_blank" rel="noopener noreferrer">KNOWN_LIMITATIONS.md</a>. Every figure here comes from the release's own files (about.json, health.json, meta.json, coverage.json, languages.json).</p>`;
}

/* ---------- primary-source document library (directive 6.3) ---------- */
let DOCS = null;
const DSTAGE = { introduced: "Introduced", second_reading: "Second reading", committee: "Committee", third_reading: "Third reading", passed: "Passed",
  enacted: "Enacted", in_force: "In force", defeated: "Defeated", not_proceeded: "Withdrawn or not proceeded", died: "Died on the order paper", agenda: "On a municipal agenda" };
async function docPage() {
  const el = $("#docbody"); if (!el) return;
  if (!DOCS) DOCS = await j("data/documents.json" + (REL.cur ? "?r=" + encodeURIComponent(REL.cur.release_id) : "")).catch(() => null);
  if (!DOCS) { el.innerHTML = `<p class="meta">The library could not be loaded. Try again when online.</p>`; return }
  const types = [...new Set(DOCS.documents.map(d => d.type))], jur = [...new Set(DOCS.documents.map(d => d.publisher))].sort();
  el.innerHTML = `<div class="filters"><label for="docq" class="sr">Search documents</label><input id="docq" class="sel" type="search" placeholder="Search titles and publishers" style="min-width:260px">
    <label>Type <select id="doct" class="sel"><option value="">All</option>${types.map(t => `<option>${esc(t)}</option>`).join("")}</select></label>
    <label>Publisher <select id="docp" class="sel"><option value="">All</option>${jur.map(t => `<option>${esc(t)}</option>`).join("")}</select></label>
    <label><input type="checkbox" id="docu"> Unavailable links only</label></div><p class="meta" id="doccount" role="status"></p><div id="doclist"></div>`;
  const draw = () => {
    const q = $("#docq").value.trim().toLowerCase(), t = $("#doct").value, p = $("#docp").value, u = $("#docu").checked;
    const rows = DOCS.documents.filter(d => (!q || (d.title + " " + d.publisher).toLowerCase().includes(q)) && (!t || d.type === t) && (!p || d.publisher === p) && (!u || /^unavailable/.test(d.availability)));
    $("#doccount").textContent = `${rows.length} of ${DOCS.count} documents`;
    $("#doclist").innerHTML = rows.slice(0, 300).map(d => `<div class="story doc"><span class="tag">${esc(d.type)}</span> <span class="meta">${esc(d.publisher)}${d.date ? " · " + esc(d.date) : ""}</span>
      <h4><a href="${safe(d.url)}" target="_blank" rel="noopener noreferrer">${esc(d.title)}</a></h4>
      <p class="meta">${d.stage ? `Stage: ${esc(DSTAGE[d.stage] || d.stage)}${d.status ? " (" + esc(d.status) + ")" : ""}. ` : ""}${d.history && d.history.length > 1 ? `History: ${d.history.map(([day, st]) => `${esc(day)} ${esc(DSTAGE[st] || st || "")}`).join(" → ")}. ` : ""}${d.event ? `<a class="up" href="#/ev/${encodeURIComponent(d.event)}">The reported development</a>. ` : ""}
      Link ${esc(d.availability)}${d.last_verified ? " (checked " + esc(d.last_verified) + ")" : ""}. First listed ${esc(d.first_seen)}. Identifier <code>${esc(d.id)}</code>.</p></div>`).join("")
      + (rows.length > 300 ? `<p class="meta">Showing the first 300; refine the search to see the rest.</p>` : "");
  };
  ["#docq", "#doct", "#docp", "#docu"].forEach(s => $(s).addEventListener(s === "#docq" ? "input" : "change", draw)); draw();
}
