"""The rules file and the case-ID / official-reference rule."""
import re

from backend import policy
from tests.test_flow import Chat, client, onboard
from tests.test_options import finish_complaint


def test_every_rule_has_a_source_a_date_and_a_status():
    rules = policy.all_rules()
    assert len(rules) >= 20 and len({r["id"] for r in rules}) == len(rules)
    for r in rules:
        assert r["source"] and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["as_of"]) and r["status"] in policy.STATUSES and r["value"], r["id"]
    assert policy.value("appeal_first", "file_within_days") == 30 and policy.value("pension_amount", "amount_inr") == 2000
    assert {r["id"] for r in policy.to_verify()} >= {"appeal_second", "home_mustering"}


def test_no_rule_status_is_ever_sent_to_the_screen():
    c = Chat(); onboard(c)
    finish_complaint(c)
    body = str(c.view) + str(c.snap)
    assert "to_verify" not in body and "sourced" not in body and "not confirmed" not in body.lower()


def test_a_simulated_send_gets_the_apps_own_case_id_and_no_government_looking_number():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("yes")
    ref = c.snap["cases"][0]["reference"]
    assert ref.startswith("APP-LOCAL-") and not re.search(r"KSMART-\d{4}", ref)
    assert "simulated" in c.snap["cases"][0]["events"][0]["note_en"].lower() or "simulated" in c.snap["cases"][0]["events"][1]["note_en"].lower()
    c.say(None, action="start_letter", case_id=c.snap["cases"][0]["id"], kind="followup")
    letter = c.view["ui"]["letter"]
    assert "APP-LOCAL" not in letter["body"] and "APP-LOCAL" not in letter["body_en"] and "reference number" not in letter["body_en"]


def test_a_real_reference_entered_by_the_person_is_kept_exactly_and_cited_in_later_letters():
    c = Chat(); onboard(c)
    client.post("/api/settings", json={"session_id": c.sid, "submit_mode": "guided"})
    finish_complaint(c)
    c.say("yes")                                                       # approve: guided mode asks for the portal's reference
    assert c.view["ui"]["field"] == "reference"
    c.say("PGRG-00002312-2023"); assert c.stage == "confirm"
    c.say("yes")
    assert c.snap["cases"][0]["reference"] == "PGRG-00002312-2023"
    c.say(None, action="start_letter", case_id=c.snap["cases"][0]["id"], kind="followup")
    assert "PGRG-00002312-2023" in c.view["ui"]["letter"]["body"] and "PGRG-00002312-2023" in c.view["ui"]["letter"]["body_en"]


def test_the_apps_own_id_cannot_be_typed_in_as_an_official_reference():
    from backend import flow
    S = type("S", (), {"today": lambda self: __import__("datetime").date(2026, 11, 29)})()
    assert flow.parse_field(S, flow.FIELDS["reference"], "APP-LOCAL-000123") is None
    assert flow.parse_field(S, flow.FIELDS["reference"], "pgrg-00002312-2023")["v"] == "PGRG-00002312-2023"
