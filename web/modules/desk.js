"use strict";
const $ = id => document.getElementById(id);
const node = (tag, text) => {
  const el = document.createElement(tag);
  el.textContent = text;
  return el;
};
const iso = seconds => new Date(seconds * 1000).toISOString();
// Capture only static interface text before any evidence or drafts are rendered.
const deskLabels = {
  "fr": {
    "Compare": "Comparer",
    "Method": "Méthode",
    "Compare countries": "Comparer des pays",
    "Indicator": "Indicateur",
    "Reports": "Rapports",
    "Latest release": "Dernière publication",
    "Title": "Titre",
    "History": "Historique",
    "Institutions": "Institutions",
    "Write": "Rédiger",
    "Research desk": "Espace de recherche",
    "First country": "Premier pays",
    "Second country": "Deuxième pays",
    "Score date · UTC": "Date du score · UTC",
    "Institutions and legislation": "Institutions et législation",
    "Institutional memberships": "Adhésions institutionnelles",
    "Legislative records": "Dossiers législatifs",
    "Electoral democracy": "Démocratie électorale",
    "First year": "Première année",
    "Last year": "Dernière année",
    "Recent reporting": "Actualités récentes",
    "Search headlines": "Rechercher des titres",
    "All indicators": "Tous les indicateurs",
    "Show more": "Voir plus",
    "Write with evidence": "Rédiger avec des sources",
    "No submission or autosave.": "Aucun envoi ni enregistrement automatique.",
    "Byline or pseudonym": "Nom ou pseudonyme",
    "Abstract": "Résumé",
    "Manuscript": "Manuscrit",
    "Disclosures and limitations": "Déclarations et limites",
    "Download manuscript (.txt)": "Télécharger le manuscrit (.txt)",
    "Save editable copy (.json)": "Enregistrer une copie modifiable (.json)",
    "Restore an editable copy from this device": "Restaurer une copie locale"
  },
  "de": {
    "Compare": "Vergleichen",
    "Method": "Methode",
    "Compare countries": "Länder vergleichen",
    "Indicator": "Indikator",
    "Reports": "Berichte",
    "Latest release": "Neueste Ausgabe",
    "Title": "Titel",
    "History": "Verlauf",
    "Institutions": "Institutionen",
    "Write": "Schreiben",
    "Research desk": "Recherchebereich",
    "First country": "Erstes Land",
    "Second country": "Zweites Land",
    "Score date · UTC": "Stichtag · UTC",
    "Institutions and legislation": "Institutionen und Gesetzgebung",
    "Institutional memberships": "Mitgliedschaften",
    "Legislative records": "Gesetzgebungsakten",
    "Electoral democracy": "Wahldemokratie",
    "First year": "Erstes Jahr",
    "Last year": "Letztes Jahr",
    "Recent reporting": "Aktuelle Berichte",
    "Search headlines": "Schlagzeilen suchen",
    "All indicators": "Alle Indikatoren",
    "Show more": "Mehr anzeigen",
    "Write with evidence": "Mit Quellen schreiben",
    "No submission or autosave.": "Kein Versand oder automatisches Speichern.",
    "Byline or pseudonym": "Name oder Pseudonym",
    "Abstract": "Zusammenfassung",
    "Manuscript": "Manuskript",
    "Disclosures and limitations": "Offenlegungen und Grenzen",
    "Download manuscript (.txt)": "Manuskript herunterladen (.txt)",
    "Save editable copy (.json)": "Bearbeitbare Kopie speichern (.json)",
    "Restore an editable copy from this device": "Lokale Kopie wiederherstellen"
  },
  "es": {
    "Compare": "Comparar",
    "Method": "Método",
    "Compare countries": "Comparar países",
    "Indicator": "Indicador",
    "Reports": "Informes",
    "Latest release": "Última edición",
    "Title": "Título",
    "History": "Historial",
    "Institutions": "Instituciones",
    "Write": "Escribir",
    "Research desk": "Mesa de investigación",
    "First country": "Primer país",
    "Second country": "Segundo país",
    "Score date · UTC": "Fecha de puntuación · UTC",
    "Institutions and legislation": "Instituciones y legislación",
    "Institutional memberships": "Afiliaciones institucionales",
    "Legislative records": "Registros legislativos",
    "Electoral democracy": "Democracia electoral",
    "First year": "Primer año",
    "Last year": "Último año",
    "Recent reporting": "Noticias recientes",
    "Search headlines": "Buscar titulares",
    "All indicators": "Todos los indicadores",
    "Show more": "Mostrar más",
    "Write with evidence": "Escribir con fuentes",
    "No submission or autosave.": "Sin envío ni guardado automático.",
    "Byline or pseudonym": "Nombre o seudónimo",
    "Abstract": "Resumen",
    "Manuscript": "Manuscrito",
    "Disclosures and limitations": "Declaraciones y limitaciones",
    "Download manuscript (.txt)": "Descargar manuscrito (.txt)",
    "Save editable copy (.json)": "Guardar copia editable (.json)",
    "Restore an editable copy from this device": "Restaurar copia local"
  }
};
const picker = $("uilang");
const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
const originals = new Map();
while (walker.nextNode()) {
  const n = walker.currentNode;
  if (Object.hasOwn(deskLabels.de,n.data.trim())) originals.set(n,n.data);
}
picker.onchange = () => {
  const lang = picker.value;
  document.documentElement.lang = lang;
  for (const [n,original] of originals) {
    const key = original.trim();
    n.data = original.replace(key, deskLabels[lang]?.[key] || key);
  }
  document.title = (deskLabels[lang]?.["Research desk"] || "Research desk") + " · WWAM";
};
try { const lang = JSON.parse(localStorage.getItem("wwam.prefs"))?.ui;
  if (Object.hasOwn(deskLabels,lang)) picker.value = lang;
} catch { /* storage unavailable */ }
picker.onchange();
const fields = ["title", "author", "abstract", "body", "notes"];
let refs = [], changed = false;
function saved() {
  $("refs").replaceChildren();
  refs.forEach((ref, i) => {
    const item = node("li", ref + " ");
    const remove = node("button", "Remove source " + (i + 1));
    remove.onclick = () => {
      if (!confirm("Remove this source and renumber the list? Check references in your text afterwards.")) return;
      refs.splice(i, 1);
      changed = true;
      saved();
    };
    item.append(remove);
    $("refs").append(item);
  });
  $("saved").textContent = "Sources · " + refs.length;
  document.querySelectorAll("[data-ref]").forEach(b => {
    const i = refs.indexOf(b.dataset.ref);
    b.disabled = i >= 0;
    b.textContent = i < 0 ? "Cite in draft" : "Saved [" + (i + 1) + "]";
  });
}
function cite(ref) {
  const b = node("button", "Cite in draft");
  b.dataset.ref = ref;
  b.onclick = () => {
    if (!refs.includes(ref)) refs.push(ref);
    changed = true;
    saved();
  };
  return b;
}
function words() {
  $("words").textContent = ($("body").value.match(/\S+/gu) || []).length + " words in manuscript";
}
fields.forEach(k => $(k).oninput = () => { changed = true; words(); });
window.addEventListener("beforeunload", e => {
  if (changed) { e.preventDefault(); e.returnValue = true; }
});
function save(editable) {
  const draft = { format: "wwam-draft-1", refs };
  for (const k of fields) draft[k] = $(k).value;
  const body = editable ? JSON.stringify(draft, null, 2) :
    [draft.title, draft.author, draft.abstract, draft.body, draft.notes, "Sources",
      ...refs.map((s,i) => "[" + (i+1) + "] " + s)].join("\n\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([body], {type: editable ? "application/json" : "text/plain"}));
  a.download = "wwam-manuscript." + (editable ? "json" : "txt");
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
  $("notice").textContent = "Download requested. Verify the file before leaving.";
}
$("download").onclick = () => save(false);
$("backup").onclick = () => save(true);
$("file").onchange = async e => {
  const f = e.target.files[0];
  if (!f) return;
  e.target.value = "";
  try {
    if (f.size > 5000000) throw Error();
    const d = JSON.parse(await f.text());
    if (d.format !== "wwam-draft-1" || !fields.every(k => typeof d[k] === "string") ||
        !Array.isArray(d.refs) || d.refs.length > 2000 || !d.refs.every(x => typeof x === "string")) throw Error();
    if (changed && !confirm("Replace the current draft and sources?")) return;
    fields.forEach(k => $(k).value = d[k]);
    refs = d.refs;
    saved(); words(); changed = true;
    $("notice").textContent = "Draft restored on this device.";
  } catch { $("notice").textContent = "Unable to restore. Choose a WWAM draft JSON up to 5 MB and 2,000 sources."; }
};
let manifest, countries, leaders, reports = [], renderId = 0, shown = 15;
const metric = { score:"Overall score", baseline:"Baseline", adjustment:"Event adjustment", violence:"Political violence",
  press:"Press freedom", courts:"Courts and law", elections:"Elections", minorities:"Minority rights", events30:"Events · 30d", sources30:"Outlets · 30d" };
async function read(name, verify=true) {
  const path = "data/" + name + ".json";
  const res = await fetch(path, {cache:"no-store", credentials:"omit", signal:AbortSignal.timeout(15000)});
  if (!res.ok) throw Error();
  const bytes = await res.arrayBuffer();
  if (verify) {
    const expected = manifest.datasets[path];
    const hash = await crypto.subtle.digest("SHA-256", bytes);
    if (!expected || expected.sha256 !== Array.from(new Uint8Array(hash), b=>b.toString(16).padStart(2,"0")).join("")) throw Error();
  }
  return JSON.parse(new TextDecoder().decode(bytes));
}
function cadence(health) {
  const end = Math.floor(Date.parse(manifest.generated) / 3600000);
  const runs = new Set(health.history.map(h=>Math.floor(h.t/3600)));
  const gaps = [];
  let n=0, unknown=0;
  for(let t=end-24;t<end;t++) {
    const label = iso(t*3600).slice(0,13).replace("T"," ") + ":00";
    const bar=node("span","");
    if (runs.has(t)) { n++; bar.className="ok"; }
    else if (t < Math.min(...runs)) { unknown++; bar.className="unknown"; }
    else gaps.push(label);
    bar.title=label + " UTC · " + (bar.className || "gap");
    $("hours").append(bar);
  }
  $("gaps").textContent = "Gaps (UTC): " + (gaps.join(", ") || "none recorded") + ". Unknown hours: " + unknown;
  const age = Math.floor((Date.now()-Date.parse(manifest.generated))/60000);
  $("status").textContent = (age>=120?"Stale · ":age>=90?"Delayed · ":"") + health.state + " · " + n +
    "/24 hours with runs · Release " + manifest.generated + " · " + manifest.release_id;
}
function displayReports() {
  const fold=s=>s.toLowerCase().normalize("NFD").replace(/([a-z])[\u0300-\u036f]+/g,"$1");
  const q=fold($("q").value.trim()), topic=$("topic").value;
  const list=reports.filter(e=>(!topic || e.type===topic) && fold(e.title).includes(q));
  $("articles").replaceChildren();
  $("count").textContent=list.length + " matching reports";
  for(const e of list.slice(0,shown)) {
    const a=node("article","");
    const date=iso(e.ts).slice(0,10);
    a.append(node("small",[date,e.iso3.join(" / "),metric[e.type]||e.type,e.source].join(" · ")));
    const link=node("a",e.title);
    link.dir="auto";
    link.href=e.url; link.target="_blank"; link.rel="noopener noreferrer";
    a.append(link,cite([e.title,e.source,date,e.url,"WWAM "+e.id,manifest.release_id].join(" · ")));
    $("articles").append(a);
  }
  $("more").hidden=shown>=list.length;
  saved();
}
$("more").onclick=()=>{shown+=15;displayReports();};
$("q").oninput=$("topic").onchange=()=>{shown=15;displayReports();};
async function compare() {
  const key=++renderId, ids=Array.from(new Set([$("left").value,$("right").value])), date=$("day").value;
  $("stamp").textContent="Loading observations…";
  $("matrix").replaceChildren(); $("people").replaceChildren();
  reports=[];shown=15;displayReports();
  $("count").textContent="Checking country feeds…";
  const feed=Promise.allSettled(ids.map(async id=>{
    const data=await read("events/countries/"+id,false);
    if (data.generated!==manifest.generated || data.iso3!==id || !Array.isArray(data.events)) throw Error();
    return data.events;
  }));
  try {
    const snap=date?(await read("archive/"+date.slice(0,7),false)).days[date]:null;
    if(date && (!snap || snap.date!==date || !snap.release_id || Date.parse(snap.generated)>Date.parse(manifest.generated))) throw Error();
    if(key!==renderId)return;
    const table=node("table","");
    const head=table.createTHead().insertRow();
    head.append(node("th","Indicator"),...ids.map(id=>node("th",countries[id].name)));
    const body=table.createTBody();
    const stamp=snap||manifest;
    $("stamp").textContent="Snapshot "+stamp.generated+" · "+stamp.release_id;
    const lines=[];
    for(const [k,label] of Object.entries(metric)) {
      const row=body.insertRow();
      row.append(node("th",label));
      const values=ids.map(id=>snap?snap.countries[id]?.[snap.columns.indexOf(k)]:countries[id][k]??countries[id].components?.[k]);
      values.forEach(v=>row.append(node("td",v??"—")));
      lines.push(label+" "+values.map(v=>v??"—").join(" / "));
    }
    $("matrix").append(table,cite(["WWAM",ids.join(" / "),stamp.generated,stamp.release_id,...lines].join(" · ")));
    saved();
    if(!date && leaders) {
      const detail=node("details","");
      detail.append(node("summary","Public offices · current source snapshot only"));
      detail.append(node("p","Wikidata · "+(leaders.status||"Update status unavailable")+". Selected offices only. No personal scores or attribution of events."));
      for(const id of ids) {
        const group=leaders.people.filter(p=>p.iso3===id);
        detail.append(node("h3",countries[id].name));
        if(!group.length) detail.append(node("p","No records available."));
        for(const p of group) {
          const line=node("p",p.office+" · "+p.name+" ");
          if(/^Q\d+$/.test(p.qid)) {
            const a=node("a","Wikidata"); a.href="https://www.wikidata.org/wiki/"+p.qid;
            a.target="_blank"; a.rel="noopener noreferrer"; line.append(a," ",cite([p.name,p.office,id,"Wikidata",a.href,manifest.generated,manifest.release_id].join(" · ")));
          }
          detail.append(line);
        }
      }
      $("people").append(detail);
      saved();
    }
  } catch { if(key===renderId)$("stamp").textContent="Snapshot unavailable. Choose a different date."; }
  const results=await feed;
  if(key!==renderId)return;
  const all=results.flatMap(x=>x.status==="fulfilled"?x.value:[]);
  reports=[...new Map(all.filter(e=>e.id && typeof e.title==="string" && Array.isArray(e.iso3) &&
    Number.isFinite(e.ts) && /^https?:\/\//i.test(e.url)).map(e=>[e.id,e])).values()].sort((a,b)=>b.ts-a.ts);
  const missing=ids.filter((id,i)=>results[i].status==="rejected");
  $("feednote").textContent=missing.length?"No matching feed file for "+missing.join(", ")+". Coverage may be incomplete.":"";
  displayReports();
}
function trend(ids, from, until, area) {
  const years = Array.from({length:until-from+1}, (_,i)=>from+i);
  const value = (id,y)=>annual.countries[id]?.[y];
  const common = years.filter(y=>ids.every(id=>Number.isFinite(value(id,y))));
  const first=common[0], last=common.at(-1);
  const summary=node("p",common.length+" of "+years.length+" years with data for "+(ids.length===2?"both countries":"this country")+".");
  summary.id="coverage";
  if(common.length>=2) {
    summary.append(" Change from "+first+" to "+last+" in index points, rounded to three decimals.");
  } else summary.append(" At least two comparable years are needed to calculate change.");
  area.append(summary);
  const svg=(tag,attributes)=>{
    const el=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(attributes))el.setAttribute(k,v);
    return el;
  };
  const chart=svg("svg",{viewBox:"0 0 620 200","aria-hidden":"true",class:"trend"});
  for(const y of [10,90,170]){
    chart.append(svg("line",{x1:42,x2:605,y1:y,y2:y,stroke:"#486177"}));
    const label=svg("text",{x:3,y:y+6});
    label.textContent=(170-y)/160;
    chart.append(label);
  }
  for(const y of new Set([from,until])){
    const label=svg("text",{x:y===from?42:557,y:197});
    label.textContent=y;
    chart.append(label);
  }
  ids.forEach((id,i)=>{
    const color=i?"#ffcb85":"#82dcdb";
    const change=common.length>=2?value(id,last)-value(id,first):null;
    const line=node("p",(i?"Dashed · ":"Solid · ")+countries[id].name+
      (change===null?"":" · "+(change>0?"+":"")+change.toFixed(3)));
    line.className=i?"second":"first";
    area.append(line);
    let path="",pen=false;
    for(const y of years){
      const v=value(id,y);
      if(!Number.isFinite(v)){pen=false;continue;}
      const x=until===from?323:42+563*(y-from)/(until-from), cy=170-160*v;
      path+=(pen?"L":"M")+x+" "+cy;
      if(years.length<40 || (!pen && !Number.isFinite(value(id,y+1))))chart.append(svg("circle",{cx:x,cy,r:i?3:5,fill:color}));
      pen=true;
    }
    chart.append(svg("path",{d:path,fill:"none",stroke:color,"stroke-width":3,"stroke-dasharray":i?"8 5":"none"}));
  });
  area.append(chart,node("p","Lines break at missing years. Changes use the first and last comparable years only."));
  const csv=node("button","Download annual CSV");
  csv.id="exportAnnual";
  csv.onclick=()=>{
    const rows=[["year",...ids,"source_sha256","retrieved_utc"],...years.map(y=>[y,...ids.map(id=>value(id,y)??""),annual.sha256,iso(annual.fetched)])];
    const a=node("a","");
    a.href=URL.createObjectURL(new Blob([rows.map(row=>row.join(",")).join("\r\n")],{type:"text/csv"}));
    a.download="electoral-democracy-"+ids.join("-")+"-"+from+"-"+until+".csv";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  };
  area.append(csv);
}
let network, legislation;
function evidenceRow(title, detail, url, source){
  const row=node("div","");
  row.className="record";
  const link=node("a",title);
  if(/^https:\/\//i.test(url)){
    link.href=url;
    link.target="_blank";
    link.rel="noopener noreferrer";
  }
  row.append(link,node("p",detail),cite([title,detail,source,url,manifest.release_id].join(" · ")));
  return row;
}
function context(){
  const ids=[...new Set([$("left").value,$("right").value])];
  const groups=$("groups"), bills=$("bills");
  groups.replaceChildren();
  bills.replaceChildren();
  if(network?.nodes && network?.edges){
    const entries=network.nodes.filter(n=>n.type==="bloc").map(n=>({
      n,edges:network.edges.filter(e=>e.type==="member_of" && e.target===n.id && ids.includes(e.source))
    })).filter(x=>x.edges.length);
    const shared=x=>ids.length===2 && ids.every(id=>x.edges.some(e=>e.source===id));
    groups.append(node("p","Wikidata · "+(network.fetched?iso(network.fetched):"date unknown").slice(0,10)+" · "+entries.length+" institutions with records"+
      (ids.length===2?" · "+entries.filter(shared).length+" list both countries":"")));
    for(const x of entries.sort((a,b)=>Number(shared(b))-Number(shared(a)))){
      const periods=x.edges.map(e=>e.source+" · "+(e.since||"start unknown")+" to "+(e.until||"end unrecorded"));
      groups.append(evidenceRow(x.n.name,periods.join(" / "),x.n.source_url,"Wikidata · "+(network.fetched?iso(network.fetched):"date unknown")));
    }
  } else groups.textContent="No verified network available.";
  if(!legislation){bills.textContent="No verified legislation available.";saved();return;}
  const areas=new Map(legislation.jurisdictions.filter(j=>ids.includes(({CA:"CAN",GB:"GBR"})[j.id.split("-")[0]])).map(j=>[j.id,j]));
  const query=$("billQuery").value.trim().toLowerCase();
  const matches=legislation.bills.filter(b=>areas.has(b.jurisdiction) &&
    [b.number,b.title,b.long_title,b.status,areas.get(b.jurisdiction).name].join(" ").toLowerCase().includes(query))
    .sort((a,b)=>String(b.latest||"").localeCompare(String(a.latest||"")));
  const warnings=[...areas.values()].filter(j=>j.stale||!j.ok).map(j=>j.name);
  bills.append(node("p",areas.size?matches.length+" matches · collection "+String(legislation.fetched||"date unknown").slice(0,10):"No covered jurisdiction selected."));
  if(warnings.length)bills.append(node("p","Stale or unavailable sources · "+warnings.join(", ")));
  let count=0;
  const more=node("button","Show next 20");
  more.onclick=()=>{
    more.remove();
    for(const b of matches.slice(count,count+20)){
      const j=areas.get(b.jurisdiction);
      bills.append(evidenceRow([b.number,b.title].filter(Boolean).join(" · "),
        [j.name,b.session,b.status,b.latest,(j.stale||!j.ok)?"Stale source":""].filter(Boolean).join(" · "),b.url,j.source+" · "+b.id));
    }
    count+=20;
    if(count<matches.length)bills.append(more);
    saved();
  };
  more.onclick();
}
$("billQuery").oninput=context;
async function loadContext(){
  [network,legislation]=await Promise.all(["network","legislation"].map(name=>read(name).catch(()=>null)));
  context();
}

let annual;
function drawAnnual() {
  const area=$("series");
  area.replaceChildren();
  if (!annual) return;
  const ids=Array.from(new Set([$("left").value,$("right").value]));
  const years=ids.flatMap(id=>Object.keys(annual.countries[id]||{}).map(Number));
  if (!years.length) { area.textContent="No annual observations for this selection."; return; }
  const first=Math.min(...years), last=Math.max(...years);
  const from=Math.max(first, Number($("since").value)||first);
  const until=Math.min(last, Number($("until").value)||last);
  if (from>until || !Number.isInteger(from) || !Number.isInteger(until)) {area.textContent="Choose whole years within "+first+"–"+last+".";return;}
  const table=node("table","");
  table.className="annual";
  const row=table.createTHead().insertRow();
  row.append(node("th","Year"),...ids.map(id=>node("th",countries[id].name)));
  const body=table.createTBody();
  for(let y=until;y>=from;y--){
    const r=body.insertRow();
    r.append(node("th",y));
    for(const id of ids){
      const v=annual.countries[id]?.[y], cell=node("td","");
      if (v==null) cell.textContent="—";
      else {
        const meter=node("meter","");
        meter.min=0;meter.max=1;meter.value=v;
        meter.setAttribute("aria-hidden","true");
        cell.append(meter,document.createTextNode(String(v)));
      }
      r.append(cell);
    }
  }
  const wrap=node("div","");
  wrap.className="scroll";wrap.tabIndex=0;wrap.setAttribute("role","region");wrap.setAttribute("aria-label","Annual values");
  wrap.append(table);
  const ref=[annual.source,annual.column,ids.join(" / "),from+"–"+until,"Retrieved "+iso(annual.fetched).slice(0,10),annual.url,"Source SHA-256 "+annual.sha256].join(" · ");
  trend(ids,from,until,area);
  area.append(cite(ref),wrap);
  saved();
}
$("since").onchange=$("until").onchange=drawAnnual;
async function historical() {
  try {
    annual=await read("archive_annual");
    $("annualSource").textContent=annual.source+" · "+annual.column+" · source retrieved "+iso(annual.fetched).slice(0,10);
    $("years").hidden=false;
    drawAnnual();
  } catch { $("annualSource").textContent="No verified annual edition in this release."; }
}

async function start() {
  manifest=await read("release",false);
  if(manifest.validation?.status!=="valid")throw Error();
  const [c,h,archive,l]=await Promise.all([read("countries"),read("health"),read("archive").catch(()=>null),read("leaders").catch(()=>null)]);
  countries=c.countries; leaders=l; cadence(h);
  const ids=Object.keys(countries).filter(k=>/^[A-Z]{3}$/.test(k)).sort((a,b)=>countries[a].name.localeCompare(countries[b].name));
  for(const k of ["left","right"])for(const id of ids)$(k).add(new Option(countries[id].name,id));
  $("left").value=countries.CAN?"CAN":ids[0];
  $("right").value=countries.DEU?"DEU":ids.at(-1);
  for(const day of (archive?.months||[]).flatMap(m=>m.days).sort().reverse())
    if(/^\d{4}-\d\d-\d\d$/.test(day))$("day").add(new Option(day,day));
  for(const k of ["violence","press","courts","elections","minorities","context"])$("topic").add(new Option(metric[k]||"Context",k));
  $("controls").disabled=false;
  $("controls").onchange=()=>{ drawAnnual(); context(); compare(); };
  historical();
  await compare();
  loadContext();
}
start().catch(()=>{$("status").textContent="Unable to verify this release. Reload later. Local drafting is available.";});
