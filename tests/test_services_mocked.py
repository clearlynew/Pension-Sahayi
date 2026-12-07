"""The outside services, faked at the library level so the real client code runs: Sarvam (speech in and out), Wispr (token) and
AWS Bedrock (the language model). Each one answering, failing and timing out; the app must always carry on."""
import sys
import types

import httpx
import pytest
from botocore.exceptions import ClientError, ReadTimeoutError

from tests.test_flow import Chat, client  # noqa: F401  (also sets up the temp DB and env)

from backend import llm, metrics, speech, voice


# ---- Sarvam ---------------------------------------------------------------------------------------------------------------------
class FakeSarvam:
    calls: list = []
    mode = "ok"              # "ok" | "fail" | "slow"

    def __init__(self, api_subscription_key):
        assert api_subscription_key == "test-key"
        self.text_to_speech = types.SimpleNamespace(convert=self._convert)
        self.speech_to_text = types.SimpleNamespace(transcribe=self._transcribe)

    def _check(self):
        if FakeSarvam.mode == "fail":
            raise RuntimeError("Sarvam is down")
        if FakeSarvam.mode == "slow":
            raise httpx.ReadTimeout("Sarvam took too long")

    def _convert(self, **kw):
        self._check()
        FakeSarvam.calls.append(("tts", kw))
        return types.SimpleNamespace(audios=[f"clip{len(FakeSarvam.calls)}"])

    def _transcribe(self, **kw):
        self._check()
        FakeSarvam.calls.append(("stt", kw))
        return types.SimpleNamespace(transcript="  പെൻഷൻ കിട്ടുന്നില്ല  ")


@pytest.fixture
def sarvam(monkeypatch):
    FakeSarvam.calls, FakeSarvam.mode = [], "ok"
    monkeypatch.setitem(sys.modules, "sarvamai", types.SimpleNamespace(SarvamAI=FakeSarvam))
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    speech._tts_cache.clear()
    voice._CACHE.clear()
    yield FakeSarvam
    speech._tts_cache.clear()
    voice._CACHE.clear()


def test_sarvam_speech_long_text_is_sent_in_pieces_and_cached(sarvam, monkeypatch):
    monkeypatch.setenv("SARVAM_SPEAKER_MALE", "rahul")
    text = "ഇത് ഒരു വാക്യമാണ്. " * 60                                    # about 1,200 characters
    clips = speech.tts(text, "male", slow=True)
    sent = [kw for kind, kw in sarvam.calls if kind == "tts"]
    assert len(sent) >= 3 and all(len(kw["text"]) <= 450 for kw in sent) and len(clips) == len(sent)
    assert {kw["speaker"] for kw in sent} == {"rahul"} and {kw["pace"] for kw in sent} == {0.65} and sent[0]["language_code"] == "ml-IN"
    n = len(sarvam.calls)
    assert speech.tts(text, "male", slow=True) == clips and len(sarvam.calls) == n          # the second time comes from the cache


