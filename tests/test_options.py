"""Pick-lists (five at a time), guided district choice, bilingual letters, appeal levels and case buttons."""
import re

from tests.test_flow import Chat, client, onboard

ML = re.compile(r"[ഀ-ൿ]")


def finish_complaint(c, picks=("panchayat", "no_reply", "3m", "release")):
    c.say("complaint about the panchayat office")
    n = 0
    while c.stage in ("confirm", "ask"):
        if c.stage == "confirm":
            c.say("yes")
        else:
            c.say(None, action="pick", value=picks[n]); n += 1


def test_option_questions_list_five_then_the_next_five_then_other():
    c = Chat(); onboard(c)
    c.say("complaint about the panchayat office")
    o = c.view["ui"]["options"]
    assert [i["value"] for i in o["items"]] == ["panchayat", "municipality", "corporation", "village", "akshaya"] and o["more"] and not o["other"]
    c.say(None, action="pick", value="__more")
    o = c.view["ui"]["options"]
    assert len(o["items"]) == 5 and o["items"][0]["value"] == "welfare_board" and not o["more"] and o["other"]
    c.say(None, action="pick", value="__other")
    assert c.view["ui"]["other"] and "options" not in c.view["ui"]


def test_asking_what_the_options_are_shows_the_list():
    c = Chat(); onboard(c)
    c.say("complaint")
    while c.view["ui"].get("field") != "office":
        c.say("yes")
    c.say("what offices are there?")
    assert len(c.view["ui"]["options"]["items"]) == 5


def test_letters_are_entirely_in_their_own_language():
    c = Chat(); onboard(c)
    finish_complaint(c)
    assert c.stage == "letter_review"
    body_ml, body_en = c.view["ui"]["letter"]["body"], c.view["ui"]["letter"].get("body_en") or ""
    assert "പഞ്ചായത്ത് ഓഫീസ്" in body_ml and "അപേക്ഷയ്ക്ക് മറുപടി" in body_ml and "Panchayat office" not in body_ml
    assert "Panchayat office" in body_en and "My application got no reply" in body_en
    assert not ML.search(re.sub(r"Mary Thomas", "", body_en)), body_en


def test_unknown_local_body_leads_to_a_district_then_five_at_a_time():
    c = Chat()
    c.say("അതെ"); c.say("pensioner"); c.say("അതെ"); c.say("Mary Thomas"); c.say("yes")
    assert c.view["ui"]["field"] == "local_body" and c.view["ui"].get("dontknow")
    c.say("അറിയില്ല")
    o = c.view["ui"]["options"]
    assert o["stage"] == "district" and len(o["items"]) == 5 and o["items"][0]["en"] == "Thiruvananthapuram"
    c.say(None, action="pick", value="__more")
    assert c.view["ui"]["options"]["items"][0]["en"] == "Idukki" or c.view["ui"]["options"]["page"] == 1
    c.say(None, action="pick", value="d:Thrissur")
    o = c.view["ui"]["options"]
    assert o["stage"] == "body" and o["district"] == "Thrissur" and len(o["items"]) == 5
    pick = o["items"][0]["value"]
    c.say(None, action="pick", value=pick)
    assert c.view["ui"].get("field") == "family_ok" and c.view["saved"]


def test_escalation_goes_beyond_the_first_appeal_and_the_button_never_goes_away():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("yes")
    keys = lambda: [a["key"] for a in c.snap["cases"][0]["actions"]]
    assert "appeal" in keys()                                        # even before any reminder: always available
    assert [a for a in c.snap["cases"][0]["actions"] if a["key"] == "appeal"][0]["en"] == "Appeal to a higher authority"
    c.say(None, action="start_letter", case_id=c.snap["cases"][0]["id"], kind="appeal")
    assert "ഒന്നാം അപ്പീൽ അധികാരി" in c.view["ui"]["letter"]["body"] or "ഒന്നാം അപ്പീൽ അധികാരി" in c.ml
    c.say("yes")
    case = c.snap["cases"][0]
    assert case["status"] == "Escalated" and case["level"] == 1
    assert [a for a in case["actions"] if a["key"] == "appeal"][0]["en"] == "Appeal again to a higher authority"
    r = client.post("/api/fastforward", json={"session_id": c.sid, "days": 31}).json()
    assert r["view"]["stage"] == "proposal" and "രണ്ടാം അപ്പീൽ" in r["view"]["reply"]["ml"]
    c.view = r["view"]; c.say("yes")
    assert "രണ്ടാം അപ്പീൽ" in c.view["ui"]["letter"]["body"]
    assert "Second appeal" in c.view["ui"]["letter"]["body_en"] or "second appeal" in c.view["ui"]["letter"]["body_en"]
    c.say("yes")
    case = c.snap["cases"][0]
    assert case["level"] == 2 and [a for a in case["actions"] if a["key"] == "appeal"][0]["en"] == "Appeal again to a higher authority"


