"""The browser helper: the page explanation, the masking before the AI model, the form-field matching, who may call it, the local-only mock
portal, and the extension's own limits (localhost only, never submits)."""
import json
import os
import re
import tempfile
from pathlib import Path

os.environ.setdefault("PS_DB", os.path.join(tempfile.mkdtemp(), "t.db"))
os.environ["RL_SIGNUP"] = "0"; os.environ["RL_TURN"] = "0"

from fastapi.testclient import TestClient  # noqa: E402

from backend import llm, pageread  # noqa: E402
from backend.main import app  # noqa: E402

client = TestClient(app)
ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "extension"

MARY_PAGE = ("Pension details Pension ID MOCK-0451 Pensioner Mary Joseph Scheme Fisheries pension Local body Kodungallur Municipality "
             "Aadhaar XXXX XXXX 4521 Status Suspended Reason Name as per Aadhaar does not match the name in the bank account.")
FORM = [{"key": "#f_name", "label": "Pensioner's full name"}, {"key": "#f_aadhaar", "label": "Name as on Aadhaar"},
        {"key": "#f_bank", "label": "Name as on bank passbook"}, {"key": "#f_scheme", "label": "Type of pension", "type": "select"},
        {"key": "#f_lb", "label": "Local body (panchayat / municipality / corporation)"}, {"key": "#f_pid", "label": "Pension ID"},
        {"key": "#f_mobile", "label": "Mobile number"}, {"key": "#pw", "label": "Password", "type": "password"},
        {"key": "#otp", "label": "Enter the OTP"}, {"key": "[name=\"declaration\"]", "label": "I declare that the details are true", "type": "checkbox"}]


def demo(who="mary"):
    d = client.post("/api/auth/demo", json={"who": who}).json()
    return d["token"], d["session_id"]


def post(path, tok, sid, **body):
    return client.post(path, json={"session_id": sid, **body}, headers={"Authorization": "Bearer " + tok})


def test_each_mock_portal_status_is_read_by_the_rules_with_no_model(monkeypatch):
    monkeypatch.setattr(llm, "provider", lambda: None)
    tok, sid = demo()
    cases = {MARY_PAGE: "pension_stopped",
             "Status Mustering pending Reason Annual mustering not done.": "mustering_due",
             "Status Active Last payment 10 December 2026 (₹2,000 credited) Reason No action needed.": None}
    for text, want in cases.items():
        r = post("/api/page/explain", tok, sid, page={"text": text}).json()
        assert r["case_type"] == want and r["source"] == "rules" and r["ml"] and r["en"], (text, r)
    assert "name" in post("/api/page/explain", tok, sid, page={"text": MARY_PAGE}).json()["en"].lower()


def test_an_unknown_page_goes_to_the_model_masked_and_without_a_model_says_so(monkeypatch):
    tok, sid = demo()
    seen = {}

    def fake(text):
        seen["text"] = text
        return {"en": "The page asks for a life certificate.", "ml": "ലൈഫ് സർട്ടിഫിക്കറ്റ് ചോദിക്കുന്നു.", "case_type": "document_due"}
    monkeypatch.setattr(llm, "explain_page", fake)
    page = "Dear Mary Joseph of Kodungallur, phone 9847012345, ID MOCK-0451: please upload your life certificate."
    r = post("/api/page/explain", tok, sid, page={"text": page}).json()
    assert r["source"] == "model" and r["case_type"] == "document_due"
    sent = seen["text"]
    for secret in ("Mary", "Joseph", "Kodungallur", "9847012345", "0451"):
        assert secret not in sent, (secret, sent)
    assert not re.search(r"\d", sent)
    monkeypatch.setattr(llm, "explain_page", lambda text: None)
    r = post("/api/page/explain", tok, sid, page={"text": page}).json()
    assert r["source"] == "none" and r["case_type"] is None


def test_the_model_answer_is_checked_before_it_is_used(monkeypatch):
    monkeypatch.setattr(llm, "provider", lambda: "anthropic")
    monkeypatch.setattr(llm, "_ask_json", lambda prov, text, system=None: {"en": "ok", "ml": "ശരി", "case_type": "launch_rocket"})
    assert llm.explain_page("some page")["case_type"] is None
    monkeypatch.setattr(llm, "_ask_json", lambda prov, text, system=None: {"en": "", "ml": "x"})
    assert llm.explain_page("some page") is None


