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
