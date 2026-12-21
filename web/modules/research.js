/* WWAM research module (loaded on first use): the score sensitivity explorer (directive 4.6).
   Recomputes scores in the browser from the exact published scoring inputs (data/sensitivity.json) under documented
   alternative conditions. With no option set it reproduces the published scores, and says so. Nothing here changes
   any published score; recalculations are labelled experimental. Classic script sharing app.js's global scope. */
let SENS = null;
const SENSOPT = { window: 0, syn: false, rules: false, corr: false, off: false, en: false };
const SENSLAB = { syn: "Exclude reports that are only syndicated copies", rules: "Rules-classified reports only (exclude AI-model classifications)",
  corr: "Independently corroborated reports only (2 or more outlets)", off: "Reports from official sources only", en: "English-language reports only (common language coverage)" };

function sensRecompute(S, o, perIndicator) {
  const P = S.params, now = S.now, win = o.window || P.window_days, hl = P.half_life_days, K = P.pressure_k, cap = P.adjust_max_points;
  const langs = o.en ? ["en"] : P.languages_enabled, ws = {}, cnt = {}, srcs = {}, used = {};
  for (const [iso3, ind, sev, nov, ds, ts, lang, rec, syn, basis, off] of S.events) {
    if (ts < now - win * 86400 || rec || (lang && !langs.includes(lang))) continue;
    const n = nov || ds.length || 1;
    if ((o.syn && syn) || (o.rules && basis) || (o.corr && n < 2) || (o.off && !off)) continue;
    const w = sev * Math.min(1, .5 + .25 * n) * Math.pow(.5, Math.max(0, (now - ts) / 86400) / hl) / iso3.length;
    for (const c of iso3) {
      ((ws[c] = ws[c] || {})[S.indicators[ind]] = ws[c][S.indicators[ind]] || []).push(w);
      cnt[c] = (cnt[c] || 0) + 1; (srcs[c] = srcs[c] || new Set()); ds.forEach(d => srcs[c].add(d)); used[c] = (used[c] || 0) + 1;
    }
  }
  const out = {};
  for (const c of new Set([...Object.keys(ws), ...Object.keys(S.baselines)])) {
    const b = S.baselines[c] || {}, ns = srcs[c] ? srcs[c].size : 0, hasB = Object.keys(b).length > 0;
    if (!hasB && !(((cnt[c] || 0) >= P.min_events_no_baseline && ns >= P.min_sources_no_baseline) || ns >= 3)) continue;
    let tot = 0; const ind = {};
    for (const i of S.indicators) {
      const base = b[i] != null ? b[i] : S.prior[i], lst = ((ws[c] || {})[i] || []).slice().sort((x, y) => y - x);
      const raw = lst.reduce((a, w, k) => a + w / Math.sqrt(k + 1), 0), v = Math.min(100, base + cap * (1 - Math.exp(-raw / K)));
      tot += S.weights[i] * v; ind[i] = { base, events: lst.length, points: v - base, score: v };
    }
    out[c] = perIndicator ? { score: Math.round(tot), ind, used: used[c] || 0 } : Math.round(tot);
  }
  return out;
}
const sensRound = x => Math.round(x * 10) / 10;
function sensOptsFromHash() {
  const m = location.hash.match(/\/Sensitivity\/([\w,]+)/), o = { ...SENSOPT, window: 0 };
  if (m) m[1].split(",").forEach(k => { if (/^w\d+$/.test(k)) o.window = +k.slice(1); else if (k in o) o[k] = true });
  return o;
}
async function sensTab(id) {
  const el = $("#sensbox"); if (!el) return;
  if (!SENS) {
    el.innerHTML = `<p class="meta">Loading the scoring inputs…</p>`;
    SENS = await j("data/sensitivity.json" + (REL.cur ? "?r=" + encodeURIComponent(REL.cur.release_id) : "")).catch(() => null);
    if (!SENS) { el.innerHTML = `<p class="meta">The scoring inputs could not be loaded. Try again when online.</p>`; return }
    const base = sensRecompute(SENS, {}), offc = Object.keys(SENS.official);
    SENS.check = { same: offc.filter(c => base[c] === SENS.official[c]).length, total: offc.length };
  }
  if (!$("#sensbox")) return;
  const o = sensOptsFromHash(), S = SENS, cur = sensRecompute(S, o, true), def = sensRecompute(S, {}, true);
  const off = S.official[id], r = cur[id], d0 = def[id];
  const ctrl = `<fieldset class="sensopt"><legend>Conditions</legend>${Object.entries(SENSLAB).map(([k, l]) => `<label><input type="checkbox" data-o="${k}" ${o[k] ? "checked" : ""}> ${esc(l)}</label>`).join("")}
    <label>Observation window <select class="sel" id="sensw">${[0, 7, 14, 30].map(w => `<option value="${w}" ${o.window === w ? "selected" : ""}>${w ? w + " days" : "as published (" + S.params.window_days + " days)"}</option>`).join("")}</select></label></fieldset>`;
  const rows = r ? S.indicators.map(i => `<tr><th scope="row">${esc(COMP[i] || i)}</th><td>${Math.round(r.ind[i].base)}</td><td>${sensRound(d0 ? d0.ind[i].points : 0)}</td><td>${sensRound(r.ind[i].points)}</td><td>${d0 ? d0.ind[i].events : 0} → ${r.ind[i].events}</td></tr>`).join("") : "";
  const all = Object.keys(S.official).filter(c => cur[c] != null).map(c => [c, (cur[c].score) - S.official[c]]).filter(x => x[1]).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 8);
  el.innerHTML = `<p class="meta"><b>Experimental recalculation.</b> The published score never changes here. ${esc(S.check.same + " of " + S.check.total)} published scores are reproduced exactly with no condition set${S.check.same === S.check.total ? "" : " (the rest differ by rounding or by data loaded at different times)"}.</p>${ctrl}
    ${r == null ? `<p class="meta">Under these conditions ${esc(cname(id))} has too little evidence for a score (no expert baseline and fewer than the minimum reports or outlets).</p>`
      : `<div class="sensres"><div><span class="meta">Published</span><b>${off}</b></div><div><span class="meta">Recalculated</span><b>${r.score}</b></div><div><span class="meta">Difference</span><b>${r.score - off > 0 ? "+" : ""}${r.score - off}</b></div><div><span class="meta">Reports used</span><b>${r.used}</b><span class="meta">of ${d0 ? d0.used : 0}</span></div></div>
      <table class="tbl"><caption class="sr">Indicators under the selected conditions</caption><thead><tr><th scope="col">Indicator</th><th scope="col">Baseline</th><th scope="col">Event points, published</th><th scope="col">Event points, recalculated</th><th scope="col">Reports</th></tr></thead><tbody>${rows}</tbody></table>`}
    ${all.length ? `<h4>Largest changes worldwide under these conditions</h4><ul>${all.map(([c, dv]) => `<li><a class="up" href="#/c/${esc(c)}/Sensitivity${location.hash.match(/\/Sensitivity(\/[\w,]+)/)?.[1] || ""}">${esc(cname(c))}</a> ${dv > 0 ? "+" : ""}${dv}</li>`).join("")}</ul>` : ""}
    <p class="meta"><b>Assumptions and limits.</b> The same formula, baselines, severity and recency as the published score (methodology ${esc(S.methodology_version)}); only the set of reports changes. Excluding reports can only lower event points: a lower recalculation does not mean the published score is too high, only how much it rests on that kind of report. "Official sources" are recognised by web address (government, parliament, court and intergovernmental domains). Scores are computed for ${new Date(S.now * 1000).toISOString().slice(0, 16).replace("T", " ")} UTC. <a class="up" href="${esc(location.href.split("#")[0] + location.hash)}" id="senslink">Link to this configuration</a></p>`;
  const apply = () => {
    const sel = Object.keys(SENSLAB).filter(k => $(`#sensbox input[data-o="${k}"]`).checked), w = +$("#sensw").value;
    const tag = [...sel, ...(w ? ["w" + w] : [])].join(",");
    history.replaceState(null, "", `#/c/${id}/Sensitivity${tag ? "/" + tag : ""}`); sensTab(id);
  };
  $$("#sensbox input[data-o]").forEach(x => x.onchange = apply); $("#sensw").onchange = apply;
}
