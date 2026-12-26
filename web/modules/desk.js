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
Object.assign(deskLabels, {
  "pt": {
    "Map": "Mapa",
    "Briefing": "Resumo",
    "Rankings": "Classificação",
    "News": "Notícias",
    "Compare": "Comparar",
    "Laws": "Leis",
    "Network": "Rede",
    "Data": "Dados",
    "Transparency": "Transparência",
    "Method": "Método",
    "Settings": "Configurações",
    "More": "Mais",
    "Search": "Pesquisar",
    "Research desk": "Área de pesquisa",
    "History": "História",
    "Institutions": "Instituições",
    "Reports": "Relatórios",
    "Write": "Escrever",
    "Compare countries": "Comparar países",
    "First country": "Primeiro país",
    "Second country": "Segundo país",
    "Recent reporting": "Notícias recentes",
    "Search headlines": "Pesquisar títulos",
    "Show more": "Mostrar mais",
    "Title": "Título",
    "Abstract": "Resumo",
    "Manuscript": "Manuscrito",
    "Electoral democracy": "Democracia eleitoral",
    "First year": "Ano inicial",
    "Last year": "Ano final",
    "Interface language": "Idioma da interface",
    "Overview": "Visão geral",
    "Daily news": "Notícias do dia",
    "Legislation": "Legislação",
    "Privacy": "Privacidade",
    "Corrections": "Correções",
    "Close": "Fechar",
    "Download": "Baixar",
    "Source": "Fonte",
    "Country": "País",
    "Score": "Pontuação",
    "Language": "Idioma"
  },
  "it": {
    "Map": "Mappa",
    "Briefing": "Sintesi",
    "Rankings": "Classifica",
    "News": "Notizie",
    "Compare": "Confronta",
    "Laws": "Leggi",
    "Network": "Rete",
    "Data": "Dati",
    "Transparency": "Trasparenza",
    "Method": "Metodo",
    "Settings": "Impostazioni",
    "More": "Altro",
    "Search": "Cerca",
    "Research desk": "Area di ricerca",
    "History": "Storia",
    "Institutions": "Istituzioni",
    "Reports": "Rapporti",
    "Write": "Scrivi",
    "Compare countries": "Confronta paesi",
    "First country": "Primo paese",
    "Second country": "Secondo paese",
    "Recent reporting": "Notizie recenti",
    "Search headlines": "Cerca titoli",
    "Show more": "Mostra altro",
    "Title": "Titolo",
    "Abstract": "Sintesi",
    "Manuscript": "Manoscritto",
    "Electoral democracy": "Democrazia elettorale",
    "First year": "Anno iniziale",
    "Last year": "Anno finale",
    "Interface language": "Lingua dell’interfaccia",
    "Overview": "Panoramica",
    "Daily news": "Notizie del giorno",
    "Legislation": "Legislazione",
    "Privacy": "Privacy",
    "Corrections": "Correzioni",
    "Close": "Chiudi",
    "Download": "Scarica",
    "Source": "Fonte",
    "Country": "Paese",
    "Score": "Punteggio",
    "Language": "Lingua"
  },
  "pl": {
    "Map": "Mapa",
    "Briefing": "Przegląd",
    "Rankings": "Ranking",
    "News": "Wiadomości",
    "Compare": "Porównaj",
    "Laws": "Ustawy",
    "Network": "Sieć",
    "Data": "Dane",
    "Transparency": "Przejrzystość",
    "Method": "Metoda",
    "Settings": "Ustawienia",
    "More": "Więcej",
    "Search": "Szukaj",
    "Research desk": "Warsztat badawczy",
    "History": "Historia",
    "Institutions": "Instytucje",
    "Reports": "Raporty",
    "Write": "Pisz",
    "Compare countries": "Porównaj kraje",
    "First country": "Pierwszy kraj",
    "Second country": "Drugi kraj",
    "Recent reporting": "Najnowsze wiadomości",
    "Search headlines": "Szukaj nagłówków",
    "Show more": "Pokaż więcej",
    "Title": "Tytuł",
    "Abstract": "Streszczenie",
    "Manuscript": "Tekst",
    "Electoral democracy": "Demokracja wyborcza",
    "First year": "Pierwszy rok",
    "Last year": "Ostatni rok",
    "Interface language": "Język interfejsu",
    "Overview": "Przegląd",
    "Daily news": "Wiadomości dnia",
    "Legislation": "Ustawodawstwo",
    "Privacy": "Prywatność",
    "Corrections": "Korekty",
    "Close": "Zamknij",
    "Download": "Pobierz",
    "Source": "Źródło",
    "Country": "Kraj",
    "Score": "Wynik",
    "Language": "Język"
  },
  "uk": {
    "Map": "Мапа",
    "Briefing": "Огляд",
    "Rankings": "Рейтинг",
    "News": "Новини",
    "Compare": "Порівняти",
    "Laws": "Закони",
    "Network": "Мережа",
    "Data": "Дані",
    "Transparency": "Прозорість",
    "Method": "Метод",
    "Settings": "Налаштування",
    "More": "Більше",
    "Search": "Пошук",
    "Research desk": "Дослідницький простір",
    "History": "Історія",
    "Institutions": "Установи",
    "Reports": "Звіти",
    "Write": "Писати",
    "Compare countries": "Порівняти країни",
    "First country": "Перша країна",
    "Second country": "Друга країна",
    "Recent reporting": "Останні новини",
    "Search headlines": "Пошук заголовків",
    "Show more": "Показати більше",
    "Title": "Назва",
    "Abstract": "Анотація",
    "Manuscript": "Рукопис",
    "Electoral democracy": "Виборча демократія",
    "First year": "Перший рік",
    "Last year": "Останній рік",
    "Interface language": "Мова інтерфейсу",
    "Overview": "Огляд",
    "Daily news": "Новини дня",
    "Legislation": "Законодавство",
    "Privacy": "Конфіденційність",
    "Corrections": "Виправлення",
    "Close": "Закрити",
    "Download": "Завантажити",
    "Source": "Джерело",
    "Country": "Країна",
    "Score": "Оцінка",
    "Language": "Мова"
  },
  "ru": {
    "Map": "Карта",
    "Briefing": "Обзор",
    "Rankings": "Рейтинг",
    "News": "Новости",
    "Compare": "Сравнить",
    "Laws": "Законы",
    "Network": "Сеть",
    "Data": "Данные",
    "Transparency": "Прозрачность",
    "Method": "Метод",
    "Settings": "Настройки",
    "More": "Ещё",
    "Search": "Поиск",
    "Research desk": "Исследовательская панель",
    "History": "История",
    "Institutions": "Институты",
    "Reports": "Отчёты",
    "Write": "Писать",
    "Compare countries": "Сравнить страны",
    "First country": "Первая страна",
    "Second country": "Вторая страна",
    "Recent reporting": "Последние новости",
    "Search headlines": "Поиск заголовков",
    "Show more": "Показать ещё",
    "Title": "Название",
    "Abstract": "Аннотация",
    "Manuscript": "Рукопись",
    "Electoral democracy": "Электоральная демократия",
    "First year": "Первый год",
    "Last year": "Последний год",
    "Interface language": "Язык интерфейса",
    "Overview": "Обзор",
    "Daily news": "Новости дня",
    "Legislation": "Законодательство",
    "Privacy": "Конфиденциальность",
    "Corrections": "Исправления",
    "Close": "Закрыть",
    "Download": "Скачать",
    "Source": "Источник",
    "Country": "Страна",
    "Score": "Оценка",
    "Language": "Язык"
  },
  "ar": {
    "Map": "الخريطة",
    "Briefing": "ملخص",
    "Rankings": "الترتيب",
    "News": "الأخبار",
    "Compare": "مقارنة",
    "Laws": "القوانين",
    "Network": "الشبكة",
    "Data": "البيانات",
    "Transparency": "الشفافية",
    "Method": "المنهج",
    "Settings": "الإعدادات",
    "More": "المزيد",
    "Search": "بحث",
    "Research desk": "مكتب البحث",
    "History": "التاريخ",
    "Institutions": "المؤسسات",
    "Reports": "التقارير",
    "Write": "كتابة",
    "Compare countries": "مقارنة البلدان",
    "First country": "البلد الأول",
    "Second country": "البلد الثاني",
    "Recent reporting": "أحدث الأخبار",
    "Search headlines": "البحث في العناوين",
    "Show more": "عرض المزيد",
    "Title": "العنوان",
    "Abstract": "الملخص",
    "Manuscript": "المخطوطة",
    "Electoral democracy": "الديمقراطية الانتخابية",
    "First year": "السنة الأولى",
    "Last year": "السنة الأخيرة",
    "Interface language": "لغة الواجهة",
    "Overview": "نظرة عامة",
    "Daily news": "أخبار اليوم",
    "Legislation": "التشريعات",
    "Privacy": "الخصوصية",
    "Corrections": "التصحيحات",
    "Close": "إغلاق",
    "Download": "تنزيل",
    "Source": "المصدر",
    "Country": "البلد",
    "Score": "النتيجة",
    "Language": "اللغة"
  },
  "hi": {
    "Map": "मानचित्र",
    "Briefing": "सारांश",
    "Rankings": "रैंकिंग",
    "News": "समाचार",
    "Compare": "तुलना",
    "Laws": "कानून",
    "Network": "नेटवर्क",
    "Data": "डेटा",
    "Transparency": "पारदर्शिता",
    "Method": "पद्धति",
    "Settings": "सेटिंग्स",
    "More": "अधिक",
    "Search": "खोजें",
    "Research desk": "शोध डेस्क",
    "History": "इतिहास",
    "Institutions": "संस्थाएँ",
    "Reports": "रिपोर्ट",
    "Write": "लिखें",
    "Compare countries": "देशों की तुलना",
    "First country": "पहला देश",
    "Second country": "दूसरा देश",
    "Recent reporting": "हाल के समाचार",
    "Search headlines": "शीर्षक खोजें",
    "Show more": "और दिखाएँ",
    "Title": "शीर्षक",
    "Abstract": "सारांश",
    "Manuscript": "पांडुलिपि",
    "Electoral democracy": "चुनावी लोकतंत्र",
    "First year": "पहला वर्ष",
    "Last year": "अंतिम वर्ष",
    "Interface language": "इंटरफ़ेस की भाषा",
    "Overview": "अवलोकन",
    "Daily news": "आज के समाचार",
    "Legislation": "विधान",
    "Privacy": "गोपनीयता",
    "Corrections": "सुधार",
    "Close": "बंद करें",
    "Download": "डाउनलोड",
    "Source": "स्रोत",
    "Country": "देश",
    "Score": "स्कोर",
    "Language": "भाषा"
  },
  "zh": {
    "Map": "地图",
    "Briefing": "简报",
    "Rankings": "排名",
    "News": "新闻",
    "Compare": "比较",
    "Laws": "法律",
    "Network": "网络",
    "Data": "数据",
    "Transparency": "透明度",
    "Method": "方法",
    "Settings": "设置",
    "More": "更多",
    "Search": "搜索",
    "Research desk": "研究工作台",
    "History": "历史",
    "Institutions": "机构",
    "Reports": "报告",
    "Write": "写作",
    "Compare countries": "国家比较",
    "First country": "第一个国家",
    "Second country": "第二个国家",
    "Recent reporting": "近期报道",
    "Search headlines": "搜索标题",
    "Show more": "显示更多",
    "Title": "标题",
    "Abstract": "摘要",
    "Manuscript": "文稿",
    "Electoral democracy": "选举民主",
    "First year": "起始年份",
    "Last year": "结束年份",
    "Interface language": "界面语言",
    "Overview": "概览",
    "Daily news": "每日新闻",
    "Legislation": "立法",
    "Privacy": "隐私",
    "Corrections": "更正",
    "Close": "关闭",
    "Download": "下载",
    "Source": "来源",
    "Country": "国家",
    "Score": "评分",
    "Language": "语言"
  }
});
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
  document.documentElement.dir = lang==="ar"?"rtl":"ltr";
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
      refs.splice(i, 1); invalidateFeedback();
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
    if (!refs.includes(ref)) { refs.push(ref); invalidateFeedback(); }
    changed = true;
    saved();
  };
  return b;
}
function words() {
  $("words").textContent = ($("body").value.match(/\S+/gu) || []).length + " words in manuscript";
}
function invalidateFeedback(){
  if($("feedback").textContent.startsWith("Matched at import"))$("feedback").textContent="Manuscript changed. Check the feedback file again.";
}
fields.forEach(k => $(k).oninput = () => { changed = true; words(); if(k!=="author")invalidateFeedback(); });
window.addEventListener("beforeunload", e => {
  if (changed) { e.preventDefault(); e.returnValue = true; }
});
function privacyWarnings(){
  const body=$("body").value,errors=[];
  const reviewText=[$("title").value,$("abstract").value,body,$("notes").value,...refs].join("\n");
  if(/@[^\s@]{1,253}\.[^\s@]+/u.test(reviewText))errors.push("Remove email addresses from the review copy");
  if(/[?&](?:access_token|token|signature|api_key|key|auth|x-amz-signature)=/i.test(reviewText))errors.push("Replace private links with public citations");
  const byline=$("author").value.trim().toLowerCase();
  if(byline.length>=4&&reviewText.toLowerCase().includes(byline))errors.push("Check repeated byline in the review copy");
  return errors;
}
$("review").onclick=()=>{
  const body=$("body").value,errors=privacyWarnings();
  for(const k of ["title","abstract","body","notes"]) if(!$(k).value.trim())errors.push("Complete "+k);
  const ids=new Set(Array.from(body.matchAll(/\[(\d+)\]/g),m=>Number(m[1])));
  if(!ids.size)errors.push("Add numbered citations");
  if([...ids].some(i=>i<1||i>refs.length))errors.push("Fix out-of-range citations");
  if(refs.some((_,i)=>!ids.has(i+1)))errors.push("Check uncited sources");
  $("checks").textContent=errors.join(" · ")||"Structural checks passed. Verify claims, consent and redactions manually. Review copy requested.";
  if(!errors.length)save(true,true);
};
const settings=["caseName","left","right","indicator","since","until","recordScope","dossierCountry","recordKind","recordQuery","early","late","working"];
function downloadLocal(name,body){
  const link=node("a","");
  link.download=name;
  link.href=URL.createObjectURL(new Blob([body],{type:name.endsWith(".json")?"application/json":"text/plain"}));
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}
$("bibliography").onclick=()=>downloadLocal("wwam-bibliography.txt",refs.map((v,i)=>"["+(i+1)+"] "+v).join("\n\n"));
$("working").oninput=()=>{changed=true;};
$("comments").oninput=()=>{changed=true;};
function manuscriptSnapshot(){
  return JSON.stringify([$("title").value,$("abstract").value,$("body").value,$("notes").value,refs]);
}
async function draftDigest(){
  const body=manuscriptSnapshot();
  const hash=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(body));
  return Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,"0")).join("");
}
async function sealLocal(bytes,format){
  const key=await crypto.subtle.generateKey({name:"AES-GCM",length:256},true,["encrypt"]);
  const iv=crypto.getRandomValues(new Uint8Array(12));
  const data=await crypto.subtle.encrypt({name:"AES-GCM",iv},key,bytes);
  const secret=encode64(new Uint8Array(await crypto.subtle.exportKey("raw",key)));
  return {secret,packet:JSON.stringify({format,iv:encode64(iv),data:encode64(new Uint8Array(data))})};
}
async function exportFeedback(protectedCopy){
  const comments=$("comments").value.trim(),status=$("feedback"),field=$("feedbackKey");
  if(!comments||!$("body").value.trim()||comments.length>50000){status.textContent="Add manuscript text and 1–50,000 comment characters.";return;}
  if(protectedCopy&&field.value){status.textContent="Save the current feedback key and clear it first.";return;}
  const decision=$("decision").value;
  $("sealFeedback").disabled=$("giveFeedback").disabled=true;
  try{
    const body=JSON.stringify({format:"wwam-feedback-1",decision,comments,digest:await draftDigest()});
    if(protectedCopy){
      const sealed=await sealLocal(new TextEncoder().encode(body),"wwam-protected-feedback-1");
      if(field.value){status.textContent="Feedback key changed. Save and clear it first.";return;}
      field.type="password";
      $("showFeedbackKey").textContent="Show feedback key";
      field.value=sealed.secret;
      downloadLocal("wwam-feedback-encrypted.json",sealed.packet);
      status.textContent="Encrypted feedback prepared. Save the feedback key separately.";
    }else{
      downloadLocal("wwam-feedback.json",body);
      status.textContent="Unencrypted feedback prepared.";
    }
  }catch{status.textContent="Unable to prepare feedback. No automatic plain text fallback.";}
  finally{$("sealFeedback").disabled=$("giveFeedback").disabled=false;}
}
$("sealFeedback").onclick=()=>exportFeedback(true);
$("giveFeedback").onclick=()=>exportFeedback(false);
function hideFeedbackKey(){
  $("feedbackKey").type="password";
  $("showFeedbackKey").textContent="Show feedback key";
}
$("showFeedbackKey").onclick=()=>{
  if($("feedbackKey").type==="text")hideFeedbackKey();
  else{$("feedbackKey").type="text";$("showFeedbackKey").textContent="Hide feedback key";}
};
$("clearFeedbackKey").onclick=()=>{$("feedbackKey").value="";hideFeedbackKey();};
document.addEventListener("visibilitychange",()=>{
  if(document.hidden){
    hideFeedbackKey();
    maskWorkspaceKey();
    $("reviewKey").type="password";
    $("reveal").textContent="Show key";
  }
});
$("readFeedback").onchange=async e=>{
  const f=e.target.files[0];
  if(!f)return;
  e.target.value="";
  try{
    if(f.size>500000)throw Error();
    let d=JSON.parse(await f.text());
    const encrypted=d.format==="wwam-protected-feedback-1";
    if(encrypted)d=await unlock(d,"feedbackKey");
    if(d.format!=="wwam-feedback-1"||typeof d.comments!=="string"||d.comments.length>50000||
      ![...$("decision").options].some(o=>o.value===d.decision))throw Error();
    const snapshot=manuscriptSnapshot();
    if(d.digest!==await draftDigest()||snapshot!==manuscriptSnapshot())throw Error();
    $("feedback").textContent="Matched at import · "+(encrypted?"encrypted":"plain text")+" · "+d.decision+" · "+d.comments;
  }catch{$("feedback").textContent="Invalid feedback, wrong feedback key or different manuscript version.";}
};
const encode64=bytes=>{
  let str="";
  for(let i=0;i<bytes.length;i+=8192)str+=String.fromCharCode(...bytes.subarray(i,i+8192));
  return btoa(str);
};
const decode64=s=>Uint8Array.from(atob(s),x=>x.charCodeAt(0));
$("reveal").onclick=()=>{
  const show=$("reviewKey").type==="password";
  $("reviewKey").type=show?"text":"password";
  $("reveal").textContent=show?"Hide key":"Show key";
};
$("clearKey").onclick=()=>{
  $("reviewKey").value="";
  $("reviewKey").type="password";
  $("reveal").textContent="Show key";
};
$("editionReceipt").onclick=async()=>{
  const digest=await draftDigest();
  downloadLocal("wwam-"+digest.slice(0,12)+".json",JSON.stringify({
    format:"wwam-receipt-1",digest,algorithm:"SHA-256",scope:"JSON array of title, abstract, body, notes, references",
    release:manifest?.release_id,created:new Date().toISOString()
  },null,2));
};
$("protect").onclick=async()=>{
  const warnings=privacyWarnings();
  if(warnings.length){$("notice").textContent=warnings.join(" · ");return;}
  if($("reviewKey").value){$("notice").textContent="Save the current key and clear it first.";return;}
  $("protect").disabled=true;
  try{
    const draft={format:"wwam-draft-1",refs};
    for(const k of fields)draft[k]=k==="author"?"":$(k).value;
    const bytes=new TextEncoder().encode(JSON.stringify(draft));
    if(!draft.body.trim()||bytes.length>3500000||refs.length>2000)throw Error();
    const sealed=await sealLocal(bytes,"wwam-protected-1");
    if($("reviewKey").value){$("notice").textContent="Review key changed. Save and clear it first.";return;}
    $("reviewKey").type="password";
    $("reveal").textContent="Show key";
    $("reviewKey").value=sealed.secret;
    downloadLocal("wwam-protected.json",sealed.packet);
    $("notice").textContent="Save the key separately before leaving. Use Restore with the key to open this file.";
  }catch{$("notice").textContent="Could not encrypt. Check browser support, manuscript text and size (3.5 MB, 2,000 sources).";}
  finally{$("protect").disabled=false;}
};
async function unlock(packet,field="reviewKey"){
  const raw=decode64($(field).value.trim()),iv=decode64(packet.iv);
  if(raw.length!==32||iv.length!==12)throw Error();
  const key=await crypto.subtle.importKey("raw",raw,"AES-GCM",false,["decrypt"]);
  const plain=await crypto.subtle.decrypt({name:"AES-GCM",iv},key,decode64(packet.data));
  return JSON.parse(new TextDecoder().decode(plain));
}
function buildDraft(editable,review=false) {
  const draft = { format: "wwam-draft-1", refs };
  for (const k of fields) draft[k] = $(k).value;
  if(review)draft.author="";
  else if(editable)draft.workspace={searches,release:manifest?.release_id||"",...Object.fromEntries(settings.map(k=>[k,$(k).value]))};
  return draft;
}
function maskWorkspaceKey(){
  $("workspaceKey").type="password";
  $("showWorkspaceKey").textContent="Show workspace key";
}
$("showWorkspaceKey").onclick=()=>{
  if($("workspaceKey").type==="text")maskWorkspaceKey();
  else{$("workspaceKey").type="text";$("showWorkspaceKey").textContent="Hide workspace key";}
};
$("forgetWorkspaceKey").onclick=()=>{$("workspaceKey").value="";maskWorkspaceKey();};
$("lockWorkspace").onclick=async()=>{
  const field=$("workspaceKey"), button=$("lockWorkspace"), notice=$("notice");
  if(field.value){notice.textContent="Save and clear the existing workspace key first.";return;}
  button.disabled=true;
  try{
    const bytes=new TextEncoder().encode(JSON.stringify(buildDraft(true)));
    if(bytes.length>3500000||refs.length>2000)throw Error();
    const sealed=await sealLocal(bytes,"wwam-workspace-1");
    if(field.value){notice.textContent="Workspace key changed. Save and clear it first.";return;}
    maskWorkspaceKey();
    field.value=sealed.secret;
    downloadLocal("wwam-workspace-encrypted.json",sealed.packet);
    notice.textContent="Encrypted backup requested. Save your workspace key separately and verify recovery.";
  }catch{notice.textContent="Backup failed. Check browser support and size limits (3.5 MB, 2,000 sources). No plain text fallback.";}
  finally{button.disabled=false;}
};
function save(editable,review=false) {
  const draft=buildDraft(editable,review);
  const body = editable ? JSON.stringify(draft, null, 2) :
    [draft.title, draft.author, draft.abstract, draft.body, draft.notes, "Sources",
      ...refs.map((s,i) => "[" + (i+1) + "] " + s)].join("\n\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([body], {type: editable ? "application/json" : "text/plain"}));
  a.download = review ? "wwam-review.json" : "wwam-manuscript." + (editable ? "json" : "txt");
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
    let d = JSON.parse(await f.text());
    if(d.format==="wwam-workspace-1"){
      d=await unlock(d,"workspaceKey");
      if(!d.workspace||!Array.isArray(d.workspace.searches))throw Error();
    }else if(d.format==="wwam-protected-1")d=await unlock(d);
    if (d.format !== "wwam-draft-1" || !fields.every(k => typeof d[k] === "string") ||
        !Array.isArray(d.refs) || d.refs.length > 2000 || !d.refs.every(x => typeof x === "string")) throw Error();
    if (changed && !confirm("Replace the current draft and sources?")) return;
    fields.forEach(k => $(k).value = d[k]);
    $("comments").value=$("feedback").textContent="";
    refs = d.refs;
    const w=d.workspace;
    searches=Array.isArray(w?.searches)?w.searches.slice(0,30).map(s=>({dossierCountry:"",...s})).filter(s=>s&&searchFields.every(k=>typeof s[k]==="string"&&s[k].length<=500)):[];
    $("caseName").value=$("dossierCountry").value="";
    drawSearches();
    $("working").value=typeof w?.working==="string"?w.working:"";
    $("edition").textContent="";
    if(w && countries){
      for(const k of settings){
        const field=$(k);
        if(typeof w[k]!=="string")continue;
        if(field.options&&![...field.options].some(o=>!o.disabled&&o.value===w[k]))continue;
        field.value=w[k];
      }
      $("edition").textContent="Saved release · "+String(w.release||"unknown")+" / current · "+manifest.release_id;
      selectSeries();
      $("controls").dispatchEvent(new Event("change"));
    }
    saved(); words(); changed = true;
    $("notice").textContent = "Draft restored on this device.";
  } catch { $("notice").textContent = "Unable to restore. Check the workspace or review key, or choose a WWAM draft JSON up to 5 MB and 2,000 sources."; }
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
  const windowStats=health.collection_window;
  if(windowStats)$("betaGate").textContent="30-day collection target (99%) · "+(windowStats.unknown?
    "Insufficient history":windowStats.recorded>=713?"Met for recorded attempts":"Below target")+
    ". Independent classification and off-site recovery require separate verification.";
  if(windowStats)$("monthRuns").textContent="Last 30 days · "+windowStats.recorded+" hours with a run · "+windowStats.missing+" gaps · "+windowStats.unknown+" unknown (720 hours total)";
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
  if(health.reasons?.length)$("status").append(node("span"," · "+health.reasons.join(" · ")));
}
$("leads").onchange=()=>{shown=15;displayReports();};
const leadPattern=/protest|demonstrat|crackdown|detain|detention|repress|arrest|uprising|manifestaci|manifestation|manifestaç|répression|détention|detenc[ií]|prisão|repressão|represi[oó]|grève|huelga|greve|festnahm|verhaft|kundgebung|затриман|затримал|задержан|протест|страйк|забастов|арешт|zatrzyma|areszt|strajk|sciopero|manifestazion/iu;
function displayReports() {
  const fold=s=>s.toLowerCase().normalize("NFD").replace(/([a-z])[\u0300-\u036f]+/g,"$1");
  const q=fold($("q").value.trim()), topic=$("topic").value;
  const byId=new Map(reports.map(e=>[e.id,e]));
  const pairs=new Map();
  for(const e of reports){
    const other=byId.get(e.parallel_id);
    if(!other || (other.lang||"en")===(e.lang||"en"))continue;
    for(const [a,b] of [[e,other],[other,e]]){
      if(!pairs.has(a.id))pairs.set(a.id,new Set());
      pairs.get(a.id).add(b);
    }
  }
  const list=reports.filter(e=>(!$("leads").checked||leadPattern.test(e.title)) &&(!$("paired").checked||pairs.has(e.id)) &&
    (!$("reportLang").value||$("reportLang").value===(e.lang||"en")) && (!topic || e.type===topic) && fold(e.title).includes(q));
  $("leadExport").hidden=!$("leads").checked||!list.length;
  $("leadExport").onclick=()=>downloadLocal("wwam-leads.json",JSON.stringify({
    release:manifest.release_id,leads:list.map(({id,title,url,source,ts,iso3})=>({id,title,url,source,ts,iso3,status:"unreviewed"}))
  },null,2));
  $("articles").replaceChildren();
  $("count").textContent=list.length + " matching reports";
  for(const e of list.slice(0,shown)) {
    const a=node("article","");
    const date=iso(e.ts).slice(0,10);
    a.append(node("small",[date,e.iso3.join(" / "),metric[e.type]||e.type,e.lang||"en",e.source].join(" · ")));
    const link=node("a",e.title);
    link.dir="auto";
    link.href=e.url; link.target="_blank"; link.rel="noopener noreferrer";
    a.append(link,cite([e.title,e.source,date,e.url,"WWAM "+e.id,manifest.release_id].join(" · ")));
    for(const other of pairs.get(e.id)||[]){
      a.append(evidenceRow(other.title,"Possible related report · verify independently · "+(other.lang||"en")+" · "+iso(other.ts).slice(0,10),other.url,other.source));
    }
    $("articles").append(a);
  }
  $("more").hidden=shown>=list.length;
  saved();
}
$("more").onclick=()=>{shown+=15;displayReports();};
$("paired").onchange=$("reportLang").onchange=$("q").oninput=$("topic").onchange=()=>{shown=15;displayReports();};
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
  $("reportLang").replaceChildren(new Option("All languages",""));
  const names=new Intl.DisplayNames(["en"],{type:"language"});
  for(const code of [...new Set(reports.map(e=>e.lang||"en"))].sort()){
    if(/^[a-z]{2,3}$/.test(code))$("reportLang").add(new Option(names.of(code),code));
  }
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
  const spans=node("details","");
  spans.append(node("summary","Five-year declines and gains"),node("p","Largest fall and rise over five years. All six annual values must exist for each selected country. Overlapping windows are possible. Values are descriptive and do not establish causes."));
  const observed=new Set(common);
  const ends5=common.filter(y=>[1,2,3,4,5].every(k=>observed.has(y-k)));
  for(const id of ids){
    const windows=ends5.map(y=>({y,d:value(id,y)-value(id,y-5)})).sort((a,b)=>a.d-b.d);
    spans.append(node("h3",countries[id].name+" · "+windows.length+" windows"));
    for(const [name,v] of [["Decline",windows[0]],["Gain",windows.at(-1)]]){
      if(!v||(name==="Gain"?v.d<=0:v.d>=0)){spans.append(node("p",name+" · none observed"));continue;}
      const label=name+" · "+(v.y-5)+"–"+v.y+" · "+value(id,v.y-5)+" → "+value(id,v.y)+" · Δ "+v.d.toFixed(4);
      const row=node("p",label+" ");
      row.append(cite([annual.source,annual.column,id,label,annual.url,annual.sha256].join(" · ")));
      spans.append(row);
    }
  }
  area.append(spans);
  const changes=node("details","");
  changes.id="turns";
  changes.append(node("summary","Largest annual changes"),
    node("p","Up to five per country by absolute change. Only adjacent years observed for every selected country qualify. Changes are descriptive and may reflect uncertainty or revisions."));
  const ends=common.filter(y=>y>from && ids.every(id=>Number.isFinite(value(id,y-1))));
  for(const id of ids){
    changes.append(node("h3",countries[id].name+" · "+ends.length+" comparable intervals"));
    const ranked=ends.map(y=>({y,d:value(id,y)-value(id,y-1)}))
      .filter(x=>x.d!==0).sort((a,b)=>Math.abs(b.d)-Math.abs(a.d)||b.y-a.y).slice(0,5);
    if(!ranked.length)changes.append(node("p","No measurable change in comparable intervals."));
    for(const {y,d} of ranked){
      const label=(y-1)+"–"+y+" · "+value(id,y-1)+" → "+value(id,y)+" ("+(d>0?"+":"")+Number(d.toPrecision(4))+")";
      const line=node("p",label+" ");
      line.append(cite([annual.source,annual.column,id,label,annual.url,iso(annual.fetched),annual.sha256].join(" · ")));
      changes.append(line);
    }
  }
  area.append(changes);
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
    a.download=$("indicator").value+"-"+ids.join("-")+"-"+from+"-"+until+".csv";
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
    const year=Number($("memberYear").value);
    const memberships=new Map();
    for(const e of network.edges){
      if(e.type!=="member_of"||!ids.includes(e.source))continue;
      if(year&&!(e.since&&+String(e.since).slice(0,4)<=year&&(!e.until||+String(e.until).slice(0,4)>=year)))continue;
      if(!memberships.has(e.target))memberships.set(e.target,[]);
      memberships.get(e.target).push(e);
    }
    const entries=network.nodes.filter(n=>n.type==="bloc").map(n=>({
      n,edges:memberships.get(n.id)||[]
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
$("memberYear").onchange=context;
$("billQuery").oninput=context;
const chronology=[
  ["DEU","1933-02-28","Reichstag Fire Decree","Nazi consolidation · suspension of civil liberties","US Holocaust Memorial Museum","https://encyclopedia.ushmm.org/content/en/article/reichstag-fire-decree"],
  ["DEU","1933-03-23","Reichstag passes the Enabling Act","Nazi consolidation · cabinet gains legislative powers without parliamentary approval","US Holocaust Memorial Museum","https://encyclopedia.ushmm.org/content/en/article/the-enabling-act"],
  ["USA","1964-07-02","Civil Rights Act","Civil rights movement · discrimination in public accommodations and employment prohibited","US National Archives","https://www.archives.gov/milestone-documents/civil-rights-act"],
  ["USA","1965-08-06","Voting Rights Act","Civil rights movement · federal enforcement against racial discrimination in voting","US National Archives","https://www.archives.gov/milestone-documents/voting-rights-act"],
  ...[
    ["1912","Origins of the African National Congress (ANC)"],
    ["1955","Freedom Charter adopted following an ANC initiative"],
    ["1959","Dissidents from the ANC form the PAC"],
    ["1960","Sharpeville massacre, emergency rule and bans on the ANC and PAC"],
    ["1990-02","Liberation movements legalized and Nelson Mandela released"],
    ["1994-04","Interim constitution takes effect and multiracial elections are held"],
    ["1997","New constitution enters into force"]
  ].map(([date,title])=>["ZAF",date,title,"Anti-apartheid movement and political transition","South African Embassy in Paris · chronology","https://dirco.gov.za/paris/chronological-points-of-reference/"])
];
let library, documentLoad;
// Curated records use the source's date precision. Finance is a snapshot, not a live ledger.
function archivalRecords(add){
  const series=(iso,type,source,url,records)=>{
    for(const [date,title,detail] of records)add([iso],type,String(date),title,detail,url,source);
  };
  series("CAN","History","Women and Gender Equality Canada",
    "https://www.canada.ca/en/women-gender-equality/commemorations-celebrations/women-impact/learning-toolkit/educational-guide/why-gender-equality-matter.html",[
    [1916,"Manitoba extends provincial voting rights","Women meeting eligibility requirements gain the vote"],
    [1918,"Federal suffrage reform","Voting rights expand to some women, with exclusions remaining"],
    [1929,"Persons Case","The ruling opens Senate appointments to women"],
    [1960,"First Nations voting rights","Federal franchise expands to include status Indians without surrender of status"]
  ]);
  series("GBR","History","UK Parliament","https://www.parliament.uk/about/living-heritage/evolutionofparliament/houseofcommons/reformacts/keydates/",[
    [1729,"Bribery Act","Electoral corruption"],
    [1776,"Wilkes proposes parliamentary reform","House of Commons motion"],
    [1832,"First Reform Act","Property qualifications and redistribution of seats"],
    [1867,"Second Reform Act","Expansion of the urban male electorate"],
    [1872,"Ballot Act","Secret voting introduced"],
    [1883,"Corrupt and Illegal Practices Act","Election conduct reform"],
    [1884,"Third Reform Act","Changes to county voting qualifications"],
    [1885,"Redistribution Act","Constituency boundaries and single-member seats"]
  ]);
  series("GBR","History","UK Parliament","https://www.parliament.uk/about/living-heritage/transformingsociety/electionsvoting/chartists/keydates/",[
    [1838,"Chartism · People’s Charter","Prepared for the London Working Men’s Association"],
    ...[1839,1842,1848].map((year,i)=>[year,"Chartist petition "+(i+1),"Presented to the House of Commons"])
  ]);
  for(const [date,title,slug,description] of [
    ["1803","Marbury v. Madison","marbury-v-madison","Judicial review · archive includes an earlier procedural order"],
    ["1857","Dred Scott v. Sandford","dred-scott-v-sandford","Slavery and citizenship"],
    ["1896-05-18","Plessy v. Ferguson","plessy-v-ferguson","Court upholds Louisiana rail segregation"],
    ["1954-05-17","Brown v. Board of Education","brown-v-board-of-education","Court rejects segregation in public schools"]
  ])add(["USA"],"Court",date,title,description,"https://www.archives.gov/milestone-documents/"+slug,"US National Archives · Supreme Court records");
  const merger="https://www.consilium.europa.eu/en/policies/how-eu-treaties-shaped-the-council-of-the-eu-and-the-european-council/";
  for(const predecessor of ["European Coal and Steel Community (ECSC)","European Economic Community (EEC)","European Atomic Energy Community (Euratom)"]){
    add(["BEL","DEU","FRA","ITA","LUX","NLD"],"Lineage","1967-07-01",predecessor+" → shared Council and Commission",
      "Merger Treaty · institutional consolidation across three communities. The communities retained separate legal identities.",merger,"Council of the EU");
  }
  add(["ZAF"],"Lineage","1959","African National Congress → Pan Africanist Congress","Split · dissidents formed a separate organization",
    "https://dirco.gov.za/paris/chronological-points-of-reference/","South African Embassy in Paris");
  for(const code of ["BGR","EST","LVA","LTU","ROU","SVK","SVN"]){
    add([code],"Lineage","2004-03-29",code+" joins NATO","Alliance accession · deposit of accession instruments",
      "https://www.nato.int/en/news-and-events/articles/news/2004/03/29/seven-new-members-join-nato","NATO");
  }
  const committees=["DNC","DSCC","DCCC","RNC","NRSC","NRCC"];
  for(const [cycle,values] of [
    ["2019-2020",[[491.7,461.5],[303.9,300.3],[345.8,330.4],[890.5,833.5],[338.3,331.3],[280.9,284.9]]],
    ["2021-2022",[[306.8,315],[296.8,298],[363,367.7],[335.2,401.4],[250,256.3],[289.3,285.5]]],
    ["2023-2024",[[683.6,692.1],[275.5,272.7],[339.9,331.9],[475.8,452],[296.5,302],[236.3,219.8]]]
  ]){
    values.forEach(([income,spent],i)=>add(["USA"],"Finance",cycle.slice(-4)+"-12-31",committees[i]+" · "+cycle,
      "Cycle totals in nominal USD millions · receipts "+income.toFixed(1)+" · disbursements "+spent.toFixed(1),
      cycle==="2019-2020"?"https://www.fec.gov/updates/statistical-summary-24-month-campaign-activity-2019-2020-election-cycle/":
      "https://www.fec.gov/updates/statistical-summary-of-24-month-campaign-activity-of-the-"+cycle+"-election-cycle/",
      "Federal Election Commission · Political Party Committees"));
  }
}
let searches=[];
const searchFields=["caseName","left","right","recordKind","recordScope","dossierCountry","recordQuery","early","late"];
function drawSearches(){
  const area=$("bookmarks");
  area.replaceChildren();
  searches.forEach((s,i)=>{
    const open=node("button",[s.caseName||"Search "+(i+1),s.recordKind,s.recordQuery].filter(Boolean).join(" · "));
    open.onclick=()=>{
      for(const k of searchFields){
        const field=$(k);
        if(!field.options||[...field.options].some(o=>o.value===s[k]))field.value=s[k];
      }
      $("controls").dispatchEvent(new Event("change"));
      $("recordQuery").focus();
      changed=true;
    };
    const remove=node("button","Remove search "+(i+1));
    remove.onclick=()=>{searches.splice(i,1);changed=true;drawSearches();};
    area.append(open,remove);
  });
  $("bookmark").disabled=searches.length>=30;
}
$("caseName").oninput=()=>{changed=true;};
$("bookmark").onclick=()=>{
  if(searchFields.some(k=>$(k).value.length>500)){$("notice").textContent="Shorten the search to 500 characters.";return;}
  searches.push(Object.fromEntries(searchFields.map(k=>[k,$(k).value])));
  changed=true;
  drawSearches();
};
let recordCache;
const imports={};
async function loadImports(){
  const status=[];
  await Promise.all(["coups","parties"].map(async key=>{
    try{
      const data=await read("archive_"+key);
      imports[key]=data;
      status.push(key+" · "+data.rows.length+" records · "+iso(data.fetched).slice(0,10)+(data.retained?" · retained edition":""));
    }catch{status.push(key+" · unavailable");}
  }));
  $("imports").textContent=status.join(" / ");
  for(const [key,data] of Object.entries(imports)){
    const line=node("p",key+" · SHA-256 "+data.sha256+" · ");
    const link=node("a","Publisher CSV");
    link.href=data.url;
    link.rel="noopener noreferrer";
    link.target="_blank";
    line.append(link);
    $("sourceEditions").append(line);
  }
  recordCache=null;
  timeline();
}
let regimes;
const regimeNames=["Closed autocracy","Electoral autocracy","Electoral democracy","Liberal democracy"];
function showPeriods(){
  const area=$("periods");
  area.replaceChildren();
  if(!regimes)return;
  for(const id of new Set([$("left").value,$("right").value])){
    const ranges=[];
    for(const [year,code] of Object.entries(regimes.countries[id]||{})){
      const previous=ranges.at(-1);
      if(previous && previous.end+1===Number(year) && previous.code===code)previous.end=Number(year);
      else ranges.push({start:Number(year),end:Number(year),code});
    }
    area.append(node("h3",countries[id].name+" · available periods"));
    if(!ranges.length)area.append(node("p","No observations"));
    let last;
    for(const r of ranges){
      if(last && last+1<r.start)area.append(node("p","Missing · "+(last+1)+"–"+(r.start-1)));
      last=r.end;
      const text=r.start+(r.start===r.end?"":"–"+r.end)+" · "+regimeNames[r.code];
      const line=node("p",text+" ");
      line.append(cite([regimes.source,regimes.column,id,text,regimes.url,regimes.sha256].join(" · ")));
      area.append(line);
    }
  }
  saved();
}
function buildRecords(){
  const rows=[];
  const add=(codes,type,date,title,detail,url,source,links={})=>{
    const label=[date||"Undated",codes.join(" / "),type,detail,source].join(" · ");
    rows.push({date:date||"",type,codes,title,label,url,source,...links});
  };
  const registry=new Map();
  let last="";
  function register(code,party,date,...names){
    const id=(/^\d+$/.test(party)?"ParlGov":"WWAM")+"/"+code+"/"+party;
    if(!registry.has(id))registry.set(id,{id,code,party,names:new Set(),first:date,last:date});
    const entry=registry.get(id);
    for(const name of names)if(name)entry.names.add(name);
    if(date<entry.first)entry.first=date;
    if(date>entry.last)entry.last=date;
  }
  archivalRecords(add);
  for(const [id,date,party,name,abbr,english,kind,election,share,seats,total] of imports.parties?.rows||[]){
    register(id,party,date,name,abbr,english);
    if(date>last)last=date;
    add([id],"Party result",date,name+" ("+abbr+")",[english,kind,"Party ID "+party,"Election ID "+election,
      "Vote "+(share?share+"%":"—"),"Seats "+(seats||"—")+" / "+(total||"—")].join(" · "),
      "https://www.parlgov.org/data-info/","ParlGov · Döring, Quaas, Hesse & Manow · 2023",{party,election,seats:seats===""?null:Number(seats),voteShare:share===""?null:Number(share),contest:kind});
  }
  for(const [id,date,name,row,code] of imports.coups?.rows||[]){
    add([id||"Unmatched"],"Coup archive",date,name+" · coup attempt","Source row "+row+" · source code "+(code||"—"),
      "https://jonathanmpowell.com/coups/","Powell & Thyne · August 2026 edition");
  }
  for(const [id,series] of Object.entries(regimes?.countries||{})){
    for(const [year,code] of Object.entries(series)){
      const before=series[Number(year)-1];
      if(before==null||before===code)continue;
      add([id],"Transition",year,regimeNames[before]+" → "+regimeNames[code],
        (countries[id]?.name||id)+" · "+(Number(year)-1)+"–"+year+" · annual classifications",
        "https://ourworldindata.org/grapher/political-regime",regimes.source+" · "+regimes.sha256);
    }
  }
  for(const [code,...entry] of chronology)add([code],"History",...entry);
  for(const d of library?.documents||[]){
    const codes=d.type==="bill"?[({CA:"CAN",GB:"GBR"})[d.jurisdiction.split("-")[0]]||d.jurisdiction]:d.jurisdiction.split(",");
    const links=d.donor?{donor:d.donor,recipient:d.recipient,currency:d.currency,donations:d.donations}:
      d.successor?{relation:d.relation,origins:d.origins,successor:d.successor}:d.party?{party:d.party,election:d.election,seats:d.seats}:d.currency?
      {currency:d.currency,donations:d.donations,publicFunds:d.funds}:{};
    if(d.censusYear)Object.assign(links,{censusYear:d.censusYear,reportYear:d.reportYear,detained:d.detained});
    if(d.edge)links.edge=d.edge;
    if(d.eventKey)links.eventKey=d.eventKey;
    if(d.person)Object.assign(links,{person:d.person,profileId:d.profileId});
    if(d.party){
      register(codes[0],d.party,d.date,d.title);
      links.allocated=d.allocated;
    }
    if(d.type==="archive")links.archiveId=d.id;
    if(d.companyId)Object.assign(links,{companyId:d.companyId,controllerId:d.controllerId});
    if(d.payer)Object.assign(links,{payer:d.payer,recipient:d.recipient,destination:d.destination,amount:d.amount,currency:d.currency});
    add(codes,d.category||"Document",d.date,d.title,[d.summary,d.party?"Party ID "+d.party:null,
      d.election?"Election ID "+d.election:null,d.type,d.id,d.availability,d.last_verified,
      d.last_ok?"Last reachable "+d.last_ok:""].filter(Boolean).join(" · "),d.url,d.publisher,links);
  }
  const firms=new Map((network?.nodes||[]).filter(n=>n.type==="firm").map(n=>[n.id,n.name]));
  for(const edge of network?.edges||[]){
    if(edge.type!=="foreign_agent"||!firms.has(edge.source))continue;
    for(const period of edge.periods||[]){
      const parties=(edge.principal_periods||[]).filter(p=>p.periods.some(t=>
        (!period.until||t.since<=period.until)&&(!t.until||t.until>=period.since))).map(p=>p.name);
      add([edge.target],"Registration",period.since,firms.get(edge.source),
        ["FARA #"+edge.registration,period.until?"ended "+period.until:"end unrecorded",parties.join(", ")].join(" · "),
        "https://efile.fara.gov/","US Department of Justice");
    }
  }
  rows.sort((a,b)=>b.date.localeCompare(a.date));
  return {library,network,registry,last,index:rows.map(record=>({record,text:[record.label,record.title].join(" ").toLowerCase(),year:Number(record.date.slice(0,4))}))};
}
const contextSeries=["judicial","legislative","rulelaw","civic","annual"];
function institutionalWindow(record,year,ids){
  const box=node("details","");
  box.className="institutional";
  const picker=node("select","");
  const choices=record.codes.filter(k=>countries[k]);
  for(const code of choices)picker.add(new Option(countries[code].name,code));
  picker.value=choices.find(k=>ids.includes(k))||choices[0];
  const label=node("label","Context country");
  label.append(picker);
  const output=node("div","");
  output.setAttribute("aria-live","polite");
  box.append(node("summary","Institutional context · "+(year-1)+"–"+(year+1)),label,
    node("p","Annual V-Dem estimates, 0–1. Higher values indicate stronger institutions on the named measure. A dash means no observation. Timing alone cannot establish cause."),output);
  let version=0;
  async function show(){
    const run=++version,id=picker.value;
    output.textContent="Checking editions…";
    const years=[year-1,year,year+1];
    const results=await Promise.allSettled(contextSeries.map(key=>manifest.datasets["data/archive_"+key+".json"]?editionFor(key):null));
    if(run!==version||!box.isConnected)return;
    const records=[];
    output.replaceChildren();
    for(const [i,result] of results.entries()){
      const key=contextSeries[i],name=indicators[key][0],data=result.value;
      const values=years.map(y=>data?.countries[id]?.[y]??null);
      const line=node("p","");
      const detail=data?years.map((y,j)=>y+" · "+(values[j]??"—")).join(" / "):"Edition unavailable";
      line.append(node("strong",name),node("br",""),detail);
      if(data?.refresh_failed)line.append(" · Retained edition");
      if(values.some(v=>v!==null)){
        line.append(" ",cite([data.source,data.column,id,detail,data.url,data.sha256].join(" · ")));
      }
      output.append(line);
      records.push({key,name,values,available:!!data,url:data?.url,sha256:data?.sha256,fetched:data?.fetched,retained:data?.refresh_failed});
    }
    const download=node("button","Download record and context");
    download.onclick=()=>downloadLocal("wwam-"+id+"-"+year+".json",JSON.stringify({release:manifest.release_id,record,id,years,records},null,2));
    output.append(download);
    saved();
  }
  box.ontoggle=()=>{if(box.open)show();};
  picker.onchange=show;
  return box;
}
let graphRows=[], timer;
function pauseGraph(){clearInterval(timer);timer=null;}
function prepareGraph(){
  const grouped=new Map();
  for(const row of graphRows){
    const y=row.date.slice(0,4);
    if(!/^\d{4}$/.test(y))continue;
    if(!grouped.has(y))grouped.set(y,new Map());
    const map=grouped.get(y), label=row.codes.join("/")+" · "+row.type;
    if(!map.has(label))map.set(label,[]);
    map.get(label).push(row);
  }
  const years=[...grouped.keys()].sort(), slider=$("scrub");
  slider.max=Math.max(0,years.length-1);
  slider.value=slider.max;
  $("play").disabled=slider.disabled=!years.length;
  function draw(){
    const y=years[Number(slider.value)];
    slider.setAttribute("aria-valuetext",y||"No dated records");
    $("frame").textContent=y||"No dated records";
    $("linked").replaceChildren();
    const area=$("visual");
    area.replaceChildren();
    if(!y)return;
    const groups=[...grouped.get(y)].sort((a,b)=>b[1].length-a[1].length);
    const svg=(tag,attrs)=>{
      const n=document.createElementNS("http://www.w3.org/2000/svg",tag);
      for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);
      return n;
    };
    const chart=svg("svg",{viewBox:"0 0 360 "+(groups.length*26+16),width:"100%","aria-hidden":"true"});
    chart.style.maxWidth="500px";
    const mid=groups.length*13+8;
    const stamp=svg("text",{x:3,y:mid+5,fill:"#82dcdb"});
    stamp.textContent=y;
    chart.append(stamp);
    groups.forEach(([name,items],i)=>{
      const pos=21+26*i;
      const link=svg("path",{d:"M48 "+mid+" L102 "+pos,stroke:"#82dcdb",fill:"none"});
      const dot=svg("circle",{cx:102,cy:pos,r:5,fill:"#ffcb85"});
      const label=svg("text",{x:115,y:pos+5,fill:"#ecf3fa","font-size":13});
      label.textContent=name+" ("+items.length+")";
      const b=node("button",label.textContent);
      b.onclick=()=>{
        pauseGraph();
        $("linked").replaceChildren(...items.map(r=>evidenceRow(r.title,r.label,r.url,r.source)));
        saved();
      };
      label.onclick=dot.onclick=b.onclick;
      chart.append(link,dot,label);
      area.append(b);
    });
    area.prepend(chart);
  }
  slider.oninput=()=>{pauseGraph();draw();};
  $("play").onclick=()=>{
    pauseGraph();
    if(slider.value===slider.max)slider.value=0;
    draw();
    timer=setInterval(()=>{
      if(slider.value===slider.max){pauseGraph();return;}
      slider.stepUp();draw();
    },1800);
  };
  draw();
}
$("playback").ontoggle=()=>{pauseGraph();if($("playback").open)prepareGraph();};
$("stop").onclick=pauseGraph;
document.addEventListener("visibilitychange",pauseGraph);
function sequenceSearch(){
  if(!$("sequence").open||!recordCache)return;
  const area=$("seqResults"), output=$("seqCount"), save=$("seqExport");
  area.replaceChildren();
  save.disabled=true;
  const days=$("seqDays").valueAsNumber;
  const first=$("seqFirst").value, second=$("seqSecond").value,same=$("seqSame").checked;
  if(!Number.isInteger(days)||days<0||days>3650){
    output.textContent="Choose a whole number from 0 to 3650.";
    return;
  }
  if(!library){output.textContent="Institutional records unavailable or loading.";return;}
  const grouped=new Map();
  let skipped=0;
  for(const {record:r} of recordCache.index){
    if(!r.archiveId||![first,second].includes(r.type))continue;
    if(!/^\d{4}-\d\d-\d\d$/.test(r.date)||!Number.isFinite(Date.parse(r.date))){skipped++;continue;}
    for(const code of r.codes){
      if(!grouped.has(code))grouped.set(code,new Map());
      const map=grouped.get(code), id=r.eventKey||r.archiveId;
      if(!map.has(id))map.set(id,{id,type:r.type,date:r.date,sources:[]});
      map.get(id).sources.push(r);
    }
  }
  const matches=[];
  for(const [country,map] of grouped){
    const events=[...map.values()];
    for(const a of events.filter(x=>x.type===first)){
      for(const b of events.filter(x=>x.type===second)){
        const gap=(Date.parse(b.date)-Date.parse(a.date))/86400000;
        if(a===b||gap<0||gap>days||(!gap&&(!same||(first===second&&a.id>b.id))))continue;
        matches.push({country,gap,a,b});
      }
    }
  }
  matches.sort((a,b)=>a.gap-b.gap||a.country.localeCompare(b.country));
  output.textContent=matches.length+" pairs · "+new Set(matches.map(x=>x.country)).size+" countries · "+skipped+" records excluded without exact dates";
  save.disabled=!matches.length;
  save.onclick=()=>downloadLocal("wwam-timing.json",JSON.stringify({release:manifest.release_id,first,second,days,same,matches}));
  for(const {country,gap,a,b} of matches){
    const box=node("details","");
    box.append(node("summary",(countries[country]?.name||country)+" · "+a.date+" / "+b.date+" · "+(gap?gap+" days":"same day")));
    for(const r of [...a.sources,...b.sources])box.append(evidenceRow(r.title,r.label,r.url,r.source));
    area.append(box);
  }
  saved();
}
for(const id of ["seqFirst","seqSecond"]){
  for(const type of ["Coup","Emergency","Repression","Resistance","Imprisonment","Release","Censorship","Institutional change","Institutional purge","Office","Law","Constitution","Donation","Disclosure","Control","Election","Lineage"])$(id).add(new Option(type,type));
  $(id).onchange=sequenceSearch;
}
$("seqSecond").value="Repression";
$("sequence").ontoggle=$("seqSame").onchange=$("seqDays").oninput=sequenceSearch;
let linkTimer;
function pauseLinks(){clearInterval(linkTimer);linkTimer=null;}
document.addEventListener("visibilitychange",pauseLinks);
function relationshipPaths(){
  pauseLinks();
  if(!$("relationPaths").open||!recordCache)return;
  const adjacency=new Map(), edges=new Map(), root=$("pathRoot");
  function link(from,relation,to,r){
    const id=JSON.stringify([from,relation,to,r.eventKey||r.archiveId]);
    if(!edges.has(id)){
      edges.set(id,{from,relation,to,date:r.date,sources:[]});
      for(const name of new Set([from,to])){
        if(!adjacency.has(name))adjacency.set(name,[]);
        adjacency.get(name).push(id);
      }
    }
    edges.get(id).sources.push(r);
  }
  for(const {record:r} of recordCache.index){
    if(!r.archiveId)continue;
    if(r.edge)link(...r.edge,r);
    if(r.origins)for(const origin of r.origins)link(origin,r.relation||"Merger",r.successor,r);
    if(r.donor)link(r.donor,"donated "+r.currency+" "+r.donations,r.recipient,r);
    if(r.payer)link(r.payer,"disclosure "+r.currency+" "+r.amount,r.recipient,r);
  }
  function sourceKey(value){
    try{
      const u=new URL(value);
      u.hash="";
      for(const key of [...u.searchParams.keys()])if(/^(utm_|fbclid$|gclid$)/i.test(key))u.searchParams.delete(key);
      u.searchParams.sort();
      return u.href;
    }catch{return "";}
  }
  for(const edge of edges.values()){
    const links=new Set(edge.sources.map(s=>sourceKey(s.url)).filter(Boolean));
    edge.linkCount=links.size;
    edge.hosts=[...new Set([...links].map(url=>new URL(url).hostname.replace(/^www\./,"")).filter(Boolean))].sort();
    edge.publishers=[...new Set(edge.sources.map(s=>s.source).filter(Boolean))].sort();
  }
  const slider=$("linkTime");
  let years=[];
  const prior=root.value;
  root.replaceChildren();
  for(const name of [...adjacency.keys()].sort())root.add(new Option(name,name));
  if(adjacency.has(prior))root.value=prior;
  function draw(){
    const area=$("pathRows"), seen=new Set(), displayed=[];
    area.replaceChildren();
    const start=root.value, through=years[Number(slider.value)]||"";
    $("linkYear").textContent=through||"unknown";
    slider.setAttribute("aria-valuetext",through||"unknown");
    const chart=$("linkChart");
    chart.replaceChildren(node("strong",start));
    function visit(name,depth,parent,branch){
      const list=node("ul","");
      for(const id of adjacency.get(name)||[]){
        if(seen.has(id))continue;
        const edge=edges.get(id);
        if($("linkMinimum").value==="2"&&edge.linkCount<2)continue;
        if($("linkMinimum").value==="hosts"&&edge.hosts.length<2)continue;
        if(edge.date.slice(0,4)>through)continue;
        if(depth===2&&(edge.from===start||edge.to===start))continue;
        seen.add(id);
        displayed.push(edge);
        const row=node("li",""), box=node("details","");
        const next=edge.from===name?edge.to:edge.from;
        box.append(node("summary",edge.date+" · "+edge.from+" → "+edge.relation+" → "+edge.to+" · sources "+edge.sources.length));
        if(edge.linkCount===1)box.firstChild.append(" · single link");
        box.append(node("p","Source hosts · "+(edge.hosts.join(", ")||"unknown")+" · Credits · "+edge.publishers.join(" / ")));
        for(const r of edge.sources)box.append(evidenceRow(r.title,r.label,r.url,r.source));
        const button=node("button","Start from "+next);
        button.onclick=()=>{root.value=next;resetYears();root.focus();};
        box.append(button);
        row.append(box);
        const twig=node("div","");
        const jump=node("button",(edge.from===name?"→ ":"← ")+next);
        jump.setAttribute("aria-label","Open evidence for "+edge.from+" "+edge.relation+" "+edge.to+" "+edge.date);
        jump.onclick=()=>{
          pauseLinks();
          for(let ancestor=box;ancestor;ancestor=ancestor.parentElement)if(ancestor.tagName==="DETAILS")ancestor.open=true;
          box.querySelector("summary").focus();
        };
        twig.append(node("small",edge.date+" · "+edge.relation),jump);
        branch.append(twig);
        if(depth<Number($("pathDepth").value))visit(next,2,row,twig);
        list.append(row);
      }
      if(list.childElementCount)parent.append(list);
    }
    visit(start,1,area,chart);
    if(!displayed.length)area.textContent="No relationships match the current filters.";
    const endpoints=new Set(displayed.flatMap(e=>[e.from,e.to]));
    const urls=new Set(displayed.flatMap(e=>e.sources.map(s=>sourceKey(s.url))).filter(Boolean));
    const evidence={filter:$("linkMinimum").selectedOptions[0].textContent,hosts:new Set(displayed.flatMap(e=>e.hosts)).size,entities:endpoints.size,relationships:displayed.length,distinctLinks:urls.size,
      singleLink:displayed.filter(e=>e.linkCount===1).length};
    $("networkEvidence").textContent=evidence.entities+" entities · "+evidence.relationships+" relationships · "+evidence.distinctLinks+" distinct source links · "+evidence.singleLink+" relationships with one source link · "+evidence.hosts+" hosts. Hosts may share ownership or syndicate the same report.";
    $("pathSave").disabled=!displayed.length;
    $("pathSave").onclick=()=>downloadLocal("wwam-relationships.json",JSON.stringify({release:manifest.release_id,start,through,depth:Number($("pathDepth").value),evidence,displayed},null,2));
    saved();
  }
  function resetYears(){
    pauseLinks();
    const dates=new Set();
    for(const id of adjacency.get(root.value)||[]){
      const direct=edges.get(id), year=direct.date.slice(0,4);
      dates.add(year);
      if($("pathDepth").value==="2"){
        const neighbor=direct.from===root.value?direct.to:direct.from;
        for(const other of adjacency.get(neighbor)||[]){
          const y=edges.get(other).date.slice(0,4);
          if(y>year)dates.add(y);
        }
      }
    }
    years=[...dates].sort();
    slider.max=Math.max(0,years.length-1);
    slider.value=slider.max;
    slider.disabled=$("linkPlay").disabled=years.length<2;
    draw();
  }
  root.onchange=$("pathDepth").onchange=resetYears;
  $("linkMinimum").onchange=slider.oninput=()=>{pauseLinks();draw();};
  $("linkStop").onclick=pauseLinks;
  $("linkLatest").onclick=()=>{pauseLinks();slider.value=slider.max;draw();};
  $("linkPlay").onclick=()=>{
    pauseLinks();
    if(slider.value===slider.max)slider.value=0;
    draw();
    linkTimer=setInterval(()=>{
      slider.stepUp();
      draw();
      if(slider.value===slider.max)pauseLinks();
    },2000);
  };
  resetYears();
}
$("relationPaths").ontoggle=relationshipPaths;
function offices(){
  if(!$("officeHistory").open||!recordCache)return;
  const area=$("roleList"), profiles=new Map();
  area.replaceChildren();
  for(const {record:r} of recordCache.index){
    if(!r.profileId)continue;
    if(!profiles.has(r.profileId))profiles.set(r.profileId,[]);
    profiles.get(r.profileId).push(r);
  }
  for(const events of profiles.values()){
    const box=node("details",""), first=events[0];
    box.append(node("summary",first.person+" · "+first.codes[0]+" · "+events.length+" entries"));
    for(const row of events.reverse())box.append(evidenceRow(row.title,row.label,row.url,row.source));
    const save=node("button","Download "+first.person+" record");
    save.onclick=()=>downloadLocal("wwam-"+first.profileId+".json",JSON.stringify({release:manifest.release_id,events},null,2));
    box.append(save);
    if(events.some(e=>e.edge)){
      const follow=node("button","Explore connections");
      follow.onclick=()=>{
        $("relationPaths").open=true;
        relationshipPaths();
        $("linkMinimum").value="1";
        $("pathRoot").value=first.person;
        $("pathRoot").onchange();
        $("pathRoot").focus();
      };
      box.append(follow);
    }
    area.append(box);
  }
  if(!profiles.size)area.textContent="No office records loaded.";
  saved();
}
$("officeHistory").ontoggle=offices;
let turnoutRun=0;
async function turnoutHistory(){
  const run=++turnoutRun;
  if(!$("turnout").open||!countries)return;
  const ids=[...new Set([$("left").value,$("right").value])];
  const area=$("voteRows"),status=$("voteStatus"),sources=$("voteSources"),save=$("voteDownload");
  area.replaceChildren();
  sources.replaceChildren();
  save.disabled=true;
  const from=Number($("voteFrom").value||1), to=Number($("voteTo").value||9999);
  if(from>to||!$("voteFrom").validity.valid||!$("voteTo").validity.valid){
    status.textContent="Enter a valid year range.";
    return;
  }
  status.textContent="Checking turnout editions…";
  const keys=["registered","votingage","regime"];
  const results=await Promise.allSettled(keys.map(key=>manifest.datasets["data/archive_"+key+".json"]?editionFor(key):null));
  if(run!==turnoutRun)return;
  const data=results.map(r=>r.status==="fulfilled"?r.value:null);
  const provenance=[];
  const missing=[];
  const labels=["Registered voters","Voting-age population","Regime"];
  data.forEach((edition,i)=>{
    if(!edition){missing.push(labels[i]);return;}
    const {url,column,sha256,source,fetched,refresh_failed}=edition;
    provenance.push({key:keys[i],url,column,sha256,source,fetched,refresh_failed});
    const detail=[source,column,sha256,refresh_failed?"Refresh failed · retained edition":""].filter(Boolean).join(" · ");
    sources.append(evidenceRow(labels[i],detail,url,source));
  });
  saved();
  const years=new Set();
  for(const id of ids)for(const edition of data.slice(0,2)){
    for(const year of Object.keys(edition?.countries?.[id]||{}))if(year>=from&&year<=to)years.add(year);
  }
  const rows=[],both=$("voteBoth").checked;
  for(const year of [...years].sort((a,b)=>b-a)){
    const observations=ids.map(code=>{
      const [registered,votingage,regime]=data.map(d=>d?.countries?.[code]?.[year]??null);
      return {code,registered,votingage,regime:regimeNames[regime]??null};
    });
    if(both&&(ids.length!==2||observations.some(x=>x.registered===null&&x.votingage===null)))continue;
    rows.push({year,observations});
  }
  status.textContent=rows.length+" election years · "+ids.join(" / ")+(missing.length?" · Unavailable · "+missing.join(", "):"")+
    (both&&ids.length!==2?" · Select two different countries":"");
  save.disabled=!rows.length;
  save.onclick=()=>downloadLocal("wwam-turnout.json",JSON.stringify({release:manifest.release_id,ids,from,to,both,units:"percent",provenance,missing,rows}));
  const pct=x=>x===null?"—":Number(x.toFixed(2))+"%"+(x>100?" · check source":"");
  let offset=0;
  const more=node("button","Next 15 years");
  more.onclick=()=>{
    more.remove();
    for(const {year,observations} of rows.slice(offset,offset+15)){
      const card=node("div","");
      card.className="record";
      card.append(node("strong",year));
      for(const item of observations){
        const line=[item.code,"Registered "+pct(item.registered),"Voting age "+pct(item.votingage),item.regime||"Regime —"].join(" · ");
        const p=node("p",line);
        p.append(cite([year,line,manifest.release_id,...provenance.map(x=>x.url+" "+x.sha256)].join(" · ")));
        card.append(p);
      }
      area.append(card);
    }
    offset+=15;
    if(offset<rows.length)area.append(more);
    saved();
  };
  more.onclick();
}
$("turnout").ontoggle=$("voteFrom").oninput=$("voteTo").oninput=$("voteBoth").onchange=turnoutHistory;
$("controls").addEventListener("change",turnoutHistory);
function contests(){
  if(!$("contests").open||!recordCache)return;
  const byCountry=new Map(), country=$("contestCountry"), pick=$("contestPick"), area=$("contestBody");
  for(const {record:r} of recordCache.index){
    if(!r.party||!r.election)continue;
    const code=r.codes[0];
    if(!byCountry.has(code))byCountry.set(code,new Map());
    const group=byCountry.get(code);
    if(!group.has(r.election))group.set(r.election,[]);
    group.get(r.election).push(r);
  }
  const old=country.value||$("left").value;
  country.replaceChildren();
  for(const code of [...byCountry.keys()].sort())country.add(new Option(code+" · "+(countries[code]?.name||code),code));
  if(byCountry.has(old))country.value=old;
  function draw(){
    area.replaceChildren();
    const rows=byCountry.get(country.value)?.get(pick.value)||[];
    if(!rows.length){area.textContent="No results available.";return;}
    const groups=new Map();
    for(const r of rows){
      if(!groups.has(r.party))groups.set(r.party,[]);
      groups.get(r.party).push(r);
    }
    const total=rows[0].allocated;
    area.append(node("p",groups.size+" result groups · "+rows.length+" source records · "+(total?total+" seats allocated":"coverage may be partial")));
    const exportButton=node("button","Download election results");
    exportButton.onclick=()=>downloadLocal("wwam-election.json",JSON.stringify({release:manifest.release_id,rows},null,2));
    area.append(exportButton);
    for(const [party,items] of groups){
      const box=node("details",""), seats=[...new Set(items.map(x=>x.seats).filter(Number.isFinite))];
      box.append(node("summary",items[0].title+" · "+(seats.length>1?"Conflicting seats · "+seats.join(" vs "):"Seats · "+(seats[0]??"unknown"))));
      for(const x of items)box.append(evidenceRow(x.title,x.label,x.url,x.source));
      const follow=node("button","View party profile");
      follow.onclick=()=>{
        const entry=[...recordCache.registry.values()].find(e=>e.code===country.value&&e.party===party);
        $("registry").open=true;
        $("partyFind").value=entry.id;
        showRegistry();
        partyProfile(entry);
      };
      box.append(follow);
      area.append(box);
    }
    saved();
  }
  function select(){
    const prior=pick.value;
    pick.replaceChildren();
    for(const [id,rows] of byCountry.get(country.value)||[])pick.add(new Option(rows[0].date+" · "+(rows[0].contest||id),id));
    if(byCountry.get(country.value)?.has(prior))pick.value=prior;
    draw();
  }
  country.onchange=select;
  pick.onchange=draw;
  select();
}
$("contests").ontoggle=contests;
function partyProfile(entry){
  const area=$("partyProfile");
  const rows=recordCache.index.map(x=>x.record).filter(r=>r.party===entry.party&&r.codes.includes(entry.code));
  const contests=new Map();
  for(const row of rows){
    if(!contests.has(row.election))contests.set(row.election,[]);
    contests.get(row.election).push(row);
  }
  const heading=node("h3",entry.id+" · "+contests.size+" elections · "+rows.length+" records");
  heading.tabIndex=-1;
  area.replaceChildren(heading);
  const out=node("button","Download party history");
  out.onclick=()=>downloadLocal("wwam-party.json",JSON.stringify({release:manifest.release_id,id:entry.id,names:[...entry.names],rows},null,2));
  const follow=node("button","Open in timeline");
  follow.onclick=()=>{
    $("recordScope").value="all";
    $("dossierCountry").value=entry.code;
    $("recordKind").value="Party result";
    $("early").value=$("late").value="";
    $("recordQuery").value="Party ID "+entry.party+" ·";
    timeline();
    $("recordQuery").focus();
  };
  area.append(out,follow);
  for(const group of contests.values()){
    const box=node("details","");
    const values=[...new Set(group.map(x=>x.seats).filter(Number.isFinite))];
    const caption=values.length>1?"Conflicting seats · "+values.join(" vs "):"Seats · "+(values[0]??"unknown");
    box.append(node("summary",group[0].date+" · "+(group[0].contest||group[0].election)+" · "+caption));
    for(const r of group)box.append(evidenceRow(r.title,r.label,r.url,r.source));
    area.append(box);
  }
  saved();
  heading.focus();
}
function showRegistry(){
  if(!recordCache||!$("registry").open)return;
  const q=$("partyFind").value.toLowerCase().trim(),area=$("partyHits");
  area.replaceChildren();
  $("partyProfile").replaceChildren();
  const matches=[...recordCache.registry.values()].filter(e=>[e.id,...e.names].join(" ").toLowerCase().includes(q));
  $("partyCoverage").textContent="ParlGov through "+(recordCache.last||"unknown")+" · selected additions from other sources · "+matches.length+" IDs · first 25 shown";
  for(const entry of matches.slice(0,25)){
    const b=node("button",entry.id+" · "+[...entry.names].join(" / ")+" · "+entry.first+" – "+entry.last);
    b.onclick=()=>partyProfile(entry);
    area.append(b);
  }
}
$("registry").ontoggle=()=>{if(!$("partyProfile").childElementCount)showRegistry();};
$("partyFind").oninput=showRegistry;
function auditLinks(){
  const area=$("checksList");
  area.replaceChildren();
  if(!$("audit").open)return;
  const groups=new Map(), edges=[];
  for(const r of graphRows){
    if(["Law","Constitution","Emergency","Institutional change","Institutional purge"].includes(r.type))edges.push(["Legal record",r.codes.join("/")+" · "+r.date+" · "+r.title,[r]]);
    if(r.payer)edges.push(["Cross-border disclosure",r.codes[0]+" → "+r.destination+" · "+r.currency+" "+r.amount.toLocaleString("en-US")+" · "+r.recipient,[r]]);
    if(r.donor)edges.push(["Payment",r.donor+" → "+r.recipient,[r]]);
    if(r.successor)edges.push([r.relation||"Merger",r.origins.join(" + ")+" → "+r.successor,[r]]);
    if(!r.archiveId||!r.party||!Number.isInteger(r.seats))continue;
    const key=JSON.stringify([r.codes,r.party,r.election]);
    if(!groups.has(key))groups.set(key,new Map());
    groups.get(key).set(r.url,r);
  }
  for(const group of groups.values()){
    if(group.size<2)continue;
    const items=[...group.values()], seats=new Set(items.map(x=>x.seats));
    edges.push([seats.size>1?"Conflict":"Agreement",items[0].title+" · "+[...seats].join(" vs ")+" seats",items]);
  }
  for(const [type,title,items] of edges){
    if($("edgeType").value && $("edgeType").value!==type)continue;
    const box=node("details","");
    box.append(node("summary",type+" · "+title));
    if(type==="Agreement"||type==="Conflict"){
      const sources=new Set(items.map(x=>x.source));
      box.append(node("p",sources.size+" publisher labels · "+items.length+" URLs · "+new Set(items.map(x=>x.seats)).size+" reported values · independence unverified"));
    }
    const r=items[0];
    if(r.origins){
      const tree=node("ul","");
      for(const name of r.origins){
        const branch=node("li",name);
        const children=node("ul","");
        children.append(node("li",type+" · "+r.date+" → "+r.successor));
        branch.append(children);
        tree.append(branch);
      }
      box.append(tree);
    }
    for(const x of items)box.append(evidenceRow(x.title,x.label,x.url,x.source));
    for(const term of new Set(items.flatMap(r=>r.origins?[...r.origins,r.successor]:r.donor?[r.donor,r.recipient]:[]))){
      const button=node("button","Trace "+term);
      button.onclick=()=>{
        $("recordKind").value="";
        $("recordQuery").value=term;
        $("recordQuery").focus();
        timeline();
      };
      box.append(button);
    }
    area.append(box);
  }
  if(!area.childElementCount)area.textContent="No matching links. Try all countries with the search cleared.";
  saved();
}
$("audit").ontoggle=$("edgeType").onchange=auditLinks;
let dossierCache;
function dossiers(){
  if(!$("dossier").open||!recordCache)return;
  const ids=[...new Set([$("left").value,$("right").value])];
  if(dossierCache?.index===recordCache.index&&dossierCache.ids===ids.join())return;
  dossierCache={index:recordCache.index,ids:ids.join()};
  const area=$("countryFiles");
  area.replaceChildren();
  for(const code of ids){
    const records=recordCache.index.filter(x=>x.record.codes.includes(code)).map(x=>x.record);
    const types=new Map();
    for(const r of records)types.set(r.type,(types.get(r.type)||0)+1);
    const offices=(leaders?.people||[]).filter(p=>p.iso3===code).map(p=>({
      office:p.office,name:p.name,source:/^Q\d+$/.test(p.qid)?"https://www.wikidata.org/wiki/"+p.qid:null
    }));
    const title=countries[code]?.name||code;
    area.append(node("h3",title+" · "+records.length+" records"));
    const missing=[!library&&"documents",!network&&"network",!leaders&&"officeholders",!imports.parties&&"ParlGov",!imports.coups&&"coup archive",!regimes&&"regimes"].filter(Boolean);
    if(missing.length)area.append(node("p","Loading or unavailable · "+missing.join(", ")));
    const download=node("button","Download "+code+" dossier (.json)");
    download.onclick=()=>downloadLocal("wwam-"+code+"-dossier.json",JSON.stringify({
      release:manifest.release_id,generated:manifest.generated,code,title,missing,
      counts:Object.fromEntries(types),offices,officeStatus:leaders?.status,records
    },null,2));
    const citations=node("button","Download "+code+" cited chronology (.txt)");
    citations.disabled=!records.length;
    citations.onclick=()=>{
      const links=new Map();
      const lines=[title+" ("+code+")","WWAM release "+manifest.release_id,
        "Selected records. Missing entries do not establish absence.",
        "Unavailable at export: "+(missing.join(", ")||"none reported"),""];
      for(const r of [...records].sort((a,b)=>(a.date||"9999").localeCompare(b.date||"9999"))){
        if(r.url&&!links.has(r.url))links.set(r.url,links.size+1);
        lines.push(r.title+" "+(r.url?"["+links.get(r.url)+"]":"[no link]"),r.label,"");
      }
      lines.push("Source links",...[...links].map(([url,n])=>"["+n+"] "+url));
      downloadLocal("wwam-"+code+"-chronology.txt",lines.join("\n"));
    };
    const ris=node("button","Download "+code+" sources (.ris)");
    const references=new Map();
    for(const r of records)if(/^https?:\/\//i.test(r.url)&&!references.has(r.url))references.set(r.url,r);
    ris.disabled=!references.size;
    ris.onclick=()=>{
      const clean=value=>String(value||"").replace(/[\r\n\u2028\u2029]+/g," ").trim();
      const entries=[...references.values()].map(r=>[
        "TY  - ELEC","TI  - "+clean(r.title||r.source),"UR  - "+clean(r.url),
        "N1  - WWAM "+code+" · "+clean(manifest.release_id)+" · Record label supplied by WWAM. Verify original metadata. Source credit: "+clean(r.source),
        "ER  - ",""
      ].join("\r\n"));
      downloadLocal("wwam-"+code+".ris",entries.join("\r\n"));
    };
    const bib=node("button","Download "+code+" sources (.bib)");
    bib.disabled=!references.size;
    bib.onclick=()=>{
      const escapeTex=value=>String(value||"").replace(/[\r\n\u2028\u2029]+/g," ").trim()
        .replace(/[\\{}%$#&_~^]/g,ch=>({"\\":"\\textbackslash{}","~":"\\textasciitilde{}","^":"\\textasciicircum{}"}[ch]||"\\"+ch));
      const entries=[...references.values()].map((r,i)=>[
        "@misc{wwam"+code+(i+1)+",",
        "  title = {{"+escapeTex(r.title||r.source)+"}},",
        "  url = {"+r.url.replace(/[{}\\\s]/g,ch=>encodeURIComponent(ch))+"},",
        "  note = {WWAM "+escapeTex(manifest.release_id)+" · Provisional record label. Verify original metadata. Source credit: "+escapeTex(r.source)+"}",
        "}"
      ].join("\n"));
      downloadLocal("wwam-"+code+".bib",entries.join("\n\n")+"\n");
    };
    area.append(download,citations,ris,bib);
    for(const [type,count] of [...types].sort((a,b)=>b[1]-a[1])){
      const button=node("button",code+" · "+type+" ("+count+")");
      button.onclick=()=>{
        $("recordScope").value="all";
        $("recordKind").value=type;
        $("early").value=$("late").value=$("recordQuery").value="";
        $("dossierCountry").value=code;
        timeline();
        $("dossierCountry").focus();
      };
      area.append(button);
    }
  }
}
$("dossier").ontoggle=dossiers;
$("dossierCountry").onchange=timeline;
function timeline(){
  if(!countries)return;
  if(!recordCache || recordCache.library!==library || recordCache.network!==network){recordCache=buildRecords();showRegistry();contests();offices();relationshipPaths();sequenceSearch();}
  const ids=[...new Set([$("left").value,$("right").value])];
  const kind=$("recordKind").value, q=$("recordQuery").value.trim().toLowerCase();
  const all=$("recordScope").value==="all";
  const start=$("early").value, end=$("late").value;
  dossiers();
  const exact=$("dossierCountry").value;
  const rows=recordCache.index.filter(({record,text,year})=>
    (exact?record.codes.includes(exact):all||record.codes.some(id=>ids.includes(id))) && (!kind||kind===record.type) &&
    (!(start||end)||(year && year>=Number(start) && year<=Number(end||9999))) &&
    text.includes(q)).map(x=>x.record);
  graphRows=rows;
  auditLinks();
  pauseGraph();
  if($("playback").open)prepareGraph();
  $("exportRecords").disabled=!rows.length;
  $("exportRecords").onclick=()=>downloadLocal("wwam-evidence.json",JSON.stringify({release:manifest.release_id,editions:Object.entries(imports).map(([key,d])=>({key,url:d.url,hash:d.sha256})),rows},null,2));
  const area=$("recordList");
  area.replaceChildren(node("p",rows.length+" records"+(!library?" · Document collection unavailable":"")+(!network?" · Network unavailable":"")));
  let offset=0;
  const more=node("button","Next 20 records");
  more.onclick=()=>{
    more.remove();
    for(const r of rows.slice(offset,offset+20)){
      const item=evidenceRow(r.title,r.label,r.url,r.source);
      if(r.archiveId){
        const permalink=node("a","Link to this record");
        permalink.href="desk.html?record="+encodeURIComponent(r.archiveId)+"#timeline";
        item.append(permalink);
      }
      if(r.party&&r.election){
        const follow=(label,query)=>{
          const b=node("button",label);
          b.onclick=()=>{
            $("recordKind").value="Party result";
            $("recordQuery").value=query+" ·";
            $("early").value=$("late").value="";
            timeline();
            $("recordQuery").focus();
          };
          item.append(b);
        };
        follow("Party history","Party ID "+r.party);
        follow("Other results in this election","Election ID "+r.election);
      }
      const year=Number(r.date.slice(0,4));
      if(year && r.codes.some(code=>countries[code])){
        const jump=node("button","Compare around "+year);
        jump.onclick=()=>{
          const code=item.querySelector(".institutional select").value;
          if(!ids.includes(code))$("left").value=code;
          $("since").value=year-5;
          $("until").value=year+5;
          $("controls").dispatchEvent(new Event("change"));
          $("annual").scrollIntoView();
          $("indicator").focus({preventScroll:true});
        };
        item.append(institutionalWindow(r,year,ids),jump);
      }
      area.append(item);
    }
    offset+=20;
    if(offset<rows.length)area.append(more);
    saved();
  };
  more.onclick();
}
$("early").onchange=$("late").onchange=$("recordQuery").oninput=$("recordKind").onchange=timeline;
$("recordScope").onchange=()=>{$("dossierCountry").value="";timeline();};
function registrationGraph(){
  const area=$("branches"), hub=$("hub");
  const firms=new Map((network?.nodes||[]).filter(n=>n.type==="firm").map(n=>[n.id,n]));
  const byCountry=new Map(), byFirm=new Map();
  for(const e of network?.edges||[]){
    if(e.type!=="foreign_agent"||!firms.has(e.source))continue;
    if(!byCountry.has(e.target))byCountry.set(e.target,new Set());
    if(!byFirm.has(e.source))byFirm.set(e.source,[]);
    byCountry.get(e.target).add(e.source);
    byFirm.get(e.source).push(e);
  }
  const name=id=>countries[id]?.name||id;
  for(const id of [...byCountry.keys()].sort((a,b)=>name(a).localeCompare(name(b))))hub.add(new Option(name(id),id));
  if(!hub.length){area.textContent="No registration links available.";return;}
  if(byCountry.has($("left").value))hub.value=$("left").value;
  function draw(){
    const q=$("firmQuery").value.trim().toLowerCase();
    const year=Number($("firmYear").value);
    const during=t=>!year||(t.since && Number(String(t.since).slice(0,4))<=year &&
      year<=Number(String(t.until||manifest.generated).slice(0,4)));
    const links=id=>byFirm.get(id).filter(e=>e.periods.some(during));
    const matches=[...byCountry.get(hub.value)].map(k=>firms.get(k)).filter(f=>
      links(f.id).some(e=>e.target===hub.value) && (f.name+" "+f.registration).toLowerCase().includes(q)).sort((a,b)=>a.name.localeCompare(b.name));
    area.replaceChildren(node("p",name(hub.value)+" → "+matches.length+" firms"));
    for(const f of matches){
      const branch=node("details","");
      branch.className="record";
      branch.append(node("summary",f.name+" · #"+f.registration+" · "+links(f.id).length+" country links"));
      branch.ontoggle=()=>{
        if(!branch.open||branch.childElementCount>1)return;
        for(const e of links(f.id)){
          const pivot=node("button","Explore "+name(e.target));
          pivot.onclick=()=>{
            hub.value=e.target;
            $("firmQuery").value="";
            draw();
            hub.focus();
          };
          const periods=e.periods.filter(during).map(t=>t.since+" to "+(t.until||"end unrecorded")).join(" / ");
          const row=evidenceRow(f.name+" → "+name(e.target),"FARA #"+f.registration+" · "+periods,
            "https://efile.fara.gov/","US Department of Justice");
          row.append(pivot);
          branch.append(row);
        }
        saved();
      };
      area.append(branch);
    }
  }
  hub.onchange=$("firmYear").onchange=$("firmQuery").oninput=draw;
  draw();
}
function transitionStudy(){
  const all=[], byCountry=new Map();
  let revision=0;
  const view=$("shiftView"), status=$("shiftStatus"), save=$("shiftExport");
  const name=code=>countries[code]?.name||code;
  const source=({source,column,sha256,url,fetched,refresh_failed})=>({source,column,sha256,url,fetched,refresh_failed});
  for(const [code,series] of Object.entries(regimes.countries)){
    for(const [date,after] of Object.entries(series)){
      const year=Number(date),before=series[year-1];
      if(!regimeNames[before]||!regimeNames[after]||before===after)continue;
      all.push({code,year,before,after,from:regimeNames[before],to:regimeNames[after]});
    }
  }
  all.sort((a,b)=>b.year-a.year||a.code.localeCompare(b.code));
  for(const [key,[label]] of Object.entries(indicators)){
    if(manifest.datasets["data/archive_"+key+".json"])$("shiftMetric").add(new Option(label,key));
  }
  function clear(){
    revision++;
    save.disabled=true;
    save.onclick=null;
    status.textContent="";
    view.replaceChildren();
  }
  function dates(side){
    clear();
    const select=$("shiftYear"+side), year=select.value;
    select.replaceChildren();
    const changes=byCountry.get($("shift"+side).value)||[];
    for(const x of changes)select.add(new Option(x.year+" · "+x.from+" → "+x.to,x.year));
    if(changes.some(x=>String(x.year)===year))select.value=year;
  }
  function filter(){
    clear();
    const from=$("shiftFrom"),to=$("shiftTo"),direction=$("shiftDirection").value;
    const min=Number(from.value||1),max=Number(to.value||9999);
    const valid=from.validity.valid&&to.validity.valid&&min<=max;
    const results=all.filter(x=>valid&&x.year>=min&&x.year<=max&&(!direction||
      (direction==="down"&&x.after<x.before)||(direction==="up"&&x.after>x.before)||
      (direction==="loss"&&x.before>=2&&x.after<2)||(direction==="gain"&&x.before<2&&x.after>=2)));
    byCountry.clear();
    for(const change of results){
      if(!byCountry.has(change.code))byCountry.set(change.code,[]);
      byCountry.get(change.code).push(change);
    }
    const codes=[...byCountry.keys()].sort((a,b)=>name(a).localeCompare(name(b)));
    for(const side of ["A","B"]){
      const select=$("shift"+side),old=select.value||$(side==="A"?"left":"right").value;
      select.replaceChildren();
      for(const code of codes)select.add(new Option(name(code)+" · "+code,code));
      if(codes.includes(old))select.value=old;
      else if(side==="B"&&codes.length>1)select.value=codes.find(x=>x!==$("shiftA").value);
      if(side==="B"&&select.value===$("shiftA").value&&!$("shiftYearB").value&&codes.length>1)select.value=codes.find(x=>x!==$("shiftA").value);
      dates(side);
    }
    if(codes.length===1&&results.length>1&&$("shiftYearA").value===$("shiftYearB").value)$("shiftYearB").selectedIndex=1;
    $("shiftCount").textContent=valid?results.length+" transitions · "+codes.length+" country codes · "+(regimes.refresh_failed?"retained edition":"consecutive years only"):"Check the year range.";
    $("studyShifts").disabled=!results.length||!$("shiftMetric").value;
    $("shiftIndex").disabled=!results.length;
    $("shiftIndex").onclick=()=>downloadLocal("wwam-transitions.json",JSON.stringify({release:manifest.release_id,source:source(regimes),min,max,direction,results}));
  }
  for(const side of ["A","B"]){
    $("shift"+side).onchange=()=>dates(side);
    $("shiftYear"+side).onchange=clear;
  }
  $("shiftDirection").onchange=$("shiftFrom").oninput=$("shiftTo").oninput=filter;
  $("shiftFocus").onchange=$("shiftMetric").onchange=$("shiftSpan").onchange=clear;
  filter();
  $("studyShifts").onclick=async()=>{
    clear();
    const request=revision,key=$("shiftMetric").value,span=Number($("shiftSpan").value);
    const cases=["A","B"].map(side=>byCountry.get($("shift"+side).value).find(x=>x.year===Number($("shiftYear"+side).value)));
    status.textContent="Checking source edition…";
    let data;
    try{[data]=await Promise.all([editionFor(key),documentLoad]);}catch{
      if(request===revision)status.textContent="Measure unavailable. Try a different series.";
      return;
    }
    if(request!==revision)return;
    const focus=$("shiftFocus").value;
    const filters={rights:["Imprisonment","Release","Repression","Press detention"],press:["Censorship","Press detention"],law:["Emergency","Constitution","Institutional change","Institutional purge","Law"]};
    const archived=library?(recordCache?.index||[]).map(x=>x.record).filter(r=>r.archiveId&&(!focus||filters[focus].includes(r.type))):[];
    const series=(cases[0]===cases[1]?cases.slice(0,1):cases).map(change=>{
      const {year,code}=change;
      const points=Array.from({length:2*span+1},(_,i)=>{
        const date=year+i-span;
        return {offset:i-span,year:date,value:data.countries[code]?.[date]??null,regime:regimeNames[regimes.countries[code]?.[date]]??null};
      });
      const prior=points[span-1].value,current=points[span].value;
      const delta=prior===null||current===null?null:Number((current-prior).toFixed(6));
      const evidence=archived.filter(r=>r.codes.includes(code)&&Math.abs(Number(r.date.slice(0,4))-year)<=span)
        .sort((a,b)=>a.date.localeCompare(b.date));
      const first=points[0].value,last=points.at(-1).value;
      const windowDelta=first===null||last===null?null:Number((last-first).toFixed(6));
      const observed=points.filter(p=>p.value!==null).length;
      return {change,points,delta,windowDelta,observed,evidence};
    });
    const fmt=v=>v===null?"—":v.toFixed(3);
    status.textContent=(series.length===1?"One distinct case · ":"")+indicators[key][0]+" · "+indicators[key][1]+(data.refresh_failed?" Retained edition.":"");
    view.append(node("p","Indices range from 0 to 1. A dash marks an unavailable observation. The highlighted row is year 0. Later years can contain further transitions."));
    const table=node("table",""),head=table.createTHead().insertRow(),body=table.createTBody();
    head.append(node("th","Offset"));
    for(const {change,points,delta} of series){
      const {code,year,from,to}=change;
      head.append(node("th",code+" · "+year));
      view.append(node("p",name(code)+" · "+year+" · "+from+" → "+to+" · change from −1 to 0: "+fmt(delta)+" · missing observations: "+points.filter(x=>x.value===null).length));
    }
    for(let i=0;i<=2*span;i++){
      const row=body.insertRow();
      if(i===span)row.className="pivot";
      const label=node("th",i>span?"+"+(i-span):String(i-span));
      label.scope="row";
      row.append(label);
      for(const item of series){
        const point=item.points[i],cell=row.insertCell();
        cell.append(node("strong",fmt(point.value)),node("br",""),node("small",point.year+" · "+(point.regime||"—")));
      }
    }
    view.append(table);
    for(const {change,windowDelta,observed,points} of series){
      view.append(node("p",change.code+" · "+change.year+" · change from −"+span+" to +"+span+": "+fmt(windowDelta)+" · "+observed+"/"+points.length+" years observed"));
    }
    for(const {change,evidence} of series){
      const box=node("details","");
      box.className="caseSources";
      box.append(node("summary",name(change.code)+" · "+change.year+" · "+(library?evidence.length+" source records":"archive unavailable")));
      if(!evidence.length)box.append(node("p",library?"No matching records. Try a wider window or another category.":"Reload to retry document verification."));
      for(const r of evidence){
        const offset=Number(r.date.slice(0,4))-change.year;
        const item=evidenceRow(r.title,"Year "+(offset>0?"+":"")+offset+" · "+r.label,r.url,r.source);
        const link=node("a","Open timeline record");
        link.href="desk.html?record="+encodeURIComponent(r.archiveId)+"#timeline";
        link.target="_blank";
        link.rel="noopener noreferrer";
        item.append(link);
        box.append(item);
      }
      view.append(box);
    }
    for(const edition of [regimes,data])view.append(evidenceRow(edition.column||"Edition",edition.sha256||"",edition.url,edition.source));
    saved();
    save.onclick=()=>downloadLocal("wwam-transition-study.json",JSON.stringify({release:manifest.release_id,key,span,focus,archiveAvailable:!!library,documentHash:manifest.datasets["data/documents.json"]?.sha256,deltaDefinition:"year 0 minus year -1",series,sources:[source(regimes),source(data)]}));
    save.disabled=false;
  };
}
async function loadRegimes(){
  try{
    regimes=await editionFor("regime");
    recordCache=null;
    $("regimeStatus").textContent=Object.keys(regimes.countries).length+" country codes · retrieved "+iso(regimes.fetched).slice(0,10)+(regimes.refresh_failed?" · retained edition":"");
    showPeriods();
    timeline();
    transitionStudy();
  }catch{$("shiftCount").textContent=$("regimeStatus").textContent="Classification archive unavailable in this release.";}
}
function custodyPanel(){
  const select=$("custodyCode"),grid=$("custodyGrid"),area=$("custodySources"),save=$("custodyDownload");
  const rows=recordCache.index.map(x=>x.record).filter(r=>r.censusYear&&Number.isInteger(r.detained));
  const available=[...new Set(rows.map(r=>r.censusYear))].sort();
  const from=$("custodyFrom"),until=$("custodyUntil");
  for(const y of available)for(const menu of [from,until])menu.add(new Option(y,y));
  until.value=available.at(-1);
  from.onchange=()=>{if(+from.value>+until.value)until.value=from.value;draw();};
  until.onchange=()=>{if(+until.value<+from.value)from.value=until.value;draw();};
  $("custodyReset").onclick=()=>{from.value=available[0];until.value=available.at(-1);draw();};
  const codes=[...new Set(rows.map(r=>r.codes[0]))].sort();
  const peer=$("custodyPeer");
  const combined=[4,1,7].map((detained,i)=>({
    geography:"Israel and the Occupied Palestinian Territories",year:2014+i,detained,
    url:"https://cpj.org/reports/"+(2014+i)+"/12/"+(2014+i)+"/"
  }));
  const csv=node("button","Download census spreadsheet (.csv)");
  csv.id="custodyCsv";
  save.after(csv);
  const index=new Map();
  for(const row of rows){
    const key=row.codes[0]+row.censusYear;
    if(!index.has(key))index.set(key,[]);
    index.get(key).push(row);
  }
  for(const group of index.values())group.sort((a,b)=>a.reportYear-b.reportYear);
  for(const id of codes)for(const menu of [select,peer])menu.add(new Option(id+" · "+(countries[id]?.name||id),id));
  function draw(){
    const years=available.filter(y=>y>=+from.value&&y<=+until.value);
    peer.disabled=!select.value;
    if(!select.value||peer.value===select.value)peer.value="";
    const paired=!!peer.value;
    grid.replaceChildren();
    area.replaceChildren();
    const table=node("table",""), head=table.createTHead().insertRow(), body=table.createTBody();
    head.append(node("th","Code"),...years.map(y=>node("th",y)));
    const results=[];
    for(const id of codes){
      if(select.value&&id!==select.value&&id!==peer.value)continue;
      const line=node("tr","");
      const heading=node("th",id);
      heading.scope="row";
      line.append(heading);
      let any=false;
      for(const year of years){
        const group=index.get(id+year)||[];
        const other=id===select.value?peer.value:select.value;
        const matched=!paired||index.has(other+year);
        const distinct=new Set(group.map(r=>r.detained));
        if(!matched||!group.length||($("custodyChanges").checked&&distinct.size<2)){
          line.append(node("td","—"));
          continue;
        }
        any=true;
        const previous=year>+from.value?index.get(id+(year-1))?.at(-1):null;
        const change=previous?group.at(-1).detained-previous.detained:null;
        const cell=node("td",[...distinct].join(" / ")+(paired?" (Δ "+(change===null?"—":change>0?"+"+change:change)+")":""));
        line.append(cell);
        const box=node("details","");
        box.append(node("summary",(countries[id]?.name||id)+" · "+year+" · "+(distinct.size>1?"Different editions":"Source")));
        for(const r of group)box.append(evidenceRow(r.reportYear+" report · "+r.detained,r.label,r.url,r.source));
        area.append(box);
        results.push({id,year,records:group,...(paired?{change,previous:previous||null}:{})});
      }
      if(any)body.append(line);
    }
    if(results.length)grid.append(table);
    const grouped=select.value||$("custodyChanges").checked?[]:combined.filter(r=>years.includes(r.year));
    if(grouped.length){
      const note=node("details","");
      note.id="combinedCensus";
      note.append(node("summary","Combined geography · "+grouped.length+" additional "+(grouped.length===1?"count":"counts")),
        node("p","CPJ grouped Israel and the Occupied Palestinian Territories in these editions. These counts are excluded from individual country comparisons."));
      for(const r of grouped)note.append(evidenceRow(r.year+" · "+r.detained+" journalists",r.geography,r.url,"CPJ"));
      grid.append(note);
    }
    csv.disabled=!results.length;
    csv.onclick=()=>{
      const lines=[["code","combined_geography","census_year","report_year","detained","source_url","release"]];
      for(const x of results)for(const r of x.records)lines.push([x.id,"",x.year,r.reportYear,r.detained,r.url,manifest.release_id]);
      for(const r of grouped)lines.push(["",r.geography,r.year,r.year,r.detained,r.url,manifest.release_id]);
      const quote=v=>'"'+String(v).replace(/"/g,'""')+'"';
      downloadLocal("wwam-press-census.csv",lines.map(line=>line.map(quote).join(",")).join("\r\n")+"\r\n");
    };
    $("custodyStatus").textContent=results.length+" country-year observations · "+results.reduce((n,x)=>n+x.records.length,0)+" source records";
    save.disabled=!results.length;
    save.onclick=()=>downloadLocal("wwam-press-census.json",JSON.stringify({release:manifest.release_id,documentHash:manifest.datasets["data/documents.json"]?.sha256,
      measure:"Selected CPJ December 1 counts by detaining authority. Missing entries are unknown.",firstYear:+from.value,lastYear:+until.value,combinedGeographies:grouped,results}));
    saved();
  }
  peer.onchange=select.onchange=()=>{
    if(peer.value&&peer.value!==select.value)$("custodyChanges").checked=false;
    draw();
    $("custodyChanges").disabled=!!peer.value;
  };
  $("custodyChanges").onchange=draw;
  draw();
}
async function loadContext(){
  loadRegimes();
  loadImports();
  timeline();
  documentLoad=read("documents").then(data=>{library=data;timeline();custodyPanel();}).catch(()=>{library=null;timeline();$("custodyStatus").textContent="Document archive unavailable.";});
  [network,legislation]=await Promise.all(["network","legislation"].map(name=>read(name).catch(()=>null)));
  context();
  timeline();
  registrationGraph();
}

let annual;
let comparisonId=0, pathId=0;
function drawAnnual() {
  comparisonId++;
  pathId++;
  $("pathResults").replaceChildren();
  $("crossResults").replaceChildren();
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
const indicators={
  annual:["Electoral democracy","Elections, participation, association and expression."],
  judicial:["Judicial checks on government","How independently courts act and how far the executive respects their decisions."],
  legislative:["Legislative checks on government","How far the legislature and oversight bodies can scrutinize the executive."],
  rulelaw:["Rule of law","How consistently and impartially public authorities apply the law."],
  civic:["Civil society participation","Public participation in organized civil society and consultation on policy."],
  participation:["Participatory democracy","Participation through civil society, direct votes and local government alongside elections."],
  deliberation:["Deliberative democracy","Public reasoning, consultation and respect for opposing views alongside elections."],
  equality:["Egalitarian democracy","Equal access to political influence and resources alongside elections."],
  association:["Freedom of association","Opportunities for parties and civil society to organize."],
  fairness:["Free and fair elections","Election administration, intimidation and irregularities."],

  expression:["Freedom of expression","Freedom to discuss politics and access alternative information."],
  liberal:["Liberal democracy","Electoral democracy combined with rights and checks on power."],
  integrity:["Physical integrity","Protection from political killings and torture."],
  liberties:["Political civil liberties","V-Dem estimates of freedom of expression and association. This overlaps with the separate expression and association measures."],
  institutions:["Liberal institutions","Rights, rule of law and constraints on executive power."]
};
const editions=new Map();
let token=0;
async function editionFor(key){
  if(!editions.has(key))editions.set(key,read("archive_"+key).catch(error=>{editions.delete(key);throw error;}));
  return editions.get(key);
}
$("compareAll").onclick=async()=>{
  const run=++comparisonId, area=$("crossResults");
  const ids=[...new Set([$("left").value,$("right").value])];
  const start=Number($("since").value),end=Number($("until").value);
  if(!Number.isInteger(start)||!Number.isInteger(end)||start<0||end<0||(start&&end&&start>=end)){
    area.textContent="Choose two whole years in ascending order.";
    return;
  }
  area.textContent="Checking editions…";
  const records=[], table=node("table","");
  const head=table.createTHead().insertRow();
  head.append(node("th","Series / years"),...ids.map(id=>node("th",id+" Δ")));
  const body=table.createTBody();
  for(const [key,[label]] of Object.entries(indicators)){
    const row=body.insertRow(), heading=node("th",label);
    row.append(heading);
    let data;
    if(manifest.datasets["data/archive_"+key+".json"]){
      try{data=await editionFor(key);}catch{data=null;}
    }
    if(run!==comparisonId)return;
    const years=Object.keys(data?.countries?.[ids[0]]||{}).map(Number).filter(y=>
      (!start||y>=start)&&(!end||y<=end)&&ids.every(id=>Number.isFinite(data.countries[id]?.[y]))).sort((a,b)=>a-b);
    const from=start||years[0], until=end||years.at(-1);
    if(years.length<2||years[0]!==from||years.at(-1)!==until){
      const reason=data?"Missing shared endpoints":"Unavailable";
      const cell=node("td",reason);
      cell.colSpan=ids.length;
      row.append(cell);
      records.push({key,label,reason});
      continue;
    }
    const gaps=until-from+1-years.length;
    heading.append(node("small"," · "+from+"–"+until+" · "+"missing years · "+gaps+(data.refresh_failed?" · retained edition":"")));
    const observations={};
    for(const id of ids){
      const a=data.countries[id][from], b=data.countries[id][until];
      observations[id]={initial:a,final:b,change:b-a};
      row.append(node("td",(b>a?"+":"")+(b-a).toFixed(4)));
    }
    records.push({key,label,from,until,gaps,observations,source:data.url,sha256:data.sha256,retrieved:iso(data.fetched)});
    heading.append(cite([label,from+"–"+until,...ids.map(id=>id+" "+observations[id].initial+" → "+observations[id].final),
      gaps+" missing shared years",data.url,data.sha256].join(" · ")));
  }
  const download=node("button","Download comparison (.json)");
  download.onclick=()=>downloadLocal("wwam-comparison.json",JSON.stringify({release:manifest.release_id,ids,start:start||null,end:end||null,records},null,2));
  area.replaceChildren(table,download);
  saved();
};
$("paths").onclick=async()=>{
  const area=$("pathResults"), id=$("left").value, end=Number($("until").value||2025);
  const run=++pathId;
  const keys=["judicial","legislative","expression","fairness"];
  area.textContent="Checking annual coverage…";
  let data;
  try{data=await Promise.all(keys.map(editionFor));}
  catch{if(run===pathId)area.textContent="A required edition is unavailable.";return;}
  if(run!==pathId)return;
  function windowFor(country,y){
    const changes=[],levels=[];
    for(const d of data){
      const series=d.countries[country];
      if(!series||!Number.isFinite(series[y-5]))return null;
      for(let t=y-4;t<=y;t++){
        if(!Number.isFinite(series[t]))return null;
        changes.push(series[t]-series[t-1]);
      }
      levels.push([series[y-5],series[y]]);
    }
    return {country,end:y,levels,changes};
  }
  const target=windowFor(id,end);
  if(!target){area.textContent="Incomplete five-year window. Choose another final year.";return;}
  const matches=[];
  for(const [code,series] of Object.entries(data[0].countries)){
    if(code===id)continue;
    let best;
    for(const year of Object.keys(series)){
      const candidate=windowFor(code,+year);
      if(!candidate)continue;
      candidate.distance=candidate.changes.reduce((sum,x,i)=>sum+Math.abs(x-target.changes[i]),0)/20;
      if(!best||candidate.distance<best.distance)best=candidate;
    }
    if(best)matches.push(best);
  }
  matches.sort((a,b)=>a.distance-b.distance);
  const declines=target.levels.filter(([a,b])=>b<a).length;
  area.replaceChildren(node("h3",id+" · "+(end-5)+"–"+end+" · "+declines+" of 4 lower"));
  target.levels.forEach(([a,b],i)=>area.append(node("p",indicators[keys[i]][0]+" · "+a+" → "+b)));
  area.append(node("p","Closest periods, one per other country. Small differences may reflect measurement uncertainty."));
  for(const m of matches.slice(0,5)){
    const line=node("p",(countries[m.country]?.name||m.country)+" · "+(m.end-5)+"–"+m.end+" · distance "+m.distance.toFixed(5)+" ");
    line.append(cite(["WWAM trajectory",id,end,m.country,m.end,keys.join(", "),m.distance,manifest.release_id].join(" · ")));
    area.append(line);
  }
  const out=node("button","Download trajectories");
  out.onclick=()=>downloadLocal("wwam-trajectories.json",JSON.stringify({target,matches,keys,release:manifest.release_id,
    sources:data.map(d=>({url:d.url,sha256:d.sha256}))},null,2));
  area.append(out);
  saved();
};
async function selectSeries(){
  const request=++token, key=$("indicator").value;
  $("revision").textContent="";
  annual=null;
  $("series").replaceChildren();
  $("methodLink").hidden=true;
  $("definition").textContent=indicators[key]?.[1]||"";
  $("annualSource").textContent="Verifying edition…";
  try {
    const data=await editionFor(key);
    if(request!==token)return;
    const date=iso(data.fetched).slice(0,10);
    annual=data;
    const r=data.revision;
    $("revision").textContent="SHA-256 · "+data.sha256+" · "+(r?.previous_sha256?
      r.added+" new observations and "+r.changed+" revised since "+r.previous_sha256:"No previous comparison recorded.");
    $("annualSource").textContent=data.source+" · "+data.column+" · source retrieved "+date+" · "+Object.keys(data.countries).length+" country codes"+(data.refresh_failed?" · Refresh failed, showing retained edition":"");
    if(data.url?.startsWith("https://ourworldindata.org/grapher/")){
      $("methodLink").href=data.url.split(".csv")[0];
      $("methodLink").hidden=false;
    }
    $("years").hidden=false;
    drawAnnual();
  } catch {
    if(request===token)$("annualSource").textContent="No verified annual edition in this release.";
  }
}
function historical(){
  for(const [key,[label]] of Object.entries(indicators)){
    const option=new Option(label,key);
    option.disabled=!manifest.datasets["data/archive_"+key+".json"];
    if(option.disabled)option.text+=" · unavailable";
    $("indicator").add(option);
  }
  $("indicator").onchange=selectSeries;
  selectSeries();
}

let sample, decisions=[];
let indexedBatch,repeatCounts;
function headlineKey(title){
  return title.normalize("NFKC").toLowerCase().replace(/[\p{Z}\p{P}\s]+/gu," ").trim();
}
function showSample(){
  const i=decisions.length, item=sample.items[i];
  $("reviewProgress").textContent=sample.release+" · "+i+" of "+sample.items.length+" reviewed";
  if(indexedBatch!==sample){
    indexedBatch=sample;
    repeatCounts=new Map();
    for(const entry of sample.items){
      const key=headlineKey(entry.title);
      if(key)repeatCounts.set(key,(repeatCounts.get(key)||0)+1);
    }
  }
  const repeats=item&&repeatCounts.get(headlineKey(item.title));
  $("repeatHint").textContent=repeats>1?repeats+" similar headlines in this batch. Check for syndication before counting corroboration.":"";
  $("reviewHeadline").textContent=item?item.title:"Batch complete · download decisions";
  $("undoLabel").disabled=$("saveLabels").disabled=!i;
  for(const label of ["relevant","unrelated","unclear"]){
    $(label).disabled=!item;
    $(label).onclick=()=>{
      decisions.push({id:item.id,label});
      changed=true;
      showSample();
    };
  }
}
$("startSample").onclick=async()=>{
  $("startSample").disabled=true;
  try{
    $("openBatch").disabled=true;
    sample={...await read("review_sample"),release:manifest.release_id};
    if(!sample.items?.length||new Set(sample.items.map(x=>x.id)).size!==sample.items.length)throw Error();
    $("reviewCard").hidden=false;
    showSample();
  }catch{
    $("openBatch").disabled=$("startSample").disabled=false;
    $("reviewProgress").textContent="No verified unique sample available. Try a newer release.";
  }
};
$("blindBatch").onclick=()=>downloadLocal("wwam-blind.json",JSON.stringify({
  release:sample.release,items:sample.items.map(({id,title})=>({id,title}))
}));
$("openBatch").onchange=async event=>{
  const file=event.target.files[0];
  if(!file)return;
  $("openBatch").disabled=$("startSample").disabled=true;
  try{
    if(file.size>5000000)throw Error();
    const batch=JSON.parse(await file.text());
    if(typeof batch.release!=="string"||!batch.release||!Array.isArray(batch.items)||!batch.items.length||
      batch.items.length>5000||batch.items.some(x=>typeof x.id!=="string"||!x.id||typeof x.title!=="string"||"verdict" in x)||
      new Set(batch.items.map(x=>x.id)).size!==batch.items.length)throw Error();
    sample=batch;
    $("saveSample").hidden=true;
    $("reviewCard").hidden=false;
    showSample();
  }catch{
    event.target.value="";
    $("openBatch").disabled=$("startSample").disabled=false;
    $("reviewProgress").textContent="Invalid blind batch. Use the reviewer file without predictions.";
  }
};
$("undoLabel").onclick=()=>{decisions.pop();showSample();};
$("saveSample").onclick=()=>downloadLocal("wwam-original.json",JSON.stringify(sample));
$("saveLabels").onclick=()=>{
  const reviewer=$("reviewerCode").value.trim();
  if(!reviewer){$("reviewerCode").focus();$("reviewProgress").textContent="Enter a reviewer code to export.";return;}
  downloadLocal("wwam-decisions.json",JSON.stringify({release:sample.release,reviewer,decisions}));
};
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
  const record=new URLSearchParams(location.search).get("record");
  if(/^archive:[A-Za-z0-9:-]{1,120}$/.test(record||"")){
    $("recordScope").value="all";
    $("recordQuery").value=record+" ·";
  }
  for(const id of ids)$("dossierCountry").add(new Option(countries[id].name,id));
  $("controls").disabled=false;
  $("controls").onchange=()=>{ drawAnnual(); context(); timeline(); showPeriods(); compare(); };
  historical();
  await compare();
  loadContext();
}
start().catch(()=>{$("status").textContent="Unable to verify this release. Reload later. Local drafting is available.";});
