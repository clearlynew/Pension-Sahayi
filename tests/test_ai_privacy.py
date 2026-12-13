"""Nothing that identifies the person reaches the AI model: saved names, places, dates of birth and numbers are swapped for placeholders
before every call and put back into the answer; long digit runs (Aadhaar, phone, account numbers) and e-mail addresses are always hidden."""
import json

from tests.test_flow import Chat, client  # noqa: F401  (also sets up the temp DB and env)

from backend import db, flow, llm


def stand_in(monkeypatch, answer):
    seen = []

    def fake(text, system=None, boost=1):
        seen.append(text)
        return json.dumps(answer(text))
    monkeypatch.setitem(llm.PROVIDERS, "groq", fake)
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setattr(llm, "_down_until", 0)
    return seen


def test_placeholders_go_out_and_real_values_come_back():
    p = llm.Private([("NAME", "Mary Joseph"), ("PLACE", "Kodungallur Municipality"), ("NAME", "മേരി ജോസഫ്")])
    out = p.mask("Mary Joseph of Kodungallur, aadhaar 1234 5678 9012, phone 9847012345, mail me@x.org, മേരി ജോസഫ് here; pension 1600")
    for secret in ("Mary", "Joseph", "Kodungallur", "1234", "9847012345", "me@x.org", "മേരി"):
        assert secret not in out
    assert "1600" in out and "[NAME1]" in out and "Municipality" not in out.replace("[PLACE1]", "")
    assert p.unmask({"a": [out], "b": 3}) == {"a": [p.unmask(out)], "b": 3}
    assert p.unmask(out).startswith("Mary Joseph of Kodungallur, aadhaar 1234 5678 9012, phone 9847012345")
    assert llm.Private([]).mask("call 9847012345") == "call [NUM1]"               # numbers are hidden even with nothing saved


def test_every_model_call_in_a_conversation_is_masked_and_answers_are_restored(monkeypatch):
    ch = Chat()
    with db.conn() as c:
        S = flow.Sess(c, ch.sid)
        S.ctx["profile"]["name"] = {"v": "Mary Joseph", "ml": "മേരി ജോസഫ്", "en": "Mary Joseph"}
        S.ctx["profile"]["local_body"] = {"v": "Kodungallur Municipality", "ml": "കൊടുങ്ങല്ലൂർ നഗരസഭ", "en": "Kodungallur Municipality"}
        S.save()
    seen = stand_in(monkeypatch, lambda text: {"case_type": "pension_stopped", "confidence": 0.9, "t": text})
    ch.say("Mary Joseph from Kodungallur here, my pension has stopped, my phone is 9847012345")
    assert seen, "the model was asked"
    for text in seen:
        for secret in ("Mary", "Joseph", "Kodungallur", "9847012345"):
            assert secret not in text, text
    with db.conn() as c:                                                        # and the answer comes back with the real values
        tok = llm.private_source.set(lambda: flow.private_values(flow.Sess(c, ch.sid)))
        try:
            assert llm.translate("Mary Joseph lives in Kodungallur", "ml") == "Mary Joseph lives in Kodungallur"
        finally:
            llm.private_source.reset(tok)
    assert "Mary" not in seen[-1]


def test_a_failed_lookup_still_hides_numbers(monkeypatch):
    seen = stand_in(monkeypatch, lambda text: {"t": "ok"})

    def broken():
        raise RuntimeError("db gone")
    tok = llm.private_source.set(broken)
    try:
        llm.translate("my aadhaar is 123456789012", "ml")
    finally:
        llm.private_source.reset(tok)
    assert "123456789012" not in seen[-1]
