"""The optional family member's mobile number: the country code first, then the number, asked once at sign-up when family are to be kept updated."""
from tests.test_flow import Chat, client, login


def to_family_question(family="അതെ"):
    c = Chat()
    c.say("അതെ"); c.say("pensioner"); c.say("അതെ")
    c.say("Mary Thomas"); c.say("yes")
    c.say("Kodungallur"); c.say("yes")
    c.say(family); c.say("അതെ")
    return c


def give_code(c, said):
    c.say(said)
    assert c.stage == "confirm", said
    c.say("yes")


def test_the_country_code_is_asked_first_then_the_number_separately_and_both_can_be_skipped():
    c = to_family_question()
    assert c.view["ui"]["field"] == "family_cc" and c.view["ui"]["optional"] and "country code" in c.view["reply"]["en"]
    give_code(c, "91")
    assert c.view["ui"]["field"] == "family_phone" and "without the country code" in c.view["reply"]["en"]
    c.say("skip")
    if c.stage == "confirm":
        c.say("yes")
    assert c.stage == "idle"
    c = to_family_question()
    c.say("skip")                                                                  # no country code: no number is asked either
    if c.stage == "confirm":
        c.say("yes")
    assert c.stage == "idle" and c.view["reply"]["en"].startswith("Hello")


def test_no_questions_about_a_number_when_family_are_not_to_be_kept_updated():
    c = to_family_question(family="വേണ്ട")
    assert c.stage == "idle" and c.view["ui"].get("field") not in ("family_cc", "family_phone")


def test_country_codes_said_as_digits_words_or_the_country_name():
    for said, code in [("91", "91"), ("+971", "971"), ("country code 966", "966"), ("India", "91"), ("ഇന്ത്യ", "91"), ("Dubai", "971"), ("ഖത്തർ", "974"),
                       ("plus four four", "44"), ("nine seven one", "971"), ("USA", "1")]:
        c = to_family_question()
        c.say(said)
        assert c.stage == "confirm" and "plus" in c.view["reply"]["en"], said
        c.say("yes")
        chip = next(x for x in c.view["saved"] if x["field"] == "family_cc")
        assert chip["value"]["en"] == "+" + code, said
    c = to_family_question()
    c.say("banana")
    assert c.stage == "ask" and "did not catch the country code" in c.view["reply"]["en"]


def test_an_indian_number_is_ten_digits_said_or_typed_and_read_back_digit_by_digit():
    for said in ["9876543210", "98765 43210", "09876543210", "nine eight seven six five four three two one zero",
                 "ഒമ്പത് എട്ട് ഏഴ് ആറ് അഞ്ച് നാല് മൂന്ന് രണ്ട് ഒന്ന് പൂജ്യം"]:
        c = to_family_question()
        give_code(c, "91")
        c.say(said)
        assert c.stage == "confirm", said
        assert "nine eight seven six" in c.view["reply"]["en"], said
        c.say("yes")
        assert c.stage == "idle"
        assert next(x for x in c.view["saved"] if x["field"] == "family_phone")["value"]["en"] == "98765 43210", said
    c = to_family_question()
    give_code(c, "91")
    for wrong in ["12345", "1234567890", "919876543210"]:                           # too short, wrong first digit, country code included
        c.say(wrong)
        assert c.stage == "ask" and "does not look like a mobile number" in c.view["reply"]["en"], wrong
    c.say("9876543210"); c.say("yes")
    assert c.stage == "idle"


def test_a_number_from_another_country_is_accepted_with_its_own_length():
    c = to_family_question()
    give_code(c, "971")
    c.say("502468135"); assert c.stage == "confirm"
    c.say("yes")
    chips = {x["field"]: x["value"]["en"] for x in c.view["saved"]}
    assert chips["family_cc"] == "+971" and chips["family_phone"] == "502468135"


def test_family_updates_can_be_turned_on_later_and_then_the_number_is_asked():
    c = to_family_question(family="വേണ്ട")
    assert c.snap["family"] is False
    c.say(None, action="enable_family")
    assert c.view["ui"]["field"] == "family_cc"
    give_code(c, "91")
    c.say("9876543210"); c.say("yes")
    assert c.stage == "idle" and c.snap["family"] is True


def test_the_consent_says_what_the_number_is_for():
    c = Chat()
    en = c.view["reply"]["en"]
    assert "family member's mobile number is saved too, so that they can be kept updated" in en and "nothing is sent" not in en
