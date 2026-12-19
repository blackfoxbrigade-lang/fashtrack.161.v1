/* World Wide Authoritarianism Monitor: front end. Reads data/*.json and imagery/ produced by the pipeline.
   The app does not depend on the 3D globe: data, routing, panels, rankings, news and downloads start first, and the
   map is drawn by whichever renderer works on this device (3D globe, 2D map or an accessible table). */
const COMP = { violence: "Political violence", press: "Press freedom", courts: "Courts and law", elections: "Elections", minorities: "Minority rights" };
const TYPE = { violence: "Violence", press: "Media", courts: "Courts", elections: "Elections", minorities: "Minorities", context: "Context" };
const XTAG = { surveillance: "Surveillance", assembly: "Assembly", labour: "Labour rights", emergency_powers: "Emergency powers", academic: "Academic freedom", civil_society: "Civil society", judicial_independence: "Judicial independence", information_control: "Censorship", security_forces: "Police and military", institutional_capture: "Institutional capture" };
const KIND = { city: "City", province: "Province or state", group: "Group", party: "Party", agency: "Agency", person: "Public figure" };
const $ = q => document.querySelector(q), $$ = q => document.querySelectorAll(q);
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const safe = u => /^https?:\/\//i.test(u) ? esc(u) : "#";
const col = s => s < 25 ? "#6fb3a0" : s < 45 ? "#c9b43f" : s < 65 ? "#e39a3b" : s < 82 ? "#d9534f" : "#a3195b";
const lab = s => s < 25 ? "Low" : s < 45 ? "Guarded" : s < 65 ? "Elevated" : s < 82 ? "High" : "Severe";
const ago = t => { const m = Math.max(0, Math.round((Date.now() / 1000 - t) / 60)); return m < 60 ? m + " min ago" : m < 1440 ? Math.round(m / 60) + " h ago" : Math.round(m / 1440) + " d ago" };
const j = u => fetch(u, { cache: "no-cache" }).then(r => { if (!r.ok) throw new Error(u); return r.json() });
const txt = u => fetch(u, { cache: "no-cache" }).then(r => { if (!r.ok) throw new Error(u + " " + r.status); return r.text() });
// text on risk colours: dark ink on the light colours, white on the dark ones (WCAG AA contrast)
const pillBg = s => s < 65 ? col(s) : s < 82 ? "#b8322d" : "#a3195b", pillFg = s => s < 65 ? "#14232b" : "#fff";
const pill = (s, small) => `<span class="pill${small ? " sm" : ""}" style="background:${pillBg(s)};color:${pillFg(s)}">${s} ${lab(s)}</span>`;
const num = s => `<b class="sb" style="border-color:${col(s)}">${s}</b>`;
const RM = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
const E = window.__early || { files: {} };

let D = { c: {}, ev: [], pl: [], ent: [], meta: null, img: null, gen: null, site: {}, corr: null, cov: null }, LAND = [], NAME = {}, CEN = {}, PL = {}, ENT = {};
const S = { co: true, cp: true, cn: true, cb: true, cl: true, ct: true };
const PREF = (() => { try { return Object.assign({ mode: "auto", light: false }, JSON.parse(localStorage.getItem("wwam.prefs") || "{}")) } catch (e) { return { mode: "auto", light: false } } })();
const savePref = () => { try { localStorage.setItem("wwam.prefs", JSON.stringify(PREF)) } catch (e) { } };
/* ---------- map overlays: what colours the countries (every state has a text label in the legend and tooltips) ---------- */
const SEQ = ["#d4e9f1", "#9fcde0", "#5ea9c9", "#2f7fa8", "#0f4f73"], GRN = ["#dcefe5", "#a9d8bf", "#6fbf97", "#3a9a6e", "#1c6b48"];
const seq = (v, max, pal) => pal[Math.min(4, Math.floor(Math.max(0, v) / max * 5 - 1e-9))];
const NOBASE = "#6b5a86";
const OVL = {
  score: { label: "Overall risk", legend: () => [["Low", "#6fb3a0"], ["Guarded", "#c9b43f"], ["Elevated", "#e39a3b"], ["High", "#d9534f"], ["Severe", "#a3195b"]], fill: c => col(c.score), text: c => c.score + " (" + lab(c.score) + ")" },
  baseline: { label: "Structural risk (expert baseline)", legend: () => [["Low", "#6fb3a0"], ["Guarded", "#c9b43f"], ["Elevated", "#e39a3b"], ["High", "#d9534f"], ["Severe", "#a3195b"], ["No expert baseline", NOBASE]], fill: c => c.has_baseline ? col(c.baseline) : NOBASE, text: c => c.has_baseline ? "baseline " + c.baseline : "no expert baseline" },
  events: { label: "Recent event pressure (points added, 0 to 25)", legend: () => [["0–5", SEQ[0]], ["5–10", SEQ[1]], ["10–15", SEQ[2]], ["15–20", SEQ[3]], ["20–25", SEQ[4]]], fill: c => seq(c.adjustment, 25, SEQ), text: c => "+" + c.adjustment + " from recent events" },
  ...Object.fromEntries(Object.keys(COMP).map(k => [k, { label: COMP[k], legend: () => [["Low", "#6fb3a0"], ["Guarded", "#c9b43f"], ["Elevated", "#e39a3b"], ["High", "#d9534f"], ["Severe", "#a3195b"]], fill: c => col(c.components[k]), text: c => COMP[k] + " " + c.components[k] }])),
  coverage: { label: "Reporting coverage (how much reporting reaches WWAM)", legend: () => [["High", "#4f8fb0"], ["Medium", "#8fb3c4"], ["Low", "#c9a46b"], ["None", "#7a5a3a"]],
    fill: (c, id) => ({ high: "#4f8fb0", medium: "#8fb3c4", low: "#c9a46b", none: "#7a5a3a" })[((D.cov && D.cov.countries[id]) || {}).confidence || "none"], text: (c, id) => "coverage " + (((D.cov && D.cov.countries[id]) || {}).confidence || "none") },
  recovery: { label: "Recovery signals, 30 days (implemented)", legend: () => [["0", "#3a4a52"], ["1", GRN[1]], ["2", GRN[2]], ["3", GRN[3]], ["4+", GRN[4]]], fill: c => { const n = (c.recovery || {}).implemented || 0; return n ? GRN[Math.min(4, n)] : "#3a4a52" }, text: c => ((c.recovery || {}).implemented || 0) + " recovery signals" },
};
const ov = () => OVL[PREF.overlay] || OVL.score;
const fillFor = id => { const c = D.c[id]; return c ? ov().fill(c, id) : null };
const ovText = id => { const c = D.c[id]; return c ? ov().text(c, id) : "no score (no expert baseline and not enough independent reporting)" };
function legend() { $("#legend").innerHTML = `<span class="lt">${esc(ov().label)}</span>` + ov().legend().map(x => `<span><i style="background:${x[1]}"></i>${esc(x[0])}</span>`).join("") + `<span><i style="background:#28404b;border:1px dashed #8fa5af"></i>No score</span>` }
legend();

