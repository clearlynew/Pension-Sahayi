"""First run: "Who is using this?" on the home screen, choices taken without "is that right?", "Question 3 of 6", spoken help and the tour."""
from pathlib import Path

from tests.test_flow import Chat, onboard

STATIC = Path(__file__).resolve().parent.parent / "static"
JS = (STATIC / "app.js").read_text(encoding="utf8")
HTML = (STATIC / "index.html").read_text(encoding="utf8")


# ---- who is using this --------------------------------------------------------------------------
def test_the_home_screen_choice_comes_with_the_consent_and_the_question_is_not_asked_again():
    c = Chat()
    c.say(None, action="answer", value="yes", who="caregiver")
    assert c.stage == "ask" and c.view["ui"]["field"] == "name" and "pensioner's name" in c.view["reply"]["en"]
    assert [ch["value"]["en"] for ch in c.view["saved"] if ch["field"] == "role"] == ["Caregiver / family"]


def test_without_the_choice_or_with_a_strange_one_the_question_is_asked():
    for kw in ({}, {"who": "admin"}):
        c = Chat()
        c.say("yes", **kw)
        assert c.view["ui"]["field"] == "role"


def test_the_choice_is_only_used_with_the_consent():
    c = Chat(); onboard(c)
    c.say("my pension stopped", who="caregiver")
    assert [ch["value"]["en"] for ch in c.view["saved"] if ch["field"] == "role"] == ["Pensioner"]


def test_the_app_asks_before_sign_in_and_sends_it_with_the_consent():
    for idv in ("whoSheet", "tour", "tourRing", "tourNext", "tourSkip", "tourAgain", "screenHelpBtn"):
        assert f'id="{idv}"' in HTML, idv
    assert 'data-role="pensioner"' in HTML and 'data-role="caregiver"' in HTML
    assert '$("#startBtn").onclick = () => (token ? enterApp(false) : openWho());' in JS
    assert 'const who = view?.stage === "consent" ? store.get("who") : null;' in JS and 'store.del("who")' in JS


# ---- confirm in proportion to risk ----------------------------------------------------------------
def test_a_short_choice_is_taken_and_said_back_but_names_and_dates_are_confirmed():
    c = Chat(); onboard(c)
    c.say("my pension stopped")
    c.say("widow")
    assert c.stage == "ask" and c.view["ui"]["field"] == "aadhaar_name" and c.view["reply"]["en"].startswith("Okay: Widow pension.")
    c.say("Mary Thomas")
    assert c.stage == "confirm"                                  # a name goes into a letter word for word
    c.say("yes"); c.say("Mary Thomas"); c.say("yes")
    c.say("two months ago")
    assert c.stage == "confirm"                                  # so does a date


def test_a_choice_inside_a_long_sentence_is_still_confirmed():
    c = Chat(); onboard(c)
    c.say("my pension stopped")
    c.say("my mother gets the widow pension from the panchayat")
    assert c.stage == "confirm" and c.view["ui"]["chip"]["value"]["en"] == "Widow pension"


# ---- question 3 of 6 --------------------------------------------------------------------------------
def test_the_questions_of_a_stopped_pension_are_counted():
    c = Chat(); onboard(c)
    assert c.view["progress"] is None                            # onboarding and the idle screen: no count
    c.say("my pension stopped")
    assert c.view["progress"] == {"n": 1, "of": 6}
    c.say("widow")
    assert c.view["progress"] == {"n": 2, "of": 6}
    c.say("Mary Thomas")
    assert c.view["progress"] == {"n": 2, "of": 6}               # "is that right?" belongs to the same question
    assert "q-progress" in JS and "Question ${n} of ${of}" in JS


def test_short_problems_are_not_counted():
    c = Chat(); onboard(c)
    c.say("മസ്റ്ററിംഗ് വേണം")
    assert c.view["progress"] is None                            # one question: nothing to count


# ---- spoken help and the tour ------------------------------------------------------------------------
def test_spoken_help_is_a_setting():
    assert '$("#screenHelpBtn").onclick' in JS and 'store.set("screenhelp"' in JS


def test_the_tour_points_at_three_things_once_per_device():
    i = JS.index("const TOUR = [")
    assert [at for at in ('"#micBtn"', '"#helpBtn"', '".tabs"') if at in JS[i:i + 900]] == ['"#micBtn"', '"#helpBtn"', '".tabs"']
    assert 'if (fresh && store.get("tour") !== "done") await runTour();' in JS and 'store.set("tour", "done")' in JS
    assert '"#whoSheet", "#tour"' in JS                          # the "Need help?" nudge waits while either is open
