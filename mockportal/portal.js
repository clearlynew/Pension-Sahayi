/* Mock Pension Portal: three invented records and one practice journey (status -> name correction form -> check -> code -> received).
   It keeps its practice data in this browser only (sessionStorage for the form, localStorage for sent requests). Nothing is sent anywhere. */
const RECORDS = {
  "MOCK-0451": { name: "Mary Joseph", scheme: "Fisheries pension", lb: "Kodungallur Municipality", aadhaar: "XXXX XXXX 4521",
    status: ["bad", "Suspended"], last: "September 2026 (₹2,000)", fix: "correction",
    reason: "Name as per Aadhaar does not match the name in the bank account. Payment is on hold until a name correction is approved." },
  "MOCK-0782": { name: "Kunjamma Varghese", scheme: "Old age pension", lb: "Thrissur Corporation", aadhaar: "XXXX XXXX 7810",
    status: ["warn", "Mustering pending"], last: "November 2026 (₹2,000)",
    reason: "Annual mustering not done. Complete mustering at an Akshaya centre, or ask for a home visit if bedridden." },
  "MOCK-0933": { name: "Lakshmi Devi", scheme: "Widow pension", lb: "Kozhikode Corporation", aadhaar: "XXXX XXXX 9330",
    status: ["ok", "Active"], last: "10 December 2026 (₹2,000 credited)", reason: "No action needed." },
};
const PRACTICE_CODE = "246810";
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const q = (k) => new URLSearchParams(location.search).get(k);
const store = {
  draft: () => { try { return JSON.parse(sessionStorage.getItem("mp_draft") || "null"); } catch { return null; } },
  setDraft: (d) => sessionStorage.setItem("mp_draft", JSON.stringify(d)),
  requests: () => { try { return JSON.parse(localStorage.getItem("mp_requests") || "{}"); } catch { return {}; } },
  addRequest: (id, r) => { const all = store.requests(); all[id] = r; localStorage.setItem("mp_requests", JSON.stringify(all)); },
};
const rows = (pairs) => pairs.map(([k, v]) => `<tr><th>${esc(k)}</th><td>${v}</td></tr>`).join("");
const today = () => new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" });
const FIELDS = [["applicant_name", "Pensioner's full name"], ["aadhaar_name", "Name as on Aadhaar"], ["bank_name", "Name as on bank passbook"],
  ["pension_scheme", "Type of pension"], ["local_body", "Local body"], ["pension_id", "Pension ID"], ["mobile", "Mobile number"], ["reason", "Reason for correction"]];
function errors(list) {
  const box = $("#errors"); if (!box) return;
  box.hidden = !list.length;
  box.innerHTML = list.length ? "<b>Please correct these:</b><ul>" + list.map(e => `<li>${esc(e)}</li>`).join("") + "</ul>" : "";
  if (list.length) box.scrollIntoView({ block: "center", behavior: "smooth" });
}

/* ---- status */
function show(raw) {
  const id = String(raw || "").trim().toUpperCase(), r = RECORDS[id];
  if (!r) {
    document.body.dataset.step = "status";
    $("#result").innerHTML = `<div class="card"><b>No record found for that pension ID.</b> <span class="note">Try MOCK-0451, MOCK-0782 or MOCK-0933.</span></div>`;
    return;
  }
  const req = store.requests()[id];
  const status = req ? `<span class="status warn">Correction under review</span>` : `<span class="status ${r.status[0]}">${esc(r.status[1])}</span>`;
  const reason = req ? `Name correction request ${esc(req.ref)} was submitted on ${esc(req.date)} and is under review. Payment restarts once it is approved.` : esc(r.reason);
  const extra = req ? [["Request", esc(req.ref)]] : [];
  const cta = !req && r.fix === "correction"
    ? `<div class="next"><b>What to do:</b> ask for a name correction. <a id="correctionLink" class="btn" href="/mock/portal/correction.html?id=${encodeURIComponent(id)}">Request name correction</a></div>` : "";
  $("#result").innerHTML = `<div class="card"><h2>Pension details</h2><table>${rows([["Pension ID", esc(id)], ["Pensioner", esc(r.name)],
    ["Scheme", esc(r.scheme)], ["Local body", esc(r.lb)], ["Aadhaar", esc(r.aadhaar)], ["Status", status], ["Reason", reason], ...extra,
    ["Last payment", esc(r.last)]])}</table>${cta}</div>`;
  document.body.dataset.step = "result";
}
const lookup = $("#lookup");
if (lookup) {
  lookup.addEventListener("submit", e => { e.preventDefault(); show($("#pid").value); history.replaceState(null, "", "?id=" + encodeURIComponent($("#pid").value.trim())); });
  if (q("id")) { $("#pid").value = q("id"); show(q("id")); }
}

