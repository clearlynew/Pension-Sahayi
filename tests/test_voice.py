"""The voice chain (Sarvam -> offline Piper -> browser/text) must never crash, whatever happens to a step."""
import base64
import io
import wave

import pytest

from tests.test_flow import Chat, client  # noqa: F401  (sets up the temp DB and login helpers)

from backend import main, speech, translit_ml, voice


@pytest.fixture(autouse=True)
def no_key(monkeypatch):
    monkeypatch.setattr(voice, "_CACHE", {})          # every test hears a fresh voice, not a clip kept from another test
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)          # a developer's .env must not leak into the tests


def wav_frames(b64: str) -> int:
    with wave.open(io.BytesIO(base64.b64decode(b64))) as w:
        return w.getnframes()


def test_offline_voice_speaks_without_any_key_in_both_voices():
    for gender in ("female", "male"):
        r = voice.synthesize("നമസ്കാരം. Kunjumol Mary, ശരിയാണോ?", gender)
        assert r["engine"] == "piper" and r["clips"] and all(wav_frames(c) > 1000 for c in r["clips"])


@pytest.mark.parametrize("text", ["", "   ", "?!...", "🙏", "\n\n", "a" * 6000, "15 ഡിസംബർ 2026", "KSMART-2026-004812", "ഇത് " * 700,
                                  "x" * 400 + ". " + "y" * 400, None])
def test_awkward_text_never_raises(text):
    r = voice.synthesize(text, "female")
    assert r["engine"] in ("piper", None) and isinstance(r["clips"], list)


def test_missing_voice_files_fall_back_to_the_browser_with_malayalam_text(monkeypatch, tmp_path):
    monkeypatch.setattr(voice, "VOICE_DIR", tmp_path)
    monkeypatch.setattr(voice, "_voices", {})
    r = voice.synthesize("Kunjumol Mary, ശരിയാണോ?", "female")
    assert r["engine"] is None and r["clips"] == [] and "മേരി" in r["speakable"] and "Mary" not in r["speakable"]


def test_a_broken_voice_file_does_not_crash(monkeypatch, tmp_path):
    (tmp_path / "ml_IN-meera-medium.onnx").write_bytes(b"not a model")
    (tmp_path / "ml_IN-meera-medium.onnx.json").write_text("{}")
    monkeypatch.setattr(voice, "VOICE_DIR", tmp_path)
    monkeypatch.setattr(voice, "_voices", {})
    assert voice.synthesize("നമസ്കാരം", "female")["engine"] is None


def test_sarvam_is_first_and_its_failure_falls_back_to_piper(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "dummy")
    seen = {}
    monkeypatch.setattr(speech, "tts", lambda text, gender="female": seen.update(g=gender) or ["QUFB"])
    r = voice.synthesize("നമസ്കാരം", "male")
    assert r["engine"] == "sarvam" and r["clips"] == ["QUFB"] and seen["g"] == "male"
    def boom(text, gender="female"): raise RuntimeError("Sarvam is down")
    monkeypatch.setattr(speech, "tts", boom)
    r = voice.synthesize("നമസ്കാരം", "female")
    assert r["engine"] == "piper" and r["clips"]


def test_tts_endpoint_needs_login_and_degrades_cleanly(monkeypatch, tmp_path):
    anon = client.__class__(client.app)
    short = anon.post("/api/tts", json={"text": "നമസ്കാരം"})            # the home screen is narrated before login
    assert short.status_code == 200 and short.json()["engine"] == "piper"
    main._anon_hits.clear()
    assert all(anon.post("/api/tts", json={"text": "ശരി"}).status_code == 200 for _ in range(40))   # no limit by default
    monkeypatch.setattr(main, "ANON_TTS_LIMIT", 3)                                   # ...but it can be switched on
    monkeypatch.setattr(main, "ANON_TTS_CHARS", 100)
    main._anon_hits.clear()
    assert anon.post("/api/tts", json={"text": "ഇത് " * 400}).status_code == 401      # then long texts need a login
    codes = [anon.post("/api/tts", json={"text": "ശരി"}).status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]                                        # and visitors are rate-limited
    Chat()                                                           # logs the shared client in
    r = client.post("/api/tts", json={"text": "നമസ്കാരം", "voice": "male"})
    assert r.status_code == 200 and r.json()["engine"] == "piper" and r.json()["clips"]
    monkeypatch.setattr(voice, "VOICE_DIR", tmp_path)
    monkeypatch.setattr(voice, "_voices", {})
    r = client.post("/api/tts", json={"text": "Mary"})
    assert r.status_code == 503 and "മേരി" in r.json()["speakable"]


