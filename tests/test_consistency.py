"""Found by the consistency check (same flows with and without a model): the model's guess must not change where a letter goes,
"yes" is not a name, and "what should I do next?" / "show me the letter" get a real answer with or without a model."""
import os
import tempfile

os.environ.setdefault("PS_DB", os.path.join(tempfile.mkdtemp(), "t.db"))
os.environ["RL_SIGNUP"] = "0"; os.environ["RL_TURN"] = "0"

from fastapi.testclient import TestClient  # noqa: E402

from backend import db, flow  # noqa: E402
from backend.main import app  # noqa: E402

client = TestClient(app)


def demo(who):
    d = client.post("/api/auth/demo", json={"who": who}).json()
    return d["token"], d["session_id"]


def say(tok, sid, text):
    return client.post("/api/turn", json={"session_id": sid, "text": text}, headers={"Authorization": "Bearer " + tok}).json()["view"]


def test_a_guessed_pension_type_is_asked_not_taken():
    _, sid = demo("fresh")
    with db.conn() as c:
        S = flow.Sess(c, sid)
        v = flow.start_case(S, "pension_stopped", {"pension_type": "welfare pension"}, "my pension stopped")   # what the model guessed
        assert v["ui"].get("field") == "pension_type"                  # asked, so Mary can say "fisheries" and reach the right office


def test_a_pension_type_she_named_is_still_taken():
    _, sid = demo("fresh")
    with db.conn() as c:
        S = flow.Sess(c, sid)
        flow.start_case(S, "pension_stopped", {"pension_type": "fisheries pension"}, "my fisheries pension stopped")
        assert S.ctx["case"]["slots"]["pension_type"]["v"] == "fisheries"


def test_yes_is_not_a_name_but_sheri_may_be():
    _, sid = demo("fresh")
    with db.conn() as c:
        S = flow.Sess(c, sid)
        f = flow.FIELDS["aadhaar_name"]
        for w in ("yes", "ശരി", "no", "okay"):
            assert flow.parse_field(S, f, w) is None, w
        assert flow.parse_field(S, f, "Sheri")["v"] == "Sheri"


def test_what_next_and_show_the_letter():
    tok, sid = demo("rahul")
    assert "waiting for your yes" in say(tok, sid, "what should I do next")["reply"]["en"]
    assert "waiting for your yes" in say(tok, sid, "ഇനി എന്ത് ചെയ്യണം")["reply"]["en"]
    assert say(tok, sid, "show me the letter")["stage"] == "letter_review"
    tok, sid = demo("lakshmi")
    assert "All your letters are sent" in say(tok, sid, "show me the letter")["reply"]["en"]


def test_wait_and_later_at_the_send_step():
    def at_review():
        d = client.post("/api/auth/demo", json={"who": "rahul"}).json(); tok, sid = d["token"], d["session_id"]
        c = next(c for c in d["cases"] if c["type"] == "complaint"); a = next(a for a in c["actions"] if a["key"] == "review")
        client.post("/api/turn", json={"session_id": sid, **a["do"]}, headers={"Authorization": "Bearer " + tok})
        return tok, sid
    tok, sid = at_review()
    v = say(tok, sid, "wait")
    assert v["stage"] == "letter_review" and "take your time" in v["reply"]["en"]
    tok, sid = at_review()
    v = say(tok, sid, "later")
    assert v["stage"] == "idle" and "draft" in v["reply"]["en"] and "sent" not in v["reply"]["en"].replace("send my", "")


def test_non_answers_are_not_names():
    _, sid = demo("fresh")
    with db.conn() as c:
        S = flow.Sess(c, sid)
        f = flow.FIELDS["aadhaar_name"]
        for w in ("wait what", "യെസ്"):
            assert flow.parse_field(S, f, w) is None, w
        for w in ("I don't know", "skip", "അറിയില്ല"):                 # told where to find the name, not just "say it again"
            assert "Aadhaar card" in flow.parse_field(S, f, w)["error"][1], w