def test_the_form_gets_saved_details_but_never_passwords_codes_or_declarations():
    tok, sid = demo()
    got = {f["key"]: f for f in post("/api/page/fill", tok, sid, fields=FORM).json()["fields"]}
    assert got["#f_aadhaar"]["value"]["en"] == "Mary Joseph" and got["#f_bank"]["value"]["en"] == "Mary Joseph"
    assert got["#f_scheme"]["value"]["en"] == "Fisheries pension" and "Kodungallur" in got["#f_lb"]["value"]["en"]
    assert got["#f_name"]["field"] == "name"
    for never in ("#pw", "#otp", '[name="declaration"]', "#f_pid", "#f_mobile"):
        assert never not in got, never
    assert len({f["field"] for f in got.values()}) == len(got)          # one saved detail fills one field


def test_only_the_signed_in_owner_may_use_the_helper_for_a_session():
    tok, sid = demo()
    other, _ = demo("lakshmi")
    assert post("/api/page/explain", other, sid, page={"text": MARY_PAGE}).status_code == 404
    assert post("/api/page/fill", other, sid, fields=FORM).status_code == 404
    assert client.post("/api/page/fill", json={"session_id": sid, "fields": FORM}).status_code in (401, 404)


def test_the_mock_portal_says_it_is_simulated_may_be_framed_only_by_this_site_and_can_be_limited_or_off(monkeypatch):
    local = TestClient(app, base_url="http://localhost")
    page = client.get("/mock/portal/")
    assert page.status_code == 200 and "SIMULATED" in page.text and "Not a government website" in page.text
    assert page.headers["x-frame-options"] == "SAMEORIGIN" and "frame-ancestors 'self'" in page.headers["content-security-policy"]
    assert client.get("/").headers["x-frame-options"] == "DENY"                      # the app itself is never framed
    assert client.get("/mock/portal/correction.html").status_code == 200 and client.get("/mock/portal/portal.js").status_code == 200
    assert client.get("/mock/portal/..%2Fbackend%2Fmain.py").status_code == 404
    monkeypatch.setenv("MOCK_PORTAL", "local")
    assert local.get("/mock/portal/").status_code == 200
    assert local.get("/mock/portal/", headers={"X-Forwarded-For": "1.2.3.4"}).status_code == 404     # through the live site's proxy
    assert client.get("/mock/portal/").status_code == 404                                            # any other host name
    monkeypatch.setenv("MOCK_PORTAL", "0")
    assert local.get("/mock/portal/").status_code == 404
    for f in ("index.html", "correction.html"):
        html = (ROOT / "mockportal" / f).read_text(encoding="utf8")
        assert "Mock Pension Portal" in html and "simulated" in html.lower() and "kerala.gov" not in html.lower()


def test_the_portal_tab_reads_guides_and_fills_only_after_a_yes():
    js = (ROOT / "static" / "app.js").read_text(encoding="utf8")
    html = (ROOT / "static" / "index.html").read_text(encoding="utf8")
    assert 'id="tab-portal"' in html and 'data-tab="portal"' in html and 'id="portalFrame"' in html
    assert 'f.src = "/mock/portal/index.html"' in js and "function portalCommand(" in js and "function answerFill(yes)" in js
    assert 'document.body.dataset.tab === "portal" && portalCommand(payload.text)' in js
    i = js.index("function answerFill(yes)")
    assert "if (yes)" in js[i:i + 200] and ".click()" not in js[i:js.index("function startFromPortal")]
    assert ".submit(" not in js and "requestSubmit" not in js


def test_the_extension_stays_on_localhost_and_never_submits_or_clicks():
    m = json.loads((EXT / "manifest.json").read_text())
    assert m["manifest_version"] == 3 and set(m["host_permissions"]) == {"http://localhost/*", "http://127.0.0.1/*"}
    assert all(set(cs["matches"]) <= {"http://localhost/*", "http://127.0.0.1/*"} for cs in m["content_scripts"])
    js = (EXT / "content.js").read_text() + (EXT / "sidepanel.js").read_text()
    assert ".submit(" not in js and ".click()" not in js and "requestSubmit" not in js
    content = (EXT / "content.js").read_text()
    assert "password|hidden|checkbox|radio|submit|button|file" in content
    for f in ("background.js", "content.js", "sidepanel.html", "sidepanel.js", "sidepanel.css"):
        assert (EXT / f).is_file(), f


def test_the_app_opens_on_the_problem_the_helper_found():
    js = (ROOT / "static" / "app.js").read_text(encoding="utf8")
    assert "async function startFromLink()" in js and 'addEventListener("hashchange", () => startFromLink())' in js
    assert 'if (location.hash.startsWith("#start=")) return startFromLink();' in js
    assert 'turn({ action: "later" }' in js and 'turn({ action: "pick", value: sit[0] }' in js


def test_masking_keeps_the_words_that_explain_the_status():
    tok, sid = demo()
    from backend import db
    from backend.flow import Sess
    with db.conn() as c:
        S = Sess(c, sid)
        out = pageread.mask(S, MARY_PAGE)
    assert "Suspended" in out and "does not match" in out and "Mary" not in out and "4521" not in out
