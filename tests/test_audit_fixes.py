"""Things found in the end-to-end audit (Malayalam months, home-delivery phrases, English name edits, small phones) and fixed; each stays fixed."""
from datetime import date

import pytest

from backend import edits, llm
from backend import textutil as tu

TODAY = date(2026, 11, 23)


@pytest.mark.parametrize("text,ym", [
    ("മാർച്ച് 2026", "2026-03"), ("മാർച്ച്", "2026-03"), ("2026 മാർച്ച്", "2026-03"), ("മാർച്ച് മാസം", "2026-03"), ("മാർച്ച് മുതൽ", "2026-03"),
    ("മാർച്ചിൽ", "2026-03"), ("മാർച്ച് മാസത്തിൽ", "2026-03"), ("മാര്‍ച്ച്", "2026-03"), ("ഒക്ടോബർ", "2026-10"), ("ഒക്ടോബറിൽ", "2026-10"),
    ("ജൂൺ", "2026-06"), ("ജൂണിൽ", "2026-06"), ("മേയിൽ", "2026-05"), ("ഡിസംബറിൽ", "2025-12"),
    ("this month", "2026-11"), ("ഈ മാസം", "2026-11"), ("3/2026", "2026-03"), ("03-2026", "2026-03"),
    ("രണ്ട് മാസം മുമ്പ്", "2026-09"), ("കഴിഞ്ഞ മാസം", "2026-10"), ("March 2026", "2026-03"), ("last month", "2026-10")])
def test_the_month_the_pension_stopped_in_every_way_it_is_said(text, ym):
    assert tu.parse_month(text, TODAY)[0] == ym


@pytest.mark.parametrize("text,n", [("അമ്പത്തഞ്ച്", "55"), ("ഇരുപത്തഞ്ച്", "25"), ("മുപ്പത്തൊന്ന്", "31"), ("അമ്പത്തിയഞ്ച്", "55"),
                                    ("ആയിരത്തി തൊള്ളായിരത്തി അമ്പത്തഞ്ച്", "1955"), ("ആയിരത്തി തൊള്ളായിരത്തി അമ്പത്തിയഞ്ച്", "1955")])
def test_colloquial_malayalam_number_words(text, n):
    assert tu.numwords_to_digits(text) == n
    if len(n) == 4:
        assert tu.parse_year_only(text, TODAY) == int(n)


@pytest.mark.parametrize("text,want", [
    ("വീട്ടിൽ പെൻഷൻ എത്തിക്കുന്നത് നിന്നു", "doorstep_ended"), ("ഹോം ഡെലിവറി നിർത്തി", "doorstep_ended"), ("pension veettil kittunnilla", "doorstep_ended"),
    ("ബാങ്കിൽ പോകണോ ഇനി പെൻഷന്", "doorstep_ended"), ("സ്റ്റാറ്റസ് നോക്കണം", "pension_check"), ("പെൻഷൻ ലിസ്റ്റിൽ പേരുണ്ടോ", "pension_check"),
    ("they rejected my application unfairly", "complaint"), ("എന്റെ അപേക്ഷ തള്ളി", "complaint"), ("ജീവൻ രേഖ", "mustering_due"),
    ("എന്റെ പെൻഷൻ നിന്നു", "pension_stopped"), ("പെൻഷൻ കിട്ടുന്നില്ല", "pension_stopped"), ("my pension stopped", "pension_stopped")])
def test_situations_are_told_apart_by_the_word_rules(text, want):
    assert llm.classify(text)["case_type"] == want


@pytest.mark.parametrize("text,y", [
    ("change the name at the end to Mary Joseph", "Mary Joseph"), ("my name is Hima", "Hima"), ("make the name Hima P", "Hima P"),
    ("name should be Hima", "Hima"), ("the name should be Hima Pillai", "Hima Pillai"), ("ഒപ്പിന്റെ ഭാഗത്ത് ഹിമ എന്ന് മതി", "ഹിമ")])
def test_ways_of_saying_what_the_name_should_be(text, y):
    r = edits.parse(text, ["Mary Thomas", "Kodungallur Municipality"])
    assert r and r["y"] == y and not r["x"] and r["at_end"]


@pytest.mark.parametrize("text", ["name is wrong", "the name is incorrect", "nothing", "it's fine", "my name is not correct"])
def test_remarks_about_the_name_are_not_taken_as_a_new_name(text):
    r = edits.parse(text, ["Mary Thomas"])
    assert not r or (r.get("loose") and r["y"] != "wrong")


def test_a_home_delivery_sentence_with_stopped_words_is_one_problem_not_two():
    for text in ["വീട്ടിൽ പെൻഷൻ എത്തിക്കുന്നത് നിന്നു", "ഹോം ഡെലിവറി നിർത്തി", "pension is not delivered at home any more"]:
        r = llm.classify(text)
        assert r["case_type"] == "doorstep_ended" and not r["slots"].get("_queued"), (text, r)


def test_the_malayalam_home_delivery_phrase_goes_straight_to_its_own_questions():
    from tests.test_flow import Chat, onboard
    c = Chat(); onboard(c)
    c.say("വീട്ടിൽ പെൻഷൻ എത്തിക്കുന്നത് നിന്നു")
    assert c.view["ui"]["field"] == "aadhaar_linked"
    c.say("ഇല്ല"); c.say("അല്ല")                                     # two yes / no questions, each taken at once
    assert c.stage == "guide_steps" and "Step 1 of 4" in c.view["reply"]["en"]          # the bank steps, not an offer of a second problem


@pytest.mark.parametrize("text,want", [("ബന്ധിപ്പിച്ചിട്ടില്ല", "no"), ("ലിങ്ക് ചെയ്തിട്ടില്ല", "no"), ("not linked", "no"), ("it hasn't been linked", "no"), ("ഇല്ല", "no"),
                                       ("അതെ", "yes"), ("yes", "yes"), ("അറിയില്ല", "unsure"), ("not sure", "unsure")])
def test_is_the_account_linked_in_natural_words(text, want):
    from backend import flow
    assert flow.parse_choice(flow.FIELDS["aadhaar_linked"], text)["v"] == want
