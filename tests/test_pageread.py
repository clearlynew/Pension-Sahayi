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
    for f in ("index.html", "correction.html", "review.html", "otp.html", "done.html"):
        html = (ROOT / "mockportal" / f).read_text(encoding="utf8")
        assert "Mock Pension Portal" in html and "simulated" in html.lower() and "kerala.gov" not in html.lower()


def test_the_portal_tab_reads_guides_and_fills_only_after_a_yes():
    js = (ROOT / "static" / "app.js").read_text(encoding="utf8")
    html = (ROOT / "static" / "index.html").read_text(encoding="utf8")
    assert 'id="tab-portal"' in html and 'data-tab="portal"' in html and 'id="portalFrame"' in html
    assert 'f.src = "/mock/portal/index.html"' in js and "function portalCommand(" in js and "function pgAnswer(a)" in js
    assert 'document.body.dataset.tab === "portal" && portalCommand(payload.text)' in js
    i = js.index("function pgAnswer(a)")
    body = js[i:js.index("async function pgHeard")]
    assert 'a === "yes" ? (pgFillBox(' in body and ".click()" not in js[js.index("function pgRead()"):js.index("function startFromPortal")]
    assert "/api/page/guide" in js and "/api/page/heard" in js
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


def _form_page():
    return {"step": "form", "text": "Request a name correction", "fields": [
        {"key": "#f_name", "label": "Pensioner's full name", "type": "text"},
        {"key": "#f_aadhaar", "label": "Name as on Aadhaar", "type": "text"},
        {"key": "#f_scheme", "label": "Type of pension", "type": "select", "options": ["Choose", "Old age pension", "Fisheries pension"]},
        {"key": "#f_pid", "label": "Pension ID", "type": "text", "filled": True},
        {"key": "#f_mobile", "label": "Mobile number", "type": "tel"},
        {"key": "#f_reason", "label": "Reason for correction", "type": "textarea"},
        {"key": "#f_doc", "label": "Copy of Aadhaar card", "type": "file"},
        {"key": "#f_decl", "label": "I declare that the details given are true.", "type": "checkbox"}],
        "buttons": [{"key": "#continueBtn", "text": "Continue"}]}


def test_the_guide_walks_the_form_one_box_at_a_time_and_leaves_her_part_to_her():
    tok, sid = demo()
    g = post("/api/page/guide", tok, sid, page=_form_page()).json()
    kinds = [(t["kind"], t.get("key")) for t in g["tasks"]]
    assert g["step"] == "form" and g["intro"]["en"]
    assert kinds == [("offer", "#f_name"), ("offer", "#f_aadhaar"), ("offer", "#f_scheme"), ("speak", "#f_mobile"), ("offer", "#f_reason"),
                     ("self", "#f_doc"), ("self", "#f_decl"), ("press", "#continueBtn")]          # the filled pension ID is not asked again
    aadhaar = g["tasks"][1]
    assert aadhaar["value"]["en"] == "Mary Joseph" and "Shall I fill it in?" in aadhaar["say"]["en"] and aadhaar["ask"]["en"]
    assert "Mary Joseph" in g["tasks"][4]["value"]["en"]                                         # a reason written from her saved names
    assert "yourself" in g["tasks"][6]["say"]["en"] and "yourself" in g["tasks"][7]["say"]["en"]


def test_the_guide_reads_each_portal_step_and_never_reads_out_the_code():
    tok, sid = demo()
    res = post("/api/page/guide", tok, sid, page={"step": "result", "text": MARY_PAGE,
                                                  "links": [{"key": "#correctionLink", "text": "Request name correction", "href": "/mock/portal/correction.html?id=MOCK-0451"}]}).json()
    assert [t["kind"] for t in res["tasks"]] == ["info", "link"] and res["tasks"][0]["case_type"] == "pension_stopped"
    review = post("/api/page/guide", tok, sid, page={"step": "review", "rows": [["Name as on Aadhaar", "Mary Joseph"]],
                                                     "buttons": [{"key": "#confirmBtn", "text": "Confirm and send code"}]}).json()
    assert "Mary Joseph" in review["tasks"][0]["say"]["en"] and review["tasks"][1]["key"] == "#confirmBtn"
    otp = post("/api/page/guide", tok, sid, page={"step": "otp", "text": "The practice code is 246810.",
                                                  "fields": [{"key": "#otp", "label": "One-time code (OTP)"}]}).json()
    assert "246810" not in json.dumps(otp) and otp["tasks"][0]["kind"] == "self"
    done = post("/api/page/guide", tok, sid, page={"step": "done", "text": "Request received Reference MOCK-REQ-4821 Status Under review"}).json()
    assert "M, O, C, K" in done["tasks"][0]["say"]["en"].replace(" ,", ",") or "MOCK" not in done["tasks"][0]["say"]["en"]
    assert done["tasks"][1]["kind"] == "start"
    review_status = post("/api/page/guide", tok, sid, page={"step": "result", "text": MARY_PAGE + " Correction under review"}).json()
    assert "under review" in review_status["tasks"][0]["say"]["en"] and len(review_status["tasks"]) == 1


def test_a_spoken_answer_is_read_for_the_step_being_asked():
    h = pageread.heard
    assert h({"kind": "offer"}, "yes")["answer"] == "yes" and h({"kind": "offer"}, "ശരി")["answer"] == "yes"
    assert h({"kind": "offer"}, "no")["answer"] == "no" and h({"kind": "link"}, "venda")["answer"] == "no"
    assert h({"kind": "speak", "format": "phone"}, "nine eight four seven one two three four five six")["value"] == "9847123456"
    assert h({"kind": "speak", "format": "phone"}, "98471")["answer"] is None                        # too short: asked again
    assert h({"kind": "speak", "format": "pension_id"}, "mock 0451")["value"] == "MOCK-0451"
    assert h({"kind": "speak", "format": "name"}, "മേരി ജോസഫ്")["value"] == "Mary Joseph"
    assert h({"kind": "speak", "format": "choice", "options": ["Old age pension", "Fisheries pension"]}, "fisheries")["value"] == "Fisheries pension"
    assert h({"kind": "speak", "format": "phone"}, "my OTP is 123456").get("secret")                  # a code is never taken
    r = h({"kind": "speak", "format": "name"}, "Mary J")
    assert r["value"] == "Mary J" and "Is that right?" in r["say"]["en"]


def test_the_portal_journey_goes_status_form_check_code_received():
    js = (ROOT / "mockportal" / "portal.js").read_text(encoding="utf8")
    for page, step in (("index.html", "status"), ("correction.html", "form"), ("review.html", "review"), ("otp.html", "otp"), ("done.html", "done")):
        html = client.get("/mock/portal/" + page).text
        assert f'data-step="{step}"' in html, page
    assert 'location.href = "/mock/portal/review.html"' in js and 'location.href = "/mock/portal/otp.html"' in js and "/mock/portal/done.html?ref=" in js
    assert 'document.body.dataset.step = "result"' in js and "Correction under review" in js and "fetch(" not in js


def test_the_extension_guides_by_voice_and_opens_only_plain_links():
    side = (EXT / "sidepanel.js").read_text(encoding="utf8")
    content = (EXT / "content.js").read_text(encoding="utf8")
    assert "/api/page/guide" in side and "/api/page/heard" in side and "SarvamSTT.start({ base: origin()" in side
    assert 'a.tagName !== "A"' in content and "u.origin !== location.origin" in content
    assert (EXT / "stt.js").read_text() == (ROOT / "static" / "stt.js").read_text()                # the extension's copy is the app's
    assert (EXT / "mic.html").is_file() and (EXT / "mic.js").is_file()
