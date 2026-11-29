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


def ff(c, days):
    r = client.post("/api/fastforward", json={"session_id": c.sid, "days": days}).json()
    c.snap = r                                                       # the fresh case list, as the page would have it
    return r


def test_the_formal_appeal_chain_opens_when_its_time_has_come():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("yes")
    cid = c.snap["cases"][0]["id"]
    keys = lambda: [a["key"] for a in c.snap["cases"][0]["actions"]]
    assert "appeal" not in keys() and "next_steps" in keys()    # the notified service time (40 days) has not passed
    c.say(None, action="start_letter", case_id=cid, kind="appeal")   # a hand-made request is refused by the server too
    assert "formal appeal opens on" in c.view["reply"]["en"] and c.snap["cases"][0]["level"] == 0
    ff(c, 15); ff(c, 25)                                             # day 40
    r = ff(c, 0)
    assert "appeal" in keys()
    assert [a for a in c.snap["cases"][0]["actions"] if a["key"] == "appeal"][0]["en"] == "File the first appeal"
    c.say(None, action="start_letter", case_id=cid, kind="appeal")
    L = c.view["ui"]["letter"]
    assert "ഡെപ്യൂട്ടി ഡയറക്ടർ" in L["body"][:200] and "Deputy Director, Office of the District Joint Director" in L["body_en"]
    assert "Kerala Right to Public Service Act, 2025" in L["body_en"] and "40 days" in L["body_en"]
    c.say("yes")
    case = c.snap["cases"][0]
    assert case["status"] == "Escalated" and case["level"] == 1 and "appeal" not in [a["key"] for a in case["actions"]]
    r = ff(c, 30)                                                    # the first appeal's decision time (30 days) has passed
    assert r["view"]["stage"] == "proposal" and "രണ്ടാം അപ്പീൽ" in r["view"]["reply"]["ml"]
    c.view = r["view"]; c.say("yes")
    assert "അഡീഷണൽ ഡയറക്ടർ" in c.view["ui"]["letter"]["body"][:200] and "second appeal" in c.view["ui"]["letter"]["body_en"]
    c.say("yes")
    r = ff(c, 30)
    assert r["view"]["stage"] == "proposal" and "റിവിഷൻ ഹർജി" in r["view"]["reply"]["ml"]
    c.view = r["view"]; c.say("yes")
    assert "Kerala State Right to Service Commission" in c.view["ui"]["letter"]["body_en"] and "revision petition" in c.view["ui"]["letter"]["body_en"]
    c.say("yes")
    keys_now = keys()
    assert c.snap["cases"][0]["level"] == 3 and "appeal" not in keys_now and "next_steps" in keys_now


def test_an_appeal_against_a_rejected_application_goes_to_the_district_collector():
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("yes")
    cid = c.snap["cases"][0]["id"]
    c.say(None, action="start_letter", case_id=cid, kind="appeal", route="rejection")
    L = c.view["ui"]["letter"]
    assert L["route"] == "rejection" and L["body"].startswith("സ്വീകർത്താവ്:\nജില്ലാ കളക്ടർ, തൃശ്ശൂർ")
    assert "District Collector, Thrissur" in L["body_en"] and "rejected" in L["body_en"] and "Right to Public Service Act" not in L["body_en"]
    c.say("yes")
    case = c.snap["cases"][0]
    assert case["status"] == "Escalated" and case["level"] == 0                      # it is a separate route, not a step of the chain
    c.say(None, action="next_steps", case_id=cid)
    assert "rejection" not in [b["value"] for b in c.view["ui"]["buttons"]]      # already sent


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


def test_after_the_last_step_no_further_appeal_is_proposed_or_accepted():
    from backend import flow
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("yes")
    cid = c.snap["cases"][0]["id"]
    ff(c, 40)
    for n in range(1, flow.MAX_APPEAL_LEVEL + 1):
        c.say(None, action="start_letter", case_id=cid, kind="appeal")
        c.say("yes")
        assert c.snap["cases"][0]["level"] == n
        ff(c, 30)
        c.say("no") if c.stage == "proposal" else None
    r = ff(c, 60)
    assert r["view"] is None
    c.say(None, action="start_letter", case_id=cid, kind="appeal")
    assert "Every step of the formal appeal chain has been used" in c.view["reply"]["en"] and c.snap["cases"][0]["level"] == flow.MAX_APPEAL_LEVEL


