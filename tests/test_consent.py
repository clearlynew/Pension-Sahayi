"""Consent safety rule: a yes must be short and unambiguous, otherwise it is not a yes and the app asks again."""
import pytest

from backend.textutil import yes_no


@pytest.mark.parametrize("text", [
    "yes", "ok", "correct", "that's right", "yes please", "ശരി", "അതെ", "അയച്ചോളൂ", "sheri",
    "yes go ahead and send the letter to the office now",          # long, but says "send" outright
])
def test_plain_yes_still_counts(text):
    assert yes_no(text) == "yes"


@pytest.mark.parametrize("text", [
    "yes but the date is wrong", "ok wait", "hold on, that's right", "correct, actually", "sure, one second",
    "ശരി, പക്ഷേ പേര് തെറ്റാണ്", "ശരി ഒന്ന് നിൽക്കൂ", "sheri pakshe",
    "yes go ahead but first fix the name",                        # explicit yes, but mixed
])
def test_a_yes_mixed_with_a_hesitation_is_never_a_yes(text):
    assert yes_no(text) != "yes"          # None (ask again), or "no" when the rest of the sentence says something is wrong


@pytest.mark.parametrize("text", [
    "I think the name you wrote is right but the village is not",
    "my son said the letter is fine to read out to the officer",
])
def test_a_long_sentence_with_only_a_yes_like_word_is_not_a_yes(text):
    assert yes_no(text) != "yes"


def test_no_and_change_are_untouched():
    assert yes_no("wait no") == "no"
    assert yes_no("no, don't send it") == "no"
    assert yes_no("I want to change something") == "change"
