"""When Sarvam refuses the account (no credits), the app stops offering it, so the browser's own recognition and the offline voice take over."""
import pytest

from backend import speech


class Refused(Exception):
    status_code = 402


class FakeSTT:
    def transcribe(self, **kw):
        raise Refused("No credits available.")


class FakeClient:
    speech_to_text = FakeSTT()


@pytest.fixture
def sarvam(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")
    monkeypatch.setattr(speech, "_down_until", 0.0)
    return monkeypatch


def test_no_credits_pauses_sarvam_and_health_says_so(sarvam):
    sarvam.setattr("sarvamai.SarvamAI", lambda **kw: FakeClient())
    assert speech.status()["sarvam"] is True
    with pytest.raises(Refused):
        speech.stt(b"RIFF", None, "en")
    assert speech.status()["sarvam"] is False                 # the app now uses the browser's recognition
    with pytest.raises(RuntimeError):                         # and Sarvam is not called again while paused
        speech.tts("നമസ്കാരം")


def test_an_ordinary_failure_does_not_pause_it(sarvam):
    class Flaky:
        class speech_to_text:
            @staticmethod
            def transcribe(**kw):
                raise TimeoutError("slow network")
    sarvam.setattr("sarvamai.SarvamAI", lambda **kw: Flaky())
    with pytest.raises(TimeoutError):
        speech.stt(b"RIFF", None, "ml")
    assert speech.status()["sarvam"] is True


def test_the_pause_ends(sarvam):
    sarvam.setattr(speech, "_down_until", 1.0)                # a pause that ended long ago
    assert speech.sarvam_ok()


def test_a_model_timeout_pauses_the_model_so_the_next_call_does_not_wait(monkeypatch):
    from backend import llm
    calls = []

    def hang(text, system=None, boost=1):
        calls.append(text)
        raise TimeoutError("read timed out")
    monkeypatch.setitem(llm.PROVIDERS, "groq", hang)
    with pytest.raises(TimeoutError):
        llm._ask_json("groq", "first")
    with pytest.raises(TimeoutError):                         # one slow answer is not an outage: asked again
        llm._ask_json("groq", "second")
    with pytest.raises(RuntimeError):                         # two in a row: paused, answered at once, the model is not called
        llm._ask_json("groq", "third")
    assert calls == ["first", "second"]


def test_an_unreachable_model_is_paused_at_once(monkeypatch):
    from backend import llm
    calls = []

    class ConnectTimeoutError(Exception):
        pass

    def down(text, system=None, boost=1):
        calls.append(text)
        raise ConnectTimeoutError("could not connect")
    monkeypatch.setitem(llm.PROVIDERS, "groq", down)
    with pytest.raises(ConnectTimeoutError):
        llm._ask_json("groq", "first")
    with pytest.raises(RuntimeError):
        llm._ask_json("groq", "second")
    assert calls == ["first"]


def test_a_model_refusal_does_not_pause_it(monkeypatch):
    from backend import llm
    monkeypatch.setitem(llm.PROVIDERS, "groq", lambda text, system=None, boost=1: (_ for _ in ()).throw(RuntimeError("AccessDenied")))
    with pytest.raises(RuntimeError):
        llm._ask_json("groq", "x")
    assert llm._down_until == 0.0
