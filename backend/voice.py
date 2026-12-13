"""Spoken replies. The chain, best first:

    1. Sarvam AI voice            (only when SARVAM_API_KEY is set)
    2. Piper offline voice        (bundled in voices/, needs no key and no internet)
    3. the browser's own voice    (the client falls back to this, using the text we return in "speakable")
    4. text only

Every step is isolated: a failure is logged to the terminal and the next step is tried. Nothing here raises to the caller."""
from __future__ import annotations

import base64
import io
import logging
import os
import re
import threading
import time
import wave
from pathlib import Path

from . import metrics, speech, translit_ml
from . import textutil as tu

log = logging.getLogger("pension_sahayi.voice")
ROOT = Path(__file__).resolve().parent.parent
VOICE_DIR = Path(os.environ.get("PS_VOICES_DIR", ROOT / "voices"))
PIPER_NAMES = {"female": "ml_IN-meera-medium", "male": "ml_IN-arjun-medium"}
PIPER_EN = {"female": "en_US-amy-medium", "male": "en_US-hfc_male-medium"}      # used when the app language is English
_MALAYALAM = re.compile(r"[\u0d00-\u0d7f]")


def is_english(text: str, lang: str) -> bool:
    """English voice only when the person chose English AND the text is plain English (Malayalam text always uses the Malayalam voice)."""
    return lang == "en" and not _MALAYALAM.search(text or "") and bool(re.search(r"[A-Za-z]", text or ""))
MAX_CHARS = 2500            # longest text spoken in one go
SLOWER = 1.3                # "read slowly": every voice is stretched by this much on top of its normal pace
SLOWNESS_EN = {"female": 1.0, "male": 1.2}   # chosen by transcribing each voice back with a speech recogniser (see voices/README.md); >1 = slower
SLOWNESS = 1.25             # Piper length_scale: >1 is slower, easier to follow for elderly listeners

_voices: dict = {}          # gender -> loaded PiperVoice, or False if it cannot be used
_lock = threading.Lock()


def piper_status() -> dict:
    try:
        import piper  # noqa: F401
        lib = True
    except Exception:
        lib = False
    return {"library": lib, **{g: (VOICE_DIR / f"{n}.onnx").exists() for g, n in PIPER_NAMES.items()},
            **{"en_" + g: (VOICE_DIR / f"{n}.onnx").exists() for g, n in PIPER_EN.items()}}


def _piper_voice(gender: str, english: bool = False):
    key = ("en:" if english else "") + gender
    with _lock:
        if key in _voices:
            return _voices[key]
        voice = False
        try:
            from piper import PiperVoice
            path = VOICE_DIR / f"{(PIPER_EN if english else PIPER_NAMES)[gender]}.onnx"
            if path.exists():
                voice = PiperVoice.load(str(path))
            else:
                log.warning("offline voice file missing: %s", path)
        except Exception as e:
            log.warning("offline voice (%s) could not be loaded: %s: %s", gender, type(e).__name__, str(e)[:120])
        _voices[key] = voice
        return voice


def speakable(text: str) -> str:
    """Text the offline/browser voices can pronounce: English words and digits turned into Malayalam script."""
    text = re.sub(r"\s*\n+\s*", ". ", text or "")
    return re.sub(r"\s+", " ", translit_ml.to_malayalam(text)).strip()


def plain(text: str) -> str:
    """English text for a voice: line breaks become pauses, spacing is tidied."""
    text = re.sub(r"([.!?:;,])\s*\n+\s*", r"\1 ", text or "")          # a line that already ends in punctuation needs no extra full stop
    return re.sub(r"\s+", " ", re.sub(r"\s*\n+\s*", ". ", text)).strip()


def _pieces(text: str, limit: int = 300) -> list[str]:
    out, cur = [], ""
    for s in [s.strip() for s in re.split(r"(?<=[.?!।])\s+", text) if s.strip()]:
        while len(s) > limit:                         # a sentence with no stops: cut at a space
            cut = s.rfind(" ", 0, limit) or limit
            out.append(s[:cut].strip()); s = s[cut:].strip()
        if len(cur) + len(s) + 1 > limit and cur:
            out.append(cur); cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        out.append(cur)
    return out


def piper_clips(text: str, gender: str, english: bool = False, slow: bool = False) -> list[str]:
    from piper import SynthesisConfig
    voice = _piper_voice(gender, english) or _piper_voice("male" if gender == "female" else "female", english)
    if not voice:
        raise RuntimeError("no offline voice available")
    clips = []
    scale = (SLOWNESS_EN.get(gender, 1.15) if english else SLOWNESS) * (SLOWER if slow else 1.0)
    for piece in _pieces((plain(text) if english else speakable(text))[:MAX_CHARS]):
        if not re.search(r"\w", piece):                # Piper fails on empty or punctuation-only text
            continue
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            with _lock:
                voice.synthesize_wav(piece, wf, syn_config=SynthesisConfig(length_scale=scale))
        clips.append(base64.b64encode(buf.getvalue()).decode())
    return clips


_ML_RUN = re.compile(r"([\u0d00-\u0d7f][\u0d00-\u0d7f\s]*)")
_QUOTED_ML = re.compile(r"""['"‘“]\s*[\u0d00-\u0d7f][\u0d00-\u0d7f\s]*['"’”]\s*""")


