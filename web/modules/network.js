/* WWAM network map. Loaded on first use, after app.js; classic script sharing app.js's global scope (no build step).
   Reads data/network.json: documented connections only (bloc memberships, US FARA registrations, owner-approved profile
   links), each with dates and a source. Two views: the bloc overview (a force layout of governments and blocs, computed
   once and cached) and a focus view (one node in the middle, its connections around it). Every view has a text list. */
let NET = null, NETF = "", NETZ = null;
const NETOPT = { member_of: true, foreign_agent: true, profile: true, ended: false, kinds: { security: true, political: true, economic: true, regional: false } };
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
  netControls(); netDraw();
}

function netControls() {
  const names = NET.nodes.filter(n => n.degree).map(n => `<option value="${esc(n.name)}">`).join("");
  const kinds = Object.keys(NETOPT.kinds).map(k => `<label><input type="checkbox" data-kind="${k}" ${NETOPT.kinds[k] ? "checked" : ""}> ${k[0].toUpperCase() + k.slice(1)} blocs</label>`).join(" ");
  $("#netctl").innerHTML = `<label class="meta" for="netq">Focus on</label> <input class="sel" id="netq" list="netlist" placeholder="A country, bloc or firm" value="${esc(NETF ? NET.by[NETF].name : "")}"><datalist id="netlist">${names}</datalist>
    ${NETF ? `<button type="button" class="share" style="position:static" id="netall">Show all blocs</button>` : ""}
    <span>${Object.entries(NETSTYLE).map(([k, s]) => `<label><input type="checkbox" data-t="${k}" ${NETOPT[k] ? "checked" : ""}> ${esc(s.label.split(" (")[0])}</label>`).join(" ")}</span>
    <label><input type="checkbox" id="netended" ${NETOPT.ended ? "checked" : ""}> Include ended connections</label>
    ${NETF ? "" : `<span class="meta">Overview:</span> ${kinds}`}`;
  $("#netq").onchange = e => { const v = e.target.value.trim().toLowerCase(), n = NET.nodes.find(x => x.name.toLowerCase() === v) || NET.nodes.find(x => x.degree && x.name.toLowerCase().startsWith(v)); if (n) location.hash = "#/network/" + encodeURIComponent(n.id) };
  if ($("#netall")) $("#netall").onclick = () => { location.hash = "#/network" };
  $$("#netctl input[data-t]").forEach(c => c.onchange = () => { NETOPT[c.dataset.t] = c.checked; NETZ = null; netDraw() });
  $$("#netctl input[data-kind]").forEach(c => c.onchange = () => { NETOPT.kinds[c.dataset.kind] = c.checked; NETZ = null; netDraw() });
  $("#netended").onchange = e => { NETOPT.ended = e.target.checked; NETZ = null; netDraw() };
}

const netShown = e => NETOPT[netKind(e.type)] && (NETOPT.ended || netActive(e));

