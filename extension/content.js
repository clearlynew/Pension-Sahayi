/* Runs on localhost pages only.
   - Everywhere on the app's site: remembers who is signed in to Pension Sahayi (its session and sign-in token), so the helper can use their
     saved details. The practice portal is served by the same site, so this also works when the person opens the portal first.
   - On the Mock Pension Portal: hands the helper the page (its step, text, form fields, buttons, links and tables), fills ONE field when the
     helper asks (after the person said yes), and opens a link the person said yes to.
     It never presses a button, never submits, and never touches passwords, codes, files, check boxes or declarations. */
const onPortal = location.pathname.startsWith("/mock/portal");

let last = "";
const share = () => {
  try {
    const token = localStorage.getItem("token"), sid = localStorage.getItem("sid"), lang = localStorage.getItem("lang") || "ml";
    const voice = localStorage.getItem("voice") || "female";
    const key = [token, sid, lang, voice].join("|");
    if (key === last) return; last = key;
    if (token && sid) chrome.storage.local.set({ link: { origin: location.origin, token, sid, lang, voice, at: Date.now() } });
    else if (!onPortal) chrome.storage.local.set({ link: null });             // signed out in the app
  } catch {}
};
share(); setInterval(share, 2000);

function labelOf(el) {
  if (el.id) { const l = document.querySelector(`label[for="${CSS.escape(el.id)}"]`); if (l) return l.innerText.trim(); }
  const wrap = el.closest("label"); if (wrap) return wrap.innerText.trim();
  return (el.getAttribute("aria-label") || el.placeholder || el.name || "").trim();
}
function keyOf(el) { return el.id ? "#" + CSS.escape(el.id) : el.name ? `[name="${CSS.escape(el.name)}"]` : ""; }
const seen = (el) => el.offsetParent !== null || el.type === "file";
function readPage() {
  const main = document.querySelector("main") || document.body;
  const fields = [...main.querySelectorAll("input, select, textarea")]
    .filter(el => seen(el) && keyOf(el))
    .map(el => ({ key: keyOf(el), label: labelOf(el), type: el.tagName === "INPUT" ? (el.type || "text") : el.tagName.toLowerCase(),
                  filled: el.type === "file" ? el.files.length > 0 : !!el.value, checked: !!el.checked,
                  options: el.tagName === "SELECT" ? [...el.options].map(o => o.text) : undefined }));
  const buttons = [...main.querySelectorAll("button, input[type=submit]")].filter(b => seen(b) && keyOf(b))
    .map(b => ({ key: keyOf(b), text: (b.innerText || b.value || "").trim() }));
  const links = [...main.querySelectorAll("a[href]")].filter(a => seen(a) && keyOf(a))
    .map(a => ({ key: keyOf(a), text: a.innerText.trim(), href: a.getAttribute("href") }));
  const rows = [...main.querySelectorAll("table tr")].map(tr => [tr.querySelector("th")?.innerText.trim(), tr.querySelector("td")?.innerText.trim()])
    .filter(r => r[0] && r[1]);
  return { url: location.href, title: document.title, step: document.body.dataset.step || "", text: main.innerText.slice(0, 6000), fields, buttons, links, rows };
}
function fillOne(key, value) {
  const el = document.querySelector(key);
  if (!el || el.disabled || el.readOnly || /^(password|hidden|checkbox|radio|submit|button|file)$/i.test(el.type || "")) return false;
  if (/otp|one.time|code|password|captcha/i.test(el.name + " " + el.id + " " + el.autocomplete)) return false;
  if (el.tagName === "SELECT") {
    const v = String(value).toLowerCase();
    const opt = [...el.options].find(o => o.text.toLowerCase() === v || o.value.toLowerCase() === v)
             || [...el.options].find(o => o.value && (o.text.toLowerCase().includes(v) || v.includes(o.text.toLowerCase())));
    if (!opt) return false;
    el.value = opt.value;
  } else el.value = value;
  el.dispatchEvent(new Event("input", { bubbles: true })); el.dispatchEvent(new Event("change", { bubbles: true }));
  el.removeAttribute("aria-invalid");
  el.scrollIntoView({ block: "center", behavior: "smooth" });
  el.style.outline = "3px solid #1f6b45"; el.style.outlineOffset = "2px";
  return true;
}
function point(key) {
  document.querySelectorAll("[data-ps-point]").forEach(e => { e.style.boxShadow = ""; delete e.dataset.psPoint; });
  const el = key && document.querySelector(key); if (!el) return;
  el.dataset.psPoint = "1"; el.style.boxShadow = "0 0 0 4px #f2b84b"; el.scrollIntoView({ block: "center", behavior: "smooth" });
}
/* Open a link the person said yes to. Only a plain link to this same site: never a button, never a form. */
function openLink(key) {
  const a = document.querySelector(key);
  if (!a || a.tagName !== "A") return false;
  const u = new URL(a.getAttribute("href"), location.href);
  if (u.origin !== location.origin) return false;
  location.href = u.href; return true;
}

/* Tell the helper when the page changes by itself (a status appears, an error list shows), so it can guide the new state. */
if (onPortal) {
  let timer = 0;
  new MutationObserver(() => { clearTimeout(timer); timer = setTimeout(() => chrome.runtime.sendMessage({ type: "pageChanged", step: document.body.dataset.step || "" }).catch(() => {}), 500); })
    .observe(document.querySelector("main") || document.body, { childList: true, subtree: true });
}

chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  if (!onPortal) return;
  if (msg.type === "read") reply(readPage());
  else if (msg.type === "fill") reply({ ok: fillOne(msg.key, msg.value) });
  else if (msg.type === "point") { point(msg.key); reply({ ok: true }); }
  else if (msg.type === "open") reply({ ok: openLink(msg.key) });
});
