"""Opt-in "help improve the app": keep the sentences the app could not understand, so a person can review them and improve the rules.

Off unless the person turns it on (Settings). What is kept, and only then:
  * a sentence the app gave up on (even the language model, when there is one, could not read it), with the stage and question it was
    said at;
  * never an answer to a personal question (a name, phone number, date of birth, reference number or free-text note): those are
    not stored at all;
  * before storing: every digit becomes "#", the person's own saved names and places become "[…]", and so does any capitalised
    English word after the first (most likely a name or place), web and email addresses too. Malayalam-script names the person has
    not saved can slip through, which is why a person reviews the list before any sentence is used.
Entries are tied to the session only so that "Delete my data", or turning the setting off, erases them; the review list never shows
who said what. They are deleted after 90 days. Review with scripts/misreads.py."""
from __future__ import annotations

import re

KEEP_DAYS = 90
MAX_CHARS = 300
PERSONAL_KINDS = {"name", "phone", "countrycode", "dob", "ref", "text"}       # answers to these questions are never stored
_PROFILE_KINDS = {"name", "text"}                                             # their saved values are removed from any sentence
GONE = "[…]"


def scrub(text: str, profile: dict, kinds: dict[str, str]) -> str:
    """The sentence with digits, the person's saved names and places, likely names, and addresses taken out."""
    t = " ".join(str(text).split())[:MAX_CHARS]
    words: set[str] = set()
    for fid, val in (profile or {}).items():
        if kinds.get(fid) in _PROFILE_KINDS and isinstance(val, dict):
            for k in ("v", "ml", "en"):
                words |= {w for w in re.split(r"[\s,.]+", str(val.get(k) or "")) if len(w) >= 3}
    for w in sorted(words, key=len, reverse=True):
        t = re.sub(re.escape(w), GONE, t, flags=re.IGNORECASE)
    t = re.sub(r"\S+@\S+|https?://\S+|www\.\S+", GONE, t)
    t = re.sub(r"[0-9൦-൯]+", "#", t)
    toks = t.split(" ")
    t = " ".join(tok if i == 0 or tok == "I" or not re.fullmatch(r"[A-Z][a-z]+[.,!?]?", tok) else GONE for i, tok in enumerate(toks))
    return t


def record(c, sid: str, text: str, stage: str, field: str | None, kind: str | None, lang: str, profile: dict, kinds: dict) -> bool:
    """Store one misread sentence (the caller has checked the person opted in). False when it is not stored."""
    if not text or not text.strip() or (stage == "ask" and kind in PERSONAL_KINDS):
        return False
    clean = scrub(text, profile, kinds)
    if not clean.strip(" #[…]"):
        return False
    c.execute("INSERT INTO misreads(session_id, stage, field, lang, text) VALUES (?,?,?,?,?)", (sid, stage, field, lang, clean))
    purge(c)
    return True


def purge(c, days: int = KEEP_DAYS) -> None:
    c.execute("DELETE FROM misreads WHERE created < datetime('now', ?)", (f"-{int(days)} days",))


def forget(c, sid: str) -> None:
    """Turning the setting off erases what this person's session gave."""
    c.execute("DELETE FROM misreads WHERE session_id=?", (sid,))


def review(c) -> list[dict]:
    """For the reviewer: newest first, without any session id."""
    purge(c)
    return [dict(zip(("created", "stage", "field", "lang", "text"), r))
            for r in c.execute("SELECT created, stage, field, lang, text FROM misreads ORDER BY id DESC")]
