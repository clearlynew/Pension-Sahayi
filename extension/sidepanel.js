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
  guide: ["എന്നെ ഘട്ടം ഘട്ടമായി സഹായിക്കൂ", "Guide me, step by step"], guiding: ["സഹായിക്കുന്നു", "Guiding you"],
  yes: ["ശരി, ചേർക്കൂ", "Yes, fill it"], no: ["അല്ല, ഞാൻ പറയാം", "No, I will say it"], skip: ["ഒഴിവാക്കൂ", "Skip"],
  right: ["ശരിയാണ്", "That's right"], wrong: ["അല്ല, വീണ്ടും", "No, again"], didit: ["ചെയ്തു, അടുത്തത്", "Done, next"],
  open: ["ശരി, തുറക്കൂ", "Yes, open it"], notnow: ["ഇപ്പോൾ വേണ്ട", "Not now"], next: ["അടുത്തത്", "Next"],
  mic: ["സംസാരിക്കാൻ തൊടൂ", "Tap to speak"], micOn: ["കേൾക്കുന്നു… (നിർത്താൻ തൊടൂ)", "Listening… (tap to stop)"],
  typeHere: ["അല്ലെങ്കിൽ ഇവിടെ ടൈപ്പ് ചെയ്യൂ", "Or type here"], send: ["അയയ്ക്കൂ", "Send"], stopGuide: ["സഹായം നിർത്തൂ", "Stop guiding"],
  notCaught: ["മനസ്സിലായില്ല. ഒന്നുകൂടി പറയൂ, അല്ലെങ്കിൽ ബട്ടൺ തൊടൂ.", "I did not catch that. Say it again, or tap a button."],
  noSecret: ["കോഡോ പാസ്‌വേഡോ എന്നോട് പറയരുത്. അത് നിങ്ങൾ തന്നെ ടൈപ്പ് ചെയ്യൂ.", "Please don't tell me a code or password. Type it yourself."],
  pageDone: ["ഈ പേജിൽ ഞാൻ ചെയ്യേണ്ടത് കഴിഞ്ഞു. ബട്ടൺ അമർത്തിയാൽ അടുത്ത പേജിലും ഞാൻ സഹായിക്കാം.", "That is all on this page. Press the button, and I will guide you on the next page too."],
  micBlocked: ["മൈക്രോഫോൺ അനുവദിച്ചിട്ടില്ല. ഒരിക്കൽ അനുവദിക്കൂ; അതുവരെ ബട്ടണുകൾ ഉപയോഗിക്കാം.", "The microphone is not allowed yet. Allow it once; until then, use the buttons."],
  allowMic: ["മൈക്രോഫോൺ അനുവദിക്കൂ", "Allow the microphone"], filledIt: ["ചേർത്തു.", "Filled."], skipped: ["ഒഴിവാക്കി.", "Skipped."],
  stepOf: ["ഘട്ടം", "Step"],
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
    const u = new SpeechSynthesisUtterance(text); u.lang = lang === "ml" ? "ml-IN" : "en-IN"; u.rate = 0.85;
    await new Promise(res => { u.onend = u.onerror = res; speechSynthesis.speak(u); setTimeout(res, 400 + text.length * 90); });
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
  $("#guideBtn").textContent = t("guide"); $("#gStop").textContent = t("stopGuide"); $("#gType").placeholder = t("typeHere");
  $("#gTypeBtn").textContent = t("send"); $("#gStart").textContent = t("start"); micLabel();
  $("#who").textContent = link ? t("who") + (link.label || t("demo")) : "";
  if (!link) notice(t("notlinked"), t("openApp"), DEFAULT_ORIGIN + "/");
  else if (!onPortal(tab)) notice(t("notportal"), t("openPortal"), origin() + "/mock/portal/index.html?id=MOCK-0451");
  else notice("");
  const ready = !!link && onPortal(tab);
  $("#readBtn").disabled = $("#fillBtn").disabled = $("#guideBtn").disabled = !ready;
  if (!ready && G.on) stopGuide();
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
$("#startBtn").onclick = () => openInApp(last?.case_type);
async function openInApp(ct) {
  if (!ct) return;
  const url = origin() + "/#start=" + ct;
  const [appTab] = (await chrome.tabs.query({ url: origin() + "/*" })).filter(x => !/\/mock\//.test(x.url));
  if (appTab) { await chrome.tabs.update(appTab.id, { url, active: true }); chrome.windows.update(appTab.windowId, { focused: true }); }
  else chrome.tabs.create({ url });
}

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

/* ------------------------------------------------------------ "Guide me": one small step at a time, by voice or by tapping
   The server turns the page into steps (/api/page/guide): offer a saved detail, ask for a value, point at something only the person may do,
   or offer to open the next page. Every value is said or shown before it is filled, and only filled after a yes. After each question the
   helper listens; what was said is read by the server (/api/page/heard): yes, no, skip, or the value, which is read back first. */
const G = { on: false, gen: 0, tasks: [], cur: null, mode: "", value: null, misses: 0, n: 0, total: 0 };
let rec = null, micBlocked = false;
function micLabel() { const on = !!rec; $("#gMic").classList.toggle("on", on); $("#gMicText").textContent = t(on ? "micOn" : "mic"); }
const L2 = (o) => (o ? (lang === "ml" ? o.ml : o.en) || o.en || "" : "");

async function startGuide() {
  G.on = true; $("#guide").hidden = false; $("#guideBtn").hidden = true; $("#otherActions").hidden = true; $("#answer").hidden = $("#fill").hidden = true;
  await guidePage();
}
function stopGuide() {
  G.on = false; G.gen++; stopListening(); stopVoice(); page("point", { key: null }).catch(() => {});
  $("#guide").hidden = true; $("#guideBtn").hidden = false; $("#otherActions").hidden = false;
}
async function guidePage() {
  const gen = ++G.gen; stopListening(); stopVoice();
  let p, g;
  try { p = await page("read"); g = await api("/api/page/guide", { page: p }); } catch { return show(t("failed")); }
  if (gen !== G.gen) return;
  G.tasks = g.tasks || []; G.step = p.step; G.total = G.tasks.length; G.n = 0; G.cur = null;
  if (g.intro) { show(L2(g.intro)); await say(L2(g.intro)); if (gen !== G.gen) return; }
  nextTask(gen);
}
function show(text, buttons = [], value = null) {
  $("#gText").textContent = text;
  $("#gStep").textContent = G.cur && G.total > 1 ? `${t("stepOf")} ${Math.min(G.n, G.total)} / ${G.total}` : t("guiding");
  $("#gValue").hidden = !value;
  if (value) { $("#gLabel").textContent = value.label; $("#gVal").textContent = value.text; }
  $("#gBtns").replaceChildren(...buttons.map(([label, fn, cls]) => { const b = document.createElement("button"); b.type = "button"; b.className = cls || "yes"; b.textContent = label; b.onclick = fn; return b; }));
}
async function nextTask(gen) {
  if (gen !== G.gen) return;
  const task = G.tasks.shift(); G.cur = task || null; G.mode = ""; G.value = null; G.misses = 0; G.n++;
  $("#gStart").hidden = true;
  if (!task) { page("point", { key: null }).catch(() => {}); show(t("pageDone")); return; }
  if (task.key) page("point", { key: task.key }).catch(() => {});
  const text = L2(task.say);
  if (task.kind === "info") {
    show(text); $("#gStart").hidden = !task.case_type; G.startCase = task.case_type;
    await say(text); if (gen === G.gen && !G.tasks.length) return;
    return nextTask(gen);
  }
  if (task.kind === "press") { show(text); await say(text); return; }        // the last step of a page: the person presses it; the next page is guided
  if (task.kind === "offer") show(text, [[t("yes"), () => answer("yes")], [t("no"), () => answer("no"), "skip"], [t("skip"), () => answer("skip"), "skip"]], { label: L2(task.name) || task.label, text: L2(task.value) });
  else if (task.kind === "speak") show(text, [[t("skip"), () => answer("skip"), "skip"]]);
  else if (task.kind === "self") show(text, [[t("didit"), () => answer("yes")]]);
  else if (task.kind === "link") show(text, [[t("open"), () => answer("yes")], [t("notnow"), () => answer("no"), "skip"]]);
  else if (task.kind === "start") show(text, [[t("open"), () => answer("yes")], [t("notnow"), () => answer("no"), "skip"]]);
  await say(text);
  if (gen === G.gen) listenFor(gen);
}
/* What a spoken or typed reply means right now. */
async function heardText(text, gen) {
  if (gen !== G.gen || !G.cur || !text) return;
  const task = G.cur;
  const asked = G.mode === "value" ? { ...task, kind: "speak" } : G.mode === "confirm" ? { kind: "confirm" } : task;
  let r; try { r = await api("/api/page/heard", { task: asked, text }); } catch { return; }
  if (gen !== G.gen) return;
  if (r.secret) { show(t("noSecret"), [[t("didit"), () => answer("yes")]]); await say(t("noSecret")); return listenFor(gen); }
  if (r.value != null) {
    G.mode = "confirm"; G.value = r.value;
    show(L2(r.say), [[t("right"), () => answer("yes")], [t("wrong"), () => answer("no"), "skip"]], { label: L2(task.name) || task.label, text: r.value });
    await say(L2(r.say)); if (gen === G.gen) listenFor(gen); return;
  }
  if (r.answer) return answer(r.answer);
  const again = L2(r.retry) || t("notCaught");
  $("#gText").textContent = again; await say(again);
  if (gen === G.gen && ++G.misses < 2) listenFor(gen);
}
async function answer(a) {
  const gen = G.gen, task = G.cur; if (!task) return;
  stopListening();
  const fillWith = async (v) => {
    const r = await page("fill", { key: task.key, value: v }).catch(() => null);
    if (r?.ok) await say(t("filledIt"));
    return nextTask(gen);
  };
  if (G.mode === "confirm") {
    if (a === "yes") return fillWith(G.value);
    G.mode = "value"; const ask = L2(task.ask) || L2(task.say);
    show(ask, [[t("skip"), () => answer("skip"), "skip"]]); await say(ask); if (gen === G.gen) listenFor(gen); return;
  }
  if (a === "skip") { await say(t("skipped")); return nextTask(gen); }
  if (task.kind === "offer") {
    if (a === "yes") return fillWith(task.value.en || task.value.ml);
    G.mode = "value"; const ask = L2(task.ask);
    show(ask, [[t("skip"), () => answer("skip"), "skip"]]); await say(ask); if (gen === G.gen) listenFor(gen); return;
  }
  if (task.kind === "link") {
    if (a === "yes") { const r = await page("open", { key: task.key }).catch(() => null); if (r?.ok) return; }   // the new page is guided when it loads
    return nextTask(gen);
  }
  if (task.kind === "start") { if (a === "yes") openInApp(task.case_type); return nextTask(gen); }
  if (task.kind === "self") return a === "no" ? listenFor(gen) : nextTask(gen);
}

/* Listening: in this panel, after each question. Stops by itself after a short silence, or after 8 seconds. */
function stopListening() { if (rec) { try { rec.abort(); } catch {} rec = null; micLabel(); } }
async function listenFor(gen) {
  if (gen !== G.gen || micBlocked || !link) return;
  stopListening();
  let heardSpeech = false, quietSince = 0, done;
  const finished = new Promise(r => { done = r; });
  try {
    rec = await SarvamSTT.start({ base: origin(), sessionId: link.sid, token: link.token, lang, onLevel: (lv) => {
      const now = performance.now();
      if (lv > 0.03) { heardSpeech = true; quietSince = 0; } else if (heardSpeech && !quietSince) quietSince = now;
      if (heardSpeech && quietSince && now - quietSince > 1100) done();
    } });
  } catch (e) {
    rec = null; micLabel();
    if (e?.name === "NotAllowedError" || e?.name === "SecurityError") { micBlocked = true; notice(t("micBlocked"), t("allowMic"), chrome.runtime.getURL("mic.html")); }
    return;
  }
  micLabel();
  const me = rec, cap = setTimeout(done, 8000);
  await finished; clearTimeout(cap);
  if (rec !== me) return;                                   // stopped or restarted meanwhile
  rec = null; micLabel();
  if (!heardSpeech) { me.abort(); return; }
  const text = await me.stop();
  if (text) heardText(text, gen);
}
$("#gMic").onclick = () => { if (rec) { const me = rec; rec = null; micLabel(); me.stop().then(tx => tx && heardText(tx, G.gen)); } else listenFor(G.gen); };
$("#gTypeForm").onsubmit = (e) => { e.preventDefault(); const v = $("#gType").value.trim(); $("#gType").value = ""; if (v) heardText(v, G.gen); };
$("#guideBtn").onclick = startGuide;
$("#gStop").onclick = stopGuide;
$("#gStart").onclick = () => openInApp(G.startCase);
chrome.runtime.onMessage.addListener((msg) => {
  if (msg.type === "pageChanged" && G.on && (!G.cur || G.cur.kind === "press" || G.cur.kind === "info" || msg.step !== G.step)) guidePage();
  if (msg.type === "micAllowed") { micBlocked = false; notice(""); refresh(); }
});

$("#langBtn").onclick = () => { lang = lang === "ml" ? "en" : "ml"; chrome.storage.local.set({ helperLang: lang }); refresh(); };

chrome.storage.local.get(["link", "helperLang"]).then(s => { link = s.link || null; lang = s.helperLang || link?.lang || "ml"; refresh(); });
chrome.storage.onChanged.addListener(ch => { if (ch.link) { link = ch.link.newValue || null; refresh(); } });
chrome.tabs.onActivated.addListener(refresh);
chrome.tabs.onUpdated.addListener(async (id, info) => {
  if (info.status !== "complete" && !info.url) return;
  await refresh();
  if (info.status === "complete" && G.on) { const tab = await activeTab(); if (tab?.id === id && onPortal(tab)) guidePage(); }
});
