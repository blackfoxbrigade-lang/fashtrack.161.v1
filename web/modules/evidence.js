/* WWAM module: evidence explorer, daily briefing, "since your last visit", citations and local settings.
   Loaded before app.js as a classic script (no build step; CSP script-src 'self'). It shares app.js's global scope:
   everything here runs only when called, after app.js has defined D, REL, PREF, esc, $, j and the other helpers.
   Top-level code here must not touch app.js globals at load time. */
"use strict";
/* ---------- evidence explorer, daily briefing, since your last visit, citations ---------- */
const EVS = { corroborated: "Independently corroborated", syndicated_only: "One report, reproduced by others", single_report: "Single report (unconfirmed)" };
// lifecycle (1.16.0): derived each run from the corrections log, later related reports and the reporting itself; never resolved automatically
const LIFE = { retracted: "Retracted (corrections log)", corrected: "Corrected (corrections log)", superseded: "Superseded (corrections log)",
  disputed: "Disputed by a later report (unverified)", possibly_reversed: "A later report describes a reversal (unverified)",
  primary_source_supported: "Supported by an official source", corroborated: "Independently corroborated", unconfirmed: "Unconfirmed" };
const BASIS = { rules: "deterministic rules", model: "rules, then the English zero-shot model", "multilingual model": "multilingual zero-shot model (no English rules)" };
const CFROM = { headline: "named in the headline", headline_place: "a place named in the headline", article_location: "the article's location (GDELT)", outlet: "the outlet's home country", actor: "the acting government named in the headline (an institution or a current office-holder)" };
const EVARCH = {};
const FUK = { reversal: "Possible reversal or release", confirmation: "Possible confirmation", dispute: "Disputed or denied", correction: "Correction or retraction" };
let BR = null, BRD = null, SINCE_OK = false, VISIT_SAVED = false;
const rq = () => REL.cur ? "?r=" + encodeURIComponent(REL.cur.release_id) : "";
const dstr = ts => new Date(ts * 1000).toISOString().slice(0, 16).replace("T", " ") + " UTC";
function dlJson(obj, name) { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 1)], { type: "application/json" })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000) }
function citeHtml(title, url, key) {
  const rel = REL.cur ? REL.cur.release_id : "unknown release", mv = (REL.cur && REL.cur.methodology_version) || "", yr = ((REL.cur && REL.cur.generated) || new Date().toISOString()).slice(0, 4);
  const av = D.about && D.about.application_version ? `, WWAM ${D.about.application_version}` : "";
  const acc = new Date().toISOString().slice(0, 10), accL = new Date().toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }), org = "World Wide Authoritarianism Monitor";
  const f = { APA: `${org}. (${yr}). ${title} [Data set; release ${rel}; methodology ${mv}${av}]. Retrieved ${accL}, from ${url}`,
    MLA: `${org}. "${title}." WWAM, release ${rel}, methodology ${mv}${av}, ${yr}, ${url}. Accessed ${accL}.`,
    Chicago: `${org}. "${title}." Release ${rel}, methodology version ${mv}${av}. Accessed ${accL}. ${url}.`,
    BibTeX: `@misc{wwam_${String(key).replace(/[^\w]/g, "_")}_${acc.replace(/-/g, "")},\n  author = {{World Wide Authoritarianism Monitor}},\n  title = {${title}},\n  year = {${yr}},\n  note = {Release ${rel}, methodology ${mv}. Automated assessment; see limitations},\n  url = {${url}},\n  urldate = {${acc}}\n}`,
    "Plain text": `${title}. World Wide Authoritarianism Monitor (WWAM), release ${rel}, methodology ${mv}${av}. ${url} (retrieved ${acc}). Automated assessment from news reports and expert indices; read with the stated limitations.` };
  return `<details class="cite noprint"><summary>Cite this</summary>${Object.entries(f).map(([k, v]) => `<div class="meta">${k}</div><pre>${esc(v)}</pre>`).join("")}</details>`;
}
async function shardEvent(id, m) {
  if (!/^\d{4}-\d{2}$/.test(m)) return null;
  const sh = /[a-z0-9]/i.test(id[0]) ? id[0].toLowerCase() : "_", k = m + "/" + sh;
  if (!EVARCH[k]) EVARCH[k] = await j(`data/archive/events/${k}.json` + rq()).catch(() => ({ events: {}, failed: true }));
  return (EVARCH[k].events || {})[id] || null;
}
async function findEvent(id, mo) {
  // the events list carries only what lists need; the full evidence record is in the month's archive shard
  const e = (D.ev || []).find(x => x.id === id);
  if (e) { const full = await shardEvent(id, new Date(e.ts * 1000).toISOString().slice(0, 7)); return { e: { ...e, ...(full || {}) }, live: true, partial: !full } }
  let months = mo ? [mo] : [];
  if (!months.length) { const idx = await j("data/archive.json" + rq()).catch(() => null); months = ((idx && idx.months) || []).map(m => m.month).reverse().slice(0, 4) }
  for (const m of months) { const x = await shardEvent(id, m); if (x) return { e: x, live: false } }
  return null;
}
async function openEvent(id, mo) {
  go("map"); $("#panel").innerHTML = `<p class="meta">Loading evidence…</p>`;
  const r = id && /^[\w-]{6,40}$/.test(id) ? await findEvent(id, mo) : null;
  if (!r) { $("#panel").innerHTML = `<div class="bc"><a href="#/map">World</a></div><h2>Event not found</h2><p class="meta">This event is not in the published window or the monthly event archive. Archived events are kept from 19 December 2026.</p>`; return }
  if ((r.e.scoring || {}).counts) await fullExplain();      // the indicator breakdown is needed for the share of points
  const e = r.e, c3 = (e.iso3 || [])[0], c = D.c[c3], sco = e.scoring || {}, ind = c && c.explain && c.explain.indicators && c.explain.indicators[e.type];
  const mon = new Date(e.ts * 1000).toISOString().slice(0, 7), perm = location.href.split("#")[0] + `#/ev/${mon}/${e.id}`;
  if (location.hash !== `#/ev/${mon}/${e.id}`) history.replaceState(null, "", `#/ev/${mon}/${e.id}`);
  if (CEN[c3] && !QUIET) fly(CEN[c3][1], CEN[c3][0], 1.6, 900);
  const share = sco.counts && ind && ind.weighted_events ? Math.round(100 * sco.weight / ind.weighted_events * ind.event_points) / 100 : null;
  const out = (e.domains || []).length ? e.domains.map(esc).join(", ") : esc(e.source);
  let h = `<div class="bc"><a href="#/map">World</a> › ${c3 ? `<a href="#/c/${esc(c3)}">${esc(cname(c3))}</a> › ` : ""}Event</div>${shareBtn()}
  <h2 style="font-size:19px;padding-right:84px"><a href="${safe(e.url)}" target="_blank" rel="noopener noreferrer" style="color:inherit">${esc(e.title)}</a> <span class="meta" style="font-size:12px;font-weight:400">(opens the publisher)</span></h2>
  <div class="chips"><span class="tag">${esc(TYPE[e.type] || e.type)}</span> <span class="evs">${esc(EVS[e.evidence] || e.evidence || "evidence not recorded")}</span>${e.lifecycle && !["corroborated", "unconfirmed"].includes(e.lifecycle) ? ` <span class="tag" title="Event lifecycle">${esc(LIFE[e.lifecycle] || e.lifecycle)}</span>` : ""}${e.recovery ? ` <span class="tag" style="background:#d7efe4;color:#14432f">Recovery${e.recovery === "announced" ? " (announced)" : ""}</span>` : ""}${e.lang ? ` <span class="tag">${esc(e.lang.toUpperCase())} · machine-classified</span>` : ""}</div>
  ${r.partial ? `<div class="note">The full evidence record could not be loaded (offline?); showing the summary only.</div>` : ""}${r.live ? "" : `<div class="note">Archived record, last published ${esc((e.last_published || "").slice(0, 10))}. This event has left the 14-day news window; its details are as last published.</div>`}
  <h3>Reporting</h3><div class="kv"><span>First reported</span><b>${dstr(e.ts)}</b><span>Last update</span><b>${dstr(e.updated || e.ts)}</b><span>Independent outlets (${e.n_src || 1})</span><b>${out}</b>
  <span>Syndicated copies (${e.n_syndicated || 0})</span><b>${(e.syndicated_domains || []).map(esc).join(", ") || "none"}</b><span>Articles collected</span><b>${e.n_articles || 1}</b></div>
  <div class="meta">${esc(EVS[e.evidence] || "")}${e.evidence === "single_report" ? ": one outlet so far; nothing here has been confirmed by another source." : e.evidence === "syndicated_only" ? ": copies of one report are not independent confirmation." : e.evidence === "corroborated" ? ": two or more outlets reported it independently. This describes reporting, not proof." : ""}${e.legacy_outlet_count ? " Merged before syndicated copies were told apart (methodology 1.2): the outlet count may include copies." : ""}</div>
  <h3>Where</h3><div class="kv"><span>Country</span><b>${(e.iso3 || []).map(x => `<a href="#/c/${esc(x)}">${esc(cname(x))}</a>`).join(", ")}</b><span>Assigned from</span><b>${esc(CFROM[e.country_from] || e.country_from || "not recorded")}</b>
  <span>Places</span><b>${(e.places || []).map((p, i) => PL[p] ? `<a href="${placeHref(p, c3)}">${esc(PL[p].name)}</a>` : esc((e.place_names || [])[i] || p)).join(", ") || "country level only"}</b><span>Place assigned from</span><b>${esc(e.place_from || "not recorded")}</b></div>
  <h3>Classification</h3><div class="kv"><span>Indicator</span><b>${esc(COMP[e.type] || TYPE[e.type] || e.type)}</b><span>Decided by</span><b>${esc(BASIS[e.basis] || e.basis || "not recorded")}</b><span>Severity (1–3)</span><b>${e.sev}</b>${(e.tags || []).length ? `<span>Descriptive tags</span><b>${e.tags.map(t => esc(XTAG[t] || t)).join(", ")}</b>` : ""}${(e.inst || []).length ? `<span>Institution watch (experimental)</span><b>${e.inst.map(t => esc(INST[t] || t)).join(", ")}</b>` : ""}</div>
  <h3>Contribution to the score</h3>${sco.counts === undefined ? `<p class="meta">Not recorded for this event.</p>` : sco.counts ? `<div class="kv"><span>Counts toward</span><b>${esc(cname(c3))}, ${esc(COMP[e.type])}</b><span>Weight</span><b>${sco.severity} severity × ${sco.corroboration_factor} corroboration × ${sco.recency_factor} recency = ${sco.weight}</b>${share != null ? `<span>Approximate share of this indicator's event points</span><b>${share} of ${ind.event_points} points</b>` : ""}</div><div class="meta">The share is a proportional attribution of a capped, non-linear adjustment: an approximation for explanation, not an exact marginal effect. Recency halves the weight every ${(c && c.explain && c.explain.recency && c.explain.recency.half_life_days) || 10} days.</div>` : `<p>Does not count toward any score: ${esc(sco.reason || "")}.</p>`}
  ${(e.followups || []).length ? `<h3>Later reports that may be related</h3><p class="meta">Matched automatically (same country, at least two shared names, a headline that signals a development). Not confirmed: check them before relying on them. Nothing is marked resolved and no score changes because of them.</p>${e.followups.map(f => `<div class="ev"><span class="tag">${esc(FUK[f.kind] || f.kind)}</span> <span class="src">${dstr(f.ts)} · ${esc(f.source)} · <a class="up" href="#/ev/${esc(f.id)}">evidence</a></span><br><span class="hl"><a href="${safe(f.url)}" target="_blank" rel="noopener noreferrer">${esc(f.title)}</a></span></div>`).join("")}` : ""}
  ${(e.follows || []).length ? `<p class="meta">This report may follow up ${e.follows.map(x => `<a class="up" href="#/ev/${esc(x)}">an earlier event</a>`).join(", ")} (automatic match, not confirmed).</p>` : ""}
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
  ${(b.regions || []).length ? `<h3>By region <span class="meta">(UN M49 regions; an event naming countries in two regions counts in both)</span></h3><div style="overflow-x:auto"><table><caption class="sr">Last 24 hours by region</caption><tr><th scope="col">Region</th><th scope="col">Developments (corroborated)</th><th scope="col">Countries</th><th scope="col">Moved 2+ points</th><th scope="col">Most reported</th></tr>${b.regions.map(r => `<tr><td><b>${esc(r.region)}</b><br><span class="meta">${r.countries_scored} scored</span></td><td>${r.developments} (${r.corroborated})</td><td>${r.countries_with_developments}</td><td>${r.moved}${r.largest_moves.length ? `<br><span class="meta">${r.largest_moves.map(x => `<a class="up" href="#/c/${esc(x.iso3)}">${esc(x.name)}</a> ${sign(x.change)}`).join(", ")}</span>` : ""}</td><td>${r.top_developments.length ? r.top_developments.slice(0, 2).map(x => `<a href="#/ev/${esc(x.id)}" class="up">${esc(x.title.length > 90 ? x.title.slice(0, 88) + "…" : x.title)}</a>`).join("<br>") : `<span class="meta">none</span>`}</td></tr>`).join("")}</table></div>` : ""}
  <h3>Democratic recovery</h3>${b.recovery.length ? b.recovery.map(ev).join("") : `<p class="meta">None recorded.</p>`}
  <h3>Legislation</h3>${b.legislation.length ? b.legislation.map(x => `<div class="ev"><span class="tag">${esc(x.number || "")}</span> <span class="src">${esc(x.status || x.stage || "")} · ${esc(x.latest || "")}</span><br><a href="${safe(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a></div>`).join("") : `<p class="meta">No new steps in monitored legislatures (pilot: Canada's federal Parliament).</p>`}
  ${b.corrections.length ? `<h3>Corrections, last 7 days</h3>${b.corrections.map(x => `<p>${esc(x.date || "")}: ${esc(x.summary || x.what || "")}</p>`).join("")}` : ""}
  ${b.week ? `<h3>The last ${b.week.days} days</h3><p>${b.week.developments} developments in ${b.week.countries} countries (${b.week.corroborated} independently corroborated); ${b.week.recovery} recovery ${b.week.recovery === 1 ? "story" : "stories"}. By indicator: ${Object.entries(b.week.by_indicator).map(([k, v]) => esc(k) + " " + v).join(", ") || "none"}.</p>
  <p class="meta">Most reported: ${b.week.most_reported_countries.map(x => `<a class="up" href="#/c/${esc(x.iso3)}">${esc(x.name)}</a> (${x.developments})`).join(", ") || "none"}. ${esc(b.week.caution)}</p>
  ${b.week.score_changes_7d.length ? `<p>Largest comparable 7-day score changes: ${b.week.score_changes_7d.map(x => `<a class="up" href="#/c/${esc(x.iso3)}">${esc(x.name)}</a> ${sign(x.change)}`).join(", ")}.</p>` : `<p class="meta">${esc(b.week.score_note || "No comparable 7-day score changes.")}</p>`}` : ""}
  ${b.month ? `<h3>This month so far <span class="meta">(${esc(b.month.month)}, through ${esc(b.month.through)})</span></h3><p>${b.month.developments} developments in ${b.month.countries} countries (${b.month.corroborated} independently corroborated); ${b.month.recovery} recovery ${b.month.recovery === 1 ? "story" : "stories"}. By indicator: ${Object.entries(b.month.by_indicator || {}).map(([k, v]) => `${esc(k)} ${v}`).join(", ") || "none"}.</p>
  <p class="meta">Most reported: ${(b.month.most_reported_countries || []).map(x => `<a class="up" href="#/c/${esc(x.iso3)}">${esc(x.name)}</a> (${x.developments})`).join(", ") || "none"}.</p>
  ${(b.month.score_changes || []).length ? `<p>Largest score changes since ${esc(b.month.since)}: ${b.month.score_changes.map(x => `<a class="up" href="#/c/${esc(x.iso3)}">${esc(x.name)}</a> ${sign(x.change)}`).join(", ")}.</p>` : `<p class="meta">${esc(b.month.score_note || "No score changed this month.")}</p>`}` : ""}
  ${(PREF.watch || []).length ? (() => { const w = new Set(PREF.watch), mine = b.developments.filter(x => (x.iso3 || []).some(c => w.has(c))), ch = b.score_changes.filter(x => w.has(x.iso3)); return `<h3>Your watchlist <span class="meta">(from this browser)</span></h3>${mine.length ? mine.map(ev).join("") : `<p class="meta">No new developments for your watched countries in today's list.</p>`}${ch.length ? `<p>${ch.map(x => `${esc(x.name)} ${x.from} → ${x.to}`).join(", ")}</p>` : ""}` })() : ""}
  <h3>Reporting gaps</h3>${b.reporting_gaps.length ? `<p class="meta">High structural risk but little reporting reaches WWAM. Few reports are not evidence that nothing is happening.</p>${b.reporting_gaps.map(x => `<a class="wl" href="#/c/${esc(x.iso3)}"><span><b>${esc(x.name)}</b><br><span class="meta">reporting coverage: ${esc(x.coverage)}</span></span>${num(x.score)}</a>`).join("")}` : `<p class="meta">None flagged.</p>`}
  <p class="meta">${esc(b.note)}</p><p class="noprint"><button type="button" class="share" style="position:static" id="brdl">Download (JSON)</button> <button type="button" class="share" style="position:static" id="brpr">Print</button></p>${citeHtml("Daily briefing, " + b.date, location.href.split("#")[0] + "#/briefing/" + b.date, "brief-" + b.date)}`;
  $("#brdl").onclick = () => dlJson(b, `wwam-briefing-${b.date}.json`); $("#brpr").onclick = () => window.print();
}
/* country brief: one printable, citable page per country, assembled in the browser from published records only
   (score, its breakdown and limits, the last 30 days of stories, descriptive indicators). No sentence is generated. */
function countryBrief(id, c) {
  const x = c.explain || {}, ev = CEV[id] || [], now = Date.now() / 1000, name = cname(id);
  const dev = l => l.filter(e => COMP[e.type] && !e.recovery), wk = ev.filter(e => e.ts >= now - 7 * 86400);
  const cnt = l => { const o = {}; dev(l).forEach(e => o[e.type] = (o[e.type] || 0) + 1); return Object.entries(o).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${esc(COMP[k])} ${n}`).join(", ") || "none" };
  const cor = l => dev(l).filter(e => e.evidence === "corroborated").length, rec = ev.filter(e => e.recovery);
  const top = dev(ev).sort((a, b) => (b.evidence === "corroborated") - (a.evidence === "corroborated") || b.sev * b.n_src - a.sev * a.n_src || b.ts - a.ts).slice(0, 6);
  const cov = ((D.cov && D.cov.countries && D.cov.countries[id]) || {}).confidence || "none", day = new Date((REL.cur && REL.cur.generated) || Date.now()).toISOString().slice(0, 10);
  const ind = Object.entries(x.indicators || {}).sort((a, b) => b[1].score - a[1].score);
  const inst = Object.entries(c.institutions || {}), tags = Object.entries(c.indicators_extra || {}).sort((a, b) => b[1] - a[1]);
  const story = e => `<li><a href="#/ev/${esc(e.id)}" class="up">${esc(e.title)}</a> <span class="meta">${esc(new Date(e.ts * 1000).toISOString().slice(0, 10))} · ${esc(e.source)}${e.n_src > 1 ? " · " + e.n_src + " outlets" : ""} · ${esc(EVS[e.evidence] || e.evidence || "")}</span></li>`;
  return `<div class="cbrief"><h3>${esc(name)}: briefing, ${esc(day)}</h3>
  <p class="meta">Assembled from WWAM's published records (release <code>${esc(REL.cur ? REL.cur.release_id : "unknown")}</code>, methodology ${esc(x.methodology_version || "")}). Every count below comes from the data; nothing is written by a model. Headlines link to their evidence pages and publishers.</p>
  ${gauge(c.score)}<p><b>Risk score ${c.score} (${esc(lab(c.score))})</b>: ${c.has_baseline ? `structural baseline ${c.baseline} from expert data (${esc(x.baseline_source || "V-Dem")})` : `no expert baseline, so it starts from a neutral prior of ${c.baseline}`}, plus ${c.adjustment} points from recent events. ${chg(c) ? "Change: " + esc(chgTxt(c)) + "." : "Not enough comparable history yet for a change figure."}</p>
  ${ind.length ? `<p class="meta">By indicator (score, events counted in 30 days): ${ind.map(([k, v]) => `${esc(COMP[k] || k)} ${v.score} (${v.events})`).join(" · ")}.</p>` : ""}
  ${(x.reasons || []).length ? `<h4>Why it changed since the previous day</h4><ul>${x.reasons.slice(0, 4).map(r => `<li>${esc(r)}</li>`).join("")}</ul>` : ""}
  <h4>Reported developments</h4><p>Last 7 days: ${dev(wk).length} (${cor(wk)} independently corroborated); by indicator: ${cnt(wk)}.<br>Last 30 days: ${dev(ev).length} (${cor(ev)} corroborated); by indicator: ${cnt(ev)}. Recovery stories: ${rec.length}.</p>
  ${top.length ? `<h4>Most significant reports, 30 days</h4><ul>${top.map(story).join("")}</ul>` : `<p class="meta">No reports in the last 30 days.</p>`}
  ${inst.length ? `<h4>Institution watch (experimental)</h4><p>${inst.map(([k, n]) => `${esc(INST[k] || k)} ${n}`).join(", ")}: reports of actions against these institutions in 30 days. Descriptive; not a finding that any action was improper.</p>` : ""}
  ${tags.length ? `<p class="meta">Other descriptive indicators, 30 days: ${tags.map(([k, n]) => `${esc(XTAG[k] || k)} ${n}`).join(", ")}.</p>` : ""}
  <h4>Limits</h4><ul>${(x.limits || []).map(l => `<li>${esc(l)}</li>`).join("")}<li>Reporting coverage reaching WWAM: ${esc(cov)}. Few reports are not evidence that nothing is happening.</li></ul>
  <p class="noprint"><button type="button" class="share" style="position:static" id="cbpr">Print</button> <button type="button" class="share" style="position:static" id="cbdl">Download (JSON)</button></p>
  ${citeHtml(`${name}: country briefing, ${day}`, location.href.split("#")[0] + "#/c/" + id + "/Brief", "cb-" + id)}</div>`;
}
document.addEventListener("click", e => {
  if (e.target.id === "cbpr") window.print();
  if (e.target.id === "cbdl" && FOCUS && D.c[FOCUS]) { const c = D.c[FOCUS]; dlJson({ country: FOCUS, name: cname(FOCUS), release: REL.cur && REL.cur.release_id, score: c.score, baseline: c.baseline, adjustment: c.adjustment, changes: c.changes, explain: c.explain, institutions: c.institutions || {}, indicators_extra: c.indicators_extra || {}, recovery: c.recovery, events_30d: CEV[FOCUS] || [] }, `wwam-brief-${FOCUS}.json`) }
});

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
// display settings (directive 14): text size and data saving; stored in this browser only
function settingsHtml() {
  const fs = PREF.fs || 0;
  return `<fieldset class="sensopt"><legend>Text size</legend>${["Standard", "Large", "Larger"].map((l, i) => `<label><input type="radio" name="fsz" value="${i}" ${fs === i ? "checked" : ""}> ${l}</label>`).join("")}</fieldset>
  <p><label><input type="checkbox" id="dsave" ${PREF.save ? "checked" : ""}> Save data: start with the flat map and the flat network drawing, no satellite imagery</label></p>
  <p><label><input type="checkbox" id="hcon" ${PREF.hc ? "checked" : ""}> High contrast</label></p>
  <fieldset class="sensopt"><legend>Interface language</legend><label><input type="radio" name="uil" value="en" ${(PREF.ui || "en") === "en" ? "checked" : ""}> English</label><label lang="fr"><input type="radio" name="uil" value="fr" ${PREF.ui === "fr" ? "checked" : ""}> Français</label></fieldset>
  <p class="meta">Animations follow your system's reduced-motion setting.</p>`;
}
document.addEventListener("change", e => {
  if (e.target.name === "fsz") { PREF.fs = +e.target.value; savePref(); applyDisplay() }
  if (e.target.id === "hcon") { PREF.hc = e.target.checked; savePref(); applyDisplay() }
  if (e.target.name === "uil") setUiLang(e.target.value);
  if (e.target.id === "dsave") { PREF.save = e.target.checked; PREF.mode = PREF.save ? "2d" : "auto"; PREF.net2d = PREF.save; savePref(); applyDisplay(); toast(PREF.save ? "Data saving on: the flat map is used from the next page load." : "Data saving off.") }
});
function localHtml() {
  return `<h3>Display</h3>${settingsHtml()}<h3>Stored in your browser</h3><p class="meta">Your watchlist, view settings and, if enabled, a snapshot of scores from your last visit are stored only in this browser. Nothing is sent anywhere; there are no accounts or trackers.</p>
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
    PREF.searches = Array.isArray(p.searches) ? p.searches.filter(x => typeof x === "string" && x.length <= 200).slice(0, 20) : [];
    savePref(); m(`Imported: ${w.length} watched countries, ${PREF.searches.length} saved searches.`) } catch (x) { m("That file is not a WWAM settings export.") } };
  $("#lclr").onclick = () => { try { for (const k of Object.keys(localStorage)) if (k.startsWith("wwam.")) localStorage.removeItem(k) } catch (x) { } PREF.watch = []; PREF.searches = []; m("Cleared. Reload to start fresh.") };
}