def test_banner_says_what_is_and_is_not_available():
    text = "\n".join(voice.banner())
    assert "Sarvam key NOT set" in text and "offline Piper voices: Malayalam female, Malayalam male, English female, English male" in text and "Login" in text


def test_names_and_words_become_malayalam():
    assert translit_ml.to_malayalam("Kunjumol Mary") == "കുഞ്ഞുമോൾ മേരി"
    assert translit_ml.to_malayalam("Ramachandran Nair of Kodungallur") == "രാമചന്ദ്രൻ നായർ ഓഫ് കൊടുങ്ങല്ലൂർ"
    assert translit_ml.to_malayalam("K. Thomas") == "കെ. തോമസ്"
    assert translit_ml.to_malayalam("OTP") == "ഒ ടി പി"
    assert translit_ml.to_malayalam("നമസ്കാരം, 15 ഡിസംബർ") == "നമസ്കാരം, പതിനഞ്ച് ഡിസംബർ"
    assert len(translit_ml.DICT) > 300
    assert translit_ml.to_malayalam("Zzyzx Qwrt")                    # unknown words still produce something pronounceable, no crash


def test_english_voices_speak_english_offline_in_both_genders():
    for gender in ("female", "male"):
        r = voice.synthesize("Your pension has stopped. Shall I write the letter?", gender, "en")
        assert r["engine"] == "piper" and r["clips"] and all(wav_frames(c) > 1000 for c in r["clips"])
    # the English voice speaks real English: much longer audio than the same words read as Malayalam letters would be is not
    # the point; the point is that the text reaches it unchanged (no Malayalam transliteration)
    seen = []
    orig = voice.piper_clips
    import pytest as _p
    with _p.MonkeyPatch.context() as mp:
        mp.setattr(voice, "piper_clips", lambda text, g, english=False, slow=False: seen.append((text, english)) or orig(text, g, english, slow))
        voice.synthesize("Hello Mary", "female", "en")
        voice.synthesize("നമസ്കാരം Mary", "female", "en")          # mixed: the Malayalam word uses the Malayalam voice, "Mary" the English one
        voice.synthesize("Hello Mary", "female", "ml")              # Malayalam mode keeps the old behaviour
        voice.synthesize("12345", "female", "en")                   # digits alone have no English letters: Malayalam path
    assert [e for _, e in seen] == [True, False, True, False, False]


def test_english_mode_falls_back_cleanly(monkeypatch, tmp_path):
    monkeypatch.setattr(voice, "VOICE_DIR", tmp_path)
    monkeypatch.setattr(voice, "_voices", {})
    r = voice.synthesize("Your pension has stopped.", "female", "en")
    assert r["engine"] is None and r["speakable"] == "Your pension has stopped."          # the browser reads plain English, not Malayalam letters
    for t in ("", "?!", None, "x" * 6000):
        assert voice.synthesize(t, "male", "en")["engine"] in ("piper", None)
    st = voice.piper_status()
    assert st["en_female"] is False and st["en_male"] is False


def test_english_status_and_endpoint():
    assert voice.piper_status()["en_female"] and voice.piper_status()["en_male"]
    r = client.post("/api/tts", json={"text": "Hello. This is Pension Sahayi.", "voice": "male", "lang": "en"})
    assert r.status_code == 200 and r.json()["engine"] == "piper" and r.json()["clips"]
    assert client.post("/api/tts", json={"text": "Hello", "lang": "klingon"}).status_code == 200      # unknown language -> default, no crash


