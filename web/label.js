// Headline labelling for evaluation and tuning. All state stays in localStorage; export as a test-format file.
const CATS = [["violence", "Political violence"], ["press", "Press / expression"], ["courts", "Courts, police, law"], ["elections", "Elections / opposition"],
  ["minorities", "Minorities / migrants"], ["context", "Far-right / authoritarian movement"], ["none", "Not relevant"]];
const KEY = "wwam-labels-v1", $ = s => document.querySelector(s);
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const safe = u => /^https?:\/\//i.test(u) ? esc(u) : "#";
let L = {}; try { L = JSON.parse(localStorage.getItem(KEY) || "{}") } catch (e) { L = {} }
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(L)) } catch (e) { } };
let items = [], queue = [], cur = null, history = [];

function shuffle(a, seed) { let s = seed; for (let i = a.length - 1; i > 0; i--) { s = (s * 9301 + 49297) % 233280; const k = Math.floor(s / 233280 * (i + 1));[a[i], a[k]] = [a[k], a[i]] } return a }
function next() {
  cur = queue.find(x => !L[x.id]);
  if (!cur) { $("#q").innerHTML = `<p class="hl">All caught up.</p><p class="meta">New headlines arrive with each hourly run. ${Object.keys(L).length} labelled so far.</p>`; stats(); return }
  $("#q").innerHTML = `<div class="meta">${esc(cur.source)} · ${new Date(cur.ts * 1000).toISOString().slice(0, 16).replace("T", " ")} UTC · ${esc(cur.origin || "")}</div>
  <div class="hl"><a href="${safe(cur.url)}" target="_blank" rel="noopener noreferrer">${esc(cur.title)}</a></div>
  <div class="keys">${CATS.map((c, i) => `<button data-c="${c[0]}">${c[1]}<kbd>${i + 1}</kbd></button>`).join("")}</div>
  <div class="row" style="margin-top:10px"><button id="skip">Skip<kbd>S</kbd></button><button id="undo">Undo<kbd>U</kbd></button></div>
  <div class="verdict meta" id="v"></div>`;
  document.querySelectorAll("[data-c]").forEach(b => b.onclick = () => label(b.dataset.c));
  $("#skip").onclick = skip; $("#undo").onclick = undo;
  stats();
}
function label(c) {
  if (!cur) return;
  L[cur.id] = { c, title: cur.title, verdict: cur.verdict, t: Date.now() }; save(); history.push(cur.id);
  const agree = (c === "none") === (cur.verdict === "none") && (c === "none" || c === cur.verdict);
  const v = $("#v"); v.innerHTML = `Pipeline said <b>${esc(cur.verdict)}</b>: <span class="${agree ? "agree" : "disagree"}">${agree ? "agrees" : "disagrees"}</span>`;
  setTimeout(next, 450);
}
function skip() { if (cur) { queue = queue.filter(x => x !== cur).concat([cur]); next() } }
function undo() { const id = history.pop(); if (id) { delete L[id]; save(); queue.sort((a, b) => (b.id === id) - (a.id === id)); next() } }
function stats() {
  const v = Object.values(L); let tp = 0, fp = 0, fn = 0, same = 0, both = 0;
  v.forEach(x => { const y = x.c !== "none", p = x.verdict !== "none"; if (y && p) { tp++; both++; same += x.c === x.verdict } else if (p) fp++; else if (y) fn++ });
  const pct = (a, b) => b ? Math.round(100 * a / b) + "%" : "–";
  $("#P").textContent = pct(tp, tp + fp); $("#R").textContent = pct(tp, tp + fn); $("#T").textContent = pct(same, both);
  $("#count").textContent = `${v.length} labelled · ${v.filter(x => x.c !== "none").length} relevant`;
}
$("#dl").onclick = () => {
  const v = Object.values(L).sort((a, b) => a.t - b.t);
  const d = new Date().toISOString().slice(0, 10);
  const txt = `# type|headline  Real headlines labelled with label.html on ${d} (${v.length} labels). Labeller saw the pipeline's\n# verdict only after choosing. Sampled at random from kept AND rejected headlines.\n` + v.map(x => `${x.c}|${x.title.replace(/[\r\n|]+/g, " ")}`).join("\n") + "\n";
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([txt], { type: "text/plain" })); a.download = `headlines_labelled_${d}.txt`; a.click();
};
$("#clear").onclick = () => { if (Object.keys(L).length && window.confirm("Delete all labels stored in this browser?")) { L = {}; save(); history = []; next() } };
document.addEventListener("keydown", e => {
  if (e.target.closest && e.target.closest("input,textarea")) return;
  const n = parseInt(e.key, 10); if (n >= 1 && n <= CATS.length) { label(CATS[n - 1][0]); e.preventDefault() }
  else if (e.key.toLowerCase() === "s") skip(); else if (e.key.toLowerCase() === "u") undo();
});
fetch("data/review_sample.json", { cache: "no-cache" }).then(r => r.ok ? r.json() : { items: [] }).then(d => {
  items = d.items || []; queue = shuffle(items.slice(), 12345); next();
}).catch(() => { $("#q").innerHTML = `<p class="meta">No review sample published yet; it appears after the next pipeline run.</p>` });