def test_dates_are_understood_in_any_order_or_style():
    from datetime import date
    from backend.textutil import parse_date as p
    today = date(2026, 11, 27)
    want = date(2003, 4, 30)
    for t in ("2003-04-30", "30-04-2003", "04/30/2003", "30.4.03", "30042003", "30 April 2003", "April 30, 2003", "30th of April 2003",
              "2003 April 30", "2003/30/04", "൩൦-൦൪-൨൦൦൩", "30 ഏപ്രിൽ 2003", "my birthday is 30/4/2003 ok"):
        assert p(t, today) == want, t
    assert p("03/04/2003", today) == date(2003, 4, 3)               # both could be day or month: day first, as in India
    assert p("15 December", today) == date(2026, 12, 15) and p("tomorrow", today) == date(2026, 11, 28)


def test_a_birth_date_from_the_date_picker_is_accepted_and_a_silly_one_gets_a_clear_message():
    c = Chat(); onboard(c)
    c.say("my pension stopped")
    while c.view["ui"].get("field") != "dob_aadhaar":
        c.say(None, action="pick", value=c.view["ui"]["options"]["items"][0]["value"]) if c.view["ui"].get("options") else (
            c.say("yes") if c.stage == "confirm" else c.say("Mary Thomas" if "name" in c.view["ui"].get("field", "") else "two months ago"))
    c.say("2026-11-03")
    assert "does not look right" in c.view["reply"]["en"]
    c.say("1950-03-12")
    assert c.stage == "confirm" and "nineteen fifty" in c.view["ui"]["chip"]["value"]["en"]


def test_dates_said_in_number_words_are_understood():
    from datetime import date
    from backend.textutil import parse_date as p
    today = date(2026, 11, 27)
    for text, want in {"thirty April two thousand three": date(2003, 4, 30), "thirtieth of April two thousand and three": date(2003, 4, 30),
                       "twelve March nineteen fifty": date(1950, 3, 12), "the twenty first of June nineteen eighty five": date(1985, 6, 21),
                       "fifteen December twenty twenty six": date(2026, 12, 15), "first January nineteen forty": date(1940, 1, 1),
                       "മുപ്പത് ഏപ്രിൽ രണ്ടായിരത്തി മൂന്ന്": date(2003, 4, 30), "പന്ത്രണ്ട് മാർച്ച് ആയിരത്തി തൊള്ളായിരത്തി അമ്പത്": date(1950, 3, 12),
                       "ഇരുപത്തി അഞ്ച് ജൂൺ ആയിരത്തി തൊള്ളായിരത്തി എൺപത്തി അഞ്ച്": date(1985, 6, 25), "in ten days": date(2026, 12, 7)}.items():
        assert p(text, today) == want, text
    assert p("have you eaten?", today) is None and p("one two three", today) is None


def test_dates_as_malayalis_say_them():
    from datetime import date
    from backend import textutil as tu
    today = date(2026, 11, 27)
    want = date(2003, 4, 30)
    for t in ("മുപ്പതാം തീയതി ഏപ്രിൽ രണ്ടായിരത്തി മൂന്നിൽ", "ഏപ്രിൽ മുപ്പതിന്, 2003", "30-ാം തീയതി ഏപ്രിൽ 2003",
              "muppathu april randayirathi moonu", "തേർട്ടി ഏപ്രിൽ ടൂ തൗസൻഡ് ത്രീ", "three zero zero four two zero zero three",
              "മൂന്ന് പൂജ്യം പൂജ്യം നാല് രണ്ട് പൂജ്യം പൂജ്യം മൂന്ന്"):
        assert tu.parse_date(t, today) == want, t
    assert tu.parse_year_only("ആയിരത്തി തൊള്ളായിരത്തി അമ്പതിൽ ജനിച്ചു", today) == 1950 and tu.parse_year_only("30-04-1950", today) is None
    assert tu.parse_age("എനിക്ക് 75 വയസ്സ്", today) == 75 and tu.parse_age("seventy five years old", today) == 75


def test_a_birth_year_or_an_age_is_accepted_and_written_as_just_the_year():
    from backend import flow
    S = type("S", (), {"today": lambda self: __import__("datetime").date(2026, 11, 27)})()
    f = flow.FIELDS["dob_aadhaar"]
    for text in ("1950", "nineteen fifty", "എനിക്ക് 76 വയസ്സ്", "76 years old"):
        v = flow.parse_field(S, f, text)
        assert v and v["approx"] and v["v"] == "1950-01-01" and "year only" in v["en"], text
    assert "year" in flow.parse_field(S, f, "30 April")["error"][1]
    assert flow.parse_field(S, f, "30.4.50")["v"] == "1950-04-30"                    # a two-digit year for an elderly person is 19xx
    from backend import letters
    assert letters.val({"dob_aadhaar": v}, "dob_aadhaar") == "1950" and letters._val_en({"dob_aadhaar": v}, "dob_aadhaar") == "1950"
