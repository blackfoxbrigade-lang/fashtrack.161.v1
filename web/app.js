/* World Wide Authoritarianism Monitor: front end. Reads data/*.json and imagery/ produced by the pipeline. */
const COMP = { violence: "Political violence", press: "Press freedom", courts: "Courts and law", elections: "Elections", minorities: "Minority rights" };
const TYPE = { violence: "Violence", press: "Media", courts: "Courts", elections: "Elections", minorities: "Minorities", context: "Context" };
const KIND = { city: "City", province: "Province or state", group: "Group", party: "Party", agency: "Agency", person: "Public figure" };
const $ = q => document.querySelector(q), $$ = q => document.querySelectorAll(q);
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const safe = u => /^https?:\/\//i.test(u) ? esc(u) : "#";
const col = s => s < 25 ? "#6fb3a0" : s < 45 ? "#c9b43f" : s < 65 ? "#e39a3b" : s < 82 ? "#d9534f" : "#a3195b";
const lab = s => s < 25 ? "Low" : s < 45 ? "Guarded" : s < 65 ? "Elevated" : s < 82 ? "High" : "Severe";
const ago = t => { const m = Math.max(0, Math.round((Date.now() / 1000 - t) / 60)); return m < 60 ? m + " min ago" : m < 1440 ? Math.round(m / 60) + " h ago" : Math.round(m / 1440) + " d ago" };
const j = u => fetch(u, { cache: "no-cache" }).then(r => { if (!r.ok) throw new Error(u); return r.json() });
const pill = (s, small) => `<span class="pill${small ? " sm" : ""}" style="background:${col(s)}">${s} ${lab(s)}</span>`;

let D = { c: {}, ev: [], pl: [], ent: [], meta: null, img: null, gen: null, site: {} }, LAND = [], NAME = {}, CEN = {}, PL = {}, ENT = {}, base = null, near = false;
const S = { co: true, cp: true, cn: true, cb: true, cl: true };
$("#legend").innerHTML = [["Low", "#6fb3a0"], ["Guarded", "#c9b43f"], ["Elevated", "#e39a3b"], ["High", "#d9534f"], ["Severe", "#a3195b"]].map(x => `<span><i style="background:${x[1]}"></i>${x[0]}</span>`).join("");

