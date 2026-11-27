"""Spoken or typed edit requests for a letter: "change the name at the end from Mary to Kunjumol Mary".

Without this, anything said at the "what should be changed?" step was pasted into the letter as a note, so the letter ended up
containing the instruction itself. Here a "replace X with Y" request is recognised (English, typed Malayalam, Malayalam) and X is
replaced by Y in the details the letter is built from. Rule based, so it works with no AI key."""
from __future__ import annotations

import re

_QUOTES = " .,;:!?'\"‘’“”()"
_END = re.compile(r"\b(at the end|in the end|the end|signature|signed|sign|bottom|last line|ending)\b|അവസാനം|ഒടുവിൽ|ഒപ്പ്|oppu|avasanam", re.I)
_GENERIC = {"it", "this", "that", "name", "the name", "my name", "letter", "the letter", "something", "everything", ""}

# "change ... from X to Y" / "replace X with Y" / "make X into Y"
_EN_FROM = re.compile(r"\b(?:change|replace|correct|edit|update|make|fix|set|write)\b.*?\bfrom\s+(?P<x>.+?)\s+(?:to|into|as|with)\s+(?P<y>.+)$", re.I | re.S)
_EN_PLAIN = re.compile(r"\b(?:change|replace|correct|edit|update|make|fix)\b\s+(?P<x>.+?)\s+(?:to|into|with)\s+(?P<y>.+)$", re.I | re.S)
_EN_BARE_FROM = re.compile(r"\bfrom\s+(?P<x>.+?)\s+to\s+(?P<y>.+)$", re.I | re.S)         # "the name from Mary to Kunjumol Mary"
_EN_INSTEAD = re.compile(r"\b(?:write|put|use)\s+(?P<y>.+?)\s+instead of\s+(?P<x>.+)$", re.I | re.S)
# Malayalam: "X മാറ്റി Y ആക്കൂ", "X എന്നത് Y എന്നാക്കൂ", "X-ന് പകരം Y"; typed: "X maatti Y aakku"
_ML = re.compile(r"(?P<x>.+?)\s*(?:എന്നത്|എന്ന് ഉള്ളത്|മാറ്റി|ന് പകരം|-ന് പകരം)\s*(?P<y>.+?)\s*(?:ആക്കൂ|ആക്കു|ആക്ക്|ആക്കിക്കോളൂ|ആക്കിക്കോ|ആക്കണം|ആക്കുക|എന്നാക്കൂ|എന്ന് ആക്കൂ|എന്ന് എഴുതൂ|എന്ന് മാറ്റൂ|ആക്കിയാൽ മതി)\s*$", re.S)
# "ലക്ഷ്മി ദേവി മാറ്റി ലക്ഷ്മി" (no closing verb): only a guess, so it is marked loose and must find X in the letter to count
_ML_LOOSE = re.compile(r"^(?P<x>\S+(?:\s+\S+)?)\s+(?:മാറ്റി|മാറ്റിയിട്ട്)\s+(?P<y>\S+(?:\s+\S+){0,2})\s*$", re.S)
_FILLER = re.compile(r"^(?:വെറും|ഒണ്ലി|ജസ്റ്റ്|just|only|simply|plain)\s+", re.I)
_MANGLISH = re.compile(r"(?P<x>.+?)\s+(?:maatti|mati|mattu|mattiyittu)\s+(?P<y>.+?)\s+(?:aakku|aakkoo|aakkam|aakkanam|akku|ezhuthu|ezhuthoo)\s*$", re.I | re.S)


# "make the signature Kunjumol Mary", "sign it as Kunjumol Mary", "the name at the end should be Kunjumol Mary"
_EN_SIGN = re.compile(r"(?:\bsign(?:ed|ature)?\b|name (?:at|in) the end|name at the bottom|last name line)\W*(?:\w+\W+){0,3}?(?:to|as|be|is|say|read|should be|should say|will be|:)\s+(?P<y>.+)$|"
                      r"\b(?:make|change|set)\s+(?:the\s+)?(?:signature|signed name|name (?:at|in) the end|name at the bottom)\s+(?P<y2>.+)$", re.I | re.S)


_VERBS = ("change", "replace", "correct", "edit", "update", "make", "fix", "instead", "signature")


def _fix_typos(t: str) -> str:
    """'chnage' -> 'change', 'replce' -> 'replace': people type fast, and speech recognition mishears. Only the instruction words are touched."""
    from rapidfuzz import fuzz
    out = []
    for w in re.split(r"(\s+)", t):
        lw = w.lower()
        if lw.isalpha() and lw.isascii() and len(lw) >= 4 and lw not in _VERBS:
            best = max(_VERBS, key=lambda v: fuzz.ratio(lw, v))
            if fuzz.ratio(lw, best) >= 80 and lw not in ("chance", "charge", "mark", "made", "wake", "take"):
                w = best
        out.append(w)
    return "".join(out)


# English instruction words that a Malayalam-script transcription writes in Malayalam letters ("ചേഞ്ച് മേരി ടു മേരി ജോസഫ്")
_EN_IN_ML = {"ചേഞ്ച്": "change", "ചേഞ്ജ്": "change", "ചെയ്ഞ്ച്": "change", "റീപ്ലേസ്": "replace", "ടു": "to", "വിത്ത്": "with", "ഫ്രം": "from",
             "ഇൻടു": "into", "ഇൻസ്റ്റഡ്": "instead", "ഓഫ്": "of", "ദി": "the", "നെയിം": "name", "അറ്റ്": "at", "എൻഡ്": "end", "സിഗ്നേച്ചർ": "signature"}


