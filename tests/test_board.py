"""Welfare Fund Board pensions (fisheries): the Board's own rules apply, not the local-body appeal chain (policy: welfare_fund_boards).
So the app offers the follow-up letter and Next steps, but never an LSGD appeal, an appeal date, or the District Collector route."""
from tests.test_flow import Chat, onboard
from tests.test_options import ff, finish_complaint

from backend import flow


def sent_fisheries():
    c = Chat(); onboard(c)
    c.say("my pension stopped")
    c.say(None, action="pick", value="fisheries")
    c.say("K. Mary"); c.say("yes"); c.say("Kunjumol Mary"); c.say("yes")
    while c.stage in ("ask", "confirm"):
        c.say("yes") if c.stage == "confirm" else c.say("skip" if c.view["ui"].get("optional") else "two months ago")
    assert c.stage == "letter_offer"
    c.say("yes")                                                       # write the letter
    assert "Fisheries Board" in c.view["ui"]["letter"]["body_en"]
    c.say("yes")                                                       # send it
    case = c.snap["cases"][0]
    assert case["status"] in ("Submitted", "Waiting")
    return c, case["id"]


def keys(c):
    return [a["key"] for a in c.snap["cases"][0]["actions"]]


def test_is_board_by_pension_or_office():
    fish = {"pension_type": {"v": "fisheries"}}
    assert flow.is_board({"slots": fish}) and flow.is_board({"slots": '{"pension_type": {"v": "fisheries"}}'})
    assert flow.is_board({"slots": {"office": {"v": "welfare_board"}}})
    assert flow.is_board({"slots": {"office": {"v": "Fisheries office, Kollam", "en": "Fisheries office, Kollam"}}})
    assert flow.is_board({"slots": {"office": {"v": "x", "ml": "ക്ഷേമനിധി ബോർഡ് ഓഫീസ്"}}})
    assert not flow.is_board({"slots": {"pension_type": {"v": "widow"}}})
    assert not flow.is_board({"slots": {"office": {"v": "panchayat", "en": "Panchayat office"}}})
    assert not flow.is_board({"slots": None})


def test_a_fisheries_case_gets_a_follow_up_but_never_an_appeal_date_or_offer():
    c, cid = sent_fisheries()
    assert "appeal" not in c.snap["cases"][0]["next"]["en"].lower()
    ff(c, 15)
    nxt = c.snap["cases"][0]["next"]["en"]
    assert "follow-up letter is ready" in nxt and "appeal" not in nxt.lower()
    assert "followup" in keys(c)
    r = ff(c, 30)                                                      # day 45: past the 40 days that open an LSGD appeal
    v = r.get("view") or {}                                            # no view at all: nothing new to say, which is right
    assert not (v.get("stage") == "proposal" and "appeal" in v["reply"]["en"].lower())
    assert "appeal" not in keys(c) and "appeal" not in c.snap["cases"][0]["next"]["en"].lower()
    c.say(None, action="start_letter", case_id=cid, kind="appeal")     # a hand-made request is refused, with the reason
    assert "Welfare Fund Board" in c.view["reply"]["en"] and "local-body appeal chain does not apply" in c.view["reply"]["en"]
    assert c.snap["cases"][0]["level"] == 0 and c.view["stage"] != "letter_review"


def test_next_steps_for_a_board_pension_offer_the_cm_system_rti_and_legal_help():
    c, cid = sent_fisheries()
    ff(c, 45)
    c.say(None, action="next_steps", case_id=cid)
    en = c.view["reply"]["en"]
    assert c.stage == "next_steps" and [b["value"] for b in c.view["ui"]["buttons"]] == ["cm", "rti", "legal"]
    assert "Welfare Fund Board" in en and "deadline for a formal appeal" not in en and "opens on" not in en
    c.say(None, action="pick", value="cm")
    en = c.view["reply"]["en"]
    assert c.stage == "idle" and "Chief Minister" in en and "1076" in en and "cmo.kerala.gov.in" in en and "15 days" in en
    assert "1076" not in c.view["reply"]["ml"] or "ഹെൽപ്പ്ലൈൻ" in c.view["reply"]["ml"]


def test_local_body_routes_are_refused_for_a_board_pension_even_when_asked_directly():
    c, cid = sent_fisheries()
    c.say(None, action="next_steps", case_id=cid)
    for pick in ("rejection", "grievance"):
        c.say(None, action="pick", value=pick)
        assert c.stage == "next_steps" and pick not in [b["value"] for b in c.view["ui"]["buttons"]]
    assert all(L["route"] != "rejection" for cs in c.snap["cases"] for L in cs.get("letters", []))


def test_a_local_body_complaint_still_gets_the_appeal_chain():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("yes")
    ff(c, 40)
    assert "appeal" in keys(c)
    c.say(None, action="next_steps", case_id=c.snap["cases"][0]["id"])
    assert [b["value"] for b in c.view["ui"]["buttons"]][:2] == ["appeal", "rejection"] and "grievance" in [b["value"] for b in c.view["ui"]["buttons"]]