/* ---- 1. the form */
const form = $("#correction");
if (form) {
  const d = store.draft();
  if (d && q("edit")) for (const [k] of FIELDS) { const el = form.elements[k]; if (el && d[k]) el.value = d[k]; }
  else if (q("id")) form.elements.pension_id.value = q("id").toUpperCase();
  form.addEventListener("submit", e => {
    e.preventDefault();
    const v = Object.fromEntries(FIELDS.map(([k]) => [k, String(form.elements[k].value || "").trim()]));
    const bad = FIELDS.filter(([k]) => !v[k]).map(([, l]) => l + " is empty.");
    if (v.mobile && !/^[6-9]\d{9}$/.test(v.mobile.replace(/\D/g, ""))) bad.push("Mobile number must have 10 digits.");
    if (v.pension_id && !RECORDS[v.pension_id.toUpperCase()]) bad.push("No pension found with that Pension ID.");
    if (!form.elements.declaration.checked) bad.push("Tick the declaration.");
    form.querySelectorAll("[aria-invalid]").forEach(x => x.removeAttribute("aria-invalid"));
    FIELDS.forEach(([k]) => { if (!v[k]) form.elements[k].setAttribute("aria-invalid", "true"); });
    errors(bad);
    if (bad.length) return;
    v.mobile = v.mobile.replace(/\D/g, ""); v.pension_id = v.pension_id.toUpperCase();
    v.attached = form.elements.aadhaar_copy.files.length ? form.elements.aadhaar_copy.files[0].name : "";
    store.setDraft(v);
    location.href = "/mock/portal/review.html";
  });
}

/* ---- 2. check */
const review = $("#reviewTable");
if (review) {
  const d = store.draft();
  if (!d) location.replace("/mock/portal/correction.html");
  else {
    review.innerHTML = rows([...FIELDS.map(([k, l]) => [l, esc(d[k])]), ["Copy of Aadhaar", d.attached ? esc(d.attached) : "Not attached"]]);
    $("#confirmBtn").onclick = () => { location.href = "/mock/portal/otp.html"; };
  }
}

/* ---- 3. the code */
const otpForm = $("#otpForm");
if (otpForm) {
  const d = store.draft();
  if (!d) location.replace("/mock/portal/correction.html");
  else $("#mobEnd").textContent = d.mobile.slice(-2);
  otpForm.addEventListener("submit", e => {
    e.preventDefault();
    if ($("#otp").value.replace(/\D/g, "") !== PRACTICE_CODE) { $("#otp").setAttribute("aria-invalid", "true"); return errors(["That code is not right. Check the SMS and type it again."]); }
    const ref = "MOCK-REQ-" + Math.floor(1000 + Math.random() * 9000);
    store.addRequest(d.pension_id, { ref, date: today() });
    sessionStorage.removeItem("mp_draft");
    location.href = "/mock/portal/done.html?ref=" + encodeURIComponent(ref) + "&id=" + encodeURIComponent(d.pension_id);
  });
}

/* ---- 4. received */
const done = $("#doneTable");
if (done) {
  const id = (q("id") || "").toUpperCase(), req = store.requests()[id];
  done.innerHTML = rows([["Reference", esc(q("ref") || req?.ref || "")], ["Pension ID", esc(id)], ["Submitted on", esc(req?.date || today())],
    ["Status", `<span class="status warn">Under review</span>`]]);
  $("#trackLink").href = "/mock/portal/index.html?id=" + encodeURIComponent(id);
  $("#printBtn").onclick = () => print();
}

$("#resetPractice")?.addEventListener("click", e => {
  e.preventDefault(); localStorage.removeItem("mp_requests"); sessionStorage.removeItem("mp_draft"); location.href = "/mock/portal/index.html";
});
