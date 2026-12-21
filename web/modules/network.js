/* WWAM network map. Loaded on first use, after app.js; classic script sharing app.js's global scope (no build step).
   Reads data/network.json: documented connections only (bloc memberships, US FARA registrations, owner-approved profile
   links), each with dates and a source. Two views: the bloc overview and a focus view (one node in the middle, its
   connections on a shell around it). Drawn in 3D on a canvas (positions precomputed by pipeline/network.py; orbit, zoom,
   select) or, on request or without canvas support, as a flat SVG. Every view has a text list, which is the accessible
   way through the map. */
let NET = null, NETF = "", NETZ = null, NETZOOM2D = () => { };
const NETOPT = { member_of: true, foreign_agent: true, profile: true, ended: false, histOnly: false, year: 0, region: "",
  kinds: { security: true, political: true, economic: true, regional: false } };
let NETPLAY = null;
const NOWY = new Date().getUTCFullYear();
const yr = d => d ? +d.slice(0, 4) : null;
// a relationship was active in year y if one of its periods covers that year (unknown starts count from the first record)
const netActiveIn = (e, y) => (e.periods && e.periods.length ? e.periods : [e]).some(p => (yr(p.since) || 0) <= y && (p.until == null || yr(p.until) >= y));
const netRegionOk = id => { if (!NETOPT.region || typeof REG === "undefined" || !REG) return true; const n = NET.by[id]; if (!n || n.type !== "government") return true; return (REG.countries[id] || [])[0] === NETOPT.region };
const NETSTYLE = {   // never colour alone: each type also has its own line pattern and marker shape
  member_of: { col: "#5ea9c9", dash: "", label: "Member of a bloc" },
  foreign_agent: { col: "#e39a3b", dash: "6 4", label: "Registered to act for a government (US FARA)" },
  profile: { col: "#c983d6", dash: "2 3", label: "Profile link (funding, affiliation, alliance, ownership; owner-approved, sourced)" }
};
const netKind = t => t === "member_of" || t === "foreign_agent" ? t : "profile";
const netActive = e => !e.until;
const netSvg = (tag, a) => { const el = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const k in a) el.setAttribute(k, a[k]); return el };

async function netPage() {
  if (!NET) {
    $("#netside").innerHTML = `<p class="meta">Loading the network…</p>`;
    NET = await j("data/network.json" + (REL.cur ? "?r=" + encodeURIComponent(REL.cur.release_id) : "")).catch(() => null);
    if (NET && NET.nodes) { NET.by = Object.fromEntries(NET.nodes.map(n => [n.id, n])); NET.adj = {}; NET.edges.forEach(e => { (NET.adj[e.source] = NET.adj[e.source] || []).push(e); (NET.adj[e.target] = NET.adj[e.target] || []).push(e) }) }
  }
  if (!NET || !(NET.nodes || []).length) {
    $("#netsvg").innerHTML = ""; $("#netctl").innerHTML = "";
    $("#netside").innerHTML = `<p class="meta">No connections are published yet. The sources are read once a week${NET && NET.status ? ": " + esc(Object.values(NET.status).join("; ")) : ""}.</p>`;
    return;
  }
  if (NETQ !== null) { NETF = NET.by[NETQ] ? NETQ : ""; NETQ = null }
  $$(".netzoom button[data-z]").forEach(b => b.onclick = () => { const z = b.dataset.z; if (netFlat()) NETZOOM2D(z); else if (z === "in") n3Zoom(N3.cam.dist / 1.3); else if (z === "out") n3Zoom(N3.cam.dist * 1.3); else n3Reset() });
  $("#netimg").onclick = netSaveImage;
  $$(".netmode button").forEach(b => { b.hidden = !N3.ok; b.onclick = () => { PREF.net2d = b.dataset.m === "flat"; savePref(); netDraw() } });
  netControls(); netDraw();
}

