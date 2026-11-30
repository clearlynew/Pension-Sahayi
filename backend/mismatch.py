"""Name mismatch check between the Aadhaar name and the passbook/pension-record
name. Pure code (no LLM). Names are transliterated to a Latin phonetic skeleton
with indic-transliteration, then checked in order:
  (a) an initial matching a full word's first letter
  (b) the same words in a different order
  (c) token-sort score: 95+ match, 80-94 spelling variant, <80 ask "same person?"
  (d) birth dates more than 5 years apart
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date

from indic_transliteration import sanscript

from .textutil import ML_LETTER_TO_LATIN

def _cons(s: str) -> str:
    """Consonant skeleton: vowels dropped (keeps a leading vowel)."""
    return s[:1] + re.sub(r"[aeiou]", "", s[1:])


try:
    from rapidfuzz import fuzz

    def _tsr(a: str, b: str) -> float:
        return fuzz.token_sort_ratio(a, b)
except Exception:  # pragma: no cover - fallback when rapidfuzz is missing
    from difflib import SequenceMatcher

    def _tsr(a: str, b: str) -> float:
        sa, sb = " ".join(sorted(a.split())), " ".join(sorted(b.split()))
        return 100 * SequenceMatcher(None, sa, sb).ratio()

_CHILLU = {"ൺ": "ണ്", "ൻ": "ന്", "ർ": "ര്", "ൽ": "ല്", "ൾ": "ള്", "ൿ": "ക്"}
_ML = re.compile(r"[ഀ-ൿ]")


def _skeleton(word: str) -> str:
    """Phonetic skeleton so 'Kunjumol' == 'കുഞ്ഞുമോൾ' and 'Meri' ~ 'Mary'."""
    w = word
    if _ML.search(w):
        for k, v in _CHILLU.items():
            w = w.replace(k, v)
        w = sanscript.transliterate(w, sanscript.MALAYALAM, sanscript.ITRANS)
        w = w.replace("~n~n", "nj")  # കുഞ്ഞു -> kunju
        # ITRANS uses case for long vowels / retroflex: fold after removing diacritics
        w = unicodedata.normalize("NFD", w)
        w = "".join(c for c in w if not unicodedata.combining(c))
        w = w.replace("è", "e").replace("ò", "o")
    w = w.lower()
    w = re.sub(r"[^a-z]", "", w)
    for a, b in (("aa", "a"), ("ee", "i"), ("ii", "i"), ("oo", "u"), ("uu", "u"), ("th", "t"), ("dh", "d"), ("zh", "l"),
                 ("ph", "f"), ("sh", "s"), ("w", "v"), ("y", "i"), ("e", "i"), ("o", "u"), ("c", "k"), ("q", "k"),
                 ("x", "ks")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", w)


@dataclass
class Tok:
    raw: str
    key: str            # skeleton
    initial: bool       # a single-letter initial like "K."


def tokenize(name: str) -> list[Tok]:
    toks: list[Tok] = []
    for raw in re.findall(r"[^\s.]+\.?", name.replace(".", ". ")):
        word = raw.strip(".")
        if not word:
            continue
        dotted = raw.endswith(".")
        latin_init = len(word) == 1 and word.isascii() and word.isalpha()
        ml_init = word in ML_LETTER_TO_LATIN and (dotted or len(name.split()) > 1)
        if latin_init or ml_init:
            letter = word.lower() if latin_init else ML_LETTER_TO_LATIN[word].lower()
            toks.append(Tok(raw, letter, True))
        else:
            k = _skeleton(word)
            if k:
                toks.append(Tok(raw, k, False))
    return toks


@dataclass
class Flag:
    code: str                 # initial | order | spelling | different | dob
    ml: str
    en: str
    fix_ml: str
    fix_en: str
    ask_same_person: bool = False
    extra: dict = field(default_factory=dict)


def _all_close(a: list[str], b: list[str]) -> bool:
    if len(a) != len(b):
        return False
    return all(_tsr(x, y) >= 80 or _tsr(_cons(x), _cons(y)) >= 100 for x, y in zip(sorted(a), sorted(b)))


def _expand_initials(a: list[Tok], b: list[Tok]) -> list[str] | None:
    """Replace initials in `a` by matching full words from `b`. None if no initial matched."""
    used: set[int] = set()
    out: list[str] = []
    matched = False
    for t in a:
        if t.initial:
            hit = next((i for i, o in enumerate(b) if not o.initial and i not in used and o.key[0] == t.key[0]), None)
            if hit is not None:
                used.add(hit)
                out.append(b[hit].key)
                matched = True
                continue
        out.append(t.key)
    return out if matched else None


def check(aadhaar_name: str, passbook_name: str, dob_aadhaar: date | None = None,
          dob_passbook: date | None = None, year_only: bool = False) -> list[Flag]:
    """All flags in check order (a, b, c, d). The caller speaks flags[0]."""
    A, B = tokenize(aadhaar_name), tokenize(passbook_name)
    flags: list[Flag] = []
    ka, kb = [t.key for t in A], [t.key for t in B]
    name_done = False

    # exact skeleton equality in the same order = identical
    if ka == kb:
        name_done = True

    # (a) initial vs full word
    if not name_done:
        for side, x, y in (("aadhaar", A, B), ("passbook", B, A)):
            if any(t.initial for t in x) and any(not t.initial for t in y):
                exp = _expand_initials(x, y)
                if exp and _all_close(exp, [t.key for t in y]):
                    word = next(t.raw for t in y if not t.initial and t.key[0] in {u.key[0] for u in x if u.initial})
                    if side == "aadhaar":
                        flags.append(Flag(
                            "initial",
                            f"ആധാറിൽ ഒരു ഇനിഷ്യൽ ആണ് ഉള്ളത്, പാസ്ബുക്കിൽ '{word}' എന്ന് മുഴുവനായി ഉണ്ട്. ഇതാണ് സാധ്യതയുള്ള കാരണം.",
                            f"Aadhaar uses an initial where the passbook has '{word}' in full. This is the likely reason.",
                            "രണ്ട് രേഖയിലും ഒരേ പേരാക്കണം.", "Both records need the same name.",
                            extra={"word": word, "side": side}))
                    else:
                        flags.append(Flag(
                            "initial",
                            f"പാസ്ബുക്കിൽ ഒരു ഇനിഷ്യൽ ആണ് ഉള്ളത്, ആധാറിൽ '{word}' എന്ന് മുഴുവനായി ഉണ്ട്. ഇതാണ് സാധ്യതയുള്ള കാരണം.",
                            f"The passbook uses an initial where Aadhaar has '{word}' in full. This is the likely reason.",
                            "രണ്ട് രേഖയിലും ഒരേ പേരാക്കണം.", "Both records need the same name.",
                            extra={"word": word, "side": side}))
                    name_done = True
                    break

    # (b) same words, different order
    if not name_done and sorted(ka) == sorted(kb):
        flags.append(Flag(
            "order", "രണ്ട് രേഖയിലും പേരിലെ വാക്കുകൾ ഒരുപോലെയാണ്, പക്ഷേ ക്രമം വ്യത്യസ്തമാണ്.",
            "Both records have the same words, but in a different order.",
            "പേരിന്റെ ക്രമം ഒന്നാക്കണം.", "The word order should be made the same."))
        name_done = True

    # (c) token-sort score
    if not name_done:
        score = _tsr(" ".join(ka), " ".join(kb))
        if score < 95 and _tsr(" ".join(map(_cons, ka)), " ".join(map(_cons, kb))) >= 100:
            score = max(score, 90)  # same consonants, different vowels: a spelling variant
        if score >= 95:
            name_done = True
        elif score >= 80:
            flags.append(Flag(
                "spelling", "പേരിന്റെ അക്ഷരവിന്യാസത്തിൽ ചെറിയ വ്യത്യാസമുണ്ട്.",
                "There is a small spelling difference in the name.",
                "അക്ഷരവിന്യാസം ഒന്നാക്കണം.", "The spelling should be made the same.", extra={"score": score}))
            name_done = True
        else:
            flags.append(Flag(
                "different", "രണ്ട് രേഖയിലെയും പേരുകൾ തമ്മിൽ വലിയ വ്യത്യാസമുണ്ട്.",
                "The two names are quite different.",
                "ഒരേ ആളുടെ പേരാണെങ്കിൽ രണ്ടും ഒന്നാക്കണം.", "If it is the same person, both should be made the same.",
                ask_same_person=True, extra={"score": score}))

    # (d) birth dates that differ at all: the usual cause of a stopped pension once the record is linked to Aadhaar.
    #     year_only: one of the dates is only a year (or an age), so only the years are compared.
    if dob_aadhaar and dob_passbook:
        gap = abs((dob_aadhaar - dob_passbook).days) / 365.25
        differs = dob_aadhaar.year != dob_passbook.year if year_only else dob_aadhaar != dob_passbook
        if differs:
            far = gap > 5
            flags.append(Flag(
                "dob",
                "രണ്ട് രേഖയിലെയും ജനനത്തീയതികൾ അഞ്ച് വർഷത്തിലേറെ വ്യത്യാസമുള്ളതാണ്. പെൻഷൻ മുടങ്ങിയതിന്റെ കാരണം ഇതാകാം."
                if far else "ആധാറിലെയും പെൻഷൻ രേഖയിലെയും ജനനത്തീയതികൾ വ്യത്യസ്തമാണ്. പെൻഷൻ മുടങ്ങിയതിന്റെ കാരണം ഇതാകാം.",
                "The two birth dates are more than five years apart. This may be why the pension stopped."
                if far else "The birth date on Aadhaar and on the pension record are different. This may be why the pension stopped.",
                "ശരിയായ ജനനത്തീയതി തെളിയിക്കുന്ന രേഖ കാണിച്ച് ഒരേ തീയതിയാക്കി തിരുത്തണം.",
                "The correct birth date should be proved with a document and made the same on both records.",
                extra={"years": round(gap, 1), "far": far}))
    return flags
