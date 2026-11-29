"""Step 5: the Next steps screen, the RTI application, the grievance and legal-aid answers."""
from tests.test_flow import Chat, client, onboard
from tests.test_options import ff, finish_complaint


def sent_complaint():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("yes")
    return c, c.snap["cases"][0]["id"]


def buttons(c):
    return [b["value"] for b in c.view["ui"]["buttons"]]


def test_next_steps_is_always_on_a_chased_case_and_lists_what_applies():
    c, cid = sent_complaint()
    assert "next_steps" in [a["key"] for a in c.snap["cases"][0]["actions"]]
    c.say(None, action="next_steps", case_id=cid)
    assert c.stage == "next_steps" and buttons(c) == ["rejection", "grievance", "rti", "legal"]
    assert "does not extend the deadline for a formal appeal" in c.view["reply"]["en"] and "formal appeal opens on" in c.view["reply"]["en"]
    ff(c, 40)
    c.say(None, action="next_steps", case_id=cid)
    assert buttons(c)[0] == "appeal"                                    # the formal appeal is listed once its time has come


def test_the_grievance_answer_gives_the_ksmart_steps_and_the_cm_system():
    c, cid = sent_complaint()
    c.say(None, action="next_steps", case_id=cid)
    c.say(None, action="pick", value="grievance")
    en = c.view["reply"]["en"]
    assert "Applying for other Person" in en and "Chief Minister" in en and "1076" in en and "15 days" in en and "docket" in en
    steps = c.view["ui"]["checklist"]
    assert len(steps) == 9 and "PGR & Complaints" in steps[1]["en"] and "Applying for other Person" in steps[4]["en"]


def test_legal_help_names_vayonanma_and_the_helpline_without_promising_eligibility():
    c, cid = sent_complaint()
    c.say(None, action="next_steps", case_id=cid)
    c.say(None, action="pick", value="legal")
    en = c.view["reply"]["en"]
    assert "Vayonanma" in en and "15100" in en and "decides whether you qualify" in en


def test_an_rti_application_is_written_as_its_own_case_with_the_five_questions():
    c, cid = sent_complaint()
    c.say(None, action="next_steps", case_id=cid)
    c.say(None, action="pick", value="rti")
    L = c.view["ui"]["letter"]
    assert "State Public Information Officer" in L["body_en"] and "Right to Information Act, 2005" in L["body_en"]
    for n in "12345":
        assert f"\n{n}. " in L["body_en"] and f"\n{n}. " in L["body"]
    c.say("yes")
    en = c.view["reply"]["en"]
    assert "₹10" in en and "30 days" in en and "Kerala State Information Commission" in en and "90 days" in en and "K-SMART" in en
    titles = [x["title_en"] for x in c.snap["cases"]]
    assert "Information request (RTI)" in titles and len(titles) == 2
    rti = next(x for x in c.snap["cases"] if x["type"] == "rti_request")
    assert rti["status"] == "Waiting" and any("RTI" in r["text_en"] for r in c.snap["reminders"])
    assert "Information received" in [a["en"] for a in rti["actions"]]
    assert rti["reference"].startswith("APP-LOCAL-")                     # the app's own case ID, never a government number


def test_next_steps_after_the_last_formal_step_says_so():
    c, cid = sent_complaint()
    ff(c, 40)
    for n in (1, 2, 3):
        c.say(None, action="start_letter", case_id=cid, kind="appeal"); c.say("yes"); ff(c, 30)
        c.say("no") if c.stage == "proposal" else None
    c.say(None, action="next_steps", case_id=cid)
    assert "Every step of the formal appeal chain has been used" in c.view["reply"]["en"] and "appeal" not in buttons(c)
    assert {"grievance", "rti", "legal"} <= set(buttons(c))