def test_sarvam_speech_needs_its_key(monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.setitem(sys.modules, "sarvamai", types.SimpleNamespace(SarvamAI=FakeSarvam))
    with pytest.raises(RuntimeError):
        speech.tts("നമസ്കാരം")


@pytest.mark.parametrize("mode", ["fail", "slow"])
def test_voice_endpoint_uses_sarvam_and_falls_back_to_the_offline_voice(sarvam, mode):
    Chat()                                                                    # signs the shared client in
    r = client.post("/api/tts", json={"text": "സർവം ശബ്ദം പരീക്ഷണം"})
    assert r.status_code == 200 and r.json()["engine"] == "sarvam"
    sarvam.mode = mode
    r = client.post("/api/tts", json={"text": "സർവം ഇല്ലാത്ത പരീക്ഷണം " + mode})
    assert r.status_code == 200 and r.json()["engine"] == "piper" and r.json()["clips"]     # Sarvam down or slow: the offline voice speaks


def test_speech_to_text_modes_and_failure(sarvam):
    ch = Chat()
    wav = b"RIFF" + b"\0" * 2000
    r = client.post(f"/api/stt?sid={ch.sid}", content=wav, headers={"Content-Type": "audio/wav"})
    assert r.status_code == 200 and r.json()["text"] == "പെൻഷൻ കിട്ടുന്നില്ല"
    kw = sarvam.calls[-1][1]
    assert kw["language_code"] == "ml-IN" and kw["mode"] in ("codemix", "transcribe", "translit")
    client.post(f"/api/stt?sid={ch.sid}&lang=en", content=wav, headers={"Content-Type": "audio/wav"})
    kw = sarvam.calls[-1][1]
    assert kw["language_code"] == "en-IN" and kw["mode"] == "transcribe"                      # English mode: English only
    sarvam.mode = "slow"
    r = client.post(f"/api/stt?sid={ch.sid}", content=wav, headers={"Content-Type": "audio/wav"})
    assert r.status_code == 503 and r.json()["error"] == "ReadTimeout"                        # the app says so; typing still works


# ---- Wispr ---------------------------------------------------------------------------------------------------------------------
def test_wispr_token_never_sends_the_session_id_and_failure_is_quiet(monkeypatch):
    sent = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        sent.update(json=json, auth=headers["Authorization"])
        return httpx.Response(200, json={"access_token": "tok"}, request=httpx.Request("POST", url))

    monkeypatch.setattr(speech.httpx, "post", fake_post)
    monkeypatch.delenv("WISPR_API_KEY", raising=False)
    assert speech.wispr_token("abc") == {"configured": False}
    monkeypatch.setenv("WISPR_API_KEY", "wk")
    t = speech.wispr_token("session-1234")
    assert t["configured"] and t["access_token"] == "tok" and "session-1234" not in str(sent["json"]) and sent["auth"] == "Bearer wk"
    Chat()

    def down(*a, **kw):
        raise httpx.ConnectError("no network")

    monkeypatch.setattr(speech.httpx, "post", down)
    r = client.post("/api/wispr/token", json={"session_id": "x"})
    assert r.status_code == 200 and r.json()["configured"] is False                          # the browser falls back by itself


# ---- Bedrock ------------------------------------------------------------------------------------------------------------------
def bedrock(monkeypatch, behaviour):
    """Fake boto3 whose Converse call does `behaviour()`: return a reply text, or raise."""
    class Client:
        def converse(self, **kw):
            return {"output": {"message": {"content": [{"text": behaviour()}]}}}
    monkeypatch.setitem(sys.modules, "boto3", types.SimpleNamespace(client=lambda *a, **kw: Client()))
    monkeypatch.setenv("LLM_PROVIDER", "bedrock")
    monkeypatch.setenv("BEDROCK_MODEL_ID", "apac.amazon.nova-pro-v1:0")


def throttled():
    raise ClientError({"Error": {"Code": "ThrottlingException", "Message": "Rate exceeded"}}, "Converse")


def timed_out():
    raise ReadTimeoutError(endpoint_url="https://bedrock-runtime.ap-south-1.amazonaws.com")


def test_bedrock_answer_is_used(monkeypatch):
    bedrock(monkeypatch, lambda: '{"case_type": "doorstep_ended", "confidence": 0.9, "unclear": false, "slots": {}, "reply_ml": ""}')
    before = metrics.snapshot()["events"].get("understood: bedrock", 0)
    r = llm.classify("the man who brings my pension home stopped coming")
    assert r["source"] == "bedrock" and r["case_type"] == "doorstep_ended"
    assert metrics.snapshot()["events"]["understood: bedrock"] == before + 1


@pytest.mark.parametrize("behaviour", [throttled, timed_out, lambda: "not json at all", lambda: '{"case_type": "invented_type"}'])
def test_bedrock_trouble_falls_back_to_the_keyword_rules(monkeypatch, behaviour):
    bedrock(monkeypatch, behaviour)
    r = llm.classify("pension kittunnilla")
    assert r["source"] == "rules" and r["case_type"] == "pension_stopped"                     # the person is still understood


def test_bedrock_failure_is_counted_on_the_metrics_page(monkeypatch):
    bedrock(monkeypatch, throttled)
    before = metrics.snapshot()["events"].get("model failed, keywords used", 0)
    llm.classify("pension kittunnilla")
    assert metrics.snapshot()["events"]["model failed, keywords used"] == before + 1


def test_reading_a_reply_in_context_gives_up_quietly_when_bedrock_fails(monkeypatch):
    bedrock(monkeypatch, timed_out)
    assert llm.understand("athe athe sheri", {"assistant_question": "Shall I send it?"}, [], []) is None