function netDraw() {
  const svg = $("#netsvg"), W = 1000, H = 640;
  svg.innerHTML = `<title id="netcap"></title>`; svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const g = netSvg("g", {}); svg.appendChild(g);
  let nodes, edges, pos;
  if (NETF) {
    const center = NET.by[NETF];
    edges = (NET.adj[NETF] || []).filter(netShown);
    const nb = [...new Set(edges.map(e => e.source === NETF ? e.target : e.source))].map(id => NET.by[id]).filter(Boolean)
      .sort((a, b) => a.type.localeCompare(b.type) || a.name.localeCompare(b.name));
    nodes = [center, ...nb]; pos = { [NETF]: [W / 2, H / 2] };
    const R = Math.min(270, 110 + nb.length * 3);
    nb.forEach((n, i) => { const a = -Math.PI / 2 + 2 * Math.PI * i / Math.max(1, nb.length); pos[n.id] = [W / 2 + R * 1.35 * Math.cos(a), H / 2 + R * Math.sin(a)] });
  } else {
    edges = NET.edges.filter(e => e.type === "member_of" && netShown(e) && NETOPT.kinds[(NET.by[e.target] || {}).kind]);
    if (NETOPT.foreign_agent) edges = edges.concat(NET.edges.filter(e => e.type === "foreign_agent" && netShown(e) && (NET.by[e.target] || {}).score >= 65));
    if (NETOPT.profile) edges = edges.concat(NET.edges.filter(e => netKind(e.type) === "profile" && netShown(e)));
    const ids = [...new Set(edges.flatMap(e => [e.source, e.target]))];
    nodes = ids.map(id => NET.by[id]).filter(Boolean);
    pos = netLayout(nodes, edges, W, H);
  }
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
    const fill = n.type === "government" ? (n.score != null ? col(n.score) : "#5d6b72") : n.type === "bloc" ? "#2a7f9e" : n.type === "firm" ? "#b8b8b8" : "#c983d6";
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
  $("#netcap").textContent = NETF ? `Connections of ${NET.by[NETF].name}: ${edges.length}` : `Bloc overview: ${nodes.length} governments, blocs and firms, ${edges.length} connections`;
  netPanZoom(svg, g, W, H);
  $("#netside").innerHTML = NETF ? netList(NETF, edges) : netOverview(nodes, edges);
  $("#netlegend").innerHTML = Object.values(NETSTYLE).map(s => `<span style="margin-right:14px"><svg width="34" height="8" aria-hidden="true"><line x1="0" y1="4" x2="34" y2="4" stroke="${s.col}" stroke-width="2" stroke-dasharray="${s.dash}"/></svg> ${esc(s.label)}</span>`).join("")
    + ` · Squares: blocs; circles: governments, coloured by WWAM score; diamonds: registered firms. Faded lines have ended. ${esc(NET.note || "")} Sources: ${Object.values(NET.sources || {}).map(s => `<a class="up" href="${safe(s.url)}" target="_blank" rel="noopener noreferrer">${esc(s.name)}</a>`).join(", ")}. Updated weekly; last read ${NET.fetched ? new Date(NET.fetched * 1000).toISOString().slice(0, 10) : "not yet"}.`;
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
  $$(".netzoom button").forEach(b => b.onclick = () => { if (b.dataset.z === "in") zoom(1.4); else if (b.dataset.z === "out") zoom(1 / 1.4); else { s = 1; tx = ty = 0; apply() } });
}

const netDates = e => `${e.since ? e.since.slice(0, 4) : "?"}–${e.until ? e.until.slice(0, 4) : "present"}`;
function netList(id, edges) {
  const n = NET.by[id], other = e => NET.by[e.source === id ? e.target : e.source];
  const groups = {};
  edges.slice().sort((a, b) => (a.until ? 1 : 0) - (b.until ? 1 : 0) || (other(a).name || "").localeCompare(other(b).name || "")).forEach(e => (groups[netKind(e.type)] = groups[netKind(e.type)] || []).push(e));
  const hidden = (NET.adj[id] || []).length - edges.length;
  return `<h3>${esc(n.name)}</h3><p class="meta">${esc(n.type === "government" ? "Government" + (n.score != null ? " · WWAM score " + n.score : "") : n.type === "bloc" ? (n.kind || "") + " bloc" : n.type === "firm" ? "Firm registered under the US Foreign Agents Registration Act (registration " + n.registration + ")" : "Organisation (owner-approved profile)")}
    ${n.type === "government" ? ` · <a class="up" href="#/c/${esc(n.id)}">country page</a>` : ""}${n.source_url ? ` · <a class="up" href="${safe(n.source_url)}" target="_blank" rel="noopener noreferrer">source record</a>` : ""}${n.profile ? ` · <a class="up" href="#/e/${esc(n.profile)}">profile</a>` : ""}</p>
    ${Object.entries(groups).map(([k, l]) => `<h4>${esc(NETSTYLE[k].label)} (${l.length})</h4><ul>${l.map(e => { const o = other(e); return `<li><a class="up" href="#/network/${encodeURIComponent(o.id)}">${esc(o.name)}</a> <span class="meta">${netDates(e)}${e.until ? " (ended)" : ""}${e.principals ? " · for " + esc(e.principals.join("; ")) : ""}${e.source_url ? ` · <a class="up" href="${safe(e.source_url)}" target="_blank" rel="noopener noreferrer">source</a>` : ""}</span></li>` }).join("")}</ul>`).join("") || `<p class="meta">No connections with the current filters.</p>`}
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
  const rows = [["from", "to", "type", "since", "until", "detail", "source"], ...(NET.adj[NETF] || []).filter(netShown).map(x => [NET.by[NETF].name, other(x).name, x.type, x.since || "", x.until || "", (x.principals || []).join("; "), x.source_url || (NET.sources[x.type] || {}).url || ""])];
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([rows.map(r => r.map(cell).join(",")).join("\n")], { type: "text/csv" })); a.download = `wwam-network-${NETF.replace(/[^A-Za-z0-9]/g, "_")}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});
