/* Pension Sahayi helper: explains the pension page that is open, in Malayalam or English, out loud; offers the person's saved details for
   the page's form one field at a time; and opens the matching problem in the app. It never submits a form: the person does that. */
const T = {
  sub: ["പേജ് സഹായി", "Page helper"], lang: ["English", "മലയാളം"],
  read: ["ഈ പേജ് വായിച്ചു തരൂ", "Read this page to me"], fill: ["എന്റെ വിവരങ്ങൾ ഫോമിൽ ചേർക്കാം", "Fill the form with my details"],
  listen: ["▶ വീണ്ടും കേൾക്കാം", "▶ Listen again"], stop: ["■ നിർത്തൂ", "■ Stop"],
  start: ["ഇത് പെൻഷൻ സഹായിയിൽ തുടങ്ങാം", "Start this in Pension Sahayi"],
  who: ["ഇതിനായി: ", "Helping: "], demo: ["ഡെമോ", "demo"],
  notlinked: ["ആദ്യം ഈ ബ്രൗസറിൽ പെൻഷൻ സഹായി തുറന്ന് സൈൻ ഇൻ ചെയ്യൂ (അല്ലെങ്കിൽ ഡെമോ തുടങ്ങൂ). എന്നിട്ട് ഇവിടെ തിരിച്ചു വരൂ.",
              "First open Pension Sahayi in this browser and sign in (or start the demo). Then come back here."],
  openApp: ["പെൻഷൻ സഹായി തുറക്കൂ", "Open Pension Sahayi"],
  notportal: ["ഈ സഹായി ഇപ്പോൾ പരിശീലന പോർട്ടലിൽ മാത്രമേ പ്രവർത്തിക്കൂ.", "For now this helper works only on the practice portal."],
  openPortal: ["പരിശീലന പോർട്ടൽ തുറക്കൂ", "Open the practice portal"],
  reading: ["വായിക്കുന്നു…", "Reading the page…"], failed: ["പേജ് വായിക്കാൻ പറ്റിയില്ല. പേജ് വീണ്ടും തുറന്ന് നോക്കൂ.", "Could not read the page. Reload it and try again."],
  nofields: ["ഈ പേജിൽ എനിക്ക് പൂരിപ്പിക്കാവുന്ന ഫീൽഡുകളില്ല.", "There is nothing on this page I can fill from your details."],
  fillIntro: ["ഓരോന്നും നോക്കി 'ചേർക്കൂ' തൊടൂ. സമർപ്പിക്കുന്നത് നിങ്ങൾ തന്നെ.", "Check each one and tap 'Fill'. You press Submit yourself."],
  put: ["ചേർക്കൂ", "Fill"], skip: ["വേണ്ട", "Skip"], filled: ["✓ ചേർത്തു", "✓ Filled"], into: ["ഫീൽഡ്: ", "Field: "],
  fillDone: ["കഴിഞ്ഞു. ഫോം ഒന്നുകൂടി നോക്കി, ശരിയാണെങ്കിൽ നിങ്ങൾ തന്നെ സമർപ്പിക്കൂ.", "Done. Check the form once more, and submit it yourself if it is right."],
  rule: ["ഈ സഹായി ഒന്നും സമർപ്പിക്കില്ല, പാസ്‌വേഡോ OTP-യോ തൊടില്ല. പേജിലെ പേരുകളും നമ്പറുകളും AI-ക്ക് അയയ്ക്കുന്നതിന് മുമ്പ് മറയ്ക്കും.",
         "This helper never submits anything and never touches passwords or OTPs. Names and numbers on the page are hidden before anything goes to the AI."],
};
const $ = (s) => document.querySelector(s);
let lang = "ml", link = null, last = null, audio = null, stopped = false;
const t = (k) => T[k][lang === "ml" ? 0 : 1];
const DEFAULT_ORIGIN = "http://localhost:8000";

const FORCED_TAB = Number(new URLSearchParams(location.search).get("tab")) || 0;      // only for testing the panel opened as a page
async function activeTab() {
  if (FORCED_TAB) return chrome.tabs.get(FORCED_TAB);
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true }); return tab;
}
const origin = () => link?.origin || DEFAULT_ORIGIN;
const onPortal = (tab) => !!tab?.url && /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?\/mock\/portal/.test(tab.url);

async function api(path, body) {
  const r = await fetch(origin() + path, { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + link.token },
    body: JSON.stringify({ session_id: link.sid, ...body }) });
  if (!r.ok) throw Object.assign(new Error(path), { status: r.status });
  return r.json();
}

/* Speaking: the app's own voice (Sarvam or the offline voice); the browser voice if the server has none. */
function stopVoice() { stopped = true; try { audio?.pause(); } catch {} try { speechSynthesis.cancel(); } catch {} }
async function say(text) {
  stopVoice(); stopped = false;
  try {
    const r = await fetch(origin() + "/api/tts", { method: "POST", headers: { "Content-Type": "application/json", ...(link ? { Authorization: "Bearer " + link.token } : {}) },
      body: JSON.stringify({ text, voice: link?.voice || "female", lang }) });
    if (!r.ok) throw new Error("tts");
    for (const c of (await r.json()).clips) {
      if (stopped) return;
      await new Promise((res, rej) => { audio = new Audio("data:audio/wav;base64," + c); audio.onended = res; audio.onerror = rej; audio.play().catch(rej); });
    }
  } catch {
    if (stopped) return;
    const u = new SpeechSynthesisUtterance(text); u.lang = lang === "ml" ? "ml-IN" : "en-IN"; u.rate = 0.85; speechSynthesis.speak(u);
  }
}

