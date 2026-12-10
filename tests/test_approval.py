"""Who said yes to a letter is recorded, and shown. A caregiver's tick ("the pensioner agrees") is a declaration, not proof, so the
record says plainly that a caregiver approved it, and when."""
from tests.test_board import sent_fisheries
from tests.test_flow import Chat, onboard


def caregiver_sends():
    c = Chat(); onboard(c, role="caregiver")
    c.say("പെൻഷൻ മുടങ്ങി"); c.say("വിധവ"); c.say("yes")
    c.say("Mary"); c.say("yes"); c.say("Mary"); c.say("yes"); c.say("last month"); c.say("yes")
    c.say("വേണ്ട"); c.say("yes")
    c.say("yes"); c.say("ശരി")
    c.say(None, action="tick", value=True)
    c.say("ശരി")
    assert c.stage == "idle"
    return c


def test_a_caregivers_approval_is_recorded_on_the_letter_and_the_timeline():
    c = caregiver_sends()
    case = c.snap["cases"][0]
    L = case["letters"][0]
    assert L["approved_by"] == "caregiver" and L["approved"]["by"] == "caregiver" and L["approved"]["en"]
    ev = [e["note_en"] for e in case["events"]]
    assert "Letter approved by a caregiver, who ticked that Mary Thomas agrees." in ev
    assert any("സഹായി" in e["note_ml"] for e in case["events"])


def test_the_pensioners_own_approval_is_recorded_as_theirs():
    c, cid = sent_fisheries()
    case = c.snap["cases"][0]
    assert case["letters"][0]["approved_by"] == "pensioner"
    assert "Letter approved by Mary Thomas (the pensioner)." in [e["note_en"] for e in case["events"]]


def test_a_board_follow_up_does_not_promise_an_appeal():
    from tests.test_options import ff
    c, cid = sent_fisheries()
    ff(c, 15)
    c.say(None, action="start_letter", case_id=cid, kind="followup")
    c.say("yes")
    en = c.view["reply"]["en"]
    assert "Next steps" in en and "appeal" not in en.lower()