def test_sarvam_gets_the_english_language_code(monkeypatch):
    monkeypatch.setenv("SARVAM_API_KEY", "dummy")
    seen = {}
    monkeypatch.setattr(speech, "tts", lambda text, gender="female", lang="ml": seen.update(lang=lang) or ["QUFB"])
    voice.synthesize("Hello Mary", "female", "en"); assert seen["lang"] == "en"
    seen.clear()
    voice.synthesize("നമസ്കാരം", "female", "en")
    assert "lang" not in seen or seen["lang"] == "ml"


def test_mixed_english_and_malayalam_text_is_split_by_script():
    calls = []
    orig = voice.synthesize
    def spy(text, gender="female", lang="ml", slow=False):
        calls.append((text.strip(), lang)); return orig(text, gender, lang, slow)
    import pytest as _p
    with _p.MonkeyPatch.context() as mp:
        mp.setattr(voice, "synthesize", spy)
        r = orig("Shall I send this? Say 'ശരി' (yes), 'മാറ്റണം' (change) or 'വേണ്ട' (no).", "female", "en")
        assert r["engine"] == "piper" and r["clips"]
        assert all(lang == "en" for _, lang in calls) and "ശരി" not in " ".join(t for t, _ in calls)     # quoted Malayalam keywords dropped
        calls.clear()
        r = orig("Your letter to കോഴിക്കോട് corporation is ready.", "male", "en")
        assert r["engine"] == "piper"
    assert [l for _, l in calls] == ["en", "ml", "en"]                  # English, the Malayalam name, English again - each in its own voice


def test_built_in_english_prompts_contain_no_malayalam():
    import re
    from backend import flow
    assert not re.search(r"[ഀ-ൿ]", flow.APPROVE_Q_EN)


def test_slow_reading_is_slower_and_the_letter_has_a_line_by_line_reading_plan():
    import io as _io
    text = "Your pension letter is ready. Shall I send it?"
    normal = voice.synthesize(text, "female", "en")
    slow = voice.synthesize(text, "female", "en", True)
    secs = lambda r: sum(wave.open(_io.BytesIO(base64.b64decode(c))).getnframes() / 22050 for c in r["clips"])
    assert secs(slow) > secs(normal) * 1.15
    assert client.post("/api/tts", json={"text": "Hello there", "voice": "male", "lang": "en", "slow": True}).json()["engine"] == "piper"
    # the plan: one spoken entry per shown line, in both languages
    anon = client.__class__(client.app)
    r = anon.post("/api/auth/demo", json={"who": "mary"}).json()
    h = {"Authorization": "Bearer " + r["token"]}
    v = anon.post("/api/turn", headers=h, json={"session_id": r["session_id"], "text": "yes"}).json()["view"]
    L = v["ui"]["letter"]
    assert len(L["read"]["ml"]["lines"]) == len(L["body"].split("\n")) and len(L["read"]["en"]["lines"]) == len(L["body_en"].split("\n"))
    assert L["read"]["en"]["outro"].endswith("'no'.") and "Malayalam" in L["read"]["en"]["intro"]
    assert not any("KSMART" in x for x in L["read"]["en"]["lines"])        # reference numbers are spelled out for the voice


def test_english_mode_listens_for_english_only(monkeypatch):
    """English mode asks Sarvam for plain English (en-IN, transcribe), never auto-detect or Latin-letter Malayalam."""
    seen = []

    class FakeSTT:
        def transcribe(self, **kw):
            seen.append(kw)
            return type("R", (), {"transcript": "hello"})()

    class FakeClient:
        speech_to_text = FakeSTT()

    monkeypatch.setattr(speech, "_client", lambda: FakeClient())
    monkeypatch.delenv("SARVAM_STT_EN_LANG", raising=False)
    monkeypatch.delenv("SARVAM_STT_EN_MODE", raising=False)
    assert speech.stt(b"x", lang="en") == "hello"
    assert seen[0]["language_code"] == "en-IN" and seen[0]["mode"] == "transcribe"
    speech.stt(b"x", lang="ml")
    assert seen[1]["language_code"] == "ml-IN"