function netStopPlay() { if (NETPLAY) clearInterval(NETPLAY); NETPLAY = null }
function netMinYear() {
  if (NET && !NET.minYear) NET.minYear = Math.max(1945, Math.min(...NET.edges.flatMap(e => (e.periods || [e]).map(p => yr(p.since) || NOWY))));
  return (NET && NET.minYear) || 1945;
}
function netControls() {
  const names = NET.nodes.filter(n => n.degree).map(n => `<option value="${esc(n.name)}">`).join("");
  const kinds = Object.keys(NETOPT.kinds).map(k => `<label><input type="checkbox" data-kind="${k}" ${NETOPT.kinds[k] ? "checked" : ""}> ${k[0].toUpperCase() + k.slice(1)} blocs</label>`).join(" ");
  $("#netctl").innerHTML = `<label class="meta" for="netq">Focus on</label> <input class="sel" id="netq" list="netlist" placeholder="A country, bloc or firm" value="${esc(NETF ? NET.by[NETF].name : "")}"><datalist id="netlist">${names}</datalist>
    ${NETF ? `<button type="button" class="share" style="position:static" id="netall">Show all blocs</button>` : ""}
    <span>${Object.entries(NETSTYLE).map(([k, s]) => `<label><input type="checkbox" data-t="${k}" ${NETOPT[k] ? "checked" : ""}> ${esc(s.label.split(" (")[0])}</label>`).join(" ")}</span>
    <label><input type="checkbox" id="netended" ${NETOPT.ended ? "checked" : ""}> Include ended connections</label>
    <label><input type="checkbox" id="nethist" ${NETOPT.histOnly ? "checked" : ""}> Ended connections only</label>
    <label>Region <select class="sel" id="netreg"><option value="">All</option>${["Africa", "Americas", "Asia", "Europe", "Oceania"].map(r => `<option ${NETOPT.region === r ? "selected" : ""}>${r}</option>`).join("")}</select></label>
    <span class="netyear"><label for="nety">As of</label> <input type="range" id="nety" min="${netMinYear()}" max="${NOWY}" value="${NETOPT.year || NOWY}" aria-valuetext="${NETOPT.year || "today"}">
    <output id="netyo">${NETOPT.year || "today"}</output> <button type="button" class="share" style="position:static" id="netplay" aria-pressed="${!!NETPLAY}">${NETPLAY ? "Stop" : "Play"}</button>${NETOPT.year ? ` <button type="button" class="share" style="position:static" id="netnow">Today</button>` : ""}</span>
    ${NETF ? "" : `<span class="meta">Overview:</span> ${kinds}`}`;
  $("#netq").onchange = e => { const v = e.target.value.trim().toLowerCase(), n = NET.nodes.find(x => x.name.toLowerCase() === v) || NET.nodes.find(x => x.degree && x.name.toLowerCase().startsWith(v)); if (n) location.hash = "#/network/" + encodeURIComponent(n.id) };
  if ($("#netall")) $("#netall").onclick = () => { location.hash = "#/network" };
  $$("#netctl input[data-t]").forEach(c => c.onchange = () => { NETOPT[c.dataset.t] = c.checked; NETZ = null; netDraw() });
  $$("#netctl input[data-kind]").forEach(c => c.onchange = () => { NETOPT.kinds[c.dataset.kind] = c.checked; NETZ = null; netDraw() });
  $("#netended").onchange = e => { NETOPT.ended = e.target.checked; NETZ = null; netDraw() };
  $("#nethist").onchange = e => { NETOPT.histOnly = e.target.checked; NETZ = null; netDraw() };
  $("#netreg").onchange = e => { NETOPT.region = e.target.value; NETZ = null; regP().then(() => { netControls(); netDraw() }) };
  const setYear = y => { NETOPT.year = y >= NOWY ? 0 : y; NETZ = null; $("#netyo").textContent = NETOPT.year || "today"; $("#nety").setAttribute("aria-valuetext", NETOPT.year || "today"); netDraw() };
  $("#nety").oninput = e => setYear(+e.target.value);
  $("#nety").onchange = () => netControls();
  if ($("#netnow")) $("#netnow").onclick = () => { netStopPlay(); setYear(NOWY); netControls() };
  $("#netplay").onclick = () => {
    if (NETPLAY) { netStopPlay(); netControls(); return }
    let y = NETOPT.year && NETOPT.year < NOWY ? NETOPT.year : netMinYear();
    const step = () => { if (y > NOWY || $("#network").hidden) { netStopPlay(); netControls(); return } $("#nety").value = y; setYear(y); y += 1 };
    NETPLAY = setInterval(step, RM() ? 1600 : 900); step(); netControls();
  };
}

const netShown = e => NETOPT[netKind(e.type)] && netRegionOk(e.source) && netRegionOk(e.target) && (
  NETOPT.year ? netActiveIn(e, NETOPT.year) : NETOPT.histOnly ? !netActive(e) : (NETOPT.ended || netActive(e)));

const NTORD = { bloc: 0, government: 1, organisation: 2, firm: 3 };
function netSelect() {
  // the nodes and connections in the current view (shared by the 3D and flat drawings and the caption)
  let nodes, edges;
  if (NETF) {
    edges = (NET.adj[NETF] || []).filter(netShown);
    const nb = [...new Set(edges.map(e => e.source === NETF ? e.target : e.source))].map(id => NET.by[id]).filter(Boolean)
      .sort((a, b) => (NTORD[a.type] ?? 9) - (NTORD[b.type] ?? 9) || a.name.localeCompare(b.name));
    nodes = [NET.by[NETF], ...nb];
  } else {
    edges = NET.edges.filter(e => e.type === "member_of" && netShown(e) && NETOPT.kinds[(NET.by[e.target] || {}).kind]);
    if (NETOPT.foreign_agent) edges = edges.concat(NET.edges.filter(e => e.type === "foreign_agent" && netShown(e) && (NET.by[e.target] || {}).score >= 65));
    if (NETOPT.profile) edges = edges.concat(NET.edges.filter(e => netKind(e.type) === "profile" && netShown(e)));
    nodes = [...new Set(edges.flatMap(e => [e.source, e.target]))].map(id => NET.by[id]).filter(Boolean);
  }
  return { nodes, edges };
}
const netFlat = () => !!PREF.net2d || !N3.ok;

function netDraw() {
  const { nodes, edges } = netSelect(), flat = netFlat();
  $("#net3dwrap").hidden = flat; $("#netsvg").toggleAttribute("hidden", !flat);   // an SVG element has no .hidden property
  $$(".netmode button").forEach(b => b.setAttribute("aria-pressed", String((b.dataset.m === "flat") === flat)));
  const when = NETOPT.year ? ` in ${NETOPT.year}` : NETOPT.histOnly ? ", ended only" : "", where = NETOPT.region ? `, ${NETOPT.region}` : "";
  const cap = NETF ? `Connections of ${NET.by[NETF].name}${when}${where}: ${edges.length}` : `Bloc overview${when}${where}: ${nodes.length} governments, blocs and firms, ${edges.length} connections`;
  if (flat) { n3Stop(); netDraw2d(nodes, edges); $("#netcap").textContent = cap }
  else { $("#net3dcap").textContent = cap + ". 3D map: drag to turn it, scroll or pinch to zoom, or use the arrow keys and plus and minus. The list beside the map has every connection."; n3Show(nodes, edges) }
  $("#netside").innerHTML = NETF ? netList(NETF, edges) : netOverview(nodes, edges);
  $("#netlegend").innerHTML = Object.values(NETSTYLE).map(s => `<span style="margin-right:14px"><svg width="34" height="8" aria-hidden="true"><line x1="0" y1="4" x2="34" y2="4" stroke="${s.col}" stroke-width="2" stroke-dasharray="${s.dash}"/></svg> ${esc(s.label)}</span>`).join("")
    + ` · Squares: blocs; circles: governments, coloured by WWAM score; diamonds: registered firms. Faded lines have ended. "As of" shows the connections active in that year, from their recorded periods (Wikidata and FARA dates; a missing start date counts from the first record). ${esc(NET.note || "")} Sources: ${Object.values(NET.sources || {}).map(s => `<a class="up" href="${safe(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.name)}</a>`).join(", ")}. Updated weekly; last read ${NET.fetched ? new Date(NET.fetched * 1000).toISOString().slice(0, 10) : "not yet"}.`;
}