/* ---------- trends: only over windows the history actually covers ---------- */
const WIN = [["84d", "12 weeks"], ["30d", "30 days"], ["7d", "7 days"]];
function chg(c) { const ch = (c && c.changes) || {}; for (const [k, l] of WIN) if (ch[k] != null) return { v: ch[k], k, l }; return null }
const sign = v => (v > 0 ? "+" : v < 0 ? "−" : "±") + Math.abs(v);
const chgTxt = c => { const x = chg(c); return x ? sign(x.v) + " in " + x.l : "" };
const histTxt = c => { const h = c.history || {}; if (!h.first) return "Trend builds as the monitor runs"; const d7 = new Date(Date.parse(h.first) + 7 * 864e5).toISOString().slice(0, 10); return `Observed since ${h.first} (${h.observations} day${h.observations === 1 ? "" : "s"}). The first comparison, over 7 days, is possible from ${d7}.` };
const spark = (v, c, label) => {
  if (!v || v.filter(x => x != null).length < 2) return "";        // one observation is not a trend
  const n = v.length, step = 118 / Math.max(1, n - 1), y = x => (30 - x * .28).toFixed(1);
  let segs = [], cur = [];
  v.forEach((x, k) => { if (x == null) { if (cur.length) segs.push(cur); cur = [] } else cur.push(`${(1 + k * step).toFixed(1)},${y(x)}`) });
  if (cur.length) segs.push(cur);
  const seen = v.filter(x => x != null).length;
  return `<svg viewBox="0 0 120 32" width="100%" height="34" role="img" aria-label="${esc(label || "Weekly score")}: ${seen} of ${n} weekly observations available">${segs.map(s => s.length > 1 ? `<polyline fill="none" stroke="${c}" stroke-width="2" points="${s.join(" ")}"/>` : `<circle cx="${s[0].split(",")[0]}" cy="${s[0].split(",")[1]}" r="2.2" fill="${c}"/>`).join("")}</svg>`;
};
const toast = m => { const t = $("#toast"); t.textContent = m; t.style.display = "block"; clearTimeout(toast.t); toast.t = setTimeout(() => t.style.display = "none", 6000) };
const scored = () => Object.entries(D.c).map(([id, c]) => ({ id, ...c }));
const cname = id => (D.c[id] && D.c[id].name) || NAME[id] || id;
const evHtml = (list, n) => list.slice(0, n || 40).map(e => `<div class="ev"><span class="tag">${esc(TYPE[e.type] || e.type)}</span> <span class="src">${ago(e.ts)} · ${esc(e.source)}${e.n_src > 1 ? " · " + e.n_src + " outlets" : ""}${e.evidence ? ` · <a class="up" href="#/ev/${esc(e.id)}">evidence</a>` : ""}</span><br><span class="hl"><a href="${safe(e.url)}" target="_blank" rel="noopener noreferrer">${esc(e.title)}</a></span></div>`).join("") || `<div class="ev meta">No recent stories.</div>`;
const watchHtml = w => w && w.length ? `<ul>${w.map(x => `<li class="hl"><a href="${safe(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a></li>`).join("")}</ul>` : `<p class="meta">No notable recent reports.</p>`;
const issueUrl = () => { const s = D.site || {}; return /^https?:\/\//.test(s.repo_url || "") ? s.repo_url + "/issues/new/choose" : "" };
const privateChannel = () => { const s = D.site || {}; if (/^https?:\/\//.test(s.corrections_form_url || "")) return { href: s.corrections_form_url, label: "private correction form" }; if (/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(s.corrections_email || "")) return { href: "mailto:" + s.corrections_email, label: s.corrections_email }; return null };
const corrLink = () => issueUrl() ? `<a class="up" href="${esc(issueUrl())}" target="_blank" rel="noopener noreferrer">Report a correction</a>` : privateChannel() ? `<a class="up" href="${esc(privateChannel().href)}">Report a correction</a>` : `<a class="up" href="#/corrections">Corrections</a>`;
const shareBtn = () => `<button class="share" type="button" id="share">Copy link</button>`;

/* ---------- activity and social charts (plain SVG, no library) ---------- */
const TCOL = { violence: "#d9534f", press: "#5db6d6", courts: "#c9b43f", elections: "#e39a3b", minorities: "#a36bd6", context: "#8fa5af" };
function activityChart(filter) {
  const a = D.act; if (!a || !a.days) return "";
  const types = Object.keys(a.by_type).filter(t => !filter || t === filter), n = a.days.length;
  const tot = a.days.map((_, i) => types.reduce((s, t) => s + a.by_type[t][i], 0)), mx = Math.max(1, ...tot), sum = tot.reduce((x, y) => x + y, 0);
  if (!sum) return "";
  const W = 300, Hh = 64, bw = W / n;
  let bars = "";
  a.days.forEach((d, i) => { let y = Hh; types.forEach(t => { const v = a.by_type[t][i]; if (!v) return; const h = v / mx * (Hh - 4); y -= h; bars += `<rect x="${(i * bw + .5).toFixed(1)}" y="${y.toFixed(1)}" width="${(bw - 1).toFixed(1)}" height="${h.toFixed(1)}" fill="${TCOL[t] || "#8fa5af"}"><title>${d}: ${v} ${esc(TYPE[t] || t)}</title></rect>` }) });
  const legend = types.filter(t => a.by_type[t].some(Boolean)).map(t => `<span><i style="background:${TCOL[t] || "#8fa5af"}"></i>${esc(TYPE[t] || t)}</span>`).join("");
  return `<svg viewBox="0 0 ${W} ${Hh + 14}" width="100%" role="img" aria-label="Classified stories per day, last 30 days: ${sum} in total">${bars}<text x="0" y="${Hh + 12}" font-size="7" fill="currentColor" opacity=".6">${a.days[0].slice(5)}</text><text x="${W}" y="${Hh + 12}" font-size="7" fill="currentColor" opacity=".6" text-anchor="end">${a.days[n - 1].slice(5)}</text></svg><div class="mini-legend">${legend}</div><div class="meta">${sum} stories in 30 days. The monitor started collecting on 18 December 2026, so earlier days are empty, not quiet.</div>`;
}
const SOC = { far_right: "Far right", far_left: "Far left", fascism: "Fascism", christian_nationalism: "Christian nationalism", populism: "Populism", techno_authoritarianism: "Techno-authoritarianism", press_freedom: "Press freedom", election_integrity: "Election integrity" };
function socialBlock() {
  const so = D.soc; if (!so || !so.series) return "";
  const rows = Object.entries(so.series).map(([k, v]) => ({ k, v, last: v[v.length - 1][1] })).sort((a, b) => b.last - a.last);
  const mx = Math.max(.01, ...rows.flatMap(r => r.v.map(p => p[1])));
  const sp = v => v.length < 2 ? "" : `<svg viewBox="0 0 80 20" width="80" height="20" aria-hidden="true"><polyline fill="none" stroke="var(--acc)" stroke-width="1.5" points="${v.map((p, i) => `${(i / (v.length - 1) * 78 + 1).toFixed(1)},${(19 - p[1] / mx * 17).toFixed(1)}`).join(" ")}"/></svg>`;
  return `<h3>Online conversation</h3><div class="meta">Mentions per 1,000 public Bluesky posts, sampled each run (${so.samples} sample${so.samples === 1 ? "" : "s"}, ${so.posts_total.toLocaleString()} posts). Counts only: no posts or accounts are stored. A rough signal from one platform, not public opinion, and never used in any score.</div>
  ${rows.map(r => `<div class="srow"><span>${esc(SOC[r.k] || r.k)}</span>${sp(r.v)}<b>${r.last.toFixed(1)}</b></div>`).join("")}`;
}

/* ---------- routing: every view and panel has a shareable hash URL ---------- */
const VIEWS = { map: "map", briefing: "briefing", rankings: "rank", news: "news", data: "data", method: "method", corrections: "corrections", compare: "compare", legislation: "legislation", review: "review" };
function go(v) { $$("nav a").forEach(x => { const on = x.dataset.v === v; x.classList.toggle("on", on); on ? x.setAttribute("aria-current", "page") : x.removeAttribute("aria-current") }); $$(".view").forEach(x => x.hidden = x.id !== v); if (v === "map") fit(); if (v === "rank") rk(); if (v === "news") stories(); if (v === "data") dataPage(); if (v === "corrections") corrPage(); if (v === "compare") cmpPage(); if (v === "legislation") lgPage(); if (v === "review") revPage(); if (v === "briefing") brPage() }
function route() {
  const [a, ...r] = (location.hash.replace(/^#\/?/, "") || "map").split("/"), b = decodeURIComponent(r.join("/"));
  if (a === "c" && (NAME[b] || D.c[b])) return openCountry(b, r[1] ? decodeURIComponent(r[1]) : null);
  if (a === "p") { const c3 = /^[A-Z]{3}$/.test(r[0] || "") && r.length > 1 ? r[0] : null, id = decodeURIComponent(c3 ? r.slice(1).join("/") : r.join("/")); return openPlace(id, c3) }
  if (a === "e" && ENT[b]) return openEntity(b);
  if (a === "ev" && r[0]) return /^\d{4}-\d{2}$/.test(r[0]) ? openEvent(r[1], r[0]) : openEvent(r[0]);
  if (a === "briefing") BRD = /^\d{4}-\d{2}-\d{2}$/.test(r[0] || "") ? r[0] : null;
  if (a === "compare" && r[0]) CMP = [...new Set(decodeURIComponent(r[0]).split(",").filter(c => /^[A-Z]{3}$/.test(c)))].slice(0, 5);
  if (VIEWS[a] && a !== "map") return go(VIEWS[a]);
  go("map"); home(); view0();
}
window.addEventListener("hashchange", route);
document.addEventListener("click", e => { const q = e.target.closest("a[data-q]"); if (q) { nq = q.dataset.q } });
document.addEventListener("click", e => { const b = e.target.closest("button.star"); if (!b) return; const id = b.dataset.w, w = new Set(PREF.watch || []); w.has(id) ? w.delete(id) : w.add(id); PREF.watch = [...w].slice(0, 30); savePref(); b.setAttribute("aria-pressed", String(w.has(id))); b.textContent = w.has(id) ? "★ Watching" : "☆ Watch" });
document.addEventListener("click", e => { const s = e.target.closest("#share"); if (s) { const done = () => { s.textContent = "Copied" }; navigator.clipboard ? navigator.clipboard.writeText(location.href).then(done, () => toast(location.href)) : toast(location.href) } });

/* ---------- panel ---------- */
function home() {
  const sc = scored().sort((a, b) => b.score - a.score), day = Date.now() / 1000 - 86400;
  const risers = sc.filter(c => { const x = chg(c); return x && x.v >= 3 }).sort((a, b) => chg(b).v - chg(a).v).slice(0, 3);
  const anyTrend = sc.some(c => chg(c));
  $("#panel").innerHTML = `<div class="bc">World</div><h2>Global overview</h2><div class="lvl">${D.gen ? "Updated " + ago(D.gen) : "No data yet"}</div>
  <div class="tiles"><div class="tile"><b>${sc.length}</b><span>countries scored</span></div><div class="tile"><b>${D.ev.filter(e => e.ts > day).length}</b><span>stories, last 24 h</span></div><div class="tile"><b>${D.pl.length}</b><span>provinces and cities</span></div><div class="tile"><b>${D.ent.length}</b><span>reviewed profiles</span></div></div>
  ${risers.length ? `<h3>Rising</h3>${risers.map(c => `<a class="wl" href="#/c/${esc(c.id)}"><span><b>${esc(c.name)}</b><br><span class="meta chg">${chgTxt(c)}</span></span>${spark(c.trend, col(c.score))}${num(c.score)}</a>`).join("")}` : anyTrend ? "" : `<p class="meta">Score changes appear once a week of comparable daily observations exists.</p>`}
  ${sinceHtml()}
  ${(PREF.watch || []).filter(id => D.c[id]).length ? `<h3>Your watchlist <span class="meta">(stored only in this browser)</span></h3>${(PREF.watch || []).filter(id => D.c[id]).map(id => { const c = { id, ...D.c[id] }; return `<a class="wl" href="#/c/${esc(id)}"><span><b>${esc(c.name)}</b><br><span class="meta">${lab(c.score)}${chg(c) ? " · " + chgTxt(c) : ""}</span></span>${spark(c.trend, col(c.score))}${num(c.score)}</a>` }).join("")}` : ""}
  <h3>Highest risk</h3>${sc.slice(0, 8).map(c => `<a class="wl" href="#/c/${esc(c.id)}"><span><b>${esc(c.name)}</b><br><span class="meta">${lab(c.score)}${chg(c) ? " · " + chgTxt(c) : ""}</span></span>${spark(c.trend, col(c.score))}${num(c.score)}</a>`).join("") || `<p class="meta">No data yet. Run the update workflow, then reload (see README).</p>`}
  ${D.pl.length ? `<h3>Local hot spots</h3>${D.pl.slice(0, 5).map(p => `<a class="wl" href="${placeHref(p.id, p.iso3)}"><span><b>${esc(p.name)}</b><br><span class="meta">${esc(p.country)} · ${esc(KIND[p.kind])}</span></span><span></span>${num(p.pressure)}</a>`).join("")}` : ""}
  ${D.act ? `<h3>Activity, last 30 days</h3>${activityChart()}` : ""}
  ${socialBlock()}
  <h3>Latest stories</h3>${evHtml(D.ev, 5)}`;
  const so = $("#sinceok"); if (so) so.onclick = () => { SINCE_OK = true; saveVisit(true); home() };
}
function explainHtml(id, c) {
  const x = c.explain, by = D.meta && D.meta.baseline && D.meta.baseline.year;
  let h = `<h3>How this score is built</h3><div class="kv"><span>${c.has_baseline ? "Baseline (V-Dem " + esc(by) + ")" : "Baseline (no expert data: neutral prior)"}</span><b>${c.baseline}</b><span>Recent-event adjustment</span><b>${c.adjustment >= 0 ? "+" : ""}${c.adjustment}</b><span>Overall score</span><b>${c.score}</b></div>`;
  if (x && x.indicators) h += `<table class="xt"><caption class="sr">Indicator breakdown</caption><tr><th>Indicator</th><th>Baseline</th><th>Events</th><th>Event points</th><th>Score</th></tr>${Object.entries(x.indicators).map(([k, v]) => `<tr><td>${COMP[k]}</td><td>${v.baseline}</td><td>${v.events}</td><td>+${v.event_points}</td><td>${v.score}</td></tr>`).join("")}</table>`;
  if (x && x.reasons && x.reasons.length) h += `<h3>Why it changed since yesterday</h3><ul>${x.reasons.map(r => `<li>${esc(r)}</li>`).join("")}</ul>`;
  if (x && x.dimensions) { const dm = x.dimensions, L = { baseline_quality: "Baseline", reporting_coverage: "Reporting coverage (30 days)", source_diversity: "Source diversity", classification_basis: "Classification basis", geographic_basis: "Geographic basis", historical_completeness: "History", corroboration: "Corroboration" };
    h += `<h3>Evidence behind this score</h3><div class="kv">${Object.entries(L).map(([k, l]) => `<span>${l}</span><b>${esc(dm[k])}</b>`).join("")}</div><div class="meta">Each dimension is measured separately; they are not blended into one confidence figure. Data freshness: updated ${D.gen ? ago(D.gen) : "unknown"}.</div>` }
  if (x && x.limits && x.limits.length) h += `<div class="note">${x.limits.map(esc).join(" ")}</div>`;
  if (x) h += citeHtml(`${cname(id)}: country assessment`, location.href.split("#")[0] + "#/c/" + id + "/Explain", "c-" + id);
  if (x) h += `<div class="meta">Methodology ${esc(x.methodology_version)} · calculated ${esc(x.calculated)} · <a class="up" href="data/countries.json">machine-readable breakdown</a></div>`;
  return h;
}
let EXP = null;
async function expBlock(id, c) {
  if (!EXP) EXP = await j("data/experimental.json" + (REL.cur ? "?r=" + encodeURIComponent(REL.cur.release_id) : "")).catch(() => ({}));
  const m = EXP.countries && EXP.countries[id], el = $("#expx"); if (!m || !el) return;
  el.innerHTML = `<h3>Experimental: coverage-balanced estimate</h3><div class="kv"><span>Production event adjustment</span><b>+${m.A.points}</b><span>Source-balanced (duplicates and syndicated copies counted once)</span><b>+${m.C.points}</b><span>Change against this country's own history</span><b>${m.D.state === "insufficient_history" ? "needs 28 days of history" : esc(m.D.state) + (m.D.z != null ? " (z " + m.D.z + ")" : "")}</b></div><div class="meta">Shown for transparency while the models are compared on live data. Not used in the score. <a class="up" href="https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/blob/main/docs/COVERAGE_BIAS.md" target="_blank" rel="noopener noreferrer">Why</a></div>`;
}
function covHtml(id) {
  const v = D.cov && D.cov.countries && D.cov.countries[id];
  if (!v) return "";
  return `<h3>Coverage behind this score</h3><div class="kv"><span>Headlines collected (30 days)</span><b>${v.headlines}</b><span>Relevant stories</span><b>${v.relevant}</b><span>Outlets reporting</span><b>${v.outlets}</b><span>Largest single outlet share</span><b>${Math.round(v.top_outlet_share * 100)}%</b><span>Reporting coverage</span><b>${esc(v.confidence)}</b></div><div class="meta">${esc(v.note || "")} Few reports is not evidence that nothing happened.</div>`;
}
function openCountry(id, tab) {
  go("map"); if (CEN[id] && !QUIET) fly(CEN[id][1], CEN[id][0], .9, 900);
  if (FOCUS !== id) { FOCUS = id; loadCountryGeo(id).then(renderLayers) }
  tab = tab || "Overview"; const c = D.c[id], name = cname(id);
  if (!c) { $("#panel").innerHTML = `<div class="bc"><a href="#/map">World</a> › ${esc(name)}</div><h2>${esc(name)}</h2><div class="lvl">Country</div><p>No assessment yet. There is no expert baseline and not enough independent recent coverage for this country. Missing reports are not evidence of safety.</p>${covHtml(id)}`; return }
  const pls = D.pl.filter(p => p.iso3 === id), ents = D.ent.filter(e => e.iso3 === id), x = chg(c);
  const allCh = c.changes ? Object.entries({ "7d": "7 days", "30d": "30 days", "84d": "12 weeks", "365d": "1 year" }).map(([k, l]) => `${l}: ${c.changes[k] != null ? sign(c.changes[k]) + (c.change_basis && c.change_basis[k] === "english_only" ? " (English-only comparison: scored languages differ)" : "") : c.change_unavailable && c.change_unavailable[k] === "methodology_changed" ? "n/a (method changed)" : "n/a"}`).join(" · ") : "";
  let h = `<div class="bc"><a href="#/map">World</a> › ${esc(name)}</div>${shareBtn()}<h2>${esc(name)}</h2><div class="lvl">Country · updated ${D.gen ? ago(D.gen) : "recently"} · <button type="button" class="star" data-w="${esc(id)}" aria-pressed="${(PREF.watch || []).includes(id)}">${(PREF.watch || []).includes(id) ? "★ Watching" : "☆ Watch"}</button></div>
  <div class="score"><b>${c.score}</b><span class="pill" style="background:${pillBg(c.score)};color:${pillFg(c.score)}">${lab(c.score)}</span><div style="flex:1">${spark(c.trend, col(c.score), "Weekly score, last 12 weeks")}<div class="meta chg">${x ? (x.v > 0 ? "Up " : x.v < 0 ? "Down " : "Unchanged ") + (x.v ? Math.abs(x.v) + " points " : "") + "over " + x.l : histTxt(c)}</div></div></div>
  ${allCh ? `<div class="meta chg">Change ${allCh}</div>` : ""}
  <div class="meta">${c.events30} events from ${c.sources30} outlets in 30 days · <a class="up" href="#/c/${esc(id)}/Explain">evidence</a> · <a class="up" href="feeds/${esc(id)}.xml" title="Atom feed of this country's stories">Follow (Atom)</a> · <a class="up" href="#/compare/${esc(id)}">Compare</a></div>
  <div class="tabs" role="tablist">${[["Overview", ""], ["Explain", ""], ["Places", pls.length], ["Events", ""], ["Profiles", ents.length]].map(t => `<button role="tab" aria-selected="${t[0] === tab}" class="${t[0] === tab ? "on" : ""}" data-t="${t[0]}">${t[0]}${t[1] !== "" ? " (" + t[1] + ")" : ""}</button>`).join("")}</div>`;
  if (tab === "Overview") {
    h += Object.keys(COMP).map(k => `<div class="row"><span>${COMP[k]}</span><div class="trk" role="img" aria-label="${COMP[k]} ${c.components[k]} of 100"><i style="width:${c.components[k]}%;background:${col(c.components[k])}"></i></div><span>${c.components[k]}</span></div>`).join("");
    const xt = Object.entries(c.indicators_extra || {}).sort((a, b) => b[1] - a[1]), rec = c.recovery || {};
    if (xt.length) h += `<h3>Other indicators <span class="meta">(experimental, descriptive, not part of the score)</span></h3><div class="chips">${xt.map(([k, n]) => `<a class="tag" href="#/news" data-q="country:${esc(id)} indicator:${esc(k)}">${esc(XTAG[k] || k)} ${n}</a>`).join(" ")}</div>`;
    if (rec.implemented || rec.announced) h += `<h3>Recovery signals, 30 days</h3><div class="meta">${rec.implemented} implemented (for example prisoners freed, bans lifted or struck down)${rec.announced ? `, ${rec.announced} announced but not yet carried out` : ""}. Shown separately: recovery never cancels out abuses in the score.</div>`;
    h += `<h3>Things to watch</h3>${watchHtml(c.watch)}`;
  } else if (tab === "Explain") { h += explainHtml(id, c) + covHtml(id) + `<div id="expx"></div>`; expBlock(id, c) }
  else if (tab === "Places") {
    h += `<div class="note">Local pressure counts reports tagged to a place only. There is no expert baseline below country level, so read it next to the country score (${c.score}).</div>` +
      (pls.sort((a, b) => b.pressure - a.pressure).map(p => `<a class="wl" href="${placeHref(p.id, p.iso3)}"><span><b>${esc(p.name)}</b><span class="lvlp">${esc(KIND[p.kind])}</span><br><span class="meta">${p.events} events · ${p.sources} outlets</span></span><span></span>${num(p.pressure)}</a>`).join("") || `<p class="meta">No places have enough reports yet (needs 2+ events from 2+ outlets).</p>`);
  } else if (tab === "Events") h += evHtml(D.ev.filter(e => e.iso3.includes(id)));
  else h += entList(ents);
  $("#panel").innerHTML = h; $$(".tabs button").forEach(b => b.onclick = () => openCountry(id, b.dataset.t));
}
const entList = ents => ents.sort((a, b) => b.activity - a.activity).map(e => `<a class="wl" href="#/e/${esc(e.id)}"><span><b>${esc(e.name)}</b><span class="lvlp">${esc(KIND[e.type] || e.type)}</span><br><span class="meta">${e.type === "person" ? esc(e.public_role) : esc((e.ideology || []).join(", ") || "reviewed profile")}</span></span><span></span>${num(e.activity)}</a>`).join("") || `<p class="meta">No reviewed profiles yet. Profiles appear only after human review with cited sources.</p>`;
const placeHref = (id, c3) => "#/p/" + (c3 ? c3 + "/" : "") + encodeURIComponent(id);
const fmtPop = n => n >= 1e6 ? (n / 1e6).toFixed(1) + " million" : n >= 1e3 ? Math.round(n / 1e3) + ",000" : String(n);
async function openPlace(id, c3) {
  go("map");
  c3 = c3 || (PL[id] && PL[id].iso3) || (id.startsWith("a:") ? id.slice(2, 5) : null);
  if (c3) { FOCUS = c3; await loadCountryGeo(c3) }
  const p = PL[id], o = ALLP[id];
  if (!p && !o) { home(); return }
  const kind = p ? p.kind : o.k, name = p ? p.name : o.n, lat = p ? p.lat : o.lat, lng = p ? p.lng : o.lng;
  const parent = p ? p.parent : (o.a || null), parentName = parent ? ((PL[parent] && PL[parent].name) || (ALLP[parent] && ALLP[parent].n) || "") : "";
  const country = cname(c3), c = D.c[c3];
  if (!QUIET) fly(lat, lng, kind === "city" ? .1 : .38, 900);
  // cities inside a province: scored first, then by population
  const kids = kind === "province" ? (GEO.places[c3] || []).filter(x => x.k === "city" && x.a === id)
    .map(x => ({ x, s: PL[x.id] })).sort((a, b) => (b.s ? 1e9 + b.s.pressure : b.x.p) - (a.s ? 1e9 + a.s.pressure : a.x.p)).slice(0, 15) : [];
  const evs = D.ev.filter(e => (e.places || []).includes(id));
  $("#panel").innerHTML = `<div class="bc"><a href="#/map">World</a> › <a href="#/c/${esc(c3)}">${esc(country)}</a>${parent ? ` › <a href="${placeHref(parent, c3)}">${esc(parentName)}</a>` : ""} › ${esc(name)}</div>${shareBtn()}
  <h2>${esc(name)}</h2><div class="lvl">${esc(KIND[kind])} in ${esc(country)}${o && o.p ? " · population about " + fmtPop(o.p) : ""}${kind === "city" ? " · shown as a point, not a boundary" : ""}</div>
  ${p ? `<div class="score"><b>${p.pressure}</b>${pill(p.pressure, false).replace(/\d+ /, "")}<div class="meta" style="flex:1">Local pressure<br>${p.events} events from ${p.sources} outlets in 30 days</div></div>`
      : `<div class="score"><div class="meta" style="flex:1"><b>No local score yet.</b><br>${evs.length ? evs.length + " report" + (evs.length > 1 ? "s" : "") + " tagged here; a local score needs 2+ reports from 2+ outlets in 30 days." : "No reports tagged to this place in the last 30 days. That is not evidence that nothing happened."}</div></div>`}
  <div class="note">Local pressure counts reports tagged to this place only; it has no expert baseline. Country context: ${c ? `<a class="up" href="#/c/${esc(c3)}">${esc(country)} scores ${c.score} (${lab(c.score)})</a>` : "not scored"}.</div>
  ${p ? `<div class="chips">${Object.entries(p.by_type).map(([t, n]) => `<span class="tag">${esc(TYPE[t] || t)} ${n}</span>`).join(" ")}</div><h3>Things to watch</h3>${watchHtml(p.watch)}` : ""}
  ${kids.length ? `<h3>Cities and towns</h3>${kids.map(k => `<a class="wl" href="${placeHref(k.x.id, c3)}"><span><b>${esc(k.x.n)}</b><br><span class="meta">${k.s ? k.s.events + " events" : "population " + fmtPop(k.x.p)}</span></span><span></span>${k.s ? `${num(k.s.pressure)}` : `<span class="meta">no score</span>`}</a>`).join("")}` : ""}
  <h3>Reports tagged here</h3>${evHtml(evs)}`;
  renderLayers();
}
function openEntity(id) {
  go("map"); const e = ENT[id]; if (CEN[e.iso3] && !QUIET) fly(CEN[e.iso3][1], CEN[e.iso3][0], 1.3, 900);
  $("#panel").innerHTML = `<div class="bc"><a href="#/map">World</a> › <a href="#/c/${esc(e.iso3)}">${esc(e.country)}</a> › ${esc(e.name)}</div>${shareBtn()}
  <h2>${esc(e.name)}</h2><div class="lvl"><span class="tag">${esc(KIND[e.type] || e.type)}</span> ${e.status && e.status !== "active" ? `<span class="tag">${esc(e.status)}</span>` : ""} ${e.type === "person" ? esc(e.public_role) : ""}</div>
  <div class="score"><b>${e.activity}</b>${pill(e.activity, false).replace(/\d+ /, "")}<div class="meta" style="flex:1">Documented-activity index<br>${e.n_events} linked reports from ${e.n_sources} outlets (90 days)</div></div>
  <div class="note">The index counts what has been reported about this ${e.type === "person" ? "person's public conduct" : "organisation"}. It is not a finding of guilt or intent.</div>
  ${(e.ideology || []).length ? `<div class="chips">${e.ideology.map(t => `<span class="tag">Ideology: ${esc(t)}</span>`).join(" ")}<span class="meta">descriptive only; does not change any score</span></div>` : ""}
  ${e.summary ? `<p>${esc(e.summary)}</p>` : ""}
  ${(e.claims || []).length ? `<h3>Documented actions</h3>${e.claims.slice().sort((a, b) => b.date.localeCompare(a.date)).map(c => `<div class="claim"><span class="tag">${esc(TYPE[c.category] || c.category)}</span> <span class="meta">${esc(c.date)}${c.status ? " · " + esc(c.status) : ""}</span><br>${esc(c.text)} <a class="up" href="${safe(c.source)}" target="_blank" rel="noopener noreferrer">source</a></div>`).join("")}` : ""}
  ${e.response ? `<h3>Response</h3><p>${esc(e.response.text)} <a class="up" href="${safe(e.response.source)}" target="_blank" rel="noopener noreferrer">source</a></p>` : ""}
  <h3>Recent reports</h3>${evHtml(e.events.map(x => ({ ...x, n_src: 1 })))}
  <h3>Sources</h3><ul>${e.sources.map(u => `<li><a class="up" href="${safe(u)}" target="_blank" rel="noopener noreferrer">${esc(u.replace(/^https?:\/\//, "").slice(0, 70))}</a></li>`).join("")}</ul>
  <p class="meta">Reviewed by ${esc(e.reviewed_by)} on ${esc(e.reviewed_on)}. ${corrLink()}</p>`;
}

/* ---------- map core: shared by every renderer ---------- */
// Zoom levels world > country > province/state > city. Boundaries and place lists load per country, only when needed.
const GEO = { adm1: {}, places: {}, pending: {} }, ALLP = {};
let FOCUS = null, LEVEL = "world", ALT = 2.4, POV = { lat: 25, lng: 20, altitude: 2.4 }, QUIET = false, M = null, MODE = null;
const showAdm = () => S.cp && FOCUS && ALT < 1.0 && (GEO.adm1[FOCUS] || []).length > 0;
function centroid(f) {
  const r = f.geometry.type === "Polygon" ? f.geometry.coordinates[0] : f.geometry.coordinates.reduce((a, b) => b[0].length > a.length ? b[0] : a, []);
  return [r.reduce((a, p) => a + p[0], 0) / r.length, r.reduce((a, p) => a + p[1], 0) / r.length];
}
function loadCountryGeo(c3) {
  if (!c3 || GEO.places[c3]) return Promise.resolve();
  return GEO.pending[c3] = GEO.pending[c3] || Promise.all([j(`geo/adm1/${c3}.json`).catch(() => null), j(`geo/places/${c3}.json`).catch(() => null)]).then(([a, p]) => {
    GEO.adm1[c3] = a ? a.features.map(f => Object.assign(f, { __adm: true, __c: c3 })) : [];
    const list = [];
    if (p) for (const r of p.rows) { const o = { id: r[0], k: r[1] === "c" ? "city" : "province", n: r[2], lat: r[3], lng: r[4], p: r[5], a: r[6], c: c3 }; ALLP[o.id] = o; list.push(o) }
    for (const f of GEO.adm1[c3]) if (!ALLP[f.id]) { const [lng, lat] = centroid(f); const o = { id: f.id, k: "province", n: f.properties.n, lat, lng, p: 0, a: "", c: c3 }; ALLP[f.id] = o; list.push(o) }
    GEO.places[c3] = list;
  });
}
function inRing(x, y, r) { let c = false; for (let i = 0, k = r.length - 1; i < r.length; k = i++) { const a = r[i], b = r[k]; if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) c = !c } return c }
function contains(f, lng, lat) { const ps = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates; return ps.some(p => inRing(lng, lat, p[0]) && !p.slice(1).some(h => inRing(lng, lat, h))) }
const countryAt = (lat, lng) => { const f = LAND.find(f => contains(f, lng, lat)); return f ? f.id : null };
const provinceAt = (lat, lng) => (GEO.adm1[FOCUS] || []).find(f => contains(f, lng, lat)) || null;
// great-circle distance in degrees, for "what is on screen"
const arc = (a, b, c, d) => { const r = Math.PI / 180; return Math.acos(Math.min(1, Math.sin(a * r) * Math.sin(c * r) + Math.cos(a * r) * Math.cos(c * r) * Math.cos((b - d) * r))) / r };
let zt = null;
const moved = p => { POV = p; ALT = p.altitude; if (!zt) zt = setTimeout(() => { zt = null; updateLevel() }, 200) };   // throttled, not debounced
async function updateLevel() {
  LEVEL = ALT > 1.4 ? "world" : ALT > .5 ? "country" : ALT > .14 ? "province" : "city";
  if (ALT < 1.4) { const c = countryAt(POV.lat, POV.lng); if (c && c !== FOCUS) { FOCUS = c; await loadCountryGeo(c) } }
  renderLayers();
}
const renderLayers = () => { if (M) { try { M.render() } catch (e) { console.warn("render", e) } } zoomChip() };
const recolor = () => { if (M) M.recolor() };
const fit = () => { if (M) M.fit() };
function fly(lat, lng, altitude, ms) { if (M) M.fly(lat, lng, altitude, RM() ? 0 : ms) }
const view0 = () => { if (!QUIET) fly(25, 20, 2.4, 900) };
// what to draw at the current zoom: shared by the 3D and 2D renderers
function layerData() {
  const view = Math.min(90, ALT * 38 + 2), adm = showAdm() ? GEO.adm1[FOCUS] : [];
  const pts = S.cp ? D.pl.map(p => ({ id: p.id, name: p.name, country: p.country, lat: p.lat, lng: p.lng, kind: p.kind, pressure: p.pressure, c3: p.iso3 })) : [];
  if (S.cp && FOCUS && ALT < .5) {
    const have = new Set(pts.map(x => x.id)), minPop = ALT > .3 ? 250000 : ALT > .14 ? 60000 : 0;
    (GEO.places[FOCUS] || []).filter(o => o.k === "city" && o.p >= minPop && !have.has(o.id) && arc(POV.lat, POV.lng, o.lat, o.lng) < view)
      .slice(0, 900).forEach(o => pts.push({ id: o.id, name: o.n, country: cname(FOCUS), lat: o.lat, lng: o.lng, kind: "city", pressure: null, pop: o.p, c3: FOCUS }));
  }
  let labels = [];
  if (S.cl) {
    const sc = scored().filter(c => CEN[c.id]);
    if (LEVEL === "world") labels = sc.sort((a, b) => b.score - a.score).slice(0, 14).map(c => ({ la: CEN[c.id][1], lo: CEN[c.id][0], t: c.name, s: .9, h: "#/c/" + c.id }));
    else if (LEVEL === "country") labels = (adm.length ? (GEO.places[FOCUS] || []).filter(o => o.k === "province").sort((a, b) => b.p - a.p)
      .filter((o, i, arr) => !arr.slice(0, i).some(k => Math.abs(k.lat - o.lat) < ALT * 2.2 && Math.abs(k.lng - o.lng) < ALT * 3)).slice(0, 40)
      .map(o => ({ la: o.lat, lo: o.lng, t: o.n, s: Math.min(.7, ALT * .5), h: placeHref(o.id, FOCUS), col: "#dfe9ee" })) : [])
      .concat(D.pl.slice(0, 30).map(p => ({ la: p.lat, lo: p.lng, t: p.name, s: Math.min(.55, ALT * .4), h: placeHref(p.id, p.iso3) })));
    else {
      const sz = Math.max(.035, ALT * .55), gap = ALT * 1.6, kept = [];       // declutter: biggest places first
      for (const o of (GEO.places[FOCUS] || [])) {
        if (o.k !== "city" || arc(POV.lat, POV.lng, o.lat, o.lng) > view * .8) continue;
        if (kept.some(k => Math.abs(k.lat - o.lat) < gap && Math.abs(k.lng - o.lng) < gap * 1.4)) continue;
        kept.push(o); if (kept.length >= (LEVEL === "city" ? 40 : 25)) break;
      }
      labels = kept.map(o => ({ la: o.lat, lo: o.lng, t: o.n, s: sz, h: placeHref(o.id, FOCUS), col: PL[o.id] ? col(PL[o.id].pressure) : "#f2f6f8" }));
    }
  }
  return { adm, pts, labels };
}
function zoomChip() {
  const el = $("#zoomlvl"); if (!el) return;
  if (MODE === "table") { el.innerHTML = `<span class="zl">Table</span> every scored country`; return }
  const parts = [`<a href="#/map">World</a>`];
  if (LEVEL !== "world" && FOCUS) {
    parts.push(`<a href="#/c/${esc(FOCUS)}">${esc(cname(FOCUS))}</a>`);
    if (LEVEL === "province" || LEVEL === "city") { const f = provinceAt(POV.lat, POV.lng); if (f) parts.push(`<a href="${placeHref(f.id, FOCUS)}">${esc(f.properties.n)}</a>`) }
    if (LEVEL === "city") { const near = (GEO.places[FOCUS] || []).filter(o => o.k === "city").reduce((b, o) => { const d = arc(POV.lat, POV.lng, o.lat, o.lng); return d < b[0] ? [d, o] : b }, [9, null])[1]; if (near) parts.push(`<a href="${placeHref(near.id, FOCUS)}">${esc(near.n)}</a>`) }
  }
  el.innerHTML = LEVEL === "world" ? `<span class="zl">World</span> ${MODE === "2d" ? "drag to move, scroll or pinch to zoom" : "drag to rotate, scroll to zoom into a country"}`
    : `<span class="zl">${{ country: "Country", province: "State / province", city: "City" }[LEVEL]}</span> ${parts.join(" › ")}`;
}
window.__wwam = { pov: (lat, lng, altitude, ms) => fly(lat, lng, altitude, ms || 0), state: () => ({ LEVEL, FOCUS, ALT, TILES: !!(M && M.tiles), MODE }) };   // used by the browser tests
const PERF = {}; window.__perf = PERF;

/* ---------- capability checks and the globe library (loaded only when the 3D view is used) ---------- */
function webglOK() {
  if (typeof E.webgl === "boolean" && webglOK.n === undefined) { webglOK.n = 1; return E.webgl }
  try { const c = document.createElement("canvas"), x = c.getContext("webgl2") || c.getContext("webgl"); if (!x) return false; const l = x.getExtension("WEBGL_lose_context"); if (l) l.loseContext(); return true } catch (e) { return false }
}
const lowMemory = () => !!(navigator.deviceMemory && navigator.deviceMemory < 2);
const saveData = () => !!(navigator.connection && navigator.connection.saveData);
function loadGlobeLib() {
  if (typeof window.Globe === "function") return Promise.resolve();
  if (!E.globe) E.globe = new Promise((ok, no) => { const s = document.createElement("script"); s.src = "vendor/globe.gl-2.46.2.min.js"; s.async = true; s.onload = () => typeof window.Globe === "function" ? ok() : no(new Error("the 3D library did not start")); s.onerror = () => no(new Error("the 3D library could not be downloaded")); document.head.appendChild(s) });
  const t = new Promise((_, no) => setTimeout(() => no(new Error("the 3D library took too long to download")), 20000));
  return Promise.race([E.globe, t]).catch(e => { E.globe = null; throw e });
}

/* ---------- renderer 1: 3D globe (globe.gl / WebGL) ---------- */
async function makeGlobe(el) {
  await loadGlobeLib();
  if (!webglOK()) throw new Error("3D graphics (WebGL) are not available in this browser");
  let H = null, TILES = false, wasClose = false, paintT = null, dead = false;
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
    const get = (src, next) => { const im = new Image(); im.crossOrigin = "anonymous";
      im.onload = () => { if (dead) return; bcv.getContext("2d").drawImage(im, 0, 0, W, HT); base = true; if (!PERF.imagery_ms) PERF.imagery_ms = Math.round(performance.now() - PERF.t_img); paint(); $("#imgnote").textContent = credit; if (next) next() };
      im.onerror = () => { if (!base && LAND.length) generated("Imagery: generated fallback (satellite imagery could not be downloaded)") }; im.src = src };
    PERF.t_img = performance.now();
    get("imagery/earth-2k.jpg?" + v, SMALL ? null : () => setTimeout(() => get("imagery/earth.jpg?" + v, null), 300));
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

/* ---------- renderer 2: 2D map (plain SVG, no library, works without WebGL) ---------- */
function makeFlat(el) {
  el.innerHTML = `<svg class="flat" xmlns="http://www.w3.org/2000/svg" role="group" aria-label="2D map. Select a country to open it."><rect class="sea" x="-400" y="-200" width="1160" height="580" fill="#0b2230"/><g class="fc"></g><g class="fa"></g><g class="fp"></g><g class="fl"></g></svg>`;
  const svg = el.firstChild, gc = svg.querySelector(".fc"), ga = svg.querySelector(".fa"), gp = svg.querySelector(".fp"), gl = svg.querySelector(".fl");
  const X = lng => (lng + 180).toFixed(2), Y = lat => (90 - lat).toFixed(2);
  // rings that cross the 180th meridian are unwrapped (kept continuous) and drawn twice, once shifted by 360 degrees,
  // so Russia or Fiji do not draw lines across the whole map
  const ringD = r => { let off = 0, prev = r[0][0], lo = 1e9, hi = -1e9; const pts = r.map(p => { const d = p[0] - prev; if (d > 180) off -= 360; else if (d < -180) off += 360; prev = p[0]; const x = p[0] + off; lo = Math.min(lo, x); hi = Math.max(hi, x); return [x, p[1]] });
    const d = sh => "M" + pts.map(p => X(p[0] + sh) + "," + Y(p[1])).join("L") + "Z";
    return d(0) + (hi > 180 ? d(-360) : "") + (lo < -180 ? d(360) : "") };
  const pathOf = f => f.__d || (f.__d = (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).map(po => po.map(ringD).join("")).join(""));
  gc.innerHTML = LAND.map(f => `<path data-id="${esc(f.id)}" data-h="#/c/${esc(f.id)}" d="${pathOf(f)}"><title></title></path>`).join("");
  let cx = 200, cy = 70, k = 1, anim = null, dead = false;
  const KMAX = 400;
  const dims = () => { const w = el.clientWidth || 800, h = el.clientHeight || 400, a = w / h, bw = a > 2 ? 180 * a : 360; return { w, h, bw, bh: bw / a } };
  const view = () => { const d = dims(), vw = d.bw / k, vh = d.bh / k; return { x: cx - vw / 2, y: cy - vh / 2, w: vw, h: vh, ppu: d.w / vw, d } };
  function apply(level) {
    k = Math.max(1, Math.min(KMAX, k));
    const d0 = dims(), vw = d0.bw / k, vh = d0.bh / k, cl = (v, a, b) => Math.max(a, Math.min(b, v));   // keep the world in view
    cx = vw >= 360 ? 180 : cl(cx, vw / 2, 360 - vw / 2); cy = vh >= 180 ? 90 : cl(cy, vh / 2, 180 - vh / 2);
    const v = view(); svg.setAttribute("viewBox", `${v.x.toFixed(3)} ${v.y.toFixed(3)} ${v.w.toFixed(3)} ${v.h.toFixed(3)}`);
    POV = { lat: 90 - cy, lng: cx - 180, altitude: 2.4 / k }; ALT = POV.altitude;
    if (level !== false) moved(POV);
    return v;
  }
  function render() {
    const v = view(), u = 1 / v.ppu, { adm, pts, labels } = layerData();
    gc.querySelectorAll("path").forEach(p => p.classList.toggle("f", p.dataset.id === FOCUS && ALT < 1.4));
    ga.innerHTML = adm.map(f => { const p = PL[f.id]; return `<path data-h="${placeHref(f.id, f.__c)}" d="${pathOf(f)}" style="fill:${p ? col(p.pressure) + "8c" : "transparent"}"><title>${esc(f.properties.n)}${p ? ": local pressure " + p.pressure + " (" + lab(p.pressure) + ")" : ": no local score"}</title></path>` }).join("");
    gp.innerHTML = pts.map(d => { const r = (d.pressure != null ? 4 + d.pressure / 25 : Math.max(1.6, Math.min(4, Math.sqrt(d.pop || 0) / 400))) * u;
      return `<circle data-h="${placeHref(d.id, d.c3)}" cx="${X(d.lng)}" cy="${Y(d.lat)}" r="${r.toFixed(3)}" fill="${d.pressure != null ? col(d.pressure) : "#e6edf0bf"}"><title>${esc(d.name)}, ${esc(d.country)}: ${d.pressure != null ? "local pressure " + d.pressure + " (" + lab(d.pressure) + ")" : "no local score yet"}</title></circle>` }).join("");
    const fs = (LEVEL === "world" ? 12 : 11) * u;
    gl.innerHTML = labels.map(l => `<text x="${X(l.lo)}" y="${Y(l.la)}" font-size="${fs.toFixed(3)}" stroke-width="${(3 * u).toFixed(3)}" text-anchor="middle" dy="${(-6 * u).toFixed(3)}" style="fill:${l.col || "#fff"}">${esc(l.t)}</text>`).join("");
  }
  function recolor() {
    gc.querySelectorAll("path").forEach(p => { const s = D.c[p.dataset.id], n = NAME[p.dataset.id] || p.dataset.id;
      const f = fillFor(p.dataset.id); p.style.fill = S.co && f ? f + "c0" : "#28404b"; p.style.strokeOpacity = S.cb ? 1 : .15;
      p.firstChild.textContent = n + ": " + ovText(p.dataset.id) });
  }
  function flyTo(lat, lng, altitude, ms) {
    cancelAnimationFrame(anim);
    const k1 = Math.max(1, Math.min(KMAX, 2.4 / Math.max(.006, altitude))), x1 = lng + 180, y1 = 90 - lat, x0 = cx, y0 = cy, k0 = k, t0 = performance.now();
    if (!ms) { cx = x1; cy = y1; k = k1; apply(); return }
    const step = t => { if (dead) return; const f = Math.min(1, (t - t0) / ms), e = f < .5 ? 2 * f * f : 1 - Math.pow(-2 * f + 2, 2) / 2;
      k = Math.exp(Math.log(k0) + (Math.log(k1) - Math.log(k0)) * e); cx = x0 + (x1 - x0) * e; cy = y0 + (y1 - y0) * e; apply(f >= 1); if (f < 1) anim = requestAnimationFrame(step) };
    anim = requestAnimationFrame(step);
  }
  // pointer interaction: drag to pan, wheel or pinch to zoom, click to open
  const ptr = new Map(); let drag = null, dragged = 0;
  const at = (ex, ey) => { const b = svg.getBoundingClientRect(), v = view(); return [v.x + (ex - b.left) / v.ppu, v.y + (ey - b.top) / v.ppu, ex - b.left, ey - b.top] };
  const zoomAt = (ex, ey, f) => { const [ux, uy, px, py] = at(ex, ey); k = Math.max(1, Math.min(KMAX, k * f)); const v = view(); cx = ux - (px - v.d.w / 2) / v.ppu; cy = uy - (py - v.d.h / 2) / v.ppu; apply() };
  let downT = null;
  svg.addEventListener("pointerdown", e => { downT = e.target; ptr.set(e.pointerId, [e.clientX, e.clientY]); cancelAnimationFrame(anim);
    const ps = [...ptr.values()]; drag = { x: e.clientX, y: e.clientY, cx, cy, k, d: ps.length === 2 ? Math.hypot(ps[0][0] - ps[1][0], ps[0][1] - ps[1][1]) : 0 }; dragged = 0 });
  svg.addEventListener("pointermove", e => {
    if (!drag || !ptr.has(e.pointerId)) return; ptr.set(e.pointerId, [e.clientX, e.clientY]);
    const ps = [...ptr.values()];
    if (ps.length === 2 && drag.d) { const d = Math.hypot(ps[0][0] - ps[1][0], ps[0][1] - ps[1][1]); k = drag.k * d / drag.d; dragged = 99; apply(); return }
    const v = view(), dx = e.clientX - drag.x, dy = e.clientY - drag.y; dragged = Math.max(dragged, Math.abs(dx) + Math.abs(dy));
    if (dragged > 3 && !svg.hasPointerCapture(e.pointerId)) svg.setPointerCapture(e.pointerId);     // capture only real drags, so clicks keep their target
    cx = drag.cx - dx / v.ppu; cy = drag.cy - dy / v.ppu; apply();
  });
  const up = e => { ptr.delete(e.pointerId); if (!ptr.size) drag = null; else { const [p] = ptr.values(); drag = { x: p[0], y: p[1], cx, cy, k, d: 0 } } };
  svg.addEventListener("pointerup", up); svg.addEventListener("pointercancel", up);
  svg.addEventListener("click", e => { if (dragged > 5) return; const t = (downT || e.target).closest && (downT || e.target).closest("[data-h]"); if (t) location.hash = t.dataset.h });
  svg.addEventListener("wheel", e => { e.preventDefault(); zoomAt(e.clientX, e.clientY, e.deltaY < 0 ? 1.25 : .8) }, { passive: false });
  svg.addEventListener("dblclick", e => { e.preventDefault(); zoomAt(e.clientX, e.clientY, 2) });
  const ro = new ResizeObserver(() => { if (!dead) { apply(false); render() } }); ro.observe(el);
  apply(false); recolor();
  return { kind: "2d", render, recolor, fit: () => { apply(false); render() }, fly: flyTo, destroy() { dead = true; cancelAnimationFrame(anim); ro.disconnect(); el.innerHTML = "" } };
}

/* ---------- renderer 3: accessible table (no graphics at all) ---------- */
function makeTable(el) {
  el.innerHTML = `<div class="tview"><p class="meta">Table view of every scored country, highest risk first. Select a country to open its profile beside the table. Use the 3D or 2D buttons to return to a map.</p><table><caption class="sr">Country risk scores</caption><thead><tr><th scope="col">#</th><th scope="col">Country</th><th scope="col">Score</th><th scope="col">Level</th><th scope="col">Top concern</th><th scope="col">Change</th></tr></thead><tbody></tbody></table></div>`;
  const tb = el.querySelector("tbody");
  const render = () => { tb.innerHTML = scored().sort((a, b) => b.score - a.score).map((c, i) => { const top = Object.entries(c.components).sort((a, b) => b[1] - a[1])[0];
    return `<tr><td>${i + 1}</td><td><a href="#/c/${esc(c.id)}">${esc(c.name)}</a></td><td>${c.score}</td><td>${lab(c.score)}</td><td>${COMP[top[0]]}</td><td class="chg">${chgTxt(c) || "n/a"}</td></tr>` }).join("") || `<tr><td colspan="6">No data yet.</td></tr>` };
  render();
  return { kind: "table", render, recolor: render, fit() { }, fly() { }, destroy() { el.innerHTML = "" } };
}

/* ---------- choosing and switching renderers ---------- */
let modeToken = 0;
async function setMode(mode, note, auto) {
  const tok = ++modeToken, el = $("#gl");
  if (M) { try { M.destroy() } catch (e) { } M = null }
  el.innerHTML = ""; document.body.dataset.mode = mode;
  try {
    const m = mode === "3d" ? await makeGlobe(el) : mode === "2d" ? makeFlat(el) : makeTable(el);
    if (tok !== modeToken) { m.destroy(); return }
    M = m; MODE = mode;
  } catch (e) {
    if (tok !== modeToken) return;
    console.warn("map renderer failed:", mode, e);
    if (mode === "3d") return setMode("2d", `3D view unavailable here: ${String(e && e.message || e).replace(/^Error: /, "")}. Showing the 2D map instead.`, true);
    if (mode === "2d") return setMode("table", "The map could not be drawn. Showing the table instead.", true);
    return;
  }
  $$("#vm button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.m === MODE)));
  $$(".m3").forEach(x => x.hidden = MODE !== "3d");
  const n = $("#mapnote");
  if (note) { n.hidden = false; n.innerHTML = `${esc(note)}<br>${MODE !== "3d" && auto ? `<button type="button" data-m="3d">Try 3D again</button>` : ""}${MODE !== "table" ? `<button type="button" data-m="table">Table view</button>` : ""}<button type="button" data-x="1">Dismiss</button>` }
  else n.hidden = true;
  recolor(); renderLayers();
  if (!QUIET && MODE !== "table") { const p = POV; M.fly(p.lat, p.lng, p.altitude, 0) }
}
function chooseMode() {
  if (PREF.mode === "2d" || PREF.mode === "table") return setMode(PREF.mode);
  if (PREF.mode === "3d") return setMode("3d");
  if (!webglOK()) return setMode("2d", "3D graphics (WebGL) are not available in this browser, so the map is shown in 2D.", true);
  if (lowMemory()) return setMode("2d", "This device reports little memory, so the lighter 2D map is shown.", true);
  return setMode("3d");
}
document.addEventListener("click", e => {
  const b = e.target.closest("#vm button, #mapnote button"); if (!b) return;
  if (b.dataset.x) { $("#mapnote").hidden = true; return }
  PREF.mode = b.dataset.m; savePref(); setMode(b.dataset.m);
});
// zoom, reset, full screen and keyboard: the same controls for every renderer
$("#zin").onclick = () => fly(POV.lat, POV.lng, Math.max(.008, ALT / 2), 400);
$("#zout").onclick = () => fly(POV.lat, POV.lng, Math.min(2.4, ALT * 2), 400);
$("#zhome").onclick = () => { if (location.hash && location.hash !== "#/map") location.hash = "#/map"; else { FOCUS = null; fly(25, 20, 2.4, 600) } };
if (!document.fullscreenEnabled) $("#zfs").hidden = true;
$("#zfs").onclick = () => { document.fullscreenElement ? document.exitFullscreen() : $("#globe").requestFullscreen().catch(() => { }) };
$("#gl").addEventListener("keydown", e => {
  if (MODE === "table" || e.target.closest(".tview")) return;
  const s = Math.max(.05, ALT) * 12, k = e.key;
  const go2 = (la, lo, al) => { e.preventDefault(); fly(Math.max(-85, Math.min(85, la)), lo, al, 250) };
  if (k === "ArrowLeft") go2(POV.lat, POV.lng - s, ALT); else if (k === "ArrowRight") go2(POV.lat, POV.lng + s, ALT);
  else if (k === "ArrowUp") go2(POV.lat + s * .6, POV.lng, ALT); else if (k === "ArrowDown") go2(POV.lat - s * .6, POV.lng, ALT);
  else if (k === "+" || k === "=") go2(POV.lat, POV.lng, Math.max(.008, ALT / 2)); else if (k === "-" || k === "_") go2(POV.lat, POV.lng, Math.min(2.4, ALT * 2));
  else if (k === "0") { e.preventDefault(); $("#zhome").click() }
});

/* ---------- layer toggles ---------- */
$("#lbtn").onclick = () => { const l = $("#lay"), o = l.style.display !== "block"; l.style.display = o ? "block" : "none"; $("#lbtn").setAttribute("aria-expanded", o) };
$("#cn").onchange = e => { S.cn = e.target.checked; if (M && M.paint) M.paint() };
$("#co").onchange = e => { S.co = e.target.checked; recolor() };
$("#cb").onchange = e => { S.cb = e.target.checked; recolor() };
$("#cl").onchange = e => { S.cl = e.target.checked; renderLayers() };
$("#cp").onchange = e => { S.cp = e.target.checked; renderLayers() };
$("#ct").onchange = e => { S.ct = e.target.checked; renderLayers() };
$("#cr").onchange = () => { if (M && M.setRot) M.setRot() };
$("#ovsel").innerHTML = Object.entries(OVL).map(([k, o]) => `<option value="${k}" ${k === (PREF.overlay || "score") ? "selected" : ""}>${esc(o.label)}</option>`).join("");
$("#ovsel").onchange = e => { PREF.overlay = e.target.value; savePref(); legend(); recolor() };
$("#clite").checked = !!PREF.light;
$("#clite").onchange = e => { PREF.light = e.target.checked; savePref(); if (MODE === "3d") setMode("3d") };
const tick = () => { $("#clock").textContent = "Live " + new Date().toISOString().slice(11, 19) + " UTC" }; tick(); setInterval(tick, 1000);

/* ---------- data: one verified release at a time ---------- */
// data/release.json lists every data file with its SHA-256. Files that do not match (for example a CDN still serving the
// previous run) are fetched again for this release; a release that still does not verify never replaces a good one.
const REL = { cur: null, last_ok: null, updating: false, incomplete: false, offline: false, error: null };
const hex = b => [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
const sha256 = async t => (self.crypto && crypto.subtle) ? hex(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t))) : null;
const parse = t => { try { return JSON.parse(t) } catch (e) { return null } };
const early = u => { const p = E.files && E.files[u]; if (p) { delete E.files[u]; return p } return null };
async function loadRelease(first) {
  let relT = first && E.rel ? await E.rel : null;
  if (relT == null) relT = await txt("data/release.json?t=" + Date.now()).catch(e => { REL.error = e; return null });
  const rel = relT && parse(relT);
  const out = {}, bad = [];
  if (rel && rel.datasets) {
    // only what the page needs on load; the archive and experimental models are fetched on demand
    await Promise.all(Object.entries(rel.datasets).filter(([u, info]) => info.required || !/archive|experimental|sources|legislation|review_candidates/.test(u)).map(async ([u, info]) => {
      const good = async t => { if (t == null) return false; const h = await sha256(t); return h === null || h === info.sha256 };
      let t = first ? await early(u) : null, ok = await good(t);
      if (!ok) { t = await txt(u + "?r=" + encodeURIComponent(rel.release_id)).catch(() => null); ok = await good(t) }
      const v = ok && parse(t);
      if (v) out[u] = v; else if (info.required) bad.push(u);
    }));
  } else {
    // no manifest (older build, or offline without one): load the core files unverified
    for (const u of ["data/countries.json", "data/events.json", "data/places.json", "data/meta.json", "data/entities.json", "data/activity.json", "data/social.json"]) {
      const t = (first && await early(u)) || await txt(u).catch(() => null), v = t && parse(t); if (v) out[u] = v;
    }
    if (!out["data/countries.json"]) bad.push("data/countries.json");
  }
  // files outside the release: produced by other steps, never mixed into scores
  for (const u of ["imagery/meta.json", "site.json"]) { const t = (first && await early(u)) || await txt(u).catch(() => null); const v = t && parse(t); if (v) out[u] = v }
  return { rel, out, bad, verified: !!rel && !!(self.crypto && crypto.subtle) };
}
function apply(r) {
  const o = r.out, c = o["data/countries.json"];
  if (c) { D.c = c.countries || {}; D.gen = Date.parse(c.generated) / 1000 }
  if (o["data/events.json"]) D.ev = o["data/events.json"].events || [];
  if (o["data/places.json"]) D.pl = o["data/places.json"].places || [];
  if (o["data/entities.json"]) D.ent = o["data/entities.json"].entities || [];
  if (o["data/meta.json"]) D.meta = o["data/meta.json"];
  D.act = o["data/activity.json"] || null; D.soc = o["data/social.json"] || null;
  D.corr = o["data/corrections.json"] || null; D.cov = o["data/coverage.json"] || null; D.lang = o["data/languages.json"] || null; D.brief = o["data/briefing.json"] || null;
  if (o["imagery/meta.json"]) D.img = o["imagery/meta.json"]; if (o["site.json"]) D.site = o["site.json"];
  PL = {}; ENT = {}; D.pl.forEach(x => PL[x.id] = x); D.ent.forEach(x => ENT[x.id] = x);
  REL.cur = r.rel; if (r.rel && !r.bad.length) REL.last_ok = r.rel;
  $("#corr").innerHTML = `Errors are fixed openly and subjects of a profile may respond; responses are published beside the profile. ${corrLink()}`;
  recolor(); renderLayers(); saveVisit();
}
function status() {
  const bar = $("#bar"), hours = D.gen ? (Date.now() / 1000 - D.gen) / 3600 : null, src = (D.meta && D.meta.sources) || [];
  const failed = src.filter(s => !s.ok).length, degraded = src.length && failed / src.length > .25;
  let cls = "ok", msg, retry = false;
  if (!D.gen) { cls = "stale"; retry = true; msg = REL.offline ? "You are offline and no saved data is available yet." : REL.error instanceof TypeError ? "The data could not be loaded. Check the connection and retry." : "No data found yet. Run the update workflow, then reload (see README)." }
  else if (REL.offline) { cls = "stale"; retry = true; msg = `Offline · showing data from ${ago(D.gen)}, saved on this device` }
  else if (REL.incomplete) { cls = "stale"; retry = true; msg = `The latest update could not be verified, so the last complete release (${ago(D.gen)}) is shown` }
  else if (hours > 4) { cls = "stale"; msg = `Stale: the data is ${Math.round(hours)} hours old. The hourly update may have failed; showing the last good release.` }
  else if (hours > 1.5) { cls = "delayed"; msg = `Delayed: last update ${ago(D.gen)}. Hourly runs sometimes start late.` }
  else msg = `<span class="live-dot" aria-hidden="true"></span>Live · updated ${ago(D.gen)} · ${Object.keys(D.c).length} countries · ${D.pl.length} places · ${D.ev.length} recent stories`;
  if (D.gen && degraded) msg += ` · ${failed} of ${src.length} sources failed in the last run`;
  if (REL.updating) msg = "Updating… " + msg;
  bar.className = "bar " + cls; bar.innerHTML = msg + (retry ? ` <button type="button" id="retry">Retry</button>` : "");
  const b = $("#retry"); if (b) b.onclick = () => refresh(true);
}
window.addEventListener("online", () => { REL.offline = false; refresh(true) });
window.addEventListener("offline", () => { REL.offline = true; status() });
async function boot() {
  const slow = setTimeout(() => { if (!D.gen) { $("#bar").className = "bar delayed"; $("#bar").innerHTML = `Still loading. The connection may be slow. <button type="button" id="retry">Retry</button>`; $("#retry").onclick = () => location.reload() } }, 10000);
  const worldP = (early("geo/world.json") || txt("geo/world.json").catch(() => null)).then(t => {
    const w = t && parse(t); if (!w) { toast("Country borders could not load. Rankings, news and profiles still work."); return }
    LAND = w.features; LAND.forEach(f => { NAME[f.id] = f.properties.name; CEN[f.id] = centroid(f) });
  });
  const r = await loadRelease(true);
  clearTimeout(slow);
  REL.offline = !navigator.onLine || (!r.rel && !r.out["data/countries.json"] && REL.error instanceof TypeError);
  REL.incomplete = r.bad.length > 0 && !!r.rel;
  apply(r); PERF.data_ms = Math.round(performance.now()); status();
  await worldP;
  route();
  chooseMode();
}
boot();
// live: check for a new release every 2 minutes (and when the tab becomes visible); update in place, keep the view
async function refresh(force) {
  if (REL.updating) return;
  const relT = await txt("data/release.json?t=" + Date.now()).catch(e => { REL.error = e; return null });
  const rel = relT && parse(relT);
  if (!rel) { REL.offline = !navigator.onLine || REL.error instanceof TypeError; status(); return }
  REL.offline = false;
  if (!force && REL.cur && rel.release_id === REL.cur.release_id) { status(); return }
  REL.updating = true; status();
  try {
    E.rel = Promise.resolve(relT);
    const r = await loadRelease(true);
    if (r.bad.length) { REL.incomplete = true; return }      // never replace a complete release with a partial one
    REL.incomplete = false;
    const before = new Set(D.ev.map(e => e.id)), imgDate = D.img && D.img.date;
    apply(r); const fresh = D.ev.filter(e => !before.has(e.id)).length;
    QUIET = true; try { route() } finally { QUIET = false }
    if (M && M.imagery && D.img && D.img.date !== imgDate) M.imagery();
    if (!force || fresh) toast(fresh ? `Updated: ${fresh} new ${fresh === 1 ? "story" : "stories"}` : "Updated with the latest scores");
  } finally { REL.updating = false; status() }
}
setInterval(refresh, 120000);
setInterval(() => status(), 60000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh() });
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) navigator.serviceWorker.register("sw.js").catch(() => { });

/* ---------- search ---------- */
let sel = -1, hits = [];
function find(v) {
  v = v.trim().toLowerCase(); if (v.length < 2) return [];
  const a = Object.entries(NAME).filter(([id, n]) => n.toLowerCase().includes(v)).slice(0, 5).map(([id, n]) => ({ n, k: D.c[id] ? "Country · " + D.c[id].score : "Country", h: "#/c/" + id }));
  const seen = new Set(D.pl.map(p => p.id));
  const pl = D.pl.filter(p => p.name.toLowerCase().includes(v)).slice(0, 4).map(p => ({ n: p.name, k: KIND[p.kind] + " · " + p.country + " · " + p.pressure, h: placeHref(p.id, p.iso3) }))
    .concat((PIDX || []).filter(r => !seen.has(r[0]) && r[2].toLowerCase().startsWith(v)).slice(0, 6).map(r => ({ n: r[2], k: (r[1] === "c" ? "City" : "State / province") + " · " + cname(r[3]), h: placeHref(r[0], r[3]) })));
  const en = D.ent.filter(x => x.name.toLowerCase().includes(v) || (x.aliases || []).some(al => al.toLowerCase() === v)).slice(0, 4).map(x => ({ n: x.name, k: KIND[x.type] + " · " + x.country, h: "#/e/" + x.id }));
  const ev = D.ev.filter(e => e.title.toLowerCase().includes(v)).slice(0, 3).map(e => ({ n: e.title.slice(0, 70), k: "Story", h: "#/news", q: v }));
  return [...a, ...pl, ...en, ...ev];
}
function draw() { const r = $("#res"); r.style.display = hits.length ? "block" : "none"; $("#q").setAttribute("aria-expanded", String(hits.length > 0)); r.innerHTML = hits.map((h, i) => `<button role="option" aria-selected="${i === sel}" class="${i === sel ? "on" : ""}" data-i="${i}"><span>${esc(h.n)}</span><span class="meta">${esc(h.k)}</span></button>`).join(""); $$("#res button").forEach(b => b.onclick = () => choose(+b.dataset.i)) }
function choose(i) { const h = hits[i]; if (!h) return; if (h.q) { nq = h.q } $("#q").value = ""; hits = []; draw(); if (location.hash === h.h) route(); else location.hash = h.h }
let PIDX = null;
$("#q").oninput = e => { if (!PIDX) { PIDX = []; j("geo/places/_index.json").then(x => { PIDX = x.rows; hits = find($("#q").value); draw() }).catch(() => { }) } hits = find(e.target.value); sel = -1; draw() };
$("#q").onkeydown = e => { if (e.key === "ArrowDown") { sel = Math.min(hits.length - 1, sel + 1); draw(); e.preventDefault() } else if (e.key === "ArrowUp") { sel = Math.max(0, sel - 1); draw(); e.preventDefault() } else if (e.key === "Enter" && hits.length) choose(Math.max(0, sel)); else if (e.key === "Escape") { hits = []; draw() } };
document.addEventListener("click", e => { if (!e.target.closest(".sw")) { hits = []; draw() } });

/* ---------- rankings ---------- */
let rtab = "Countries", sk = "score", sd = 1, lf = "All";
function rk() {
  $("#rtabs").innerHTML = ["Countries", "Provinces and cities", "Groups and public figures"].map(t => `<button class="${t === rtab ? "on" : ""}">${t}</button>`).join("");
  $$("#rtabs button").forEach(b => b.onclick = () => { rtab = b.textContent; sk = rtab === "Countries" ? "score" : rtab === "Provinces and cities" ? "pressure" : "activity"; sd = 1; lf = "All"; rk() });
  const th = (k, t) => `<th scope="col" aria-sort="${sk === k ? (sd > 0 ? "descending" : "ascending") : "none"}"><button data-k="${k}">${t}${sk === k ? (sd > 0 ? " ▼" : " ▲") : ""}</button></th>`;
  const val = (r, key) => key === "chg" ? (chg(r) ? chg(r).v : -1e9) : (r[key] || 0);
  const sortBy = (rows, key) => rows.sort((a, b) => key === "name" ? a.name.localeCompare(b.name) * sd : (val(b, key) - val(a, key)) * sd);
  let html = "";
  if (rtab === "Countries") {
    let rows = scored(); if (lf === "Severe and high") rows = rows.filter(c => c.score >= 65); if (lf === "Rising") rows = rows.filter(c => chg(c) && chg(c).v > 0);
    $("#rmeta").textContent = "Overall risk 0 to 100 from baseline plus recent events. Change uses the longest window with comparable daily observations (7 days, 30 days or 12 weeks). Select a row to open it on the map.";
    $("#rc").innerHTML = ["All", "Severe and high", "Rising"].map(t => `<button class="${t === lf ? "on" : ""}">${t}</button>`).join("");
    $$("#rc button").forEach(b => b.onclick = () => { lf = b.textContent; rk() });
    html = `<tr><th scope="col">#</th>${th("name", "Country")}${th("score", "Score")}<th scope="col">Top concern</th>${th("chg", "Change")}</tr>` + (sortBy(rows, sk).map((c, i) => { const top = Object.entries(c.components).sort((a, b) => b[1] - a[1])[0]; return `<tr class="r" data-h="#/c/${esc(c.id)}" tabindex="0"><td>${i + 1}</td><td><b>${esc(c.name)}</b></td><td>${pill(c.score, true)}</td><td class="meta">${COMP[top[0]]}</td><td class="chg">${chgTxt(c) || "n/a"}</td></tr>` }).join("") || `<tr><td colspan="5" class="meta">${lf === "Rising" ? "No rising countries yet: changes need at least 7 days of comparable observations." : "No countries match."}</td></tr>`);
  } else if (rtab === "Provinces and cities") {
    $("#rmeta").textContent = "Local pressure from reports tagged to each place. No expert baseline exists below country level.";
    $("#rc").innerHTML = "";
    html = `<tr><th scope="col">#</th>${th("name", "Place")}<th scope="col">Level</th>${th("pressure", "Local pressure")}${th("events", "Events")}<th scope="col">Country score</th></tr>` + (sortBy(D.pl.slice(), sk).map((p, i) => `<tr class="r" data-h="${placeHref(p.id, p.iso3)}" tabindex="0"><td>${i + 1}</td><td><b>${esc(p.name)}</b><br><span class="meta">${esc(p.country)}</span></td><td>${esc(KIND[p.kind])}</td><td>${pill(p.pressure, true)}</td><td>${p.events}</td><td>${D.c[p.iso3] ? D.c[p.iso3].score : "n/a"}</td></tr>`).join("") || `<tr><td colspan="6" class="meta">No places have enough reports yet.</td></tr>`);
  } else {
    $("#rmeta").textContent = "Reviewed profiles ranked by documented activity: what has been reported in 90 days, not guilt or intent.";
    $("#rc").innerHTML = "";
    html = `<tr><th scope="col">#</th>${th("name", "Profile")}<th scope="col">Type</th>${th("activity", "Activity")}${th("n_events", "Reports")}</tr>` + (sortBy(D.ent.slice(), sk).map((e, i) => `<tr class="r" data-h="#/e/${esc(e.id)}" tabindex="0"><td>${i + 1}</td><td><b>${esc(e.name)}</b><br><span class="meta">${esc(e.country)}</span></td><td>${esc(KIND[e.type] || e.type)}</td><td>${pill(e.activity, true)}</td><td>${e.n_events}</td></tr>`).join("") || `<tr><td colspan="5" class="meta">No reviewed profiles yet. See docs/EDITORIAL_POLICY.md to add one.</td></tr>`);
  }
  $("#rt").innerHTML = html;
  $$("#rt th button").forEach(b => b.onclick = () => { if (sk === b.dataset.k) sd *= -1; else { sk = b.dataset.k; sd = 1 } rk() });
  $$("#rt tr.r").forEach(r => { const f = () => { location.hash = r.dataset.h }; r.onclick = f; r.onkeydown = e => { if (e.key === "Enter") f() } });
}

/* ---------- news ---------- */
let nf = "All", nc = "", nq = "", nsort = "new";
function stories() {
  const types = ["All", ...new Set(D.ev.map(e => e.type))], ids = [...new Set(D.ev.flatMap(e => e.iso3))].sort((a, b) => cname(a).localeCompare(cname(b)));
  $("#newsact").innerHTML = activityChart(nf === "All" ? null : nf);
  $("#newsmeta").innerHTML = D.gen ? `Updated ${ago(D.gen)}. Headlines link to the original publishers. <a class="up" href="feed.xml">Atom feed</a>` : "No data yet.";
  $("#chips").innerHTML = types.map(t => `<button class="${t === nf ? "on" : ""}" data-t="${esc(t)}">${esc(TYPE[t] || t)}</button>`).join("") +
    `<select class="sel" id="nsel" aria-label="Country"><option value="">All countries</option>${ids.map(i => `<option value="${esc(i)}" ${i === nc ? "selected" : ""}>${esc(cname(i))}</option>`).join("")}</select>` +
    `<select class="sel" id="nso" aria-label="Sort"><option value="new" ${nsort === "new" ? "selected" : ""}>Newest</option><option value="top" ${nsort === "top" ? "selected" : ""}>Most reported</option></select>` +
    `<input class="sel" id="newsq" aria-label="Filter headlines" aria-describedby="newshelp" placeholder="Filter, e.g. country:Canada indicator:press after:2026-12-01" value="${esc(nq)}"><span id="newshelp" class="meta" style="flex-basis:100%">Filters: country:, indicator: (also descriptive tags and recovery), place:, after:, before:, outlets: (minimum independent outlets), source:, lang: (en, fr, es, pt, de, ar, ru, tr, fa, zh), evidence: (corroborated, single, syndicated). <span id="newscount"></span></span>`;
  $$("#chips button").forEach(b => b.onclick = () => { nf = b.dataset.t; stories() });
  $("#nsel").onchange = e => { nc = e.target.value; stories() }; $("#nso").onchange = e => { nsort = e.target.value; stories() };
  $("#newsq").oninput = e => { nq = e.target.value; list(); };
  list();
  function list() {
    // filter syntax: free text plus country:Canada indicator:press place:Ontario after:2026-12-01 before:2026-12-31 outlets:2
    const f = { text: [] };
    for (const tok of nq.match(/\w+:"[^"]+"|\S+/g) || []) { const m = tok.match(/^(country|indicator|type|place|province|city|after|before|outlets|source|lang|language|evidence|status):(.+)$/i); if (m) f[m[1].toLowerCase()] = m[2].replace(/^"|"$/g, "").toLowerCase(); else f.text.push(tok.toLowerCase()) }
    const ctry = f.country && (Object.keys(NAME).find(id => id.toLowerCase() === f.country || NAME[id].toLowerCase() === f.country) || Object.keys(NAME).find(id => NAME[id].toLowerCase().startsWith(f.country)));
    const pl = f.place || f.province || f.city, after = f.after ? Date.parse(f.after) / 1000 : 0, before = f.before ? Date.parse(f.before) / 1000 + 86400 : Infinity;
    let l = D.ev.filter(e => (nf === "All" || e.type === nf) && (!nc || e.iso3.includes(nc)) && f.text.every(t => e.title.toLowerCase().includes(t))
      && (!ctry || e.iso3.includes(ctry)) && (!(f.indicator || f.type) || (TYPE[e.type] || e.type).toLowerCase().startsWith(f.indicator || f.type) || e.type.startsWith(f.indicator || f.type) || (e.tags || []).some(t => t.startsWith(f.indicator || f.type) || (XTAG[t] || "").toLowerCase().startsWith(f.indicator || f.type)) || ((f.indicator || f.type) === "recovery" && e.recovery))
      && (!pl || (e.places || []).some(p => ((PL[p] && PL[p].name) || (ALLP[p] && ALLP[p].n) || "").toLowerCase().startsWith(pl))) && e.ts >= after && e.ts < before
      && (!f.outlets || e.n_src >= +f.outlets) && (!(f.lang || f.language) || (e.lang || "en") === (f.lang || f.language)) && (!(f.evidence || f.status) || (e.evidence || "").startsWith((f.evidence || f.status).replace(/^single$/, "single_report").replace(/^syndicated$/, "syndicated_only"))) && (!f.source || (e.source || "").toLowerCase().includes(f.source)));
    if (f.country && !ctry) l = [];
    if (nsort === "top") l = l.slice().sort((a, b) => (b.n_src * 3 + b.sev) - (a.n_src * 3 + a.sev) || b.ts - a.ts);
    let day = "", h = "";
    l.forEach(e => {
      const d = new Date(e.ts * 1000).toISOString().slice(0, 10); if (nsort === "new" && d !== day) { day = d; h += `<div class="day">${d}</div>` }
      const where = [...(e.places || []).filter(p => PL[p] && PL[p].kind === "city").map(p => PL[p].name), ...e.iso3.map(cname)].join(", ");
      h += `<div class="story"><span class="tag">${esc(TYPE[e.type] || e.type)}</span> ${e.recovery ? `<span class="tag" style="background:#d7efe4;color:#14432f">Recovery${e.recovery === "announced" ? " (announced)" : ""}</span> ` : ""}${e.lang ? `<span class="tag" title="Classified by a multilingual model">${esc(e.lang.toUpperCase())} · machine-classified${D.lang && !(D.lang.scored || []).includes(e.lang) ? ", not yet in scores" : ""}</span> ` : ""}<span class="meta">${esc(where)} · ${ago(e.ts)} · ${esc(e.source)}${e.n_src > 1 ? " · " + e.n_src + " outlets" : ""}${e.evidence ? ` · <span class="evs">${esc(EVS[e.evidence] || e.evidence)}</span> · <a class="up" href="#/ev/${esc(e.id)}">evidence</a>` : ""}</span><h4 class="hl"><a href="${safe(e.url)}" target="_blank" rel="noopener noreferrer">${esc(e.title)}</a></h4>${(e.ideo || []).length ? `<span class="src">Mentions: ${esc(e.ideo.join(", "))}</span>` : ""}</div>`;
    });
    $("#stories").innerHTML = h || `<p class="meta">No stories match.</p>`;
    const nc2 = $("#newscount"); if (nc2) nc2.textContent = l.length + " of " + D.ev.length + " stories shown.";
  }
}

/* ---------- data page ---------- */
function dataPage() {
  const files = [["data/countries.csv", "Country scores and indicators"], ["data/places.csv", "Provinces and cities, local pressure"], ["data/events.csv", "Recent classified stories (headline and link)"],
    ["data/countries.json", "Country scores, trends, score explanations"], ["data/places.json", "Provinces and cities"], ["data/events.json", "Stories"], ["data/entities.json", "Reviewed group and public-figure profiles"],
    ["data/activity.json", "Stories per day and category, 30 days"], ...(D.soc ? [["data/social.json", "Bluesky mention rates (aggregate)"]] : []), ...(D.cov ? [["data/coverage.json", "Coverage per country: headlines, outlets, concentration"]] : []),
    ["data/meta.json", "Run statistics and source health"], ["data/sources.json", "Source registry: licence, coverage, access terms and live health of every source"], ["data/archive.json", "Daily archive index (score snapshots in data/archive/YYYY-MM.json; event records in data/archive/events/YYYY-MM/<first character of id>.json; briefings in data/archive/briefings/)"], ["data/experimental.json", "Experimental coverage-bias models (not used in scores)"], ["data/release.json", "Release manifest: versions and checksums of every file above"], ["data/corrections.json", "Corrections log"], ["data/legislation.json", "Legislation monitor: tracked bills and stages (descriptive)"], ["data/languages.json", "Languages: which are scored, and the automated evidence for each"], ["data/briefing.json", "Today's daily briefing (earlier days in data/archive/briefings/)"], ["feeds/briefing.xml", "Atom feed of daily briefings"], ["#/review", "Profile review queue: organisation drafts awaiting the owner's approval"],
    ["feed.xml", "Atom feed of significant recent stories"], ["geo/world.json", "Country borders"], ["geo/adm1/index.json", "State/province boundaries (per-country files)"], ["geo/places/_index.json", "Provinces and cities of 100,000+ (search index)"]];
  $("#dl").innerHTML = files.map(f => `<a href="${esc(f[0])}"><span>${esc(f[0])}</span><span class="meta">${esc(f[1])}</span></a>`).join("");
  const rel = REL.cur, src = D.meta ? D.meta.sources : [];
  const st = s => s.quarantined ? "<span class='err'>paused</span>" : !s.ok ? "<span class='err'>failed</span>" : s.not_modified ? "unchanged" : "ok";
  const n = k => src.filter(k).length;
  const relHtml = rel ? `<p>Release <code>${esc(rel.release_id)}</code> · methodology ${esc(rel.methodology_version)} (${esc(rel.methodology_fingerprint)}) · classifier ${esc(rel.classifier_version)} · sources ${esc(rel.source_config_version)} · validation ${esc(rel.validation && rel.validation.status)}${REL.incomplete ? " · <span class='err'>latest update failed verification</span>" : ""}. Cite as: World Wide Authoritarianism Monitor, release ${esc(rel.release_id)}, methodology ${esc(rel.methodology_version)}, ${esc(location.href.split("#")[0])}data/release.json, retrieved ${new Date().toISOString().slice(0, 10)}.</p>` : "<p>No release manifest found.</p>";
  $("#health").innerHTML = relHtml + (D.meta ? `<p>Last run ${esc(D.meta.generated)} (${D.meta.seconds}s). Baseline year ${esc(D.meta.baseline && D.meta.baseline.year)}, gazetteer ${esc(D.meta.gazetteer)} places.
    ${src.length} sources: ${n(s => s.ok && !s.not_modified)} delivered, ${n(s => s.not_modified)} unchanged since the last run, ${n(s => !s.ok && !s.quarantined)} failed, ${n(s => s.quarantined)} paused after repeated failures.</p>` +
    (src.length ? `<table>${src.slice().sort((a, b) => (a.ok - b.ok) || a.name.localeCompare(b.name)).map(s => `<tr><td>${esc(s.name)}</td><td>${st(s)}</td><td>${s.count}</td><td class="meta">${esc(s.error || "")}</td></tr>`).join("")}</table>` : "") : "No pipeline status available.") +
    langHtml() + localHtml() + `<h3>Offline copy</h3><p class="meta">This site can keep a copy of the latest verified release on your device so it opens without a connection. <button type="button" id="clearoff" class="share" style="position:static">Delete offline copy</button> <span id="clearmsg"></span></p>`;
  localWire();
  $("#clearoff").onclick = async () => {
    let n = 0; try { for (const k of await caches.keys()) if (k.startsWith("wwam:" + new URL("./", location.href).pathname)) { await caches.delete(k); n++ } } catch (e) { }
    $("#clearmsg").textContent = n ? "Deleted. A fresh copy is saved the next time you visit online." : "No offline copy was stored.";
  };
}

function langHtml() {
  const L = D.lang; if (!L || !L.gate) return "";
  const NM = { fr: "French", es: "Spanish", pt: "Portuguese", de: "German", ar: "Arabic", ru: "Russian", tr: "Turkish", fa: "Persian", zh: "Chinese" }, st = L.states || {};
  const rows = Object.entries(L.gate).sort((a, b) => b[1].kept - a[1].kept).map(([k, g]) => `<tr><th scope="row">${esc(NM[k] || k)}</th><td>${esc(((st[k] || {}).state || "collecting").replace("_", " "))}</td><td>${g.kept}</td><td>${g.corroborated}</td><td>${g.related_subject}</td><td>${g.accidental_rate == null ? "n/a" : Math.round(g.accidental_rate * 100) + "%"}</td><td>${g.net_rate == null ? "n/a" : Math.round(g.net_rate * 100) + "%"}</td></tr>`).join("");
  return `<h3>Languages</h3><p class="meta">English and ${L.scored.length - 1} other language${L.scored.length === 2 ? "" : "s"} count toward scores. A non-English story counts as corroborated only when an independent story in another language reports the same incident (same country within 3 days, sharing a place, a number or names; one story can corroborate only one other). Stories on the same topic alone are listed but never counted. The accidental rate is how often matches still appear when dates are shifted by 17 days; it is subtracted. <a class="up" href="https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/blob/main/docs/LANGUAGES.md" target="_blank" rel="noopener noreferrer">How languages qualify</a></p>
  <div style="overflow-x:auto"><table><caption class="sr">Language eligibility, last 30 days</caption><tr><th scope="col">Language</th><th scope="col">State</th><th scope="col">Kept stories</th><th scope="col">Corroborated</th><th scope="col">Same topic only</th><th scope="col">Accidental</th><th scope="col">Net</th></tr>${rows}</table></div>`;
}

/* ---------- evidence explorer, daily briefing, since your last visit, citations ---------- */
const EVS = { corroborated: "Independently corroborated", syndicated_only: "One report, reproduced by others", single_report: "Single report (unconfirmed)" };
const BASIS = { rules: "deterministic rules", model: "rules, then the English zero-shot model", "multilingual model": "multilingual zero-shot model (no English rules)" };
const CFROM = { headline: "named in the headline", headline_place: "a place named in the headline", article_location: "the article's location (GDELT)", outlet: "the outlet's home country" };
const EVARCH = {};
let BR = null, BRD = null, SINCE_OK = false, VISIT_SAVED = false;
const rq = () => REL.cur ? "?r=" + encodeURIComponent(REL.cur.release_id) : "";
const dstr = ts => new Date(ts * 1000).toISOString().slice(0, 16).replace("T", " ") + " UTC";
function dlJson(obj, name) { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 1)], { type: "application/json" })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000) }
function citeHtml(title, url, key) {
  const rel = REL.cur ? REL.cur.release_id : "unknown release", mv = (REL.cur && REL.cur.methodology_version) || "", yr = ((REL.cur && REL.cur.generated) || new Date().toISOString()).slice(0, 4);
  const acc = new Date().toISOString().slice(0, 10), accL = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }), org = "World Wide Authoritarianism Monitor";
  const f = { APA: `${org}. (${yr}). ${title} [Data set; release ${rel}; methodology ${mv}]. Retrieved ${accL}, from ${url}`,
    MLA: `${org}. "${title}." WWAM, release ${rel}, methodology ${mv}, ${yr}, ${url}. Accessed ${accL}.`,
    Chicago: `${org}. "${title}." Release ${rel}, methodology version ${mv}. Accessed ${accL}. ${url}.`,
    BibTeX: `@misc{wwam_${String(key).replace(/[^\w]/g, "_")}_${acc.replace(/-/g, "")},\n  author = {{World Wide Authoritarianism Monitor}},\n  title = {${title}},\n  year = {${yr}},\n  note = {Release ${rel}, methodology ${mv}. Automated assessment; see limitations},\n  url = {${url}},\n  urldate = {${acc}}\n}`,
    "Plain text": `${title}. World Wide Authoritarianism Monitor (WWAM), release ${rel}, methodology ${mv}. ${url} (retrieved ${acc}). Automated assessment from news reports and expert indices; read with the stated limitations.` };
  return `<details class="cite noprint"><summary>Cite this</summary>${Object.entries(f).map(([k, v]) => `<div class="meta">${k}</div><pre>${esc(v)}</pre>`).join("")}</details>`;
}
async function findEvent(id, mo) {
  const e = (D.ev || []).find(x => x.id === id); if (e) return { e, live: true };
  let months = mo ? [mo] : [];
  if (!months.length) { const idx = await j("data/archive.json" + rq()).catch(() => null); months = ((idx && idx.months) || []).map(m => m.month).reverse().slice(0, 4) }
  for (const m of months) {
    if (!/^\d{4}-\d{2}$/.test(m)) continue;
    const sh = /[a-z0-9]/i.test(id[0]) ? id[0].toLowerCase() : "_", k = m + "/" + sh;
    if (!EVARCH[k]) EVARCH[k] = await j(`data/archive/events/${k}.json` + rq()).catch(() => ({ events: {} }));
    const x = (EVARCH[k].events || {})[id]; if (x) return { e: x, live: false };
  }
  return null;
}
async function openEvent(id, mo) {
  go("map"); $("#panel").innerHTML = `<p class="meta">Loading evidence…</p>`;
  const r = id && /^[\w-]{6,40}$/.test(id) ? await findEvent(id, mo) : null;
  if (!r) { $("#panel").innerHTML = `<div class="bc"><a href="#/map">World</a></div><h2>Event not found</h2><p class="meta">This event is not in the published window or the monthly event archive. Archived events are kept from 19 December 2026.</p>`; return }
  const e = r.e, c3 = (e.iso3 || [])[0], c = D.c[c3], sco = e.scoring || {}, ind = c && c.explain && c.explain.indicators && c.explain.indicators[e.type];
  const mon = new Date(e.ts * 1000).toISOString().slice(0, 7), perm = location.href.split("#")[0] + `#/ev/${mon}/${e.id}`;
  if (location.hash !== `#/ev/${mon}/${e.id}`) history.replaceState(null, "", `#/ev/${mon}/${e.id}`);
  if (CEN[c3] && !QUIET) fly(CEN[c3][1], CEN[c3][0], 1.6, 900);
  const share = sco.counts && ind && ind.weighted_events ? Math.round(100 * sco.weight / ind.weighted_events * ind.event_points) / 100 : null;
  const out = (e.domains || []).length ? e.domains.map(esc).join(", ") : esc(e.source);
  let h = `<div class="bc"><a href="#/map">World</a> › ${c3 ? `<a href="#/c/${esc(c3)}">${esc(cname(c3))}</a> › ` : ""}Event</div>${shareBtn()}
  <h2 style="font-size:19px;padding-right:84px"><a href="${safe(e.url)}" target="_blank" rel="noopener noreferrer" style="color:inherit">${esc(e.title)}</a> <span class="meta" style="font-size:12px;font-weight:400">(opens the publisher)</span></h2>
  <div class="chips"><span class="tag">${esc(TYPE[e.type] || e.type)}</span> <span class="evs">${esc(EVS[e.evidence] || e.evidence || "evidence not recorded")}</span>${e.recovery ? ` <span class="tag" style="background:#d7efe4;color:#14432f">Recovery${e.recovery === "announced" ? " (announced)" : ""}</span>` : ""}${e.lang ? ` <span class="tag">${esc(e.lang.toUpperCase())} · machine-classified</span>` : ""}</div>
  ${r.live ? "" : `<div class="note">Archived record, last published ${esc((e.last_published || "").slice(0, 10))}. This event has left the 14-day news window; its details are as last published.</div>`}
  <h3>Reporting</h3><div class="kv"><span>First reported</span><b>${dstr(e.ts)}</b><span>Last update</span><b>${dstr(e.updated || e.ts)}</b><span>Independent outlets (${e.n_src || 1})</span><b>${out}</b>
  <span>Syndicated copies (${e.n_syndicated || 0})</span><b>${(e.syndicated_domains || []).map(esc).join(", ") || "none"}</b><span>Articles collected</span><b>${e.n_articles || 1}</b></div>
  <div class="meta">${esc(EVS[e.evidence] || "")}${e.evidence === "single_report" ? ": one outlet so far; nothing here has been confirmed by another source." : e.evidence === "syndicated_only" ? ": copies of one report are not independent confirmation." : e.evidence === "corroborated" ? ": two or more outlets reported it independently. This describes reporting, not proof." : ""}${e.legacy_outlet_count ? " Merged before syndicated copies were told apart (methodology 1.2): the outlet count may include copies." : ""}</div>
  <h3>Where</h3><div class="kv"><span>Country</span><b>${(e.iso3 || []).map(x => `<a href="#/c/${esc(x)}">${esc(cname(x))}</a>`).join(", ")}</b><span>Assigned from</span><b>${esc(CFROM[e.country_from] || e.country_from || "not recorded")}</b>
  <span>Places</span><b>${(e.places || []).map((p, i) => PL[p] ? `<a href="${placeHref(p, c3)}">${esc(PL[p].name)}</a>` : esc((e.place_names || [])[i] || p)).join(", ") || "country level only"}</b><span>Place assigned from</span><b>${esc(e.place_from || "not recorded")}</b></div>
  <h3>Classification</h3><div class="kv"><span>Indicator</span><b>${esc(COMP[e.type] || TYPE[e.type] || e.type)}</b><span>Decided by</span><b>${esc(BASIS[e.basis] || e.basis || "not recorded")}</b><span>Severity (1–3)</span><b>${e.sev}</b>${(e.tags || []).length ? `<span>Descriptive tags</span><b>${e.tags.map(esc).join(", ")}</b>` : ""}</div>
  <h3>Contribution to the score</h3>${sco.counts === undefined ? `<p class="meta">Not recorded for this event.</p>` : sco.counts ? `<div class="kv"><span>Counts toward</span><b>${esc(cname(c3))}, ${esc(COMP[e.type])}</b><span>Weight</span><b>${sco.severity} severity × ${sco.corroboration_factor} corroboration × ${sco.recency_factor} recency = ${sco.weight}</b>${share != null ? `<span>Approximate share of this indicator's event points</span><b>${share} of ${ind.event_points} points</b>` : ""}</div><div class="meta">The share is a proportional attribution of a capped, non-linear adjustment: an approximation for explanation, not an exact marginal effect. Recency halves the weight every ${(c && c.explain && c.explain.recency && c.explain.recency.half_life_days) || 10} days.</div>` : `<p>Does not count toward any score: ${esc(sco.reason || "")}.</p>`}
  <div class="note">Classified and placed automatically; no person has reviewed this event. Disputes, corrections and retractions are not detected automatically. ${corrLink()}. Methodology ${esc(e.methodology_version || (c && c.explain && c.explain.methodology_version) || "")}.</div>
  <p class="noprint"><button type="button" class="share" style="position:static" id="evdl">Download (JSON)</button> <button type="button" class="share" style="position:static" id="evpr">Print</button></p>
  ${citeHtml(e.title, perm, "ev-" + e.id)}`;
  $("#panel").innerHTML = h;
  $("#evdl").onclick = () => dlJson({ ...e, permanent_url: perm, retrieved: new Date().toISOString(), release: REL.cur && REL.cur.release_id }, `wwam-event-${e.id}.json`);
  $("#evpr").onclick = () => window.print();
}
async function brPage() {
  const want = BRD; let b = null;
  if (!want) { b = D.brief || BR || (BR = await j("data/briefing.json" + rq()).catch(() => null)) }
  else { const f = await j(`data/archive/briefings/${want.slice(0, 7)}.json` + rq()).catch(() => null); b = f && f.days && f.days[want] }
  const cur = (b && b.date) || want || (D.brief && D.brief.date);
  if (cur) { const f = await j(`data/archive/briefings/${cur.slice(0, 7)}.json` + rq()).catch(() => null), ds = f ? Object.keys(f.days).sort().reverse() : [];
    $("#brnav").innerHTML = ds.length ? `<span class="meta">Briefings this month:</span> ${ds.slice(0, 31).map(d => `<a class="tag" style="color:inherit;text-decoration:none;${d === cur ? "outline:2px solid var(--acc)" : ""}" ${d === cur ? 'aria-current="page"' : ""} href="#/briefing/${d}">${esc(d.slice(5))}</a>`).join(" ")}` : "" }
  if (!b) { $("#brbody").innerHTML = `<p class="meta">${want ? "No briefing was published for " + esc(want) + "." : "No briefing published yet."}</p>`; return }
  const ev = x => `<div class="ev"><span class="tag">${esc(TYPE[x.type] || x.type)}</span> <span class="src">${esc((x.iso3 || []).map(cname).join(", "))} · ${esc(x.source)}${x.n_src > 1 ? " · " + x.n_src + " outlets" : ""} · <span class="evs">${esc(EVS[x.evidence] || x.evidence || "")}</span> · <a class="up" href="#/ev/${esc(x.id)}">evidence</a></span><br><span class="hl"><a href="${safe(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a></span></div>`;
  const nice = new Date(b.date + "T12:00:00Z").toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  $("#brbody").innerHTML = `<h3>${esc(nice)}</h3><p class="meta">Generated ${esc(b.generated.replace("T", " ").slice(0, 16))} UTC · release <code>${esc(b.release_id)}</code> · methodology ${esc(b.methodology_version)} · observations since ${esc((b.observation && b.observation.first_day) || "n/a")}</p>
  <ul>${b.summary.map(x => `<li>${esc(x)}</li>`).join("")}</ul>
  <h3>New developments, last 24 hours</h3>${b.developments.length ? b.developments.map(ev).join("") : `<p class="meta">None recorded.</p>`}
  <h3>Score changes since the previous day</h3>${b.score_changes.length ? `<div style="overflow-x:auto"><table><caption class="sr">Score changes</caption><tr><th scope="col">Country</th><th scope="col">Change</th><th scope="col">Recorded reasons</th></tr>${b.score_changes.map(x => `<tr><th scope="row"><a href="#/c/${esc(x.iso3)}">${esc(x.name)}</a></th><td>${x.from} → ${x.to} (${sign(x.change)})</td><td class="meta">${x.reasons.map(esc).join(" ")}</td></tr>`).join("")}</table></div>` : `<p class="meta">${esc(b.comparison_note || "No country moved by 2 points or more.")}</p>`}
  <h3>Democratic recovery</h3>${b.recovery.length ? b.recovery.map(ev).join("") : `<p class="meta">None recorded.</p>`}
  <h3>Legislation</h3>${b.legislation.length ? b.legislation.map(x => `<div class="ev"><span class="tag">${esc(x.number || "")}</span> <span class="src">${esc(x.status || x.stage || "")} · ${esc(x.latest || "")}</span><br><a href="${safe(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a></div>`).join("") : `<p class="meta">No new steps in monitored legislatures (pilot: Canada's federal Parliament).</p>`}
  ${b.corrections.length ? `<h3>Corrections, last 7 days</h3>${b.corrections.map(x => `<p>${esc(x.date || "")}: ${esc(x.summary || x.what || "")}</p>`).join("")}` : ""}
  <h3>Reporting gaps</h3>${b.reporting_gaps.length ? `<p class="meta">High structural risk but little reporting reaches WWAM. Few reports are not evidence that nothing is happening.</p>${b.reporting_gaps.map(x => `<a class="wl" href="#/c/${esc(x.iso3)}"><span><b>${esc(x.name)}</b><br><span class="meta">reporting coverage: ${esc(x.coverage)}</span></span>${num(x.score)}</a>`).join("")}` : `<p class="meta">None flagged.</p>`}
  <p class="meta">${esc(b.note)}</p><p class="noprint"><button type="button" class="share" style="position:static" id="brdl">Download (JSON)</button> <button type="button" class="share" style="position:static" id="brpr">Print</button></p>${citeHtml("Daily briefing, " + b.date, location.href.split("#")[0] + "#/briefing/" + b.date, "brief-" + b.date)}`;
  $("#brdl").onclick = () => dlJson(b, `wwam-briefing-${b.date}.json`); $("#brpr").onclick = () => window.print();
}
const noHist = () => { try { return localStorage.getItem("wwam.nohist") === "1" } catch (e) { return true } };
const VISIT = (() => { try { return noHist() ? null : JSON.parse(localStorage.getItem("wwam.visit") || "null") } catch (e) { return null } })();
function saveVisit(force) {
  if ((VISIT_SAVED && !force) || noHist() || !Object.keys(D.c || {}).length) return;
  try { localStorage.setItem("wwam.visit", JSON.stringify({ at: Math.floor(Date.now() / 1000), rel: REL.cur && REL.cur.release_id, s: Object.fromEntries(Object.entries(D.c).map(([k, v]) => [k, v.score])) })); VISIT_SAVED = true } catch (e) { }
}
document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden") saveVisit(true) });
function sinceHtml() {
  if (!VISIT || !VISIT.s || !VISIT.at || SINCE_OK || noHist()) return "";
  const when = new Date(VISIT.at * 1000).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }), watch = new Set(PREF.watch || []);
  const moved = Object.entries(D.c).filter(([id]) => VISIT.s[id] != null).map(([id, c]) => [id, c.score - VISIT.s[id]]).filter(([, d]) => Math.abs(d) >= 1)
    .sort((a, b) => (watch.has(b[0]) - watch.has(a[0])) || Math.abs(b[1]) - Math.abs(a[1]));
  const nev = (D.ev || []).filter(e => e.ts > VISIT.at), cor = nev.filter(e => e.evidence === "corroborated").length, rec = nev.filter(e => e.recovery).length;
  const ncorr = ((D.corr && D.corr.corrections) || []).filter(x => (x.date || "") > new Date(VISIT.at * 1000).toISOString().slice(0, 10)).length;
  const head = `<h3>Since your last visit <span class="meta">(${esc(when)}; remembered only in this browser)</span></h3>`;
  if (!moved.length && !nev.length && !ncorr) return head + `<p class="meta">Nothing new yet.</p>`;
  return head + `<p>${nev.length} new ${nev.length === 1 ? "story" : "stories"} (${cor} independently corroborated${rec ? ", " + rec + " recovery" : ""})${ncorr ? ", " + ncorr + " correction" + (ncorr > 1 ? "s" : "") : ""}; ${moved.length} ${moved.length === 1 ? "country" : "countries"} changed score.</p>
  ${moved.slice(0, 6).map(([id, d]) => `<a class="wl" href="#/c/${esc(id)}"><span><b>${esc(cname(id))}</b>${watch.has(id) ? " ★" : ""}<br><span class="meta">${VISIT.s[id]} → ${D.c[id].score} (${sign(d)})</span></span>${num(D.c[id].score)}</a>`).join("")}
  <p class="meta">A change can also come from a methodology change; each country's Explain tab says which. <button type="button" class="share" style="position:static" id="sinceok">Mark as read</button></p>`;
}
function localHtml() {
  return `<h3>Stored in your browser</h3><p class="meta">Your watchlist, view settings and, if enabled, a snapshot of scores from your last visit are stored only in this browser. Nothing is sent anywhere; there are no accounts or trackers.</p>
  <p><label><input type="checkbox" id="histon" ${noHist() ? "" : "checked"}> Remember what I have seen (for “Since your last visit”)</label></p>
  <p class="noprint"><button type="button" class="share" style="position:static" id="lexp">Export my settings (JSON)</button> <label class="share" style="position:static;display:inline-block;cursor:pointer">Import settings <input type="file" id="limp" accept="application/json" class="sr"></label> <button type="button" class="share" style="position:static" id="lclr">Clear everything stored by this site</button> <span id="lmsg" class="meta"></span></p>`;
}
function localWire() {
  const m = t => { $("#lmsg").textContent = t };
  $("#histon").onchange = e => { try { if (e.target.checked) localStorage.removeItem("wwam.nohist"); else { localStorage.setItem("wwam.nohist", "1"); localStorage.removeItem("wwam.visit") } m(e.target.checked ? "Visit history on." : "Visit history off and deleted.") } catch (x) { m("Browser storage is unavailable.") } };
  $("#lexp").onclick = () => dlJson({ wwam_settings: 1, prefs: PREF, exported: new Date().toISOString() }, "wwam-settings.json");
  $("#limp").onchange = async e => { try { const o = JSON.parse(await e.target.files[0].text()), p = o && o.prefs;
    if (!p || typeof p !== "object") throw 0;
    const w = Array.isArray(p.watch) ? p.watch.filter(x => typeof x === "string" && /^[A-Z]{3}$/.test(x)).slice(0, 30) : [];
    PREF.watch = w; if (["globe", "flat", "table"].includes(p.mode)) PREF.mode = p.mode; if (typeof p.overlay === "string" && OVL[p.overlay]) PREF.overlay = p.overlay; if (typeof p.light === "boolean") PREF.light = p.light;
    savePref(); m(`Imported: ${w.length} watched countries.`) } catch (x) { m("That file is not a WWAM settings export.") } };
  $("#lclr").onclick = () => { try { for (const k of Object.keys(localStorage)) if (k.startsWith("wwam.")) localStorage.removeItem(k) } catch (x) { } PREF.watch = []; m("Cleared. Reload to start fresh.") };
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

/* ---------- compare: two to five countries side by side, with the daily archive ---------- */
let CMP = [], ARCH = null;
const PAL = [["#2a7f9e", ""], ["#d9534f", "6 3"], ["#c9b43f", "2 3"], ["#7a5cc4", "8 3 2 3"], ["#3fa66b", "1 2"]];   // colour plus dash: never colour alone
async function loadArchive() {
  if (ARCH) return ARCH;
  const idx = await j("data/archive.json").catch(() => null);
  const days = {};
  if (idx) for (const m of idx.months.slice(-3)) { const f = await j(m.url).catch(() => null); if (f) Object.assign(days, f.days) }
  return ARCH = { idx, days };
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
  $("#lgstat").innerHTML = (LG.jurisdictions || []).map(jx => `${esc(jx.name)}: ${jx.bills} tracked bills · source <a class="up" href="https://www.parl.ca/legisinfo/" target="_blank" rel="noopener noreferrer">${esc(jx.source)}</a>${jx.ok ? "" : ` · <span class="err">last update failed; showing the previous copy</span>`}`).join("<br>") + (LG.fetched ? ` · checked ${esc(LG.fetched.replace("T", " "))} UTC` : "") || "No legislation data yet.";
  $("#lgcat").innerHTML = `<option value="">All subjects</option>` + Object.entries(cats).map(([k, v]) => `<option value="${esc(k)}" ${k === lgc ? "selected" : ""}>${esc(v)}</option>`).join("");
  $("#lgstage").innerHTML = `<option value="">All stages</option>` + Object.entries(stages).map(([k, v]) => `<option value="${esc(k)}" ${k === lgs ? "selected" : ""}>${esc(v)}</option>`).join("");
  $("#lgq").value = lgq;
  $("#lgcat").onchange = e => { lgc = e.target.value; lgPage() }; $("#lgstage").onchange = e => { lgs = e.target.value; lgPage() }; $("#lgq").oninput = e => { lgq = e.target.value; draw2() };
  draw2();
  function draw2() {
    const q = lgq.toLowerCase(), rows = (LG.bills || []).filter(b => (!lgc || b.categories.includes(lgc)) && (!lgs || b.stage === lgs) && (!q || (b.number + " " + b.title + " " + b.long_title).toLowerCase().includes(q)));
    const cnt = {}; (LG.bills || []).forEach(b => cnt[b.stage] = (cnt[b.stage] || 0) + 1);
    $("#lgsum").innerHTML = Object.entries(stages).filter(([k]) => cnt[k]).map(([k, v]) => `<span class="tag">${esc(v.split(" (")[0])}: ${cnt[k]}</span>`).join(" ");
    $("#lgt").innerHTML = `<caption class="sr">Tracked bills</caption><tr><th scope="col">Bill</th><th scope="col">Title</th><th scope="col">Stage</th><th scope="col">Subjects</th><th scope="col">Introduced</th><th scope="col">Latest step</th></tr>` +
      (rows.map(b => `<tr><td><a class="up" href="${safe(b.url)}" target="_blank" rel="noopener noreferrer">${esc(b.number)}</a><br><span class="meta">${esc(b.session)}</span></td><td>${esc(b.title)}${b.title !== b.long_title ? `<br><span class="meta">${esc(b.long_title.slice(0, 160))}</span>` : ""}<br><span class="meta">${esc(b.type || "")}${b.sponsor ? " · sponsor " + esc(b.sponsor) : ""}</span></td><td><b>${esc((stages[b.stage] || b.stage).split(" (")[0])}</b><br><span class="meta">${esc(b.status || "")}</span></td><td>${b.categories.map(c => `<span class="tag">${esc(cats[c] || c)}</span>`).join(" ")}</td><td>${esc(b.dates.introduced || "")}</td><td>${esc(b.latest || "")}</td></tr>`).join("") || `<tr><td colspan="6" class="meta">No bills match.</td></tr>`);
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