def _en_words(t: str) -> str:
    return " ".join(_EN_IN_ML.get(w, w) for w in t.split()) if any(w in _EN_IN_ML for w in t.split()) else t


def _unglue(t: str) -> str:
    """Words typed without spaces: 'changeMarytoMaryJoseph' -> 'change Mary to Mary Joseph'. Only long, space-free tokens that start with
    an instruction word are touched, and 'to/into/with/from' are only split off where a capital letter follows, so ordinary words stay whole."""
    out = []
    for tok in re.split(r"(\s+)", t):
        if len(tok) >= 12 and re.match(r"(?i)^(change|replace|correct|edit|update|make|fix)", tok):
            tok = re.sub(r"(?i)^(change|replace|correct|edit|update|make|fix)(?=[A-Za-z])", r"\1 ", tok)
            tok = re.sub(r"(?<=[a-z])(to|into|with|from)(?=[A-Z])", r" \1 ", tok)
            tok = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", tok)
        out.append(tok)
    return "".join(out)


def _clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip(_QUOTES)
    s = _FILLER.sub("", s)
    s = re.sub(r"^(?:the|a|an)\s+", "", s, flags=re.I)
    return s.strip(_QUOTES)


def parse(text: str) -> dict | None:
    """-> {"x": old, "y": new, "at_end": bool} for a replace request, else None (then it is an ordinary note to add)."""
    t = (text or "").strip()
    if not t:
        return None
    t = _en_words(t)
    t = _fix_typos(_unglue(t))
    at_end_said = bool(_END.search(t))
    # where in the letter ("the name at the end of the letter", "in the signature") says WHERE, so it is not part of the new value
    t = re.sub(r"[,;]?\s*\b(?:in |at |on |for )?(?:the )?(?:(?:name|peru) )?(?:at|in|on) the (?:end|bottom|last line)(?: of (?:the )?letter)?\b", " ", t, flags=re.I)
    if not re.search(r"\b(?:make|change|set)\s+(?:the\s+)?(?:signature|signed name)", t, re.I):
      t = re.sub(r"[,;]?\s*\b(?:in |at |on )?(?:the )?(?:signature|signed name)(?: of (?:the )?letter)?\b(?!\s+(?:should|to|as|be|is))", " ", t, flags=re.I)
    t = re.sub(r"\s+of (?:the )?letter\s*$", "", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" ,;")
    t = re.sub(r"\s+(?:at the end|in the end|at the bottom|please|pls|thanks|thank you)\s*$", "", t, flags=re.I).strip()   # polite/location tails
    m0 = re.search(r"^(?:i want |i'd like |make )?(?:the )?(?:name |signature )?(?:to be |should be |should say |to say |as )(?P<y>.+?)\s+instead of\s+(?P<x>.+)$", t, re.I)
    if m0 and at_end_said:
        return {"x": _clean(m0.group("x")), "y": _clean(m0.group("y")), "at_end": True}
    m = _EN_SIGN.search(t)
    if m and not re.search(r"\bfrom\b", t, re.I):
        y = _clean((m.group("y") or m.group("y2") or ""))
        y = re.sub(r"^(?:to|as|be|is|should be|will be)\s+", "", y, flags=re.I)
        y = re.sub(r"\s+(?:at the end|please|pls|thanks)$", "", y, flags=re.I).strip(_QUOTES)
        if y and len(y.split()) <= 6:
            return {"x": "", "y": y, "at_end": True}
    for rx in (_EN_FROM, _EN_INSTEAD, _EN_PLAIN, _EN_BARE_FROM, _ML, _MANGLISH):
        m = rx.search(t)
        if not m:
            continue
        x, y = m.groupdict().get("x", ""), m.groupdict().get("y", "")
        at_end = at_end_said or bool(_END.search(t))
        # "...the name at the end from mary to kunjumol mary": the part before "from" is not X
        x = re.split(r"\bfrom\b", x, flags=re.I)[-1] if re.search(r"\bfrom\b", x, re.I) else x
        x, y = _clean(_END.sub("", x)), _clean(y)
        y = re.sub(r"\s+(?:at the end|in the end|please|pls|thanks|thank you)$", "", y, flags=re.I).strip(_QUOTES)
        if x.lower() in _GENERIC or not y or x.lower() == y.lower():
            continue
        return {"x": x, "y": y, "at_end": at_end}
    m = _ML_LOOSE.search(t)
    if m:
        x, y = _clean(m.group("x")), _clean(m.group("y"))
        if x and y and x.lower() != y.lower():
            return {"x": x, "y": y, "at_end": at_end_said, "loose": True}
    return None


def replace_word(text: str, x: str, y: str) -> tuple[str, bool]:
    """Replace x by y as a whole word / phrase (case-insensitive). -> (new text, changed?)."""
    new, n = re.subn(r"(?<![\w])" + re.escape(x) + r"(?![\w])", y, text, flags=re.I)
    return new, n > 0