const netFill = n => n.type === "government" ? (n.score != null ? col(n.score) : "#5d6b72") : n.type === "bloc" ? "#2a7f9e" : n.type === "firm" ? "#b8b8b8" : "#c983d6";

function netDraw2d(nodes, edges) {
  const svg = $("#netsvg"), W = 1000, H = 640;
  svg.innerHTML = `<title id="netcap"></title>`; svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const g = netSvg("g", {}); svg.appendChild(g);
  let pos;
  if (NETF) {
    const nb = nodes.slice(1); pos = { [NETF]: [W / 2, H / 2] };
    const R = Math.min(270, 110 + nb.length * 3);
    nb.forEach((n, i) => { const a = -Math.PI / 2 + 2 * Math.PI * i / Math.max(1, nb.length); pos[n.id] = [W / 2 + R * 1.35 * Math.cos(a), H / 2 + R * Math.sin(a)] });
  } else pos = netLayout(nodes, edges, W, H);
  // edges first, nodes on top
  for (const e of edges) {
    const a = pos[e.source], b = pos[e.target]; if (!a || !b) continue;
    const s = NETSTYLE[netKind(e.type)];
    g.appendChild(netSvg("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: s.col, "stroke-width": NETF ? 1.6 : .6, "stroke-dasharray": s.dash, "stroke-opacity": netActive(e) ? (NETF ? .9 : .35) : .25 }));
  }
  const big = NETF ? 0 : 6;
  for (const n of nodes) {
    const p = pos[n.id]; if (!p) continue;
    const el = netSvg("g", { class: "nd", tabindex: "0", role: "link", "aria-label": `${n.name} (${n.type})` });
    const fill = netFill(n);
    const r = n.id === NETF ? 14 : n.type === "bloc" ? 9 + Math.min(10, (n.degree || 0) / 6) : n.type === "government" ? 5 : 4;
    el.appendChild(n.type === "bloc" ? netSvg("rect", { x: p[0] - r, y: p[1] - r, width: 2 * r, height: 2 * r, rx: 3, fill, stroke: "#07131a" })
      : n.type === "firm" ? netSvg("path", { d: `M${p[0]} ${p[1] - r - 1}l${r + 1} ${r + 1}l${-r - 1} ${r + 1}l${-r - 1} ${-r - 1}z`, fill, stroke: "#07131a" })
        : netSvg("circle", { cx: p[0], cy: p[1], r, fill, stroke: "#07131a" }));
    const t = netSvg("title", {}); t.textContent = `${n.name}${n.score != null ? " · WWAM score " + n.score : ""}${n.kind ? " · " + n.kind + " bloc" : ""}`; el.appendChild(t);
    if (NETF || n.type === "bloc" || (n.type === "government" && n.score >= 85 && big)) {
      const lab = netSvg("text", { x: p[0] + r + 3, y: p[1] + 4 }); lab.textContent = n.name.length > 34 ? n.name.slice(0, 32) + "…" : n.name; el.appendChild(lab);
    }
    const open = () => { location.hash = "#/network/" + encodeURIComponent(n.id) };
    el.onclick = open; el.onkeydown = ev => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); open() } };
    g.appendChild(el);
  }
  netPanZoom(svg, g, W, H);
}

function netLayout(nodes, edges, W, H) {
  // force layout computed once per selection (spring edges, pairwise repulsion, gentle centring), deterministic start
  const key = nodes.length + ":" + edges.length + ":" + JSON.stringify(NETOPT);
  if (NETZ && NETZ.key === key) return NETZ.pos;
  const ix = Object.fromEntries(nodes.map((n, i) => [n.id, i])), N = nodes.length;
  const x = new Float64Array(N), y = new Float64Array(N);
  nodes.forEach((n, i) => { const a = i * 2.399963, r = 40 + 260 * Math.sqrt((i + .5) / N); x[i] = W / 2 + r * Math.cos(a); y[i] = H / 2 + r * Math.sin(a) });
  const E = edges.map(e => [ix[e.source], ix[e.target]]).filter(p => p[0] != null && p[1] != null);
  const k = Math.sqrt(W * H / Math.max(1, N)) * .55;
  for (let it = 0, t = 60; it < 260; it++, t *= .985) {
    const dx = new Float64Array(N), dy = new Float64Array(N);
    for (let i = 0; i < N; i++) for (let j = i + 1; j < N; j++) {
      let ex = x[i] - x[j], ey = y[i] - y[j], d2 = ex * ex + ey * ey + .01; const f = k * k / d2;
      dx[i] += ex * f; dy[i] += ey * f; dx[j] -= ex * f; dy[j] -= ey * f;
    }
    for (const [a, b] of E) { const ex = x[a] - x[b], ey = y[a] - y[b], d = Math.sqrt(ex * ex + ey * ey) + .01, f = d / k; dx[a] -= ex * f; dy[a] -= ey * f; dx[b] += ex * f; dy[b] += ey * f }
    for (let i = 0; i < N; i++) {
      dx[i] += (W / 2 - x[i]) * .02; dy[i] += (H / 2 - y[i]) * .02;
      const d = Math.sqrt(dx[i] * dx[i] + dy[i] * dy[i]) + .01, m = Math.min(d, t);
      x[i] = Math.max(20, Math.min(W - 20, x[i] + dx[i] / d * m)); y[i] = Math.max(20, Math.min(H - 20, y[i] + dy[i] / d * m));
    }
  }
  const pos = Object.fromEntries(nodes.map((n, i) => [n.id, [x[i], y[i]]]));
  NETZ = { key, pos };
  return pos;
}

