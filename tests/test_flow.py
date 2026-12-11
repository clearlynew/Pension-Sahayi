"""End-to-end dialogue tests against the real FastAPI app (temp DB, no API keys)."""
import os
import tempfile


os.environ["PS_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["PS_TODAY"] = "2026-11-23"
os.environ["RL_SIGNUP"] = "0"; os.environ["RL_TURN"] = "0"       # tests make hundreds of calls; the limiter has its own test
for k in ("ANTHROPIC_API_KEY", "WISPR_API_KEY", "SARVAM_API_KEY"):
    os.environ.pop(k, None)

from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402

client = TestClient(app)


import itertools

_numbers = itertools.count(1)


def login(phone=None):
    """Sign in through the real endpoints (prototype login: any 6 digits). Returns (token, session_id, view)."""
    phone = phone or str(9100000000 + next(_numbers))                      # numbers outside the three fixed demo accounts
    client.post("/api/auth/request", json={"phone": phone})
    v = client.post("/api/auth/verify", json={"phone": phone, "code": "123456"}).json()
    return v["token"], v["session_id"], v["view"]


class Chat:
    def __init__(self):
        self.token, self.sid, self.view = login()
        self.snap = {}
        client.headers["Authorization"] = f"Bearer {self.token}"

    def say(self, text=None, **kw):
        client.headers["Authorization"] = f"Bearer {self.token}"     # tests call the API as whoever spoke last
        r = client.post("/api/turn", json={"session_id": self.sid, "text": text, **kw}).json()
        self.view = r["view"]
        self.snap = r
        return self.view

    def ans(self, text):
        """Answer, and say yes to "is that right?" if it is asked (a pick from a short list is taken without it)."""
        self.say(text)
        return self.say("yes") if self.stage == "confirm" else self.view

    @property
    def ml(self):
        return self.view["reply"]["ml"]

    @property
    def stage(self):
        return self.view["stage"]


def onboard(chat, role="pensioner", family="അതെ"):
    chat.say("അതെ")                      # consent
    assert chat.stage == "ask"
    chat.ans(role)                       # a choice: taken at once, no "is that right?"
    chat.say("Mary Thomas"); chat.say("yes")
    chat.say("Kodungallur"); chat.say("yes")
    v = chat.ans(family)
    if chat.view["ui"].get("field") == "family_cc":         # only asked when family are to be kept updated; skipped here (so no number is asked either)
        assert "country code" in chat.view["reply"]["en"] and chat.view["ui"]["optional"]
        v = chat.say("skip")
        if chat.stage == "confirm":
            v = chat.say("yes")
    assert v["reply"]["ml"] == "നമസ്കാരം. പെൻഷനുമായി ബന്ധപ്പെട്ട് എന്താണ് പ്രശ്നം?"


def test_consent_required_and_delete():
    c = Chat()
    assert c.stage == "consent" and "സമ്മതമാണോ" in c.ml
    c.say("വേണ്ട")
    assert c.stage == "declined"
    c.say(None, action="pick", value="again")
    assert c.stage == "consent"
    c.say("yes")
    c.say("delete my data")
    assert c.stage == "delete_confirm"
    r = c.say("yes")
    assert r.get("deleted")
    assert client.get(f"/api/session/{c.sid}").status_code == 401        # the account and its login were erased too


def test_confirm_before_next_question_and_correction():
    c = Chat()
    c.say("yes")
    c.say("pensioner")                    # a pick from a short list: said back and taken, no "is that right?"
    assert c.stage == "ask" and c.view["ui"]["field"] == "name" and c.view["reply"]["en"].startswith("Okay: Pensioner.")
    assert any(ch["field"] == "role" for ch in c.view["saved"])            # still editable on its chip
    c.say("Mery")
    assert c.stage == "confirm"
    c.say("അല്ല, Mary")                    # correction re-confirms, does not advance
    assert c.stage == "confirm" and c.view["ui"]["chip"]["value"]["en"] == "Mary"
    c.say("yes")
    assert c.view["ui"]["field"] == "local_body"


def test_fisheries_example_end_to_end():
    c = Chat(); onboard(c)
    c.say("My fisheries pension stopped two months ago.")
    # pension type was heard -> still confirmed as a chip before anything else
    assert c.stage == "confirm" and c.view["ui"]["chip"]["field"] == "pension_type"
    c.say("yes")
    assert c.view["ui"]["field"] == "aadhaar_name"
    c.say("K. Mary"); assert c.stage == "confirm"; c.say("yes")
    c.say("Kunjumol Mary"); c.say("yes")
    assert c.view["ui"]["chip"]["field"] == "month_stopped"      # prefilled from the first sentence
    c.say("yes")
    assert c.view["ui"]["field"] == "dob_aadhaar"
    c.say("അറിയില്ല"); c.say("yes")                              # optional DOB skipped (confirmed)
    assert c.stage == "letter_offer"
    assert "ഇനിഷ്യൽ" in c.ml and "ഫിഷറീസ് ബോർഡ്" in c.ml
    c.say("yes")
    assert c.stage == "letter_review" and "ജില്ലാ ഓഫീസർ, ഫിഷറീസ് ബോർഡ്" in c.ml
    assert "ഇത് അയയ്ക്കട്ടെ? 'ശരി', 'മാറ്റണം', അല്ലെങ്കിൽ 'വേണ്ട' എന്ന് പറയൂ." in c.ml
    # family saw the draft BEFORE the final yes, and has not approved it
    feed = client.get(f"/api/session/{c.sid}").json()["feed"]
    assert [f["kind"] for f in feed] == ["draft"]
    lid = feed[0]["letter_id"]
    r = client.post("/api/family/seen", json={"session_id": c.sid, "letter_id": lid}).json()
    assert [f["kind"] for f in r["feed"]] == ["draft", "family_ack"]
    assert c.view["stage"] == "letter_review"
    c.say("ശരി")
    assert c.stage == "idle" and "APP-LOCAL" not in c.ml     # the app's own case ID is shown on screen, not read out
    assert "not a government reference" in c.view["reply"]["en"]
    ref = c.view["reference"]
    assert ref.startswith("APP-LOCAL-")
    cases = c.snap["cases"]
    assert cases[0]["status"] == "Waiting" and [e["status"] for e in cases[0]["events"]][-2:] == ["Submitted", "Waiting"]
    assert "15" not in c.ml  # dates in words
    feed = c.snap["feed"]
    assert feed[-1]["kind"] == "submitted"


def test_family_flag_sends_back_and_never_approves():
    c = Chat(); onboard(c)
    c.say("പെൻഷൻ മുടങ്ങി"); c.say("വാർദ്ധക്യ"); c.say("yes")
    c.say("Mary"); c.say("yes"); c.say("Meri"); c.say("yes"); c.say("two months ago"); c.say("yes")
    c.say("വേണ്ട"); c.say("yes")
    c.say("yes")
    assert c.stage == "letter_review"
    lid = c.view["ui"]["letter"]["id"]
    r = client.post("/api/family/flag", json={"session_id": c.sid, "letter_id": lid, "note": "പേര് തെറ്റാണ്"}).json()
    assert r["view"]["stage"] == "letter_change"
    assert "പേര് തെറ്റാണ്" in r["view"]["reply"]["ml"]
    assert r["cases"][0]["status"] == "Drafted"
    c.view = r["view"]
    c.say("ഇത് ഒരു കുറിപ്പ്"); c.say("yes")
    assert c.stage == "letter_review" and "ഇത് ഒരു കുറിപ്പ്" in c.view["ui"]["letter"]["body"]


def test_caregiver_needs_tick():
    c = Chat(); onboard(c, role="caregiver")
    c.say("പെൻഷൻ മുടങ്ങി"); c.say("വിധവ"); c.say("yes")
    c.say("Mary"); c.say("yes"); c.say("Mary"); c.say("yes"); c.say("last month"); c.say("yes")
    c.say("വേണ്ട"); c.say("yes")
    assert c.stage == "letter_offer"
    c.say("yes")
    c.say("ശരി")
    assert c.stage == "letter_review" and c.view["ui"].get("tick_needed")
    c.say(None, action="tick", value=True)
    c.say("ശരി")
    assert c.stage == "idle" and c.view.get("reference")


def test_followup_day15_appeal_day30_and_resolution():
    c = Chat(); onboard(c)
    c.say("complaint about the panchayat office")
    assert c.stage in ("confirm", "ask")
    # drive complaint questions
    while c.stage in ("confirm", "ask"):
        f = c.view["ui"].get("field") or c.view["ui"]["chip"]["field"]
        if c.stage == "confirm":
            c.say("yes")
        else:
            c.say({"office": "Kodungallur Panchayat office", "issue": "no one answers", "since_when": "three months",
                   "desired_action": "release my pension"}[f])
    assert c.stage == "letter_review" and "Kodungallur Panchayat office" in c.ml
    c.say("yes")
    c.snap["cases"][0]["id"]
    r = client.post("/api/fastforward", json={"session_id": c.sid, "days": 15}).json()
    assert r["view"]["stage"] == "proposal" and "ഓർമ്മപ്പെടുത്തൽ കത്ത്" in r["view"]["reply"]["ml"]
    c.view = r["view"]
    c.say("yes")
    assert c.stage == "letter_review"
    c.say("ശരി")
    r = client.post("/api/fastforward", json={"session_id": c.sid, "days": 15}).json()
    assert r["view"] is None                                         # day 30: still inside the 40-day service time, so no formal appeal yet
    r = client.post("/api/fastforward", json={"session_id": c.sid, "days": 10}).json()
    assert r["view"]["stage"] == "proposal" and "ഒന്നാം അപ്പീൽ" in r["view"]["reply"]["ml"]      # day 40: the notified service time has passed
    c.view = r["view"]
    c.say("yes")
    assert "ഡെപ്യൂട്ടി ഡയറക്ടർ" in c.ml
    c.say("ശരി")
    assert c.snap["cases"][0]["status"] == "Escalated"
    c.say("പണം വന്നു")
    assert c.stage == "case_confirm"
    c.say("yes")
    assert c.snap["cases"][0]["status"] == "Resolved"
    assert c.snap["feed"][-1]["kind"] == "resolved"


def test_replied_stops_proposals():
    c = Chat(); onboard(c)
    c.say("പരാതി")
    for a in ("Office X", "bad", "two months", "fix it"):
        c.say("yes") if c.stage == "confirm" else None
        c.say(a); c.say("yes")
    assert c.stage == "letter_review"
    c.say("yes")
    c.say("they replied"); c.say("yes")
    r = client.post("/api/fastforward", json={"session_id": c.sid, "days": 40}).json()
    assert r["view"] is None


def test_mustering_doorstep_document_check():
    c = Chat(); onboard(c)
    c.say("മസ്റ്ററിംഗ് വേണം"); assert c.view["ui"]["field"] == "akshaya_reach"
    c.ans("ഇല്ല")
    assert c.stage == "letter_review" and "വീട്ടിലെത്തി പെൻഷൻ മസ്റ്ററിംഗ്" in c.ml        # cannot reach the centre: a request to the Secretary
    c.say("ശരി")
    assert c.snap["cases"][0]["status"] == "Waiting"
    c.say("doorstep delivery ended")
    c.ans("അറിയില്ല")
    c.ans("അല്ല")                                                     # not bedridden
    assert c.stage == "guide_steps" and "checklist" not in c.view["ui"] and "Step 1 of 4" in c.view["reply"]["en"]   # guided, one step at a time
    assert any(r["text_en"].startswith("Time for the bank visit") for r in c.snap["reminders"])
    for _ in range(4):
        c.say(None, action="answer", value="yes")
    assert c.stage == "idle"
    c.say("I need an income certificate deadline")
    c.say("income certificate"); c.say("yes")
    c.say("15 December 2026"); c.say("yes")
    for _ in range(3):
        c.say(None, action="answer", value="yes")
    rem = [r for r in c.snap["reminders"] if "income" in r["text_en"].lower() or "Only" in r["text_en"]]
    assert len(rem) == 2
    c.say("has my pension come?")
    assert c.stage == "check_steps"
    for _ in range(5):
        c.say("done")
    assert c.stage == "check_result"
    c.say("no"); assert c.stage == "check_to_case"


def test_low_confidence_cards_and_two_failures():
    c = Chat(); onboard(c)
    c.say("xyz abc qrs")                                          # a whole sentence about nothing we know: say what the app is for
    assert c.stage == "idle" and "I can only help with pension matters" in c.view["reply"]["en"]
    c.say("hmm")                                                  # a single word that means nothing: ask again
    assert c.stage == "idle" and "ക്ഷമിക്കണം, വ്യക്തമായില്ല" in c.ml
    c.say("hmm")                                                  # second failure: show the six situations as tap cards
    assert c.view["ui"]["kind"] == "cards" and len(c.view["ui"]["cards"]) == 6
    c.say(None, action="pick", value="mustering_due")
    assert c.view["ui"]["field"] == "akshaya_reach"


def test_privacy_and_language_and_two_problems():
    c = Chat(); onboard(c)
    c.say("മസ്റ്ററിംഗ്, പിന്നെ പരാതിയും ഉണ്ട്")
    assert c.snap  # queued second problem is offered at the end
    assert c.stage == "classify_confirm"      # tie -> "Is this about X?"
    c.say("yes"); c.say("yes")                # "is this about mustering?" yes; "can you reach the centre?" yes (a choice: no confirm step)
    assert c.stage == "queue_offer" and "പരാതി" in c.ml
    # OTP is dropped, never stored
    c.say("no")
    c.say("my otp is 123456")
    assert "ഒടിപി" in c.ml
    c.say("मुझे पेंशन नहीं मिली")
    assert "മലയാളവും ഇംഗ്ലീഷും" in c.ml
    import sqlite3
    dump = "".join(str(r) for r in sqlite3.connect(os.environ["PS_DB"]).execute("select ctx from sessions"))
    assert "123456" not in dump


def test_interrupted_resume():
    c = Chat(); onboard(c)
    c.say("My widow pension stopped")
    sid = c.sid
    v = client.get(f"/api/session/{sid}").json()["view"]
    assert v["resumed"] and v["stage"] == "ask" and v["ui"]["field"] == "aadhaar_name" and "നമുക്ക് നിർത്തിയിടത്തുനിന്ന് തുടരാം" in v["reply"]["ml"]


def test_guided_mode_takes_user_reference():
    c = Chat(); onboard(c)
    client.post("/api/settings", json={"session_id": c.sid, "submit_mode": "guided"})
    c.say("complaint"); 
    for a in ("Office Y", "slow", "a month", "act"):
        c.say(a); c.say("yes")
    c.say("yes")
    assert c.view["ui"]["field"] == "reference"
    c.say("KSMART-2026-777001"); assert c.stage == "confirm"
    c.say("yes")
    assert c.view["reference"] == "KSMART-2026-777001"


def test_stt_endpoint_uses_sarvam(monkeypatch):
    from backend import speech
    seen = {}
    monkeypatch.setattr(speech, "stt", lambda wav, mode=None, lang="ml": seen.setdefault("n", len(wav)) and "അതെ")
    Chat()                                                             # logs in (speech needs a login)
    r = client.post("/api/stt", content=b"RIFF" + b"\0" * 5000, headers={"content-type": "audio/wav"})
    assert r.json() == {"text": "അതെ"} and seen["n"] == 5004
    assert client.post("/api/stt", content=b"").status_code == 400
    monkeypatch.undo()
    assert client.post("/api/stt", content=b"RIFF1234").status_code == 503   # no key -> client falls back to typing


def test_llm_provider_switch_and_fallback(monkeypatch):
    from backend import llm
    good = '{"case_type":"complaint","confidence":0.9,"unclear":false,"slots":{"office":"Ward office"},"reply_ml":"ക്ഷമിക്കണം."}'
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setitem(llm.PROVIDERS, "groq", lambda t: "Sure! " + good)
    r = llm.classify("anything")
    assert r["case_type"] == "complaint" and r["source"] == "groq" and r["slots"]["_queued"] == []
    monkeypatch.setitem(llm.PROVIDERS, "groq", lambda t: "not json")           # bad JSON -> keyword classifier
    assert llm.classify("മസ്റ്ററിംഗ്")["source"] == "rules"
    def boom(t): raise RuntimeError("down")
    monkeypatch.setitem(llm.PROVIDERS, "groq", boom)                            # outage -> keyword classifier
    assert llm.classify("പരാതി")["case_type"] == "complaint"
    monkeypatch.delenv("LLM_PROVIDER"); monkeypatch.setenv("BEDROCK_MODEL_ID", "x")
    assert llm.provider() == "bedrock"


def test_keyword_rules_answer_when_the_model_is_not_sure(monkeypatch):
    from backend import llm
    unsure = '{"case_type":"unsupported","confidence":0.4,"unclear":true,"slots":{},"reply_ml":""}'
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setitem(llm.PROVIDERS, "groq", lambda t: unsure)
    r = llm.classify("pension kittunnilla")                                      # the model shrugs; the keyword rules know it
    assert r["case_type"] == "pension_stopped" and r["source"] == "rules"
    off = llm.classify("ration kada eppol thurakkum")                            # both unsure: still "not a pension problem"
    assert off["case_type"] == "unsupported" and off["source"] == "groq"
    assert client.get("/api/metrics").json()["events"].get("model unsure, keywords used", 0) >= 1


def _to_letter_review(c):
    c.say("complaint")
    for a in ("Office Y", "slow", "a month", "act"):
        c.say(a); c.say("yes")
    assert c.stage == "letter_review"


def test_manglish_send_and_no_changes_and_back():
    c = Chat(); onboard(c); _to_letter_review(c)
    c.say("മാറ്റണം"); assert c.stage == "letter_change"
    c.say("I do not want any changes, go back")           # the reported dead end
    assert c.stage == "letter_review"
    c.say("മാറ്റണം"); c.say("മാറ്റം വേണ്ട")
    assert c.stage == "letter_review"
    c.say("മാറ്റണം"); c.say(None, action="back")
    assert c.stage == "letter_review"
    c.say("ayyicho")                                      # Manglish for "send it"
    assert c.stage == "idle" and c.view["reference"]


def test_a_yes_only_the_model_heard_never_sends_the_letter_it_asks_for_a_clear_yes(monkeypatch):
    from backend import llm
    c = Chat(); onboard(c); _to_letter_review(c)
    monkeypatch.setattr(llm, "understand", lambda text, brief, mem, recent: _u("yes") if text == "പോയിക്കോളൂ" else None)
    c.say("പോയിക്കോളൂ")                                       # the word rules do not know it; the model reads it as yes
    assert c.stage == "letter_review" and not c.view.get("reference")
    assert "please say 'yes' clearly" in c.view["reply"]["en"] and "വ്യക്തമായി" in c.view["reply"]["ml"]
    assert c.view.get("short")                                   # it does not read the whole letter again
    assert all(L["status"] != "sent" for cs in c.snap["cases"] for L in cs["letters"])
    c.say("അതെ")                                                # a clear yes sends it
    assert c.stage == "idle" and c.view["reference"]



def test_back_goes_to_previous_question():
    c = Chat(); onboard(c)
    c.say("complaint")
    c.say("Office Y"); c.say("yes")
    assert c.view["ui"]["field"] == "issue"
    c.say(None, action="back")
    assert c.view["ui"]["field"] == "office" and "Office Y" not in str(c.view["saved"])
    c.say("go back")                                       # first question of the case -> back to the greeting
    assert c.stage == "idle"


def test_undo_replied_and_reopen_resolved():
    c = Chat(); onboard(c); _to_letter_review(c)
    c.say("yes")
    cid = c.snap["cases"][0]["id"]
    c.say(None, action="case_replied", case_id=cid)
    assert c.snap["cases"][0]["replied"] == 1
    c.say(None, action="case_undo_replied", case_id=cid)
    assert c.snap["cases"][0]["replied"] == 0
    c.say(None, action="case_resolved", case_id=cid)
    assert c.snap["cases"][0]["status"] == "Resolved"
    c.say(None, action="case_reopen", case_id=cid)
    assert c.snap["cases"][0]["status"] == "Waiting"
    assert c.snap["feed"][-1]["kind"] == "flag"           # family is told about the correction


def test_letter_uses_numeric_dates_but_is_read_with_words():
    c = Chat(); onboard(c); _to_letter_review(c)
    assert "23 നവംബർ 2026" in c.view["ui"]["letter"]["body"]
    assert "രണ്ടായിരത്തി ഇരുപത്തിയാറ് നവംബർ ഇരുപത്തിമൂന്ന്" in c.ml and "2026" not in c.ml



def test_deep_health_reports_llm_errors(monkeypatch):
    from backend import llm
    monkeypatch.setenv("LLM_PROVIDER", "bedrock")
    def boom(t, system=None): raise RuntimeError("AccessDeniedException: model access not enabled")
    monkeypatch.setitem(llm.PROVIDERS, "bedrock", boom)
    r = client.get("/api/health?deep=1").json()
    assert r["llm_check"]["ok"] is False and "AccessDenied" in r["llm_check"]["error"]
    monkeypatch.setitem(llm.PROVIDERS, "bedrock", lambda t, system=None: '{"case_type":"pension_stopped","confidence":0.9,"unclear":false,"slots":{},"reply_ml":""}')
    assert client.get("/api/health?deep=1").json()["llm_check"]["ok"] is True


def test_sentence_is_not_a_name_and_earlier_letter_can_be_reopened(monkeypatch):
    from backend import llm
    monkeypatch.setattr(llm, "extract_name", lambda t: None)
    c = Chat(); onboard(c)
    c.say("My fisheries pension stopped")                    # the pension named in the sentence is taken at once
    c.say("ഒരു O-യെ ഉള്ളൂ")                          # a remark, not a name
    assert c.stage == "ask" and "വ്യക്തമായില്ല" in c.ml
    c.say("K. Mary")
    assert c.stage == "confirm"
    # a withdrawn draft can be brought back by asking for "my earlier letter"
    c2 = Chat(); onboard(c2); _to_letter_review(c2)
    c2.say("വേണ്ട"); assert c2.stage == "idle"
    c2.say("എന്റെ മുമ്പത്തെ കത്തൊന്ന് അയക്കാൻ പറ്റുമോ?")
    assert c2.stage == "letter_review"
    c2.say("yes"); assert c2.view["reference"]


def test_chatbot_understands_references_to_earlier_work(monkeypatch):
    from backend import llm
    c = Chat(); onboard(c); _to_letter_review(c)
    c.say("yes")                                           # a sent complaint letter + a second, unsent one
    c.say("complaint")
    for a in ("Office Z", "slow", "a week", "act"):
        c.say(a); c.say("yes")
    assert c.stage == "letter_review"
    c.say("വേണ്ട")                                          # draft kept, not sent
    seen = {}
    def fake(text, memory, recent):
        seen["memory"], seen["recent"] = memory, recent
        if "ഇതിനെക്കുറിച്ച്" in text: return {"action": "status", "letter_id": None, "case_id": None, "reply_ml": ""}
        return {"action": "open_letter", "letter_id": 9999, "case_id": None, "reply_ml": ""}   # invented id is ignored
    monkeypatch.setattr(llm, "interpret", fake)
    c.say("ആ ഡ്രാഫ്റ്റ് കൂടി ഒന്ന് നോക്കട്ടെ", recent=[{"role": "user", "text": "hello"}])
    assert c.stage == "letter_review" and "Office Z" in c.view["ui"]["letter"]["body"]      # latest unsent letter, not the sent one
    assert len(seen["memory"]) == 2 and seen["recent"] == [{"role": "user", "text": "hello"}]
    c.say("start over")
    assert c.stage == "idle" and "ഡ്രാഫ്റ്റായി" in c.ml
    c.say("ഇതിനെക്കുറിച്ച് എന്തായി?")
    assert "Drafted" not in c.ml and "ഡ്രാഫ്റ്റ്" in c.ml and "കത്ത് അയച്ചു" in c.ml     # factual summary built from the database


def _u(intent, **kw):
    d = {"intent": intent, "action": intent, "value": None, "case_type": None, "letter_id": None, "case_id": None, "reply_ml": ""}
    d.update(kw); return d


def test_questions_and_interruptions_are_handled_inline(monkeypatch):
    from backend import llm
    monkeypatch.setenv("LLM_PROVIDER", "groq")                          # "an LLM is configured" (its answers are faked below)
    monkeypatch.setattr(llm, "understand", lambda *a: None)             # LLM unsure: the built-in hint still answers
    c = Chat(); onboard(c)
    c.say("complaint")
    c.say("ഓഫീസ് എന്നാൽ എന്താ?")                                       # a question about the question
    assert c.view["ui"]["field"] == "office" and "ഓഫീസിനെക്കുറിച്ചാണ്" in c.ml and "വ്യക്തമായില്ല" not in c.ml
    monkeypatch.setattr(llm, "understand", lambda t, b, m, r: _u("status"))   # status question mid-flow, then the question returns
    c.say("എന്റെ കാര്യം എന്തായി?")
    assert c.stage == "ask" and c.view["ui"]["field"] == "office"
    monkeypatch.setattr(llm, "understand", lambda t, b, m, r: _u("new_problem", case_type="mustering_due"))
    c.say("അതുപോലെ മസ്റ്ററിങ്ങും ഉണ്ട്")                              # a second problem is queued, not lost
    assert c.stage == "ask" and "മസ്റ്ററിംഗ്" in c.ml
    monkeypatch.setattr(llm, "understand", lambda t, b, m, r: _u("answer", value="Kodungallur Panchayat office"))
    c.say("ഓ അതോ, ഞാൻ പറഞ്ഞില്ലേ, കൊടുങ്ങല്ലൂർ പഞ്ചായത്ത് ഓഫീസ് ആണ് കേട്ടോ")   # answer hidden in a sentence
    assert c.stage == "confirm" and c.view["ui"]["chip"]["value"]["en"] == "Kodungallur Panchayat office"


def test_passbook_same_as_aadhaar():
    c = Chat(); onboard(c)
    c.say("My fisheries pension stopped")                    # the pension named in the sentence is taken at once
    c.say("Hima Prasobh"); c.say("yes")
    c.say("Aadhaar-ലെ ഒരേ പേര് തന്നെ")                          # "the same name as on Aadhaar"
    assert c.stage == "confirm" and c.view["ui"]["chip"]["value"]["en"] == "Hima Prasobh"



def test_names_are_transcribed_in_one_script(monkeypatch):
    from backend import speech
    modes = []
    monkeypatch.setattr(speech, "stt", lambda wav, mode=None, lang="ml": modes.append(mode) or "ഹിമ")
    c = Chat()
    c.say("അതെ"); c.say("pensioner")
    assert c.view["ui"]["field"] == "name"
    client.post(f"/api/stt?sid={c.sid}", content=b"RIFF" + b"\0" * 2000, headers={"content-type": "audio/wav"})
    c.say("Mary"); c.say("yes"); c.say("Kodungallur")                 # local body is also a place name
    client.post(f"/api/stt?sid={c.sid}", content=b"RIFF" + b"\0" * 2000, headers={"content-type": "audio/wav"})
    c.say("yes")                                                      # the next question (keep family updated?) is a yes/no step: mixed mode
    client.post(f"/api/stt?sid={c.sid}", content=b"RIFF" + b"\0" * 2000, headers={"content-type": "audio/wav"})
    assert modes == ["transcribe", "transcribe", "codemix"]


def test_unrelated_chat_is_deflected_in_fixed_words(monkeypatch):
    from backend import llm
    c = Chat(); onboard(c)
    # an LLM that wants to chat as if it were a person: its words are never shown
    monkeypatch.setattr(llm, "classify", lambda text: {"case_type": "unsupported", "confidence": 0.95, "unclear": False,
                                                          "slots": {}, "reply_ml": "ഭക്ഷണം കഴിച്ചു, നന്ദി.", "source": "llm"})
    c.say("ഭക്ഷണം കഴിച്ചോ?")
    assert "ഭക്ഷണം" not in c.ml and "പെൻഷൻ കാര്യങ്ങളിൽ മാത്രമേ" in c.ml and "അക്ഷയ" in c.ml and c.stage == "idle"
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setattr(llm, "classify", lambda text: {"case_type": "unsupported", "confidence": 0.3, "unclear": True,
                                                          "slots": {}, "reply_ml": "", "source": "llm"})
    monkeypatch.setattr(llm, "interpret", lambda t, m, r: {"action": "smalltalk", "reply_ml": "ഞാൻ സുഖമായിരിക്കുന്നു", "letter_id": None, "case_id": None})
    c.say("സുഖമാണോ നിനക്ക്")
    assert "സുഖമായിരിക്കുന്നു" not in c.ml and "പെൻഷൻ കാര്യങ്ങളിൽ മാത്രമേ" in c.ml
    # plain greetings and thanks need no LLM at all
    c.say("ഹലോ"); assert c.ml == "നമസ്കാരം. പെൻഷനുമായി ബന്ധപ്പെട്ട് എന്താണ് പ്രശ്നം?"
    c.say("നന്ദി"); assert "സന്തോഷം" in c.ml
    # mid-form chit-chat gets a short deflection and the same question comes back
    monkeypatch.setattr(llm, "classify", lambda text: {"case_type": "complaint", "confidence": 0.9, "unclear": False,
                                                          "slots": {}, "reply_ml": "", "source": "llm"})
    c.say("complaint")
    monkeypatch.setattr(llm, "understand", lambda *a: {"intent": "smalltalk", "action": "smalltalk", "value": None, "case_type": None,
                                                        "letter_id": None, "case_id": None, "reply_ml": "ഞാൻ ഭക്ഷണം കഴിച്ചു"})
    c.say("ഭക്ഷണം കഴിച്ചോ നീ")
    assert "ഭക്ഷണം കഴിച്ചു" not in c.ml and "പെൻഷൻ കാര്യം തുടരാം" in c.ml and c.view["ui"]["field"] == "office"


def test_role_answers_in_many_wordings_and_llm_picks_a_choice(monkeypatch):
    from backend import llm
    def role(text):
        c = Chat(); c.say("അതെ"); c.say(text)
        if c.stage == "confirm":
            return c.view["ui"]["chip"]["value"]["en"]
        return next((ch["value"]["en"] for ch in c.view["saved"] if ch["field"] == "role"), c.stage)
    for t in ("പെൻഷൻ വാങ്ങുന്ന ആൾ.", "Pension വാങ്ങുന്ന ആൾ", "ഞാൻ തന്നെ", "njan pensioner aanu", "I am the pension holder", "ഞാനാണ് പെൻഷൻ വാങ്ങുന്നത്"):
        assert role(t) == "Pensioner", t
    for t in ("ഞാൻ മകനാണ്", "അമ്മയ്ക്ക് വേണ്ടി സംസാരിക്കുന്നു", "I am helping my father", "sahayi aanu", "മറ്റൊരാൾ"):
        assert role(t).startswith("Caregiver"), t
    # words fail -> the LLM sees the allowed keys and answers with one of them
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    seen = {}
    def fake(text, brief, mem, recent):
        seen["choices"] = brief["expecting"]["choices"]
        return {"intent": "answer", "action": "answer", "value": "caregiver", "case_type": None, "letter_id": None, "case_id": None, "reply_ml": ""}
    monkeypatch.setattr(llm, "understand", fake)
    assert role("അത് ഒരു വിചിത്രമായ ഉത്തരം") .startswith("Caregiver")
    assert [c["key"] for c in seen["choices"]] == ["caregiver", "pensioner"]


def test_manglish_and_stage_verbs_are_understood_offline():
    from backend.textutil import yes_no
    for t in ("ezhuthoo", "ezhudu", "ezhuthu", "athey", "sheriyaanu", "cheyyam", "yeah 1st one is fine", "എഴുതൂ", "ചെയ്യാം"):
        assert yes_no(t) == "yes", t
    for t in ("vendaa", "illaa", "alla"):
        assert yes_no(t) == "no", t
    for t in ("Suresh", "what is this", "mati"):
        assert yes_no(t) is None, t


def test_status_and_help_questions_work_without_an_ai_key():
    """'How is my complaint going?' is a question about a case, not a new complaint (this used to start a new one with no key)."""
    anon = client.__class__(client.app)
    r = anon.post("/api/auth/demo", json={"who": "lakshmi"}).json()
    h = {"Authorization": "Bearer " + r["token"]}
    say = lambda t: anon.post("/api/turn", headers=h, json={"session_id": r["session_id"], "text": t}).json()["view"]
    for q in ("how is my complaint going?", "what is the status of my case", "any update on my letter", "where is my letter?",
              "എന്റെ കേസ് എന്തായി", "enthayi", "what happened to my complaint"):
        v = say(q)
        assert v["stage"] == "idle" and ("Escalated" in v["reply"]["en"] or "Resolved" in v["reply"]["en"]), (q, v["reply"]["en"])
    for q in ("help", "What can you do?", "how does this work", "സഹായം"):
        assert "I can help with" in say(q)["reply"]["en"], q
    assert say("my pension stopped")["ui"].get("field") == "pension_type"            # a real new problem still starts a case
    assert "send" not in say("hello")["reply"]["en"].lower()
