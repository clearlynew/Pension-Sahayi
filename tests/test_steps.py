"""Step 4: mustering, doorstep delivery, the income certificate, the status check and the name-mismatch advice."""
from tests.test_flow import Chat, onboard


def test_a_stopped_pension_starts_with_the_funding_delay_and_the_portal_check():
    c = Chat(); onboard(c)
    c.say("my pension stopped")
    en = c.view["reply"]["en"]
    assert "statewide delay" in en and "Has my pension come?" in en and len(en.split()) <= 40     # short: it is spoken
    c.say(None, action="pick", value="old_age") if c.view["ui"].get("options") else None
    assert "statewide delay" not in c.view["reply"]["en"]                     # said once, not at every question


def test_a_name_mismatch_comes_with_the_real_way_to_fix_it():
    c = Chat(); onboard(c)
    c.say("my pension stopped")
    c.say(None, action="pick", value="old_age")
    c.say("K. Mary Joseph"); c.say("yes"); c.say("Kunjumol Mary Joseph"); c.say("yes")
    while c.stage in ("ask", "confirm"):
        c.say("yes") if c.stage == "confirm" else c.say("skip" if c.view["ui"].get("optional") else "two months ago")
    assert c.stage in ("letter_offer", "same_person")
    if c.stage == "letter_offer":
        assert "First correct the Aadhaar" in c.view["reply"]["en"]


def test_fisheries_name_mismatch_says_to_go_to_the_fisheries_office():
    c = Chat(); onboard(c)
    c.say("my pension stopped")
    c.say(None, action="pick", value="fisheries")
    c.say("K. Mary"); c.say("yes"); c.say("Kunjumol Mary"); c.say("yes")
    while c.stage in ("ask", "confirm"):
        c.say("yes") if c.stage == "confirm" else c.say("skip" if c.view["ui"].get("optional") else "two months ago")
    assert c.stage == "letter_offer" and "nearest Fisheries Department office in person" in c.view["reply"]["en"]


def test_mustering_at_home_writes_to_the_secretary_and_names_the_fee_and_the_drive():
    c = Chat(); onboard(c)
    c.say("മസ്റ്ററിംഗ് വേണം"); c.say("ഇല്ല")                   # a yes / no question: taken at once
    L = c.view["ui"]["letter"]
    assert "Secretary" in L["body_en"] and "mustering to be done at my home through an Akshaya centre" in L["body_en"]
    assert "Request for pension mustering at home" in L["body_en"] and L["body"].count("\n") > 5
    c.say("yes")
    assert "₹50" in c.view["reply"]["en"] and "Akshaya" in c.view["reply"]["en"]
    assert any("home mustering" in r["text_en"] for r in c.snap["reminders"])


def test_mustering_at_the_centre_gives_the_usual_fee_and_the_2026_drive():
    c = Chat(); onboard(c)
    c.say("മസ്റ്ററിംഗ് വേണം"); c.say("അതെ")
    en = c.view["reply"]["en"]
    assert "₹30" in en and "thirty-first of October" in en and "ended" in en      # the test clock is after the drive
    assert c.stage == "guide_steps" and "Step 1 of 3" in en                          # then the steps, one at a time
    c.say(None, action="answer", value="yes"); c.say(None, action="answer", value="yes")
    assert "fingerprint" in c.view["reply"]["en"] and "₹30" in c.view["reply"]["en"]
    c.say(None, action="answer", value="yes")
    assert c.stage == "idle" and "check back" in c.view["reply"]["en"]


def test_typing_a_new_problem_in_the_middle_of_a_guide_starts_that_problem():
    c = Chat(); onboard(c)
    c.say("doorstep delivery ended"); c.say("അറിയില്ല"); c.say("no")
    assert c.stage == "guide_steps"
    c.say("my pension stopped")
    assert c.stage != "guide_steps" and "not clear" not in c.view["reply"]["en"]


def test_doorstep_delivery_explains_the_order_and_the_bedridden_exemption():
    c = Chat(); onboard(c)
    c.say("doorstep delivery ended")
    c.say("അതെ")                                                       # linked to Aadhaar
    c.say("yes")                                                       # completely bedridden
    en = c.view["reply"]["en"]
    assert "twenty-seventh of July" in en and "completely bedridden" in en and "pension section" in en
    acts = [a["en"] for a in c.snap["cases"][0]["actions"]]
    assert "Pension reaching my bank account" in acts and "Bedridden exemption arranged" in acts and "Doorstep delivery restarted" not in acts


def test_the_income_certificate_comes_with_the_steps_to_do_it():
    c = Chat(); onboard(c)
    c.say("I need an income certificate deadline")
    c.say(None, action="pick", value="income") if c.view["ui"].get("options") else c.say("income certificate")
    if c.stage == "confirm":
        c.say("yes")
    c.say("15 December 2026"); c.say("yes")
    en = c.view["reply"]["en"]
    assert "Village Office" in en and "31 December 2019" in en and "arrears" in en
    assert c.stage == "guide_steps" and "Step 1 of 3" in c.view["reply"]["en"] and "checklist" not in c.view["ui"]
    c.say(None, action="answer", value="yes"); assert "Akshaya" in c.view["reply"]["en"]
    c.say(None, action="answer", value="yes"); assert "Pension Thirachil" in c.view["reply"]["en"]
    c.say(None, action="answer", value="yes")
    assert c.stage == "idle" and "Well done" in c.view["reply"]["en"]


def test_the_status_check_has_the_five_portal_steps():
    from backend import flow
    assert len(flow.CHECK_STEPS) == 5
    joined = " ".join(en for _, en in flow.CHECK_STEPS)
    assert "Pension Thirachil" in joined and "Aadhaar number" in joined and "code" in joined and "Search" in joined
    assert "type it on the portal only" in joined


def test_skipping_past_a_document_deadline_says_it_has_passed_instead_of_days_left():
    from tests.test_options import ff
    c = Chat(); onboard(c)
    c.say("I need an income certificate deadline")
    c.say(None, action="pick", value="income") if c.view["ui"].get("options") else c.say("income certificate")
    if c.stage == "confirm":
        c.say("yes")
    c.say("15 December 2026"); c.say("yes")
    for _ in range(3):
        c.say(None, action="answer", value="yes")
    r = ff(c, 45)                                                                  # well past 15 December
    assert "deadline" in r["summary"]["en"].lower() and r["summary"]["ml"]
    said = r["view"]["reply"]["en"]
    assert "has passed" in said and "Only 3 days left" not in said and "Only 14 days left" not in said
    case = next(x for x in r["cases"] if x["type"] == "document_due")
    assert "has passed" in case["next"]["en"] and case["next"]["needs_you"]       # the card says what to do now
    r2 = ff(c, 3)
    assert not any(e["kind"] == "deadline" for e in r2["events"])                  # said once, not on every skip


def test_skipping_to_a_reminder_gives_the_days_left_that_are_true_that_day():
    from tests.test_options import ff
    c = Chat(); onboard(c)
    c.say("I need an income certificate deadline")
    c.say(None, action="pick", value="income") if c.view["ui"].get("options") else c.say("income certificate")
    if c.stage == "confirm":
        c.say("yes")
    c.say("15 December 2026"); c.say("yes")
    for _ in range(3):
        c.say(None, action="answer", value="yes")
    r = ff(c, 1)
    assert "Nothing new is due yet" in r["summary"]["en"] or "later" in r["summary"]["en"]