function netPanZoom(svg, g, W, H) {
  let s = 1, tx = 0, ty = 0, drag = null;
  const apply = () => g.setAttribute("transform", `translate(${tx} ${ty}) scale(${s})`);
  const zoom = (f, cx = W / 2, cy = H / 2) => { const ns = Math.max(.5, Math.min(8, s * f)); tx = cx - (cx - tx) * ns / s; ty = cy - (cy - ty) * ns / s; s = ns; apply() };
  svg.onwheel = e => { e.preventDefault(); const r = svg.getBoundingClientRect(); zoom(e.deltaY < 0 ? 1.2 : 1 / 1.2, (e.clientX - r.left) / r.width * W, (e.clientY - r.top) / r.height * H) };
  svg.onpointerdown = e => { if (e.target.closest(".nd")) return; drag = [e.clientX, e.clientY, tx, ty]; svg.setPointerCapture(e.pointerId) };
  svg.onpointermove = e => { if (!drag) return; const r = svg.getBoundingClientRect(); tx = drag[2] + (e.clientX - drag[0]) / r.width * W; ty = drag[3] + (e.clientY - drag[1]) / r.height * H; apply() };
  svg.onpointerup = () => { drag = null };
  NETZOOM2D = z => { if (z === "in") zoom(1.4); else if (z === "out") zoom(1 / 1.4); else { s = 1; tx = ty = 0; apply() } };
}

const netSpan = p => `${p.since ? p.since.slice(0, 4) : "?"}–${p.until ? p.until.slice(0, 4) : "present"}`;
// every separate period, so a relationship that stopped and resumed never reads as continuous
const netDates = e => (e.periods && e.periods.length ? e.periods : [e]).map(netSpan).join(", ");
const netPrincipals = e => e.principal_periods ? e.principal_periods.map(p => `${esc(p.name)} (${p.periods.map(netSpan).join(", ")})`).join("; ")
  : esc((e.principals || []).join("; "));
