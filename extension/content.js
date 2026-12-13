/* Runs on localhost pages only.
   - On the Pension Sahayi app: remembers who is signed in there (its session and sign-in token), so the helper can use their saved details.
   - On the Mock Pension Portal: hands the helper the page's text and form fields, and fills ONE field when the helper asks (after the
     person said yes). It never clicks a button, never submits, and never touches passwords, codes, check boxes or declarations. */
const onPortal = location.pathname.startsWith("/mock/portal");

if (!onPortal) {
  let last = "";
  const share = () => {
    try {
      const token = localStorage.getItem("token"), sid = localStorage.getItem("sid"), lang = localStorage.getItem("lang") || "ml";
      const voice = localStorage.getItem("voice") || "female";
      const key = [token, sid, lang, voice].join("|");
      if (key === last) return; last = key;
      chrome.storage.local.set({ link: token && sid ? { origin: location.origin, token, sid, lang, voice, at: Date.now() } : null });
    } catch {}
  };
  share(); setInterval(share, 2000);
}

function labelOf(el) {
  if (el.id) { const l = document.querySelector(`label[for="${CSS.escape(el.id)}"]`); if (l) return l.innerText.trim(); }
  const wrap = el.closest("label"); if (wrap) return wrap.innerText.trim();
  return (el.getAttribute("aria-label") || el.placeholder || el.name || "").trim();
}
function keyOf(el) { return el.id ? "#" + CSS.escape(el.id) : el.name ? `[name="${CSS.escape(el.name)}"]` : ""; }
function readPage() {
  const main = document.querySelector("main") || document.body;
  const fields = [...main.querySelectorAll("input, select, textarea")]
    .filter(el => el.offsetParent !== null && keyOf(el))
    .map(el => ({ key: keyOf(el), label: labelOf(el), type: el.tagName === "INPUT" ? (el.type || "text") : el.tagName.toLowerCase(), filled: !!el.value }));
  return { url: location.href, title: document.title, text: main.innerText.slice(0, 6000), fields };
}
function fillOne(key, value) {
  const el = document.querySelector(key);
  if (!el || el.disabled || el.readOnly || /^(password|hidden|checkbox|radio|submit|button|file)$/i.test(el.type || "")) return false;
  if (el.tagName === "SELECT") {
    const v = String(value).toLowerCase();
    const opt = [...el.options].find(o => o.text.toLowerCase() === v || o.value.toLowerCase() === v)
             || [...el.options].find(o => o.value && (o.text.toLowerCase().includes(v) || v.includes(o.text.toLowerCase())));
    if (!opt) return false;
    el.value = opt.value;
  } else el.value = value;
  el.dispatchEvent(new Event("input", { bubbles: true })); el.dispatchEvent(new Event("change", { bubbles: true }));
  el.scrollIntoView({ block: "center", behavior: "smooth" });
  el.style.outline = "3px solid #1f6b45"; el.style.outlineOffset = "2px";
  return true;
}
function point(key) {
  document.querySelectorAll("[data-ps-point]").forEach(e => { e.style.boxShadow = ""; delete e.dataset.psPoint; });
  const el = key && document.querySelector(key); if (!el) return;
  el.dataset.psPoint = "1"; el.style.boxShadow = "0 0 0 4px #f2b84b"; el.scrollIntoView({ block: "center", behavior: "smooth" });
}

chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  if (!onPortal) return;
  if (msg.type === "read") reply(readPage());
  else if (msg.type === "fill") reply({ ok: fillOne(msg.key, msg.value) });
  else if (msg.type === "point") { point(msg.key); reply({ ok: true }); }
});