def _mixed(text: str, gender: str, slow: bool = False) -> dict | None:
    """English-mode text that still has Malayalam words in it: each run is read by the voice for its own script, so neither the
    Malayalam nor the English is read as the wrong language. Returns None if any part cannot be spoken."""
    text = _QUOTED_ML.sub("", text)                       # quoted Malayalam keywords ("say 'ശരി'") are not read out in English mode
    clips, engine = [], None
    for part in _ML_RUN.split(text):
        if not re.search(r"\w", part):
            continue
        r = synthesize(part, gender, "ml" if _MALAYALAM.search(part) else "en", slow)
        if not r["engine"]:
            return None
        clips += r["clips"]; engine = r["engine"]
    return {"engine": engine, "clips": clips} if clips else None


# Short lines that are said again and again (the home screen's welcome, "Voice on", the demo screens) are kept, so the second time is instant
# and a paid voice is not asked twice. Only short text, only a few, only in memory.
_CACHE: dict = {}
CACHE_MAX, CACHE_CHARS = 64, 400


def synthesize(text: str, gender: str = "female", lang: str = "ml", slow: bool = False) -> dict:
    """-> {"engine": "sarvam" | "piper" | None, "clips": [base64 wav...], "speakable": text for the browser voice}."""
    gender = gender if gender in PIPER_NAMES else "female"
    text = tu.dates_in_words((text or "")[:4000], lang)        # "28/12/2026" is spoken "28 December 2026"
    key = (text, gender, lang, slow, bool(os.environ.get("SARVAM_API_KEY")))      # a different voice service: a different clip
    if key in _CACHE:
        return _CACHE[key]
    r = _synthesize(text, gender, lang, slow)
    metrics.event("voice: " + (r["engine"] or "none (browser voice)"))
    if r["engine"] and len(text) <= CACHE_CHARS:
        if len(_CACHE) >= CACHE_MAX:
            _CACHE.pop(next(iter(_CACHE)))        # oldest first
        _CACHE[key] = r
    return r


def warm(lines: tuple = ()) -> None:
    """Load the default (female) offline voices now, at start-up, instead of making the first visitor wait for them; then say `lines` once so
    they are cached. Runs in a background thread; set PRELOAD_VOICES=0 to skip (for example on a very small server)."""
    if os.environ.get("PRELOAD_VOICES", "1") == "0":
        return

    def run():
        t0 = time.time()
        for english in (False, True):
            _piper_voice("female", english)
        for text, lang in lines:
            synthesize(text, "female", lang)
        log.info("voices ready in %d ms", (time.time() - t0) * 1000)
    threading.Thread(target=run, name="warm-voices", daemon=True).start()


def _synthesize(text: str, gender: str, lang: str, slow: bool) -> dict:
    if lang == "en" and _MALAYALAM.search(text) and re.search(r"[A-Za-z]{2}", text):
        mixed = _mixed(text, gender, slow)
        if mixed:
            return mixed
    en = is_english(text, lang)
    t0 = time.time()
    if os.environ.get("SARVAM_API_KEY"):
        try:
            kw = {"slow": True} if slow else {}
            clips = speech.tts(text, gender, "en", **kw) if en else speech.tts(text, gender, **kw)
            log.info("voice: Sarvam (%s), %d chars, %d ms", gender, len(text), (time.time() - t0) * 1000)
            return {"engine": "sarvam", "clips": clips}
        except Exception as e:
            log.warning("Sarvam voice failed (%s: %s); using the offline voice", type(e).__name__, str(e)[:100])
    try:
        clips = piper_clips(text, gender, en, slow)
        if clips:
            log.info("voice: offline Piper (%s), %d chars, %d ms", gender, len(text), (time.time() - t0) * 1000)
            return {"engine": "piper", "clips": clips}
    except Exception as e:
        log.warning("offline voice failed (%s: %s); the browser voice or text will be used", type(e).__name__, str(e)[:100])
    log.info("voice: none available, the browser voice or text will be used")
    return {"engine": None, "clips": [], "speakable": plain(text) if en else speakable(text)}


def banner() -> list[str]:
    """Plain-language start-up summary printed to the terminal."""
    from . import auth, llm
    p = piper_status()
    have = [f"Malayalam {g}" for g in ("female", "male") if p[g]] + [f"English {g}" for g in ("female", "male") if p["en_" + g]]
    lines = ["Pension Sahayi is starting"]
    lines.append("  Voice out : " + ("Sarvam (key set)" if os.environ.get("SARVAM_API_KEY") else "Sarvam key NOT set") +
                 " | offline Piper voices: " + (", ".join(have) if p["library"] and have else "not available (browser voice / text only)"))
    lines.append("  Voice in  : " + ("Sarvam speech-to-text (key set)" if os.environ.get("SARVAM_API_KEY") else
                                    "Sarvam key NOT set -> browser speech recognition (Chrome/Edge) or typing"))
    lines.append("  Language model: " + (llm.provider() or "none set -> simple keyword matching"))
    lines.append("  Login     : " + ("real SMS codes (Twilio); demo accounts still sign in without one" if auth.verify_mode() == "sms" else
                                    "prototype sign-in (no SMS sent; any 6-digit code works; fixed demo accounts in the README)"))
    return lines