def test_who_are_you_and_the_amount_are_answered_without_a_model():
    tok, sid = demo("fresh")
    assert "prototype assistant" in say(tok, sid, "are you ChatGPT")["reply"]["en"]
    assert "2000 rupees" in say(tok, sid, "how much is the pension amount")["reply"]["en"]
    assert "2000 രൂപ" in say(tok, sid, "പെൻഷൻ തുക എത്രയാണ്")["reply"]["ml"]


def test_a_correction_goes_to_the_question_it_answers():
    tok, sid = demo("fresh")
    say(tok, sid, "my widow pension stopped"); say(tok, sid, "Kamalakshi Amma")
    v = say(tok, sid, "no, it is old age pension")
    assert "Old age pension" in v["reply"]["en"] and "It Widow" not in v["reply"]["en"]
    v = say(tok, sid, "yes")
    assert "Kamalakshi Amma, is that right?" in v["reply"]["en"]          # back to the name, unchanged


def test_mary_is_a_name_not_march():
    from backend import textutil as tu
    assert tu.month_of("mary") is None and tu.month_of("augustine") is None
    assert tu.month_of("march") == 3 and tu.month_of("augustil") == 8 and tu.month_of("sept") == 9


def test_side_questions_on_yes_no_screens():
    tok, sid = demo("mary")
    v = say(tok, sid, "what happens next?")
    assert v["stage"] == "proposal" and "If you say yes" in v["reply"]["en"]
    assert say(tok, sid, "haan")["stage"] == "letter_review"


def test_add_to_the_letter_is_an_edit_not_a_no():
    d = client.post("/api/auth/demo", json={"who": "rahul"}).json(); tok, sid = d["token"], d["session_id"]
    c = next(c for c in d["cases"] if c["type"] == "complaint"); a = next(a for a in c["actions"] if a["key"] == "review")
    client.post("/api/turn", json={"session_id": sid, **a["do"]}, headers={"Authorization": "Bearer " + tok})
    v = say(tok, sid, "add that I am 78 and cannot walk")
    assert "I am 78 and cannot walk" in v["reply"]["en"] and "will not send" not in v["reply"]["en"]
    tok, sid = d["token"], d["session_id"]
    assert say(tok, sid, "aa")["stage"] in ("confirm", "letter_review")      # a bare "aa" never sends


def test_manglish_pension_types_and_spoken_choices():
    for word, en in (("vidhava", "Widow"), ("vardhakya pension", "Old age"), ("bhinnasheshi", "Disability")):
        tok, sid = demo("fresh")
        say(tok, sid, "my pension stopped")
        assert en in say(tok, sid, word)["reply"]["en"], word
    tok, sid = demo("fresh")
    for w in ("my pension stopped", "blah", "xyz"):
        v = say(tok, sid, w)
    assert "Please say one of these" in v["reply"]["en"]


def test_dates_are_spoken_as_words():
    from backend import textutil as tu
    assert tu.dates_in_words("by 28/12/2026.", "en") == "by 28 December 2026."
    assert tu.dates_in_words("26/02/2027-നകം", "ml") == "2027 ഫെബ്രുവരി 26-നകം"


def test_side_questions_on_ask_and_confirm_screens():
    tok, sid = demo("fresh")
    say(tok, sid, "my widow pension stopped")
    v = say(tok, sid, "how much is the pension?")                       # on "what is the name on your Aadhaar?"
    assert "2000 rupees" in v["reply"]["en"] and v["stage"] == "ask"
    say(tok, sid, "Kamalakshi Amma")
    v = say(tok, sid, "what should I do next?")                         # on "Kamalakshi Amma, is that right?"
    assert v["stage"] == "confirm" and "Kamalakshi Amma, is that right?" in v["reply"]["en"]
    assert "answer this question" in v["reply"]["en"]
    v = say(tok, sid, "who are you?")                                   # a second side question does not pile up on the first
    assert "answer this question" not in v["reply"]["en"] and v["reply"]["en"].endswith("Kamalakshi Amma, is that right?")