def test_case_buttons_say_what_actually_happened():
    c = Chat(); onboard(c)
    c.say("മസ്റ്ററിംഗ് വേണം"); c.say("ഇല്ല"); c.say("yes")
    acts = {a["key"]: a for a in c.snap["cases"][0]["actions"]}
    assert acts["done_mustered"]["en"] == "Mustering done" and "done" not in acts and "appeal" not in acts
    c.say(None, action="case_resolved", case_id=c.snap["cases"][0]["id"], how="mustered")
    ev = c.snap["cases"][0]["events"][-1]
    assert ev["note_en"] == "Resolved: Mustering done"


def test_extra_note_is_kept_as_typed_and_marked_without_a_model():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("change")
    c.say("Please reply before the festival")
    assert c.stage == "confirm" and "Shall I add this to the letter" in c.view["reply"]["en"]
    c.say("yes")
    assert "not translated" in c.view["reply"]["en"]
    assert "Please reply before the festival" in c.view["ui"]["letter"]["body"]


def test_change_sentence_with_a_location_phrase_replaces_the_name_at_the_end():
    from backend import edits
    for t in ("change mary to mary josef, the name at the end of the letter",
              "i want the name at the end to be mary josef instead of mary", "the signature should say mary josef"):
        r = edits.parse(t)
        assert r and r["y"] == "mary josef" and r["at_end"], t


def test_malayalam_script_name_change_is_understood_for_a_latin_name():
    for phrase in ("മേരി തോമസ് മാറ്റി വെറും മേരി ആക്കു", "മേരിതോമസ് മാറ്റി മേരി ആക്കൂ", "മേരി തോമസ് മാറ്റി മേരി"):
        c = Chat(); onboard(c)
        finish_complaint(c)
        c.say("change")
        c.say(phrase)
        assert c.stage == "letter_review", phrase
        body = c.view["ui"]["letter"]["body"].rstrip().splitlines()
        assert "Mary" in body and "Mary Thomas" not in c.view["ui"]["letter"]["body"], (phrase, body)
        assert "കൂടുതൽ വിവരം" not in c.view["ui"]["letter"]["body"]


def test_english_words_written_in_malayalam_letters_still_make_an_edit():
    from backend import edits
    r = edits.parse("ചേഞ്ച് Mary ടു Mary Joseph")
    assert r and r["x"] == "Mary" and r["y"] == "Mary Joseph"
    r = edits.parse("ചേഞ്ച് ദി നെയിം അറ്റ് ദി എൻഡ് ഫ്രം Mary ടു Mary Joseph")
    assert r and r["y"] == "Mary Joseph" and r["at_end"]


def test_a_case_type_without_specific_wording_still_gets_mark_as_done():
    from backend import flow
    S = type("S", (), {"off": 0})()
    cs = {"id": 1, "status": "Waiting", "type": "something_new", "letters": [], "replied": 0, "level": 0,
          "next": {"needs_you": False}}
    assert [a["key"] for a in flow.case_actions(S, cs)] == ["done"]
    cs["type"] = "document_due"
    assert [a["key"] for a in flow.case_actions(S, cs)] == ["done_submitted"]


def test_the_appeal_ladder_ends_and_the_app_says_what_is_left():
    from backend import flow
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("yes")
    cid = c.snap["cases"][0]["id"]
    for n in range(1, flow.MAX_APPEAL_LEVEL + 1):
        keys = [a["key"] for a in c.snap["cases"][0]["actions"]]
        assert "appeal" in keys and "ladder_end" not in keys, n
        c.say(None, action="start_letter", case_id=cid, kind="appeal")
        c.say("yes")
        assert c.snap["cases"][0]["level"] == n
    keys = [a["key"] for a in c.snap["cases"][0]["actions"]]
    assert "appeal" not in keys and "ladder_end" in keys
    r = client.post("/api/fastforward", json={"session_id": c.sid, "days": 60}).json()
    assert r["view"] is None                                         # no further appeal is proposed at the top
    c.say(None, action="start_letter", case_id=cid, kind="appeal")  # and a hand-made request is refused by the server as well
    assert "Ombudsman" in c.view["reply"]["en"] and c.snap["cases"][0]["level"] == flow.MAX_APPEAL_LEVEL
