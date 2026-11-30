"""Ordinary spoken change requests, understood by the word rules with no model."""
import pytest

from backend import edits

SAID = [
    ("I want my full name at the end of the letter instead of just Mary I want it to be Mary Joseph.", "Mary", "Mary Joseph", True),
    ("i want it to be mary joseph instead of just mary", "mary", "mary joseph", False),
    ("the name at the end should say Mary Joseph not just Mary", "Mary", "Mary Joseph", True),
    ("at the end of the letter it says Mary but make it Mary Joseph", "Mary", "Mary Joseph", True),
    ("put mary joseph instead of mary at the end", "mary", "mary joseph", True),
]


@pytest.mark.parametrize("text,x,y,at_end", SAID)
def test_natural_sentences_are_read_as_a_replacement(text, x, y, at_end):
    r = edits.parse(text)
    assert r and r["x"] == x and r["y"] == y and r["at_end"] is at_end


def test_the_full_name_sentence_changes_the_name_at_the_end_of_the_letter():
    from tests.test_flow import Chat, onboard
    from tests.test_options import finish_complaint
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("change")
    c.say("I want my full name at the end of the letter instead of just Mary Thomas I want it to be Mary Thomas Joseph.")
    assert c.stage == "letter_review"
    body = c.view["ui"]["letter"]["body"]
    assert "Mary Thomas Joseph" in body and "കൂടുതൽ വിവരം" not in body


def test_a_guess_that_finds_nothing_in_the_letter_is_kept_as_a_note():
    from tests.test_flow import Chat, onboard
    from tests.test_options import finish_complaint
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("change")
    c.say("I want a reply instead of waiting")
    assert c.stage == "confirm" and "Shall I add this to the letter" in c.view["reply"]["en"]       # not "I could not find 'waiting'"


def test_the_language_model_is_given_the_letters_details_retried_once_and_checked(monkeypatch):
    from backend import llm
    calls = []

    def fake(text, system=None, boost=1):
        calls.append((text, boost))
        if boost == 1:
            return "I think the user wants {  (thinking, cut off"             # a thinking model run out of room: no usable JSON
        return 'reasoning {not json} ... {"x": "Mary", "y": "Mary Joseph", "at_end": true}'

    monkeypatch.setitem(llm.PROVIDERS, "groq", fake)
    monkeypatch.setenv("GROQ_API_KEY", "k"); monkeypatch.delenv("LLM_PROVIDER", raising=False)
    r = llm.parse_edit("make it my whole name", {"name": "Mary"})
    assert r == {"x": "Mary", "y": "Mary Joseph", "at_end": True, "loose": True}
    assert len(calls) == 2 and calls[1][1] == 2 and "LETTER DETAILS: name: Mary" in calls[0][0]           # retried once with more room


def test_a_thinking_model_gets_more_room_by_default_and_the_setting_wins(monkeypatch):
    from backend import llm
    monkeypatch.delenv("LLM_MAX_TOKENS", raising=False)
    monkeypatch.setenv("BEDROCK_MODEL_ID", "openai.gpt-oss-120b-1:0"); monkeypatch.delenv("LLM_MODEL", raising=False)
    assert llm._max_tokens() == 1500 and llm._max_tokens(2) == 3000
    monkeypatch.setenv("BEDROCK_MODEL_ID", "amazon.nova-pro-v1:0")
    assert llm._max_tokens() == 400
    monkeypatch.setenv("LLM_MAX_TOKENS", "9000")
    assert llm._max_tokens() == 4000                                      # capped


def test_the_last_json_object_in_a_reply_is_the_answer():
    from backend import llm
    assert llm._extract_json('thinking {"a": 1} more thinking {"x": "Mary", "y": "Mary Joseph"}') == {"x": "Mary", "y": "Mary Joseph"}
    assert llm._extract_json("no json here") is None


def test_the_health_check_also_tests_the_change_request_job(monkeypatch):
    from backend import llm
    good = '{"case_type":"pension_stopped","confidence":0.9,"unclear":false,"slots":{},"reply_ml":"ശരി"}'

    def fake(text, system=None, boost=1):
        return '{"x": "Mary", "y": "Mary Joseph", "at_end": true}' if "SAID:" in text else good

    monkeypatch.setitem(llm.PROVIDERS, "groq", fake)
    monkeypatch.setenv("GROQ_API_KEY", "k"); monkeypatch.delenv("LLM_PROVIDER", raising=False)
    r = llm.ping()
    assert r["ok"] and r["edit_ok"] is True and r["max_tokens"] >= 400


def test_a_name_change_said_in_malayalam_or_typed_malayalam_is_understood():
    from backend import edits
    known = ["Mary", "Kodungallur Municipality"]
    for said in ["പേര് മേരി ജോസഫ് ആക്കൂ", "പേര് മേരി ജോസഫ് എന്നാക്കണം", "മേരിയുടെ പേര് മേരി ജോസഫ് എന്ന് മാറ്റണം", "പേര് മാറ്റണം, മേരി ജോസഫ്",
                 "അവസാനം പേര് മേരി ജോസഫ് എന്ന് മാറ്റൂ", "എന്റെ പേര് മേരി ജോസഫ് ആണ്"]:
        r = edits.parse(said, known)
        assert r and r["y"] == "മേരി ജോസഫ്" and not r["x"] and r["at_end"], said
    r = edits.parse("ente peru Mary Josef ennu maattu", known)
    assert r and r["y"] == "Mary Josef" and not r["x"]
    assert edits.parse("പേര് മാറ്റണം", known) is None                              # no new name said: nothing to apply


def test_names_are_always_kept_in_english_letters():
    from backend.flow import clean_name
    from backend.translit_ml import to_latin_name
    assert to_latin_name("മേരി ജോസഫ്") == "Mary Joseph" and to_latin_name("ലക്ഷ്മി ദേവി") == "Lakshmi Devi" and to_latin_name("കുഞ്ഞമ്മ") == "Kunjamma"
    assert to_latin_name("Hima P") == "Hima P"
    assert clean_name("ഹിമ") == "Hima" and clean_name("my name is Hima") == "Hima"
