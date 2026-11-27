"""Server side of speech: Wispr Flow client tokens (the browser streams audio
straight to Wispr; the API key never leaves the server) and Sarvam AI Malayalam TTS."""
from __future__ import annotations

import base64
import hashlib
import os
import re
import time
import uuid

import httpx

WISPR_TOKEN_URL = os.environ.get("WISPR_TOKEN_URL", "https://platform-api.wisprflow.ai/api/v1/dash/generate_access_token")
WISPR_WS_URL = os.environ.get("WISPR_WS_URL", "wss://platform-api.wisprflow.ai/api/v1/dash/client_ws")

_tts_cache: dict[str, list[str]] = {}


def status() -> dict:
    return {
        "wispr": bool(os.environ.get("WISPR_API_KEY")),
        "piper": __import__("backend.voice", fromlist=["x"]).piper_status(),
        "login": __import__("backend.auth", fromlist=["x"]).verify_mode(),   # always "prototype": no SMS is sent, any 6 digits are accepted
        "sarvam": bool(os.environ.get("SARVAM_API_KEY")),
        "llm": __import__("backend.llm", fromlist=["x"]).provider(),
    }


def wispr_token(session_id: str) -> dict:
    key = os.environ.get("WISPR_API_KEY")
    if not key:
        return {"configured": False}
    # client_id is an opaque per-session id; no personal data is sent to Wispr here.
    r = httpx.post(WISPR_TOKEN_URL, headers={"Authorization": f"Bearer {key}"},
                   json={"client_id": "ps-" + hashlib.sha256(session_id.encode()).hexdigest()[:16], "duration_secs": 900},
                   timeout=10)
    r.raise_for_status()
    d = r.json()
    return {"configured": True, "access_token": d.get("access_token") or d.get("token"), "ws_url": WISPR_WS_URL,
            "languages": ["ml", "en"]}


def _chunks(text: str, limit: int = 450) -> list[str]:
    sents = [s.strip() for s in re.split(r"(?<=[.?!।\n])\s*", text) if s.strip()]
    out, cur = [], ""
    for s in sents:
        if len(cur) + len(s) + 1 > limit and cur:
            out.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        out.append(cur)
    return out


def _client():
    from sarvamai import SarvamAI
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise RuntimeError("SARVAM_API_KEY not set")
    return SarvamAI(api_subscription_key=key)


def tts(text: str, gender: str = "female", lang: str = "ml", slow: bool = False) -> list[str]:
    """Slow speech (Malayalam, or English when lang == "en") as a list of base64 WAV clips. Raises if Sarvam is unavailable."""
    code = "en-IN" if lang == "en" else "ml-IN"
    client = _client()
    speaker = ((os.environ.get("SARVAM_SPEAKER_MALE") or "rahul") if gender == "male" else (os.environ.get("SARVAM_SPEAKER") or "kavya"))
    h = hashlib.sha256(f"{code}:{speaker}:{slow}:{text}".encode()).hexdigest()
    if h in _tts_cache:
        return _tts_cache[h]
    clips = []
    for part in _chunks(text):
        r = client.text_to_speech.convert(
            text=part, language_code=code, speaker=speaker,
            model=(os.environ.get("SARVAM_MODEL") or "bulbul:v3"), pace=(0.65 if slow else 0.85), output_audio_codec="wav")
        clips.extend(r.audios)
    if len(_tts_cache) > 200:
        _tts_cache.clear()
    _tts_cache[h] = clips
    return clips


def stt(wav: bytes, mode: str | None = None, lang: str = "ml") -> str:
    """Sarvam speech-to-text for one recorded WAV clip (max ~30 s). Mode 'codemix' keeps English words
    that are mixed into Malayalam. The audio is forwarded and discarded; nothing is stored."""
    model = os.environ.get("SARVAM_STT_MODEL") or "saaras:v3"
    if lang == "en":
        # English mode: English comes out as English, and Malayalam spoken here comes out in Latin letters ("Manglish"), the way a person
        # would type it, so the same word rules handle it. Auto-detect + "translit" does that; if the service refuses that combination,
        # fall back to plain English. Both settings can be changed with SARVAM_STT_EN_LANG / SARVAM_STT_EN_MODE.
        try:
            r = _client().speech_to_text.transcribe(file=("speech.wav", wav, "audio/wav"), model=model,
                                                    mode=os.environ.get("SARVAM_STT_EN_MODE") or "translit",
                                                    language_code=os.environ.get("SARVAM_STT_EN_LANG") or "unknown")
            if (r.transcript or "").strip():
                return r.transcript.strip()
        except Exception:
            pass
        r = _client().speech_to_text.transcribe(file=("speech.wav", wav, "audio/wav"), model=model, mode="transcribe", language_code="en-IN")
        return (r.transcript or "").strip()
    r = _client().speech_to_text.transcribe(
        file=("speech.wav", wav, "audio/wav"), model=model,
        mode=mode or (os.environ.get("SARVAM_STT_MODE") or "codemix"), language_code="ml-IN")
    return (r.transcript or "").strip()
