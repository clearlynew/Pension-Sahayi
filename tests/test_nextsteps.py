"""Step 5: the Next steps screen, the RTI application, the grievance and legal-aid answers."""
from tests.test_flow import Chat, onboard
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


def test_the_grievance_walks_through_the_ksmart_steps_one_at_a_time_then_gives_the_cm_system():
    c, cid = sent_complaint()
    c.say(None, action="next_steps", case_id=cid)
    c.say(None, action="pick", value="grievance")
    assert c.stage == "guide_steps" and "checklist" not in c.view["ui"]           # instructions and "Done?", not a tick list
    assert "Step 1 of 9" in c.view["reply"]["en"] and "Applying for other Person" in c.view["reply"]["en"]
    assert c.view["ui"]["kind"] == "yesno" and c.view["ui"]["yes"]["en"] == "Done"
    c.say(None, action="answer", value="yes")
    assert "Step 2 of 9" in c.view["reply"]["en"] and "PGR & Complaints" in c.view["reply"]["en"]
    c.say(None, action="back")                                                    # Back goes one step back
    assert "Step 1 of 9" in c.view["reply"]["en"]
    for _ in range(9):
        c.say(None, action="answer", value="yes")
    en = c.view["reply"]["en"]
    assert c.stage == "idle" and "Chief Minister" in en and "1076" in en and "15 days" in en and "docket" in en
    # re-filing "quoting the earlier docket" is not confirmed by an official source (policy.json check_note): only "ask on the helpline"
    assert "quoting the earlier docket" not in en and "call the same helpline and ask what you can do next" in en
    assert "പഴയ ഡോക്കറ്റ്" not in c.view["reply"]["ml"] and "ഹെൽപ്പ്ലൈനിൽ വിളിച്ച്" in c.view["reply"]["ml"]


def test_a_step_that_cannot_be_done_ends_kindly_and_can_be_restarted_from_next_steps():
    c, cid = sent_complaint()
    c.say(None, action="next_steps", case_id=cid)
    c.say(None, action="pick", value="grievance")
    c.say(None, action="answer", value="no")
    assert c.stage == "idle" and "Akshaya" in c.view["reply"]["en"]
    c.say(None, action="next_steps", case_id=cid)
    assert c.stage == "next_steps"


def test_saying_no_to_a_draft_keeps_it_with_a_review_button_and_it_can_be_discarded():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("no")                                                                   # "No, don't send": the draft stays
    case = c.snap["cases"][0]
    keys = [a["key"] for a in case["actions"]]
    assert "review" in keys and "discard" in keys
    assert [l["status"] for l in case["letters"]] == ["drafted"] and case["letters"][0]["body"]
    c.say(None, action="open_letter", letter_id=case["letters"][0]["id"])         # and it opens again
    assert c.stage == "letter_review" and c.view["ui"]["letter"]["body"]
    c.say("no")
    c.say(None, action="discard_letter", letter_id=c.snap["cases"][0]["letters"][0]["id"])
    assert c.snap["cases"][0]["letters"] == []
    keys = [a["key"] for a in c.snap["cases"][0]["actions"]]
    assert "write" in keys                                                         # after discarding, a new letter can be written
    c.say(None, action="start_letter", case_id=c.snap["cases"][0]["id"], kind="initial")
    assert c.stage == "letter_review" and c.view["ui"]["letter"]["body"]


def test_every_letter_of_a_case_is_in_the_snapshot_with_its_text_and_date():
    c, cid = sent_complaint()
    letter = c.snap["cases"][0]["letters"][0]
    assert letter["status"] == "sent" and letter["body"] and letter["body_en"] and letter["date"]["en"] and letter["reference"].startswith("APP-LOCAL-")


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


def test_changing_the_name_by_voice_in_malayalam_works_and_the_name_stays_in_english_letters():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say(None, action="answer", value="change")
    c.say("പേര് മേരി ജോസഫ് ആക്കൂ")                                                 # "make the name Mary Joseph", said in Malayalam
    assert c.stage == "letter_review"
    body = c.view["ui"]["letter"]["body"]
    assert "Mary Joseph" in body and "മേരി ജോസഫ്" not in body and "പേര് മേരി" not in body
    assert "Mary Joseph" in c.view["ui"]["letter"]["body_en"]


def test_in_the_letter_change_step_nothing_or_its_fine_means_no_change_and_send_means_send():
    c = Chat(); onboard(c)
    finish_complaint(c)
    before = c.view["ui"]["letter"]["body"]
    c.say(None, action="answer", value="change")
    c.say("nothing")                                                              # not "Shall I add 'nothing' to the letter?"
    assert c.stage == "letter_review" and c.view["ui"]["letter"]["body"] == before
    c.say(None, action="answer", value="change")
    c.say("letter is fine send it")                                               # means: no change, and send
    assert c.stage != "letter_change" and c.snap["cases"][0]["letters"][0]["status"] == "sent"


def test_malayalam_name_changes_in_the_forms_people_actually_say_them():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say(None, action="answer", value="change")
    c.say("പേര് മേരി മാറ്റി ഹിമ എന്നാക്ക്")                                        # "name: change Mary to Hima"
    assert c.stage == "letter_review" and "Hima" in c.view["ui"]["letter"]["body"]
    c.say("എൻറെ പേര് ഹിമ പി എന്നാണ്")                                               # said while the letter is on screen: "my name is Hima P"
    assert c.stage == "letter_review" and "Hima P" in c.view["ui"]["letter"]["body"]