function netList(id, edges) {
  const n = NET.by[id], other = e => NET.by[e.source === id ? e.target : e.source];
  const groups = {};
  edges.slice().sort((a, b) => (a.until ? 1 : 0) - (b.until ? 1 : 0) || (other(a).name || "").localeCompare(other(b).name || "")).forEach(e => (groups[netKind(e.type)] = groups[netKind(e.type)] || []).push(e));
  const hidden = (NET.adj[id] || []).length - edges.length;
  return `<h3>${esc(n.name)}</h3><p class="meta">${esc(n.type === "government" ? "Government" + (n.score != null ? " · WWAM score " + n.score : "") : n.type === "bloc" ? (n.kind || "") + " bloc" : n.type === "firm" ? "Firm registered under the US Foreign Agents Registration Act (registration " + n.registration + ")" : "Organisation (owner-approved profile)")}
    ${n.type === "government" ? ` · <a class="up" href="#/c/${esc(n.id)}">country page</a>` : ""}${n.source_url ? ` · <a class="up" href="${safe(n.source_url)}" target="_blank" rel="noopener noreferrer">source record</a>` : ""}${n.profile ? ` · <a class="up" href="#/e/${esc(n.profile)}">profile</a>` : ""}</p>
    ${Object.entries(groups).map(([k, l]) => `<h4>${esc(NETSTYLE[k].label)} (${l.length})</h4><ul>${l.map(e => { const o = other(e); return `<li><a class="up" href="#/network/${encodeURIComponent(o.id)}">${esc(o.name)}</a> <span class="meta">${netDates(e)}${e.until ? " (ended)" : ""}${e.principals ? " · for " + netPrincipals(e) : ""}${e.source_url ? ` · <a class="up" href="${safe(e.source_url)}" target="_blank" rel="noopener noreferrer">source</a>` : ""}</span></li>` }).join("")}</ul>`).join("") || `<p class="meta">No connections with the current filters.</p>`}
    ${hidden > 0 ? `<p class="meta">${hidden} more ${hidden === 1 ? "connection is" : "connections are"} hidden by the filters${NETOPT.ended ? "" : " (for example ended ones)"}.</p>` : ""}
    <p class="noprint"><button type="button" class="share" style="position:static" id="netcsv">Download these connections (CSV)</button></p>`;
}
function netOverview(nodes, edges) {
  const blocs = nodes.filter(n => n.type === "bloc").map(b => { const m = edges.filter(e => e.target === b.id && e.type === "member_of").map(e => NET.by[e.source]).filter(x => x && x.score != null); return [b, m.length, m.length ? Math.round(m.reduce((a, x) => a + x.score, 0) / m.length) : null] }).sort((a, b) => (b[2] ?? -1) - (a[2] ?? -1));
  return `<h3>Blocs in this view</h3><p class="meta">Average WWAM score of current member governments (highest first). Select a bloc, government or firm, on the map or in the list, to see its connections.</p><ul>${blocs.map(([b, n, avg]) => `<li><a class="up" href="#/network/${encodeURIComponent(b.id)}">${esc(b.name)}</a> <span class="meta">${n} ${n === 1 ? "member" : "members"}${avg != null ? " · average score " + avg : ""}</span></li>`).join("")}</ul>
    ${NETOPT.foreign_agent ? `<p class="meta">Firms shown: those registered to act for governments with a WWAM score of 65 or more. Focus on any government to see all its registered firms.</p>` : ""}`;
}
document.addEventListener("click", e => {
  if (e.target.id !== "netcsv" || !NET || !NETF) return;
  const cell = v => `"${String(v ?? "").replace(/"/g, '""')}"`, other = x => NET.by[x.source === NETF ? x.target : x.source];
  // one row per period of each relationship, with its identifiers, principals and source
  const rows = [["relationship_id", "period_id", "from", "to", "type", "since", "until", "principals", "evidence", "verified", "source"],
    ...(NET.adj[NETF] || []).filter(netShown).flatMap(x => (x.periods && x.periods.length ? x.periods : [{ id: x.id, since: x.since, until: x.until }]).map(p =>
      [x.id || "", p.id || "", NET.by[NETF].name, other(x).name, x.type, p.since || "", p.until || "",
       (x.principal_periods ? x.principal_periods.map(q => q.name) : x.principals || []).join("; "), x.evidence || "", x.verified || "",
       x.source_url || (NET.sources[x.type] || {}).url || ""]))];
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([rows.map(r => r.map(cell).join(",")).join("\n")], { type: "text/csv" })); a.download = `wwam-network-${NETF.replace(/[^A-Za-z0-9]/g, "_")}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});

/* ---------- 3D drawing (canvas 2D with a small perspective camera; no WebGL, no library) ---------- */
const N3 = {
  ok: (() => { try { return !!document.createElement("canvas").getContext("2d") && "ResizeObserver" in window } catch (e) { return false } })(),
  items: new Map(), edges: [], proj: null, sprites: {}, bound: false, raf: 0, last: 0,
  cam: { yaw: .6, pitch: .3, dist: 330, c: [0, 0, 0] }, camF: null, camT: null, t0: 0, dur: 0, dist0: 330, R: 100,
  auto: true, hover: null, hiset: null, W: 0, H: 0, dpr: 1
};
const n3ShellR = n => 22 + 7 * Math.sqrt(n);
const n3Pitch = p => Math.max(-1.45, Math.min(1.45, p));
const n3Ease = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
function n3Global(n) {
  // precomputed by the pipeline; older data without positions gets a stable point near its connections
  if (n.xyz) return n.xyz;
  if (!n._xyz) {
    let h = 2166136261; for (const ch of n.id) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
    const u = ((h >>> 0) % 10007) / 10007, v = ((h >>> 12) % 9973) / 9973, y = 1 - 2 * u, r = Math.sqrt(1 - y * y);
    const nb = (NET.adj[n.id] || []).map(e => NET.by[e.source === n.id ? e.target : e.source]).filter(m => m && m.xyz);
    const c = nb.length ? [0, 1, 2].map(i => nb.reduce((a, m) => a + m.xyz[i], 0) / nb.length) : [0, 0, 0], R = nb.length ? 8 : 90;
    n._xyz = [c[0] + R * r * Math.cos(6.283 * v), c[1] + R * y, c[2] + R * r * Math.sin(6.283 * v)];
  }
  return n._xyz;
}
function n3Targets(nodes) {
  const pos = {};
  if (NETF) {
    const c = n3Global(NET.by[NETF]), nb = nodes.slice(1), n = nb.length, R = n3ShellR(n), g = Math.PI * (3 - Math.sqrt(5));
    pos[NETF] = c;   // its connections on a shell around it, grouped by kind from the top: blocs, governments, organisations, firms
    nb.forEach((m, i) => { const y = 1 - 2 * (i + .5) / n, r = Math.sqrt(1 - y * y); pos[m.id] = [c[0] + R * r * Math.cos(g * i), c[1] + R * y, c[2] + R * r * Math.sin(g * i)] });
  } else for (const n of nodes) pos[n.id] = n3Global(n);
  return pos;
}
function n3Show(nodes, edges) {
  n3Bind();
  const pos = n3Targets(nodes), keep = new Set(), from = NETF && pos[NETF];
  for (const it of N3.items.values()) it.f = [it.x, it.y, it.z, it.a];
  for (const n of nodes) {
    const p = pos[n.id]; if (!p) continue; keep.add(n.id);
    let it = N3.items.get(n.id);
    if (!it) { const s = from || p; it = { x: s[0], y: s[1], z: s[2], a: 0, f: [s[0], s[1], s[2], 0] }; N3.items.set(n.id, it) }
    it.n = n; it.t = [p[0], p[1], p[2], 1];
  }
  for (const [id, it] of N3.items) if (!keep.has(id)) it.t = [it.x, it.y, it.z, 0];
  N3.edges = edges.filter(e => keep.has(e.source) && keep.has(e.target));
  // the camera frames what is shown: the focus shell, or most of the overview (a few outlying nodes may sit outside)
  let c = NETF ? pos[NETF] : [0, 0, 0];
  if (NETF) N3.R = n3ShellR(nodes.length - 1);
  else {
    const P = Object.values(pos); c = [0, 1, 2].map(i => P.reduce((a, p) => a + p[i], 0) / Math.max(1, P.length));
    const d = P.map(p => Math.hypot(p[0] - c[0], p[1] - c[1], p[2] - c[2])).sort((a, b) => a - b);
    N3.R = Math.max(20, d[Math.floor(d.length * .85)] || 60);
  }
  N3.dist0 = Math.max(90, N3.R * 3.2);
  N3.camF = { dist: N3.cam.dist, c: N3.cam.c.slice() }; N3.camT = { dist: N3.dist0, c: c.slice() };
  N3.t0 = performance.now(); N3.dur = RM() || !N3.proj ? 0 : 750;
  N3.hover = null; N3.hiset = null; $("#nettip").hidden = true;
  if (!N3.proj) N3.auto = !RM();
  n3Kick();
}
const n3Kick = () => { if (!N3.raf) N3.raf = requestAnimationFrame(n3Frame) };
function n3Stop() { if (N3.raf) cancelAnimationFrame(N3.raf); N3.raf = 0 }
function n3Frame(ts) {
  N3.raf = 0;
  if ($("#network").hidden || $("#net3dwrap").hidden) return;      // nothing runs while the map is not on screen
  const dt = Math.min(50, ts - (N3.last || ts)); N3.last = ts;
  const k = N3.dur ? Math.min(1, Math.max(0, (ts - N3.t0) / N3.dur)) : 1, e = n3Ease(k);
  if (N3.camT) {
    N3.cam.dist = N3.camF.dist + (N3.camT.dist - N3.camF.dist) * e;
    N3.cam.c = N3.camF.c.map((v, i) => v + (N3.camT.c[i] - v) * e);
    if (k >= 1) N3.camT = null;
  }
  for (const [id, it] of N3.items) {
    if (!it.t) continue;
    it.x = it.f[0] + (it.t[0] - it.f[0]) * e; it.y = it.f[1] + (it.t[1] - it.f[1]) * e; it.z = it.f[2] + (it.t[2] - it.f[2]) * e; it.a = it.f[3] + (it.t[3] - it.f[3]) * e;
    if (k >= 1) { if (it.t[3] === 0) N3.items.delete(id); else it.t = null }
  }
  const spin = N3.auto && !RM() && !N3.hover;
  if (spin) N3.cam.yaw += dt * .00009;
  n3Render();
  if (spin || k < 1) n3Kick(); else N3.last = 0;
}
function n3Mix(hex, to, t) {
  const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), a = p(hex), b = p(to);
  return "rgb(" + a.map((v, i) => Math.round(v + (b[i] - v) * t)).join(",") + ")";
}
function n3Sprite(fill, type) {
  const key = fill + type; if (N3.sprites[key]) return N3.sprites[key];
  const S = 64, c = document.createElement("canvas"); c.width = c.height = S; const x = c.getContext("2d");
  const g = x.createRadialGradient(S * .36, S * .3, S * .03, S * .5, S * .5, S * .52);
  g.addColorStop(0, n3Mix(fill, "#ffffff", .6)); g.addColorStop(.42, fill); g.addColorStop(1, n3Mix(fill, "#000000", .6));
  x.fillStyle = g; x.strokeStyle = "rgba(255,255,255,.4)"; x.lineWidth = 2; x.beginPath();
  if (type === "bloc") { const r = 10; x.moveTo(6 + r, 6); x.arcTo(58, 6, 58, 58, r); x.arcTo(58, 58, 6, 58, r); x.arcTo(6, 58, 6, 6, r); x.arcTo(6, 6, 58, 6, r) }
  else if (type === "firm") { x.moveTo(32, 3); x.lineTo(61, 32); x.lineTo(32, 61); x.lineTo(3, 32) }
  else x.arc(32, 32, 29, 0, 6.2832);
  x.closePath(); x.fill(); x.stroke();
  return N3.sprites[key] = c;
}
function n3Render() {
  const cv = $("#net3d"), ctx = cv.getContext("2d"), { W, H, dpr, cam } = N3; if (!W || !H) return;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
  const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw), cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch), F = Math.min(W * .82, H * 1.25);
  const near = cam.dist - N3.R * 1.1, far = cam.dist + N3.R * 1.1;
  const pr = (X, Y, Z) => {
    const x = X - cam.c[0], y = Y - cam.c[1], z = Z - cam.c[2], x1 = x * cy - z * sy, z1 = x * sy + z * cy, y2 = y * cp - z1 * sp, d = cam.dist + y * sp + z1 * cp;
    return d < 4 ? null : [W / 2 + x1 * F / d, H / 2 - y2 * F / d, d, F / d];
  };
  // a faint ring around the middle of the map, so turning it reads as 3D
  ctx.beginPath(); const rr = N3.R * 1.08;
  for (let i = 0; i <= 72; i++) { const a = i / 72 * 6.2832, q = pr(cam.c[0] + rr * Math.cos(a), cam.c[1], cam.c[2] + rr * Math.sin(a)); if (q) i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]) }
  ctx.globalAlpha = .13; ctx.strokeStyle = "#8fc6dc"; ctx.lineWidth = 1; ctx.stroke();
  const P = new Map();
  for (const [id, it] of N3.items) {
    const q = pr(it.x, it.y, it.z); if (!q || it.a <= .01) continue;
    q.push(Math.max(.2, Math.min(1, 1 - (q[2] - near) / (far - near) * .8)) * it.a); P.set(id, q);
  }
  N3.proj = P;
  const hi = N3.hover, groups = new Map();
  for (const e of N3.edges) {
    const a = P.get(e.source), b = P.get(e.target); if (!a || !b) continue;
    const k = netKind(e.type), act = netActive(e), lit = !!hi && (e.source === hi || e.target === hi), band = lit ? 4 : Math.min(3, Math.floor(Math.min(a[4], b[4]) * 4));
    const key = k + act + band; let g = groups.get(key);
    if (!g) groups.set(key, g = { k, act, band, lit, p: new Path2D() });
    g.p.moveTo(a[0], a[1]); g.p.lineTo(b[0], b[1]);
  }
  for (const g of [...groups.values()].sort((a, b) => a.band - b.band)) {
    const st = NETSTYLE[g.k];
    ctx.strokeStyle = st.col; ctx.setLineDash(st.dash ? st.dash.split(" ").map(Number) : []);
    ctx.globalAlpha = g.lit ? .95 : (NETF ? .7 : .3) * (g.band + 1) / 4 * (g.act ? 1 : .5) * (hi ? .45 : 1);
    ctx.lineWidth = g.lit ? 1.8 : NETF ? 1.3 : .8; ctx.stroke(g.p);
  }
  ctx.setLineDash([]);
  const order = [...P.entries()].sort((a, b) => b[1][2] - a[1][2]);
  for (const [id, p] of order) {
    const n = N3.items.get(id).n;
    const wr = id === NETF ? 5.5 : n.type === "bloc" ? 3.1 + Math.min(3, (n.degree || 0) / 20) : n.type === "government" ? 2.1 : n.type === "firm" ? 1.35 : 2.2;
    const r = Math.max(2.2, Math.min(28, wr * p[3])); p[5] = r;
    ctx.globalAlpha = p[4] * (hi && !N3.hiset.has(id) ? .3 : 1);
    ctx.drawImage(n3Sprite(netFill(n), n.type), p[0] - r, p[1] - r, 2 * r, 2 * r);
  }
  // labels: the selected node, the hovered one, then blocs (overview) or every connection (focus); nearer first; no overlaps
  const cand = [];
  for (const [id, p] of P) {
    const n = N3.items.get(id).n; if (p[4] < .3) continue;
    const pri = id === NETF || id === hi ? 0 : hi && !N3.hiset.has(id) ? -1 : NETF ? 1 + (NTORD[n.type] ?? 4) * .1 : n.type === "bloc" ? 1 : hi ? 1.5 : n.type === "government" && n.score >= 75 ? 2 : -1;
    if (pri >= 0) cand.push([pri + p[2] / 1e5, id, p, n]);
  }
  cand.sort((a, b) => a[0] - b[0]);
  const boxes = []; ctx.textBaseline = "middle"; ctx.lineJoin = "round";
  for (const [, id, p, n] of cand) {
    if (boxes.length > 70) break;
    const big = id === NETF, y = p[1], free = b => b[0] > 2 && b[2] < W - 2 && (big || id === hi || !boxes.some(q => b[0] < q[2] && b[2] > q[0] && b[1] < q[3] && b[3] > q[1]));
    if (y < 6 || y > H - 6) continue;
    ctx.font = big ? `700 ${W < 500 ? 14 : 15}px 'Public Sans',sans-serif` : `600 ${W < 500 ? 11 : 12}px 'Public Sans',sans-serif`;
    let t = null, x = 0, ly = y, b;
    for (const L of [32, 18]) {                    // the name (shortened if long): right of the node, left, above, below; then shorter
      const s = n.name.length > L ? n.name.slice(0, L - 2).trim() + "…" : n.name, w = ctx.measureText(s).width;
      for (const [xx, yy] of [[p[0] + p[5] + 4, y], [p[0] - p[5] - 4 - w, y], [p[0] - w / 2, y - p[5] - 9], [p[0] - w / 2, y + p[5] + 9]]) {
        const bb = [xx - 2, yy - 9, xx + w + 2, yy + 9]; if (free(bb)) { t = s; x = xx; ly = yy; b = bb; break }
      }
      if (t || n.name.length <= 18) break;
    }
    if (!t) continue;
    boxes.push(b);
    ctx.globalAlpha = Math.min(1, p[4] * 1.3); ctx.lineWidth = 3.5; ctx.strokeStyle = "rgba(5,14,20,.88)"; ctx.strokeText(t, x, ly);
    ctx.fillStyle = big || id === hi ? "#ffffff" : "#d5e3e9"; ctx.fillText(t, x, ly);
  }
  ctx.globalAlpha = 1;
}
function n3Pick(mx, my) {
  let best = null, bs = 1e9;
  for (const [id, p] of N3.proj || []) {
    if (p[4] < .15) continue;
    const r = Math.max(9, (p[5] || 3) + 3), dx = mx - p[0], dy = my - p[1], d2 = dx * dx + dy * dy;
    if (d2 > r * r) continue;
    const s = p[2] + Math.sqrt(d2) * 3;          // the nearest to the camera wins, then the nearest to the pointer
    if (s < bs) { bs = s; best = id }
  }
  return best;
}
function n3Hover(id, p) {
  const tip = $("#nettip");
  if (id !== N3.hover) {
    N3.hover = id; N3.hiset = id ? new Set([id, ...N3.edges.filter(e => e.source === id || e.target === id).flatMap(e => [e.source, e.target])]) : null;
    $("#net3d").style.cursor = id ? "pointer" : "";
    if (id) { const n = NET.by[id]; tip.textContent = n.name + (n.score != null ? " · WWAM score " + n.score : "") + (n.kind ? " · " + n.kind + " bloc" : n.type === "firm" ? " · registered firm" : "") }
    tip.hidden = !id; n3Kick();
  }
  if (id && p) { tip.style.left = Math.min(N3.W - 220, p[0] + 14) + "px"; tip.style.top = p[1] + 12 + "px" }
}
function n3Zoom(d) {
  N3.cam.dist = Math.max(25, Math.min(1000, d)); N3.auto = false;
  if (N3.camT) { N3.camT.dist = N3.camF.dist = N3.cam.dist }
  n3Kick();
}
function n3Reset() { Object.assign(N3.cam, { yaw: .6, pitch: .3 }); n3Zoom(N3.dist0); N3.auto = !RM(); n3Kick() }
function n3Bind() {
  if (N3.bound) return; N3.bound = true;
  const wrap = $("#net3dwrap"), cv = $("#net3d");
  const size = () => { const r = wrap.getBoundingClientRect(); if (!r.width) return; N3.W = r.width; N3.H = r.height; N3.dpr = Math.min(2, devicePixelRatio || 1); cv.width = Math.round(N3.W * N3.dpr); cv.height = Math.round(N3.H * N3.dpr); n3Kick() };
  new ResizeObserver(size).observe(wrap); size();
  const ptrs = new Map(), xy = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top] };
  let drag = null, pinch = null;
  cv.addEventListener("pointerdown", e => {
    ptrs.set(e.pointerId, xy(e)); try { cv.setPointerCapture(e.pointerId) } catch (x) { }
    if (ptrs.size === 1) drag = { p: xy(e), yaw: N3.cam.yaw, pitch: N3.cam.pitch, moved: 0 };
    else if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, dist: N3.cam.dist }; drag = null }
  });
  cv.addEventListener("pointermove", e => {
    const p = xy(e); if (ptrs.has(e.pointerId)) ptrs.set(e.pointerId, p);
    if (pinch && ptrs.size === 2) { const [a, b] = [...ptrs.values()]; n3Zoom(pinch.dist * pinch.d / Math.max(10, Math.hypot(a[0] - b[0], a[1] - b[1]))); return }
    if (drag) {
      const dx = p[0] - drag.p[0], dy = p[1] - drag.p[1]; drag.moved = Math.max(drag.moved, Math.abs(dx) + Math.abs(dy));
      if (drag.moved > 4) { N3.auto = false; N3.cam.yaw = drag.yaw + dx * .006; N3.cam.pitch = n3Pitch(drag.pitch + dy * .006); cv.style.cursor = "grabbing"; n3Kick() }
      return;
    }
    if (e.pointerType === "mouse") n3Hover(n3Pick(p[0], p[1]), p);
  });
  cv.addEventListener("pointerup", e => {
    const p = xy(e); ptrs.delete(e.pointerId); cv.style.cursor = "";
    if (drag && drag.moved <= 4) { const id = n3Pick(p[0], p[1]); if (id) location.hash = "#/network/" + encodeURIComponent(id) }
    if (ptrs.size < 2) pinch = null; drag = null;
  });
  cv.addEventListener("pointercancel", e => { ptrs.delete(e.pointerId); drag = pinch = null });
  cv.addEventListener("pointerleave", () => { if (!drag) n3Hover(null) });
  cv.addEventListener("wheel", e => { e.preventDefault(); n3Zoom(N3.cam.dist * Math.pow(1.0015, Math.max(-200, Math.min(200, e.deltaY)))) }, { passive: false });
  wrap.addEventListener("keydown", e => {
    const k = e.key, c = N3.cam; let h = true;
    if (k === "ArrowLeft") c.yaw -= .12; else if (k === "ArrowRight") c.yaw += .12;
    else if (k === "ArrowUp") c.pitch = n3Pitch(c.pitch - .1); else if (k === "ArrowDown") c.pitch = n3Pitch(c.pitch + .1);
    else if (k === "+" || k === "=") n3Zoom(c.dist / 1.2); else if (k === "-" || k === "_") n3Zoom(c.dist * 1.2);
    else if (k === "0") n3Reset(); else h = false;
    if (h) { e.preventDefault(); N3.auto = false; n3Kick() }
  });
}
// screen position of a node in the 3D map (page coordinates), for the browser tests
function net3dScreen(id) { const p = N3.proj && N3.proj.get(id); if (!p) return null; const r = $("#net3d").getBoundingClientRect(); return [r.left + p[0], r.top + p[1]] }

// a printable, citable picture of the current view: the drawing, its caption, the date and the sources
function netSaveImage() {
  const cap = (netFlat() ? $("#netcap") : $("#net3dcap")).textContent.split(". 3D map")[0], day = new Date().toISOString().slice(0, 10);
  const foot = `World Wide Authoritarianism Monitor · ${day} · Sources: ${Object.values(NET.sources || {}).map(x => x.name).join(", ")}`;
  const a = document.createElement("a"); a.download = `wwam-network-${(NETF || "overview").replace(/[^\w-]/g, "_")}-${day}`;
  if (netFlat()) {
    const svg = $("#netsvg").cloneNode(true); svg.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    svg.insertAdjacentHTML("afterbegin", `<rect width="100%" height="100%" fill="#07131a"/>`);
    svg.insertAdjacentHTML("beforeend", `<text x="16" y="24" fill="#fff" font-family="sans-serif" font-size="16">${esc(cap)}</text><text x="16" y="628" fill="#9db2bb" font-family="sans-serif" font-size="11">${esc(foot)}</text>`);
    a.href = URL.createObjectURL(new Blob([svg.outerHTML], { type: "image/svg+xml" })); a.download += ".svg";
  } else {
    const src = $("#net3d"), c = document.createElement("canvas"), pad = 64 * N3.dpr; c.width = src.width; c.height = src.height + pad;
    const x = c.getContext("2d"); x.fillStyle = "#07131a"; x.fillRect(0, 0, c.width, c.height); x.drawImage(src, 0, pad / 2);
    x.fillStyle = "#fff"; x.font = `${15 * N3.dpr}px sans-serif`; x.fillText(cap, 14 * N3.dpr, 22 * N3.dpr);
    x.fillStyle = "#9db2bb"; x.font = `${11 * N3.dpr}px sans-serif`; x.fillText(foot, 14 * N3.dpr, c.height - 10 * N3.dpr);
    a.href = c.toDataURL("image/png"); a.download += ".png";
  }
  document.body.appendChild(a); a.click(); a.remove();
}
