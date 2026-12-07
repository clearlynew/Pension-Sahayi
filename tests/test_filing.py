"""File it yourself: the filing pack (backend/filing.py) and saving the reference number the portal gives back."""
import os
import tempfile
from pathlib import Path

os.environ.setdefault("PS_DB", os.path.join(tempfile.mkdtemp(), "filing.db"))

from backend import db, filing, policy  # noqa: E402
from tests.test_flow import Chat, _to_letter_review, client, onboard  # noqa: E402

STATIC = Path(__file__).resolve().parent.parent / "static"
JS = (STATIC / "app.js").read_text(encoding="utf8")
HTML = (STATIC / "index.html").read_text(encoding="utf8")

MARY = {"name": {"v": "Mary Thomas", "ml": "മേരി തോമസ്", "en": "Mary Thomas"},
        "local_body": {"v": "Kodungallur Municipality", "ml": "കൊടുങ്ങല്ലൂർ നഗരസഭ", "en": "Kodungallur Municipality"}}
LETTER = {"id": 7, "kind": "initial", "status": "sent", "body": "സർ, ...", "body_en": "Sir, ..."}


def case(t="pension_stopped", pension="old_age", letters=(LETTER,), ref=None, **slots):
    sl = {"pension_type": {"v": pension, "ml": pension, "en": pension}} if pension else {}
    sl.update(slots)
    return {"id": 3, "type": t, "slots": sl, "letters": list(letters), "reference": ref, "flags": []}


def test_no_letter_no_pack():
    assert filing.pack(case(letters=()), MARY, "pensioner") is None
    assert filing.pack(case(letters=({**LETTER, "status": "cancelled"},)), MARY, "pensioner") is None


def test_a_stopped_pension_is_filed_on_k_smart_with_the_details_in_the_forms_order():
    p = filing.pack(case(), MARY, "pensioner")
    assert p["where"]["how"] == "ksmart" and [x["url"] for x in p["portals"]] == [filing.KSMART, filing.STATUS_PORTAL]
    assert filing.KSMART == "https://ksmart.lsgkerala.gov.in" and filing.STATUS_PORTAL == "https://welfarepension.lsgkerala.gov.in"
    assert [f["key"] for f in p["fields"]] == ["subject", "description", "applicant", "district", "local_body", "ward", "office"]
    v = {f["key"]: f["value"]["en"] for f in p["fields"]}
    assert v["subject"] == policy.value("grievance_ksmart", "internal_category") and v["applicant"] == "Applying Self"
    assert v["district"] == "Thrissur" and v["description"] == "Sir, ..."
    ward = next(f for f in p["fields"] if f["key"] == "ward")
    assert ward["value"]["en"] == "" and "does not know" in ward["hint"]["en"]          # never made up
    assert {"letter", "aadhaar", "passbook"} <= {d["key"] for d in p["documents"]}


def test_a_helper_files_for_another_person():
    p = filing.pack(case(), MARY, "caregiver")
    v = {f["key"]: f["value"]["en"] for f in p["fields"]}
    assert v["applicant"] == "Applying for other Person" and v["for_whom"] == "Mary Thomas"


def test_a_fisheries_pension_goes_to_the_fisheries_board_in_person():
    p = filing.pack(case(pension="fisheries"), MARY, "pensioner")
    assert p["where"]["how"] == "office" and "Fisheries Board" in p["where"]["en"]
    assert not p["fields"] and not p["portals"]                  # neither K-SMART nor the local-body status site
    assert "pension_passbook" in {d["key"] for d in p["documents"]}


def test_mustering_and_documents_go_through_akshaya():
    for t in ("mustering_due", "document_due"):
        p = filing.pack(case(t=t, pension=None, document={"v": "income", "ml": "വരുമാന സർട്ടിഫിക്കറ്റ്", "en": "Income certificate"}), MARY, "pensioner")
        assert p["where"]["how"] == "akshaya" and not p["fields"]
    assert "Income certificate" in [d["en"] for d in p["documents"]]