function notice(text, btnLabel, url) {
  const n = $("#notice"); n.hidden = !text; n.replaceChildren();
  if (!text) return;
  const p = document.createElement("div"); p.textContent = text; n.append(p);
  if (btnLabel) { const b = document.createElement("button"); b.className = "big"; b.textContent = btnLabel; b.onclick = () => chrome.tabs.create({ url }); n.append(b); }
}
async function refresh() {
  const tab = await activeTab();
  document.documentElement.lang = lang;
  $("#sub").textContent = t("sub"); $("#langBtn").textContent = t("lang");
  $("#readBtn").textContent = t("read"); $("#fillBtn").textContent = t("fill");
  $("#listenBtn").textContent = t("listen"); $("#stopBtn").textContent = t("stop"); $("#startBtn").textContent = t("start");
  $("#rule").textContent = t("rule");
  $("#who").textContent = link ? t("who") + (link.label || t("demo")) : "";
  if (!link) notice(t("notlinked"), t("openApp"), DEFAULT_ORIGIN + "/");
  else if (!onPortal(tab)) notice(t("notportal"), t("openPortal"), origin() + "/mock/portal/index.html?id=MOCK-0451");
  else notice("");
  const ready = !!link && onPortal(tab);
  $("#readBtn").disabled = $("#fillBtn").disabled = !ready;
  if (last) $("#answerText").textContent = lang === "ml" ? last.ml : last.en;
}

async function page(type, extra = {}) { const tab = await activeTab(); return chrome.tabs.sendMessage(tab.id, { type, ...extra }); }

$("#readBtn").onclick = async () => {
  $("#fill").hidden = true; $("#answer").hidden = false; $("#startBtn").hidden = true;
  $("#answerText").textContent = t("reading");
  try {
    const p = await page("read");
    last = await api("/api/page/explain", { page: { url: p.url, title: p.title, text: p.text } });
    $("#answerText").textContent = lang === "ml" ? last.ml : last.en;
    $("#startBtn").hidden = !last.case_type;
    say(lang === "ml" ? last.ml : last.en);
  } catch { last = null; $("#answerText").textContent = t("failed"); }
};
$("#listenBtn").onclick = () => last && say(lang === "ml" ? last.ml : last.en);
$("#stopBtn").onclick = stopVoice;

/* "Start this in Pension Sahayi": the app opens on the matching problem (#start=...), so the person carries on there, by voice. */
$("#startBtn").onclick = async () => {
  const ct = last?.case_type; if (!ct) return;
  const url = origin() + "/#start=" + ct;
  const [appTab] = (await chrome.tabs.query({ url: origin() + "/*" })).filter(x => !/\/mock\//.test(x.url));
  if (appTab) { await chrome.tabs.update(appTab.id, { url, active: true }); chrome.windows.update(appTab.windowId, { focused: true }); }
  else chrome.tabs.create({ url });
};

$("#fillBtn").onclick = async () => {
  $("#answer").hidden = true; const box = $("#fill"); box.hidden = false; box.replaceChildren();
  try {
    const p = await page("read");
    const { fields } = await api("/api/page/fill", { fields: p.fields.filter(f => !f.filled) });
    if (!fields.length) { box.textContent = t("nofields"); say(t("nofields")); return; }
    const intro = document.createElement("p"); intro.className = "rule"; intro.textContent = t("fillIntro"); box.append(intro);
    let left = fields.length;
    const finished = () => { if (--left === 0) say(t("fillDone")); };
    fields.forEach((f, i) => {
      const card = document.createElement("div"); card.className = "field";
      const lab = document.createElement("small"); lab.textContent = t("into") + f.label;
      const val = document.createElement("b"); val.textContent = f.value[lang] || f.value.en;
      const ok = document.createElement("span"); ok.className = "ok"; ok.textContent = t("filled");
      const row = document.createElement("div"); row.className = "row";
      const yes = document.createElement("button"); yes.className = "yes"; yes.textContent = t("put");
      const no = document.createElement("button"); no.className = "skip"; no.textContent = t("skip");
      yes.onclick = async () => { const r = await page("fill", { key: f.key, value: f.value.en || f.value.ml }); if (r?.ok) { card.classList.add("done"); finished(); } };
      no.onclick = () => { card.remove(); finished(); };
      card.onmouseenter = () => page("point", { key: f.key }).catch(() => {});
      row.append(yes, no); card.append(lab, val, ok, row); box.append(card);
      if (i === 0) page("point", { key: f.key }).catch(() => {});
    });
    say(t("fillIntro"));
  } catch { box.textContent = t("failed"); }
};

$("#langBtn").onclick = () => { lang = lang === "ml" ? "en" : "ml"; chrome.storage.local.set({ helperLang: lang }); refresh(); };

chrome.storage.local.get(["link", "helperLang"]).then(s => { link = s.link || null; lang = s.helperLang || link?.lang || "ml"; refresh(); });
chrome.storage.onChanged.addListener(ch => { if (ch.link) { link = ch.link.newValue || null; refresh(); } });
chrome.tabs.onActivated.addListener(refresh);
chrome.tabs.onUpdated.addListener((_id, info) => { if (info.status === "complete" || info.url) refresh(); });
