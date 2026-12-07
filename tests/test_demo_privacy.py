"""Demo mode (short narration, one-tap Start over), voices ready at start-up, and the privacy notice."""
import threading
from pathlib import Path

from fastapi.testclient import TestClient

from backend import main, voice

STATIC = Path(__file__).resolve().parent.parent / "static"
JS = (STATIC / "app.js").read_text(encoding="utf8")
HTML = (STATIC / "index.html").read_text(encoding="utf8")
client = TestClient(main.app)


# ---- privacy notice ---------------------------------------------------------------------------
def test_the_privacy_notice_is_served_in_both_languages_with_the_security_headers():
    r = client.get("/privacy")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert "Content-Security-Policy" in r.headers
    page = r.text
    assert 'id="ml"' in page and 'id="en"' in page and "സ്വകാര്യതാ അറിയിപ്പ്" in page


def test_the_privacy_notice_says_what_is_kept_never_kept_shared_and_for_how_long():
    page = (STATIC / "privacy.html").read_text(encoding="utf8")
    for must in ("audio is not stored", "last four digits", "Amazon Bedrock", "Sarvam", "Google", "7 days", "Delete my data",
                 "Digital Personal Data Protection Act, 2023", "not legal advice", "simulated"):
        assert must in page, must


def test_the_privacy_notice_is_linked_from_the_consent_question_the_home_screen_and_settings():
    assert 'view.stage === "consent"' in JS and 'href: "/privacy"' in JS
    assert HTML.count('href="/privacy"') == 2          # home foot and the Settings privacy section


# ---- demo mode --------------------------------------------------------------------------------
def test_demo_mode_speaks_short_lines_and_starts_over_in_one_tap():
    assert "const demoMode = () => account === \"demo\"" in JS
    assert "if (!screenHelp() && n && n.short) n = n.short;" in JS
    assert 'return s ? s === "on" : !demoMode();' in JS               # spoken help: off by default in a demo, a setting otherwise
    for k in ("talk: { short:", "family: { short:", "familyOff: { short:", "cases: (n) => ({ short:"):
        assert k in JS, k
    assert '$("#clockReset").onclick = () => demoMode() ? resetDemo() : $("#resetBtn").click();' in JS      # no question in a demo
    assert "bar.hidden = !clock && !demoMode();" in JS


# ---- voices ready at start-up -------------------------------------------------------------------
def test_short_lines_are_synthesised_once_and_then_served_from_memory(monkeypatch):
    calls = []
    monkeypatch.setattr(voice, "_CACHE", {})
    monkeypatch.setattr(voice, "_synthesize", lambda text, g, lang, slow: calls.append(text) or {"engine": "piper", "clips": ["x"]})
    voice.synthesize("നമസ്കാരം")
    voice.synthesize("നമസ്കാരം")
    assert calls == ["നമസ്കാരം"]
    voice.synthesize("x" * (voice.CACHE_CHARS + 1))
    voice.synthesize("x" * (voice.CACHE_CHARS + 1))
    assert len(calls) == 3                                    # long text (a letter) is not kept


def test_a_failed_voice_is_not_cached(monkeypatch):
    calls = []
    monkeypatch.setattr(voice, "_CACHE", {})
    monkeypatch.setattr(voice, "_synthesize", lambda text, g, lang, slow: calls.append(text) or {"engine": None, "clips": [], "speakable": text})
    voice.synthesize("hello", lang="en")
    voice.synthesize("hello", lang="en")
    assert len(calls) == 2


def test_the_cache_stays_small(monkeypatch):
    monkeypatch.setattr(voice, "_CACHE", {})
    monkeypatch.setattr(voice, "_synthesize", lambda text, g, lang, slow: {"engine": "piper", "clips": ["x"]})
    for i in range(voice.CACHE_MAX + 10):
        voice.synthesize(f"line {i}")
    assert len(voice._CACHE) == voice.CACHE_MAX


def test_warm_loads_the_default_voices_and_says_the_welcome_in_the_background(monkeypatch):
    loaded, said, done = [], [], threading.Event()
    monkeypatch.setenv("PRELOAD_VOICES", "1")
    monkeypatch.setattr(voice, "_piper_voice", lambda g, english=False: loaded.append((g, english)))
    monkeypatch.setattr(voice, "synthesize", lambda text, g, lang: said.append(lang) or (done.set() if len(said) == 2 else None))
    voice.warm(main.WARM_LINES)
    assert done.wait(5)
    assert loaded == [("female", False), ("female", True)] and said == ["ml", "en"]


def test_warm_can_be_turned_off(monkeypatch):
    monkeypatch.setenv("PRELOAD_VOICES", "0")
    monkeypatch.setattr(voice, "_piper_voice", lambda *a, **k: (_ for _ in ()).throw(AssertionError("should not load")))
    voice.warm(main.WARM_LINES)


def test_the_welcome_said_at_start_up_is_the_one_the_home_screen_speaks():
    for text, _lang in main.WARM_LINES:
        assert text in JS
    assert "ttsFetch(spoken(N.splash())" in JS                 # the browser asks for it before the first tap