const spark = (v, c) => v && v.length ? `<svg viewBox="0 0 120 32" width="100%" height="34" role="img" aria-label="12 week trend"><polyline fill="none" stroke="${c}" stroke-width="2" points="${v.map((x, k) => `${k * 10.9},${30 - x * .28}`).join(" ")}"/></svg>` : "";
const toast = m => { const t = $("#toast"); t.textContent = m; t.style.display = "block"; clearTimeout(toast.t); toast.t = setTimeout(() => t.style.display = "none", 6000) };
const scored = () => Object.entries(D.c).map(([id, c]) => ({ id, ...c }));
const cname = id => (D.c[id] && D.c[id].name) || NAME[id] || id;
const evHtml = (list, n) => list.slice(0, n || 40).map(e => `<div class="ev"><span class="tag">${esc(TYPE[e.type] || e.type)}</span> <span class="src">${ago(e.ts)} · ${esc(e.source)}${e.n_src > 1 ? " · " + e.n_src + " outlets" : ""}</span><br><span class="hl"><a href="${safe(e.url)}" target="_blank" rel="noopener noreferrer">${esc(e.title)}</a></span></div>`).join("") || `<div class="ev meta">No recent stories.</div>`;
const watchHtml = w => w && w.length ? `<ul>${w.map(x => `<li class="hl"><a href="${safe(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a></li>`).join("")}</ul>` : `<p class="meta">No notable recent reports.</p>`;
const corrLink = () => { const s = D.site || {}; if (/^https?:\/\//.test(s.repo_url || "")) return `<a class="up" href="${esc(s.repo_url)}/issues/new/choose" target="_blank" rel="noopener noreferrer">Report a correction</a>`; if (/^[^\s@]+@[^\s@]+$/.test(s.corrections_email || "")) return `<a class="up" href="mailto:${esc(s.corrections_email)}">Report a correction</a>`; return `<span class="meta">Correction contact not configured</span>` };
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
  return `<svg viewBox="0 0 ${W} ${Hh + 14}" width="100%" role="img" aria-label="Classified stories per day, last 30 days">${bars}<text x="0" y="${Hh + 12}" font-size="7" fill="currentColor" opacity=".6">${a.days[0].slice(5)}</text><text x="${W}" y="${Hh + 12}" font-size="7" fill="currentColor" opacity=".6" text-anchor="end">${a.days[n - 1].slice(5)}</text></svg><div class="mini-legend">${legend}</div><div class="meta">${sum} stories in 30 days. The monitor started collecting in December 2026, so early days are thin.</div>`;
}
const SOC = { far_right: "Far right", far_left: "Far left", fascism: "Fascism", christian_nationalism: "Christian nationalism", populism: "Populism", techno_authoritarianism: "Techno-authoritarianism", press_freedom: "Press freedom", election_integrity: "Election integrity" };
function socialBlock() {
  const so = D.soc; if (!so || !so.series) return "";
  const rows = Object.entries(so.series).map(([k, v]) => ({ k, v, last: v[v.length - 1][1] })).sort((a, b) => b.last - a.last);
  const mx = Math.max(.01, ...rows.flatMap(r => r.v.map(p => p[1])));
  const sp = v => v.length < 2 ? "" : `<svg viewBox="0 0 80 20" width="80" height="20" aria-hidden="true"><polyline fill="none" stroke="var(--acc)" stroke-width="1.5" points="${v.map((p, i) => `${(i / (v.length - 1) * 78 + 1).toFixed(1)},${(19 - p[1] / mx * 17).toFixed(1)}`).join(" ")}"/></svg>`;
  return `<h3>Online conversation</h3><div class="meta">Mentions per 1,000 public Bluesky posts, sampled each run (${so.samples} sample${so.samples === 1 ? "" : "s"}, ${so.posts_total.toLocaleString()} posts). Counts only: no posts or accounts are stored. A rough signal, not a measure of support.</div>
  ${rows.map(r => `<div class="srow"><span>${esc(SOC[r.k] || r.k)}</span>${sp(r.v)}<b>${r.last.toFixed(1)}</b></div>`).join("")}`;
}

/* ---------- routing: every view and panel has a shareable hash URL ---------- */
const VIEWS = { map: "map", rankings: "rank", news: "news", data: "data", method: "method" };
function go(v) { $$("nav a").forEach(x => x.classList.toggle("on", x.dataset.v === v)); $$(".view").forEach(x => x.hidden = x.id !== v); if (v === "map") fit(); if (v === "rank") rk(); if (v === "news") stories(); if (v === "data") dataPage() }
function route() {
  const [a, ...r] = (location.hash.replace(/^#\/?/, "") || "map").split("/"), b = decodeURIComponent(r.join("/"));
  if (a === "c" && (NAME[b] || D.c[b])) return openCountry(b);
  if (a === "p" && PL[b]) return openPlace(b);
  if (a === "e" && ENT[b]) return openEntity(b);
  if (VIEWS[a] && a !== "map") return go(VIEWS[a]);
  go("map"); home(); view0();
}
window.addEventListener("hashchange", route);
document.addEventListener("click", e => { const s = e.target.closest("#share"); if (s) { const done = () => { s.textContent = "Copied" }; navigator.clipboard ? navigator.clipboard.writeText(location.href).then(done, () => toast(location.href)) : toast(location.href) } });

/* ---------- panel ---------- */
function home() {
  const sc = scored().sort((a, b) => b.score - a.score), day = Date.now() / 1000 - 86400;
  const risers = sc.filter(c => c.history_days >= 14 && c.delta >= 3).sort((a, b) => b.delta - a.delta).slice(0, 3);
  $("#panel").innerHTML = `<div class="bc">World</div><h2>Global overview</h2><div class="lvl">${D.gen ? "Updated " + ago(D.gen) : "No data yet"}</div>
  <div class="tiles"><div class="tile"><b>${sc.length}</b><span>countries scored</span></div><div class="tile"><b>${D.ev.filter(e => e.ts > day).length}</b><span>stories, last 24 h</span></div><div class="tile"><b>${D.pl.length}</b><span>provinces and cities</span></div><div class="tile"><b>${D.ent.length}</b><span>reviewed profiles</span></div></div>
  ${risers.length ? `<h3>Rising</h3>${risers.map(c => `<a class="wl" href="#/c/${esc(c.id)}"><span><b>${esc(c.name)}</b><br><span class="meta">+${c.delta} in 12 weeks</span></span>${spark(c.trend, col(c.score))}<b style="color:${col(c.score)};font-size:18px">${c.score}</b></a>`).join("")}` : ""}
  <h3>Highest risk</h3>${sc.slice(0, 8).map(c => `<a class="wl" href="#/c/${esc(c.id)}"><span><b>${esc(c.name)}</b><br><span class="meta">${lab(c.score)}${c.history_days >= 14 ? " · " + (c.delta >= 0 ? "+" : "") + c.delta + " in 12 weeks" : ""}</span></span>${spark(c.trend, col(c.score))}<b style="color:${col(c.score)};font-size:18px">${c.score}</b></a>`).join("") || `<p class="meta">No data yet. Run the update workflow, then reload (see README).</p>`}
  ${D.pl.length ? `<h3>Local hot spots</h3>${D.pl.slice(0, 5).map(p => `<a class="wl" href="#/p/${encodeURIComponent(p.id)}"><span><b>${esc(p.name)}</b><br><span class="meta">${esc(p.country)} · ${esc(KIND[p.kind])}</span></span><span></span><b style="color:${col(p.pressure)};font-size:18px">${p.pressure}</b></a>`).join("")}` : ""}
  ${D.act ? `<h3>Activity, last 30 days</h3>${activityChart()}` : ""}
  ${socialBlock()}
  <h3>Latest stories</h3>${evHtml(D.ev, 5)}`;
}
function openCountry(id, tab) {
  go("map"); if (CEN[id] && !QUIET) g.pointOfView({ lat: CEN[id][1], lng: CEN[id][0], altitude: 1.3 }, 900);
  tab = tab || "Overview"; const c = D.c[id], name = cname(id);
  if (!c) { $("#panel").innerHTML = `<div class="bc"><a href="#/map">World</a> › ${esc(name)}</div><h2>${esc(name)}</h2><div class="lvl">Country</div><p>No assessment yet. There is no baseline or enough recent coverage for this country.</p>`; return }
  const pls = D.pl.filter(p => p.iso3 === id), ents = D.ent.filter(e => e.iso3 === id);
  let h = `<div class="bc"><a href="#/map">World</a> › ${esc(name)}</div>${shareBtn()}<h2>${esc(name)}</h2><div class="lvl">Country · updated ${D.gen ? ago(D.gen) : "recently"}</div>
  <div class="score"><b>${c.score}</b><span class="pill" style="background:${col(c.score)}">${lab(c.score)}</span><div style="flex:1">${spark(c.trend, col(c.score))}<div class="meta">${c.history_days < 14 ? "Trend builds as the monitor runs" : (c.delta >= 0 ? "Up " : "Down ") + Math.abs(c.delta) + " points in 12 weeks"}</div></div></div>
  <div class="meta">${c.events30} events from ${c.sources30} outlets in 30 days · confidence ${esc(c.confidence)}</div>
  <div class="tabs">${[["Overview", ""], ["Places", pls.length], ["Events", ""], ["Profiles", ents.length]].map(x => `<button class="${x[0] === tab ? "on" : ""}" data-t="${x[0]}">${x[0]}${x[1] !== "" ? " (" + x[1] + ")" : ""}</button>`).join("")}</div>`;
  if (tab === "Overview") {
    h += Object.keys(COMP).map(k => `<div class="row"><span>${COMP[k]}</span><div class="trk"><i style="width:${c.components[k]}%;background:${col(c.components[k])}"></i></div><span>${c.components[k]}</span></div>`).join("");
    h += `<h3>How this score is built</h3><div class="kv"><span>${c.has_baseline ? "Baseline (V-Dem " + esc(D.meta && D.meta.baseline && D.meta.baseline.year) + ")" : "Baseline (no expert data, neutral prior)"}</span><b>${c.baseline}</b><span>Recent-event adjustment</span><b>${c.adjustment >= 0 ? "+" : ""}${c.adjustment}</b></div><h3>Things to watch</h3>${watchHtml(c.watch)}`;
  } else if (tab === "Places") {
    h += `<div class="note">Local pressure counts reports tagged to a place only. There is no expert baseline below country level, so read it next to the country score (${c.score}).</div>` +
      (pls.sort((a, b) => b.pressure - a.pressure).map(p => `<a class="wl" href="#/p/${encodeURIComponent(p.id)}"><span><b>${esc(p.name)}</b><span class="lvlp">${esc(KIND[p.kind])}</span><br><span class="meta">${p.events} events · ${p.sources} outlets</span></span><span></span><b style="color:${col(p.pressure)};font-size:18px">${p.pressure}</b></a>`).join("") || `<p class="meta">No places have enough reports yet (needs 2+ events from 2+ outlets).</p>`);
  } else if (tab === "Events") h += evHtml(D.ev.filter(e => e.iso3.includes(id)));
  else h += entList(ents);
  $("#panel").innerHTML = h; $$(".tabs button").forEach(b => b.onclick = () => openCountry(id, b.dataset.t));
}
const entList = ents => ents.sort((a, b) => b.activity - a.activity).map(e => `<a class="wl" href="#/e/${esc(e.id)}"><span><b>${esc(e.name)}</b><span class="lvlp">${esc(KIND[e.type] || e.type)}</span><br><span class="meta">${e.type === "person" ? esc(e.public_role) : esc((e.ideology || []).join(", ") || "reviewed profile")}</span></span><span></span><b style="color:${col(e.activity)};font-size:18px">${e.activity}</b></a>`).join("") || `<p class="meta">No reviewed profiles yet. Profiles appear only after human review with cited sources.</p>`;
function openPlace(id) {
  go("map"); const p = PL[id], c = D.c[p.iso3];
  if (!QUIET) g.pointOfView({ lat: p.lat, lng: p.lng, altitude: p.kind === "city" ? .45 : .8 }, 900);
  const kids = D.pl.filter(x => x.parent === id).sort((a, b) => b.pressure - a.pressure);
  $("#panel").innerHTML = `<div class="bc"><a href="#/map">World</a> › <a href="#/c/${esc(p.iso3)}">${esc(p.country)}</a>${p.parent ? ` › <a href="#/p/${encodeURIComponent(p.parent)}">${esc(p.parent_name)}</a>` : ""} › ${esc(p.name)}</div>${shareBtn()}
  <h2>${esc(p.name)}</h2><div class="lvl">${esc(KIND[p.kind])} in ${esc(p.country)}</div>
  <div class="score"><b>${p.pressure}</b>${pill(p.pressure, false).replace(/\d+ /, "")}<div class="meta" style="flex:1">Local pressure<br>${p.events} events from ${p.sources} outlets in 30 days</div></div>
  <div class="note">Local pressure counts reports tagged to this place only; it has no expert baseline. Country context: ${c ? `<a class="up" href="#/c/${esc(p.iso3)}">${esc(p.country)} scores ${c.score} (${lab(c.score)})</a>` : "not scored"}.</div>
  <div class="chips">${Object.entries(p.by_type).map(([t, n]) => `<span class="tag">${esc(TYPE[t] || t)} ${n}</span>`).join(" ")}</div>
  <h3>Things to watch</h3>${watchHtml(p.watch)}${kids.length ? `<h3>Places within</h3>${kids.map(k => `<a class="wl" href="#/p/${encodeURIComponent(k.id)}"><span><b>${esc(k.name)}</b></span><span></span><b style="color:${col(k.pressure)};font-size:18px">${k.pressure}</b></a>`).join("")}` : ""}
  <h3>Events</h3>${evHtml(D.ev.filter(e => (e.places || []).includes(id)))}`;
}
function openEntity(id) {
  go("map"); const e = ENT[id]; if (CEN[e.iso3] && !QUIET) g.pointOfView({ lat: CEN[e.iso3][1], lng: CEN[e.iso3][0], altitude: 1.3 }, 900);
  const ctry = D.c[e.iso3];
  $("#panel").innerHTML = `<div class="bc"><a href="#/map">World</a> › <a href="#/c/${esc(e.iso3)}">${esc(e.country)}</a> › ${esc(e.name)}</div>${shareBtn()}
  <h2>${esc(e.name)}</h2><div class="lvl"><span class="tag">${esc(KIND[e.type] || e.type)}</span> ${e.status && e.status !== "active" ? `<span class="tag">${esc(e.status)}</span>` : ""} ${e.type === "person" ? esc(e.public_role) : ""}</div>
  <div class="score"><b>${e.activity}</b>${pill(e.activity, false).replace(/\d+ /, "")}<div class="meta" style="flex:1">Documented-activity index<br>${e.n_events} linked reports from ${e.n_sources} outlets (90 days)</div></div>
  <div class="note">The index counts what has been reported about this ${e.type === "person" ? "person's public conduct" : "organisation"}. It is not a finding of guilt or intent.</div>
  ${(e.ideology || []).length ? `<div class="chips">${e.ideology.map(t => `<span class="tag">Ideology: ${esc(t)}</span>`).join(" ")}<span class="meta">descriptive only; does not change any score</span></div>` : ""}
  ${e.summary ? `<p>${esc(e.summary)}</p>` : ""}
  ${(e.claims || []).length ? `<h3>Documented actions</h3>${e.claims.slice().sort((a, b) => b.date.localeCompare(a.date)).map(c => `<div class="claim"><span class="tag">${esc(TYPE[c.category] || c.category)}</span> <span class="meta">${esc(c.date)}</span><br>${esc(c.text)} <a class="up" href="${safe(c.source)}" target="_blank" rel="noopener noreferrer">source</a></div>`).join("")}` : ""}
  ${e.response ? `<h3>Response</h3><p>${esc(e.response.text)} <a class="up" href="${safe(e.response.source)}" target="_blank" rel="noopener noreferrer">source</a></p>` : ""}
  <h3>Recent reports</h3>${evHtml(e.events.map(x => ({ ...x, n_src: 1 })))}
  <h3>Sources</h3><ul>${e.sources.map(u => `<li><a class="up" href="${safe(u)}" target="_blank" rel="noopener noreferrer">${esc(u.replace(/^https?:\/\//, "").slice(0, 70))}</a></li>`).join("")}</ul>
  <p class="meta">Reviewed by ${esc(e.reviewed_by)} on ${esc(e.reviewed_on)}. ${corrLink()}</p>`;
}

/* ---------- globe ---------- */
let H = null;
const g = Globe()($("#gl")).backgroundColor("rgba(0,0,0,0)").atmosphereColor("#7fb7c9").atmosphereAltitude(.2)
  .polygonCapColor(d => { const s = D.c[d.id]; return S.co && s ? col(s.score) + (H === d ? "e0" : "a0") : H === d ? "rgba(93,182,214,.3)" : "rgba(0,0,0,0)" })
  .polygonSideColor(() => "rgba(0,0,0,0)").polygonStrokeColor(() => S.cb ? "rgba(255,255,255,.4)" : "rgba(0,0,0,0)")
  .polygonAltitude(d => D.c[d.id] ? .006 : .003)
  .polygonLabel(d => { const s = D.c[d.id]; return `<div style="font:13px Public Sans,sans-serif;background:#07131aee;color:#e6edf0;padding:4px 8px;border-radius:4px">${esc(d.properties.name)}${s ? ": " + s.score + " (" + lab(s.score) + ")" : ""}</div>` })
  .onPolygonHover(d => { H = d; g.polygonCapColor(g.polygonCapColor()) })
  .onPolygonClick(d => { location.hash = "#/c/" + d.id })
  .pointLat("lat").pointLng("lng").pointColor(d => col(d.pressure)).pointAltitude(d => .012 + d.pressure / 1400)
  .pointRadius(d => (d.kind === "city" ? .28 : .42) + d.pressure / 300).pointResolution(8)
  .pointLabel(d => `<div style="font:13px Public Sans,sans-serif;background:#07131aee;color:#e6edf0;padding:4px 8px;border-radius:4px">${esc(d.name)}, ${esc(d.country)}<br>Local pressure ${d.pressure} (${lab(d.pressure)})</div>`)
  .onPointClick(d => { location.hash = "#/p/" + encodeURIComponent(d.id) })
  .labelLat(d => d.la).labelLng(d => d.lo).labelText(d => d.t).labelSize(d => d.s).labelDotRadius(0).labelAltitude(.02).labelColor(() => "#fff").labelResolution(2)
  .onLabelClick(d => { location.hash = d.h })
  .ringLat(d => d.la).ringLng(d => d.lo).ringColor(() => t => `rgba(217,83,79,${1 - t})`).ringMaxRadius(5).ringPropagationSpeed(2).ringRepeatPeriod(1600)
  .onZoom(p => { const n = p.altitude < 1.3; if (n !== near) { near = n; overlays() } });
g.globeMaterial().color.set("#0b2230");
let QUIET = false;
const view0 = () => { if (!QUIET) g.pointOfView({ lat: 25, lng: 20, altitude: 2.4 }, 900) };
function fit() { const e = $("#gl"); g.width(e.clientWidth).height(e.clientHeight) }
new ResizeObserver(fit).observe($("#gl")); fit();
function overlays() {
  const sc = scored().filter(c => CEN[c.id]);
  const labels = !S.cl ? [] : near ? D.pl.slice(0, 60).map(p => ({ la: p.lat, lo: p.lng, t: p.name, s: .45, h: "#/p/" + encodeURIComponent(p.id) }))
    : sc.sort((a, b) => b.score - a.score).slice(0, 14).map(c => ({ la: CEN[c.id][1], lo: CEN[c.id][0], t: c.name, s: .9, h: "#/c/" + c.id }));
  g.labelsData(labels).pointsData(S.cp ? D.pl : []).ringsData(sc.filter(c => c.adjustment >= 6).map(c => ({ la: CEN[c.id][1], lo: CEN[c.id][0] })));
}
function centroid(f) {
  const r = f.geometry.type === "Polygon" ? f.geometry.coordinates[0] : f.geometry.coordinates.reduce((a, b) => b[0].length > a.length ? b[0] : a, []);
  return [r.reduce((a, p) => a + p[0], 0) / r.length, r.reduce((a, p) => a + p[1], 0) / r.length];
}

/* ---------- globe imagery: real NASA mosaic if available, generated texture otherwise; live day/night ---------- */
const SMALL = matchMedia("(max-width: 820px)").matches, W = SMALL ? 2048 : 4096, HT = W / 2;
const cv = document.createElement("canvas"); cv.width = W; cv.height = HT;
const bcv = document.createElement("canvas"); bcv.width = W; bcv.height = HT;      // base imagery, drawn once
const MW = 360, MH = 180, mcv = document.createElement("canvas"); mcv.width = MW; mcv.height = MH;   // night mask
const ss = (a, b, x) => { x = Math.max(0, Math.min(1, (x - a) / (b - a))); return x * x * (3 - 2 * x) };
function sun() { const t = Date.now() / 86400000 + 2440587.5 - 2451545, r = Math.PI / 180, L = 280.46 + .9856474 * t, gm = (357.528 + .9856003 * t) * r, lam = (L + 1.915 * Math.sin(gm) + .02 * Math.sin(2 * gm)) * r, ep = (23.439 - 4e-7 * t) * r; const dec = Math.asin(Math.sin(ep) * Math.sin(lam)), ra = Math.atan2(Math.cos(ep) * Math.sin(lam), Math.cos(lam)) / r, gst = 280.46061837 + 360.98564736629 * t; return { dec, lng: (((ra - gst) % 360) + 540) % 360 - 180 } }
function paint() {
  if (!base) return; const t0 = performance.now(), c = cv.getContext("2d");
  c.drawImage(bcv, 0, 0);
  if (S.cn) {
    // 64,800 mask pixels instead of 8 million image pixels; the browser scales the mask smoothly
    const s = sun(), r = Math.PI / 180, sd = Math.sin(s.dec), cd = Math.cos(s.dec), m = mcv.getContext("2d"), o = m.createImageData(MW, MH), d = o.data;
    for (let y = 0; y < MH; y++) { const la = (90 - (y + .5) / MH * 180) * r, a = Math.sin(la) * sd, b = Math.cos(la) * cd; for (let x = 0; x < MW; x++) { const f = ss(-.1, .1, a + b * Math.cos(((x + .5) / MW * 360 - 180 - s.lng) * r)), i = (y * MW + x) * 4; d[i] = 3; d[i + 1] = 9; d[i + 2] = 22; d[i + 3] = (1 - f) * 220 } }
    m.putImageData(o, 0, 0); c.imageSmoothingEnabled = true; c.drawImage(mcv, 0, 0, W, HT);
  }
  // After the first upload, update the globe's existing texture in place: no JPEG re-encode, no reload.
  const tex = TEX();
  if (tex) { tex.image = cv; tex.needsUpdate = true } else g.globeImageUrl(cv.toDataURL("image/jpeg", .9));
  PERF.paint_ms = Math.round(performance.now() - t0); PERF.paint_mode = tex ? "texture" : "dataurl";
}
function TEX() { try { const m = g.globeMaterial().map; return m && m.image ? m : null } catch (e) { return null } }
const PERF = {}; window.__perf = PERF;
function generated() {
  const c = cv.getContext("2d"), gr = c.createLinearGradient(0, 0, 0, HT); gr.addColorStop(0, "#0f3a55"); gr.addColorStop(.5, "#0a3a5e"); gr.addColorStop(1, "#0f3a55"); c.fillStyle = gr; c.fillRect(0, 0, W, HT); c.fillStyle = "#4b6b45";
  LAND.forEach(f => { c.beginPath(); (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).forEach(po => po.forEach(r => r.forEach((p, i) => { const x = (p[0] + 180) / 360 * W, y = (90 - p[1]) / 180 * HT; i ? c.lineTo(x, y) : c.moveTo(x, y) }))); c.fill("evenodd") });
  bcv.getContext("2d").drawImage(cv, 0, 0); base = true; paint(); $("#imgnote").textContent = "Imagery: generated fallback (real imagery not found)";
}
function loadImagery() {
  // Small image first (fast first paint), then full resolution on large screens. Canvas size never changes.
  const d = D.img && D.img.date, credit = (d ? "Imagery: NASA VIIRS daily mosaic, " + d : "Imagery: NASA Blue Marble (daily mosaic unavailable)") + ". Credit: NASA EOSDIS GIBS.";
  const v = Math.floor(Date.now() / 3.6e6);
  const get = (src, next) => { const im = new Image(); im.crossOrigin = "anonymous";
    im.onload = () => { bcv.getContext("2d").drawImage(im, 0, 0, W, HT); base = true; if (!PERF.imagery_ms) PERF.imagery_ms = Math.round(performance.now() - PERF.t_img); paint(); $("#imgnote").textContent = credit; if (next) next() };
    im.onerror = () => { if (!base && LAND.length) generated() }; im.src = src };
  PERF.t_img = performance.now();
  get("imagery/earth-2k.jpg?" + v, SMALL ? null : () => setTimeout(() => get("imagery/earth.jpg?" + v, null), 300));
}

/* ---------- boot ---------- */
try {
  const t = Datamap.prototype.worldTopo, [sx, sy] = t.transform.scale, [tx, ty] = t.transform.translate;
  const arcs = t.arcs.map(a => { let x = 0, y = 0; return a.map(p => [(x += p[0]) * sx + tx, (y += p[1]) * sy + ty]) });
  const ring = r => r.flatMap(i => i < 0 ? arcs[~i].slice().reverse() : arcs[i]);
  LAND = t.objects.world.geometries.filter(o => o.id !== "ATA").map(o => ({ type: "Feature", id: o.id, properties: o.properties, geometry: { type: o.type, coordinates: o.type === "Polygon" ? o.arcs.map(ring) : o.arcs.map(p => p.map(ring)) } }));
  LAND.forEach(f => { NAME[f.id] = f.properties.name; CEN[f.id] = centroid(f) });
  g.polygonsData(LAND);
} catch (e) { toast("Country borders could not load.") }

const opt = u => j(u).catch(() => null);
const FILES = ["data/countries.json", "data/events.json", "data/places.json", "data/entities.json", "data/meta.json", "imagery/meta.json", "site.json", "data/activity.json", "data/social.json"];
function apply([c, e, p, n, m, i, s, a, so]) {
  if (a) D.act = a; if (so) D.soc = so;
  if (c) { D.c = c.countries; D.gen = Date.parse(c.generated) / 1000 }
  if (e) D.ev = e.events; if (p) D.pl = p.places; if (n) D.ent = n.entities; if (m) D.meta = m; if (i) D.img = i; if (s) D.site = s;
  PL = {}; ENT = {}; D.pl.forEach(x => PL[x.id] = x); D.ent.forEach(x => ENT[x.id] = x);
  status(!!c);
  $("#corr").innerHTML = `Errors are fixed openly and subjects of a profile may respond; responses are published beside the profile. ${corrLink()}`;
  g.polygonCapColor(g.polygonCapColor()); overlays();
}
function status(have) {
  const hours = D.gen ? (Date.now() / 1000 - D.gen) / 3600 : 0, bar = $("#bar");
  bar.className = "bar " + (!have || hours > 4 ? "stale" : "ok");
  bar.innerHTML = !have ? `No data found yet. Run the update workflow, then reload (see README).` : hours > 4 ? `Data is ${Math.round(hours)} hours old: the latest hourly update may have failed. Showing the last good data.` : `<span class="live-dot" aria-hidden="true"></span>Live · updated ${ago(D.gen)} · ${Object.keys(D.c).length} countries · ${D.pl.length} places · ${D.ev.length} recent stories`;
}
Promise.all(FILES.map(opt)).then(r => { PERF.data_ms = Math.round(performance.now()); apply(r); route(); loadImagery(); });
// Live: check for a new pipeline run every 2 minutes (and when the tab becomes visible); update in place, keep the view.
async function refresh() {
  const m = await j("data/meta.json").catch(() => null);
  if (!m || !D.meta || m.generated === D.meta.generated) { status(Object.keys(D.c).length > 0); return }
  const before = new Set(D.ev.map(e => e.id)), r = await Promise.all(FILES.map(opt));
  apply(r); const fresh = D.ev.filter(e => !before.has(e.id)).length;
  QUIET = true; try { route() } finally { QUIET = false }
  if (D.img && D.img.date && $("#imgnote").textContent.indexOf(D.img.date) < 0) loadImagery();
  toast(fresh ? `Updated: ${fresh} new ${fresh === 1 ? "story" : "stories"}` : "Updated with the latest scores");
}
setInterval(refresh, 120000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh() });
setInterval(() => { $("#clock").textContent = "Live " + new Date().toISOString().slice(11, 19) + " UTC" }, 1000);
setInterval(() => { if (base) paint() }, 3e5);
const ct = g.controls(); ct.autoRotateSpeed = .25;
const setRot = () => ct.autoRotate = $("#cr").checked && !matchMedia("(prefers-reduced-motion: reduce)").matches; setRot();
$("#globe").addEventListener("pointerdown", () => { ct.autoRotate = false; $("#cr").checked = false });
$("#lbtn").onclick = () => { const l = $("#lay"), o = l.style.display !== "block"; l.style.display = o ? "block" : "none"; $("#lbtn").setAttribute("aria-expanded", o) };
$("#cn").onchange = e => { S.cn = e.target.checked; paint() };
$("#co").onchange = e => { S.co = e.target.checked; g.polygonCapColor(g.polygonCapColor()) };
$("#cb").onchange = e => { S.cb = e.target.checked; g.polygonStrokeColor(g.polygonStrokeColor()) };
$("#cl").onchange = e => { S.cl = e.target.checked; overlays() };
$("#cp").onchange = e => { S.cp = e.target.checked; overlays() };
$("#cr").onchange = setRot;
if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost")) navigator.serviceWorker.register("sw.js").catch(() => { });

/* ---------- search ---------- */
let sel = -1, hits = [];
function find(v) {
  v = v.trim().toLowerCase(); if (v.length < 2) return [];
  const a = Object.entries(NAME).filter(([id, n]) => n.toLowerCase().includes(v)).slice(0, 5).map(([id, n]) => ({ n, k: D.c[id] ? "Country · " + D.c[id].score : "Country", h: "#/c/" + id }));
  const pl = D.pl.filter(p => p.name.toLowerCase().includes(v)).slice(0, 4).map(p => ({ n: p.name, k: KIND[p.kind] + " · " + p.country, h: "#/p/" + encodeURIComponent(p.id) }));
  const en = D.ent.filter(x => x.name.toLowerCase().includes(v) || (x.aliases || []).some(al => al.toLowerCase() === v)).slice(0, 4).map(x => ({ n: x.name, k: KIND[x.type] + " · " + x.country, h: "#/e/" + x.id }));
  const ev = D.ev.filter(e => e.title.toLowerCase().includes(v)).slice(0, 3).map(e => ({ n: e.title.slice(0, 70), k: "Story", h: "#/news", q: v }));
  return [...a, ...pl, ...en, ...ev];
}
function draw() { const r = $("#res"); r.style.display = hits.length ? "block" : "none"; r.innerHTML = hits.map((h, i) => `<button role="option" class="${i === sel ? "on" : ""}" data-i="${i}"><span>${esc(h.n)}</span><span class="meta">${esc(h.k)}</span></button>`).join(""); $$("#res button").forEach(b => b.onclick = () => choose(+b.dataset.i)) }
function choose(i) { const h = hits[i]; if (!h) return; if (h.q) { nq = h.q } $("#q").value = ""; hits = []; draw(); if (location.hash === h.h) route(); else location.hash = h.h }
$("#q").oninput = e => { hits = find(e.target.value); sel = -1; draw() };
$("#q").onkeydown = e => { if (e.key === "ArrowDown") { sel = Math.min(hits.length - 1, sel + 1); draw(); e.preventDefault() } else if (e.key === "ArrowUp") { sel = Math.max(0, sel - 1); draw(); e.preventDefault() } else if (e.key === "Enter" && hits.length) choose(Math.max(0, sel)); else if (e.key === "Escape") { hits = []; draw() } };
document.addEventListener("click", e => { if (!e.target.closest(".sw")) { hits = []; draw() } });

/* ---------- rankings ---------- */
let rtab = "Countries", sk = "score", sd = 1, lf = "All";
function rk() {
  $("#rtabs").innerHTML = ["Countries", "Provinces and cities", "Groups and public figures"].map(t => `<button class="${t === rtab ? "on" : ""}">${t}</button>`).join("");
  $$("#rtabs button").forEach(b => b.onclick = () => { rtab = b.textContent; sk = rtab === "Countries" ? "score" : rtab === "Provinces and cities" ? "pressure" : "activity"; sd = 1; lf = "All"; rk() });
  const th = (k, t) => `<th><button data-k="${k}">${t}${sk === k ? (sd > 0 ? " ▼" : " ▲") : ""}</button></th>`;
  const sortBy = (rows, key) => rows.sort((a, b) => key === "name" ? a.name.localeCompare(b.name) * sd : ((b[key] || 0) - (a[key] || 0)) * sd);
  let html = "";
  if (rtab === "Countries") {
    let rows = scored(); if (lf === "Severe and high") rows = rows.filter(c => c.score >= 65); if (lf === "Rising") rows = rows.filter(c => c.history_days >= 14 && c.delta > 0);
    $("#rmeta").textContent = "Overall risk 0 to 100 from baseline plus recent events. Select a row to open it on the map.";
    $("#rc").innerHTML = ["All", "Severe and high", "Rising"].map(t => `<button class="${t === lf ? "on" : ""}">${t}</button>`).join("");
    $$("#rc button").forEach(b => b.onclick = () => { lf = b.textContent; rk() });
    html = `<tr><th>#</th>${th("name", "Country")}${th("score", "Score")}<th>Top concern</th>${th("delta", "12 weeks")}</tr>` + sortBy(rows, sk).map((c, i) => { const top = Object.entries(c.components).sort((a, b) => b[1] - a[1])[0]; return `<tr class="r" data-h="#/c/${esc(c.id)}" tabindex="0"><td>${i + 1}</td><td><b>${esc(c.name)}</b></td><td>${pill(c.score, true)}</td><td class="meta">${COMP[top[0]]}</td><td>${c.history_days >= 14 ? (c.delta >= 0 ? "+" : "") + c.delta : "n/a"}</td></tr>` }).join("");
  } else if (rtab === "Provinces and cities") {
    $("#rmeta").textContent = "Local pressure from reports tagged to each place. No expert baseline exists below country level.";
    $("#rc").innerHTML = "";
    html = `<tr><th>#</th>${th("name", "Place")}<th>Level</th>${th("pressure", "Local pressure")}${th("events", "Events")}<th>Country score</th></tr>` + (sortBy(D.pl.slice(), sk).map((p, i) => `<tr class="r" data-h="#/p/${encodeURIComponent(p.id)}" tabindex="0"><td>${i + 1}</td><td><b>${esc(p.name)}</b><br><span class="meta">${esc(p.country)}</span></td><td>${esc(KIND[p.kind])}</td><td>${pill(p.pressure, true)}</td><td>${p.events}</td><td>${D.c[p.iso3] ? D.c[p.iso3].score : "n/a"}</td></tr>`).join("") || `<tr><td colspan="6" class="meta">No places have enough reports yet.</td></tr>`);
  } else {
    $("#rmeta").textContent = "Reviewed profiles ranked by documented activity: what has been reported in 90 days, not guilt or intent.";
    $("#rc").innerHTML = "";
    html = `<tr><th>#</th>${th("name", "Profile")}<th>Type</th>${th("activity", "Activity")}${th("n_events", "Reports")}</tr>` + (sortBy(D.ent.slice(), sk).map((e, i) => `<tr class="r" data-h="#/e/${esc(e.id)}" tabindex="0"><td>${i + 1}</td><td><b>${esc(e.name)}</b><br><span class="meta">${esc(e.country)}</span></td><td>${esc(KIND[e.type] || e.type)}</td><td>${pill(e.activity, true)}</td><td>${e.n_events}</td></tr>`).join("") || `<tr><td colspan="5" class="meta">No reviewed profiles yet. See docs/EDITORIAL_POLICY.md to add one.</td></tr>`);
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
    `<input class="sel" id="newsq" placeholder="Filter headlines" value="${esc(nq)}">`;
  $$("#chips button").forEach(b => b.onclick = () => { nf = b.dataset.t; stories() });
  $("#nsel").onchange = e => { nc = e.target.value; stories() }; $("#nso").onchange = e => { nsort = e.target.value; stories() };
  $("#newsq").oninput = e => { nq = e.target.value; list(); };
  list();
  function list() {
    const q = nq.toLowerCase();
    let l = D.ev.filter(e => (nf === "All" || e.type === nf) && (!nc || e.iso3.includes(nc)) && (!q || e.title.toLowerCase().includes(q)));
    if (nsort === "top") l = l.slice().sort((a, b) => (b.n_src * 3 + b.sev) - (a.n_src * 3 + a.sev) || b.ts - a.ts);
    let day = "", h = "";
    l.forEach(e => {
      const d = new Date(e.ts * 1000).toISOString().slice(0, 10); if (nsort === "new" && d !== day) { day = d; h += `<div class="day">${d}</div>` }
      const where = [...(e.places || []).filter(p => PL[p] && PL[p].kind === "city").map(p => PL[p].name), ...e.iso3.map(cname)].join(", ");
      h += `<div class="story"><span class="tag">${esc(TYPE[e.type] || e.type)}</span> <span class="meta">${esc(where)} · ${ago(e.ts)} · ${esc(e.source)}${e.n_src > 1 ? " · " + e.n_src + " outlets" : ""}</span><h4 class="hl"><a href="${safe(e.url)}" target="_blank" rel="noopener noreferrer">${esc(e.title)}</a></h4>${(e.ideo || []).length ? `<span class="src">Mentions: ${esc(e.ideo.join(", "))}</span>` : ""}</div>`;
    });
    $("#stories").innerHTML = h || `<p class="meta">No stories match.</p>`;
  }
}

/* ---------- data page ---------- */
function dataPage() {
  const files = [["countries.csv", "Country scores and indicators"], ["places.csv", "Provinces and cities, local pressure"], ["events.csv", "Recent classified stories (headline and link)"], ["data/countries.json", "Country scores with trends and sources"], ["data/places.json", "Provinces and cities"], ["data/events.json", "Stories"], ["data/entities.json", "Reviewed group and public-figure profiles"], ["data/meta.json", "Run statistics and source health"], ["feed.xml", "Atom feed of significant recent stories"]];
  $("#dl").innerHTML = files.map(f => `<a href="${f[0].startsWith("data/") || f[0] === "feed.xml" ? f[0] : "data/" + f[0]}"><span>${esc(f[0])}</span><span class="meta">${esc(f[1])}</span></a>`).join("");
  const src = D.meta ? D.meta.sources : [];
  $("#health").innerHTML = D.meta ? `<p>Last run ${esc(D.meta.generated)} (${D.meta.seconds}s). Baseline year ${esc(D.meta.baseline && D.meta.baseline.year)}, gazetteer ${esc(D.meta.gazetteer)} places.</p>` + (src.length ? `<table>${src.map(s => `<tr><td>${esc(s.name)}</td><td>${s.ok ? "ok" : "<span class='err'>failed</span>"}</td><td>${s.count}</td></tr>`).join("")}</table>` : "") : "No pipeline status available.";
}