def test_an_appeal_goes_to_the_office_it_is_addressed_to():
    p = filing.pack(case(t="complaint", pension=None, letters=({**LETTER, "kind": "appeal"},)), MARY, "pensioner")
    assert p["where"]["how"] == "appeal" and not p["fields"] and "earlier" in {d["key"] for d in p["documents"]}


def test_only_an_official_reference_is_offered_to_copy():
    real = filing.pack(case(ref="PGRG-00002312-2023"), MARY, "pensioner")
    assert real["reference"] == "PGRG-00002312-2023" and "reference" in [f["key"] for f in real["fields"]]
    own = filing.pack(case(ref=policy.value("internal_case_id", "prefix") + "0001"), MARY, "pensioner")
    assert own["reference"] is None and "reference" not in [f["key"] for f in own["fields"]]


def test_a_draft_can_not_take_a_reference_yet():
    p = filing.pack(case(letters=({**LETTER, "status": "drafted"},)), MARY, "pensioner")
    assert p["can_record"] is False


# ---- in the app --------------------------------------------------------------------------------------------------------------
def _sent_complaint():
    c = Chat(); onboard(c); _to_letter_review(c)
    c.say("yes")                                                 # simulated send
    cs = c.snap["cases"][0]
    return c, cs


def test_every_case_with_a_letter_carries_its_pack():
    c, cs = _sent_complaint()
    assert cs["filing"]["case_id"] == cs["id"] and cs["filing"]["letter_status"] == "sent" and cs["filing"]["can_record"]


def test_the_portals_reference_is_saved_on_a_sent_letter_without_leaving_the_screen():
    c, cs = _sent_complaint()
    stage = c.stage
    c.say(None, action="set_reference", case_id=cs["id"], value="pgrg-00002312-2023")
    cs2 = c.snap["cases"][0]
    assert c.stage == stage and "PGRG-00002312-2023" in c.view["reply"]["en"]
    assert cs2["reference"] == "PGRG-00002312-2023" and cs2["filing"]["reference"] == "PGRG-00002312-2023"
    assert cs2["events"][-1]["note_en"] == "Official reference number added: PGRG-00002312-2023"


def test_a_wrong_or_made_up_reference_is_refused():
    c, cs = _sent_complaint()
    for bad in ("hello", "12", policy.value("internal_case_id", "prefix") + "0042"):
        c.say(None, action="set_reference", case_id=cs["id"], value=bad)
        assert "does not look like a reference" in c.view["reply"]["en"], bad
    assert c.snap["cases"][0]["filing"]["reference"] is None


def test_someone_elses_case_is_not_touched():
    c, cs = _sent_complaint()
    other = Chat(); onboard(other)
    other.say(None, action="set_reference", case_id=cs["id"], value="PGRG-00002312-2023")
    assert "does not look like a reference" in other.view["reply"]["en"]
    with db.conn() as conn:
        assert db.row(conn, "SELECT reference FROM cases WHERE id=?", cs["id"])["reference"] != "PGRG-00002312-2023"


def test_in_guided_mode_the_pack_is_offered_and_the_number_files_the_letter():
    c = Chat(); onboard(c)
    client.post("/api/settings", json={"session_id": c.sid, "submit_mode": "guided"})
    _to_letter_review(c)
    c.say("yes")
    assert c.stage == "ask" and c.view["ui"]["field"] == "reference"
    cid = c.view["ui"]["filing"]
    assert c.snap["cases"][0]["filing"]["letter_status"] == "approved"
    c.say(None, action="set_reference", case_id=cid, value="PGRG-00002312-2023")
    cs = c.snap["cases"][0]
    assert cs["reference"] == "PGRG-00002312-2023" and cs["status"] == "Waiting" and c.stage == "idle"


def test_the_app_shows_the_pack_from_the_case_and_from_the_submit_step():
    assert 'id="filingSheet"' in HTML and 'id="filingBody"' in HTML
    assert "function openFiling(cid)" in JS and 'action: "set_reference"' in JS and '"#filingSheet"' in JS
    assert "c.filing ? el(\"button\"" in JS and "if (u.filing) box.append(" in JS
