/* Mock Pension Portal: three invented records, a status page and a practice form. Nothing is sent anywhere. */
const RECORDS = {
  "MOCK-0451": { name: "Mary Joseph", scheme: "Fisheries pension", lb: "Kodungallur Municipality", aadhaar: "XXXX XXXX 4521",
    status: ["bad", "Suspended"], last: "September 2026 (₹2,000)",
    reason: "Name as per Aadhaar does not match the name in the bank account. Payment is on hold until a name correction is approved." },
  "MOCK-0782": { name: "Kunjamma Varghese", scheme: "Old age pension", lb: "Thrissur Corporation", aadhaar: "XXXX XXXX 7810",
    status: ["warn", "Mustering pending"], last: "November 2026 (₹2,000)",
    reason: "Annual mustering not done. Complete mustering at an Akshaya centre, or ask for a home visit if bedridden." },
  "MOCK-0933": { name: "Lakshmi Devi", scheme: "Widow pension", lb: "Kozhikode Corporation", aadhaar: "XXXX XXXX 9330",
    status: ["ok", "Active"], last: "10 December 2026 (₹2,000 credited)", reason: "No action needed." },
};
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
function show(id) {
  const r = RECORDS[id.trim().toUpperCase()];
  $("#result").innerHTML = r ? `<div class="card"><h2>Pension details</h2><table>
    <tr><th>Pension ID</th><td>${esc(id.trim().toUpperCase())}</td></tr><tr><th>Pensioner</th><td>${esc(r.name)}</td></tr>
    <tr><th>Scheme</th><td>${esc(r.scheme)}</td></tr><tr><th>Local body</th><td>${esc(r.lb)}</td></tr><tr><th>Aadhaar</th><td>${esc(r.aadhaar)}</td></tr>
    <tr><th>Status</th><td><span class="status ${r.status[0]}">${esc(r.status[1])}</span></td></tr>
    <tr><th>Reason</th><td>${esc(r.reason)}</td></tr><tr><th>Last payment</th><td>${esc(r.last)}</td></tr></table></div>`
    : `<div class="card"><b>No record found for that pension ID.</b> <span class="note">Try MOCK-0451, MOCK-0782 or MOCK-0933.</span></div>`;
}
const lookup = $("#lookup");
if (lookup) {
  lookup.addEventListener("submit", e => { e.preventDefault(); show($("#pid").value); history.replaceState(null, "", "?id=" + encodeURIComponent($("#pid").value.trim())); });
  const q = new URLSearchParams(location.search).get("id"); if (q) { $("#pid").value = q; show(q); }
}
const form = $("#correction");
if (form) form.addEventListener("submit", e => {
  e.preventDefault();
  $("#result").innerHTML = `<div class="card done"><b>Practice request recorded (simulated).</b> Nothing was sent. Reference: MOCK-REQ-${Math.floor(1000 + Math.random() * 9000)}</div>`;
});
