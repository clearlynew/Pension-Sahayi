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
_EN_PLAIN = re.compile(r"\b(?:change|replace|correct|edit|update|make|fix)\b\s+(?P<x>.+?)\s+(?:to|into|with|by)\s+(?P<y>.+)$", re.I | re.S)
_EN_BARE_FROM = re.compile(r"\bfrom\s+(?P<x>.+?)\s+to\s+(?P<y>.+)$", re.I | re.S)         # "the name from Mary to Kunjumol Mary"
_EN_INSTEAD = re.compile(r"\b(?:write|put|use)\s+(?P<y>.+?)\s+instead of\s+(?P<x>.+)$", re.I | re.S)
# Malayalam: "X മാറ്റി Y ആക്കൂ", "X എന്നത് Y എന്നാക്കൂ", "X-ന് പകരം Y"; typed: "X maatti Y aakku"
_ML = re.compile(r"(?P<x>.+?)\s*(?:എന്നത്|എന്ന് ഉള്ളത്|മാറ്റി|ന് പകരം|-ന് പകരം)\s*(?P<y>.+?)\s*(?:ആക്കൂ|ആക്കു|ആക്ക്|ആക്കിക്കോളൂ|ആക്കിക്കോ|ആക്കണം|ആക്കുക|എന്നാക്കണം|എന്നാക്കി|എന്നാക്ക്|എന്നാക്കൂ|എന്ന് ആക്കൂ|എന്ന് എഴുതൂ|എന്ന് മാറ്റൂ|ആക്കിയാൽ മതി)\s*$", re.S)
# "ലക്ഷ്മി ദേവി മാറ്റി ലക്ഷ്മി" (no closing verb): only a guess, so it is marked loose and must find X in the letter to count
_ML_LOOSE = re.compile(r"^(?P<x>\S+(?:\s+\S+)?)\s+(?:മാറ്റി|മാറ്റിയിട്ട്)\s+(?P<y>\S+(?:\s+\S+){0,2})\s*$", re.S)
_FILLER = re.compile(r"^(?:വെറും|ഒണ്ലി|ജസ്റ്റ്|just|only|simply|plain)\s+", re.I)
_MANGLISH = re.compile(r"(?P<x>.+?)\s+(?:maatti|mati|mattu|mattiyittu)\s+(?P<y>.+?)\s+(?:aakku|aakkoo|aakkam|aakkanam|akku|ezhuthu|ezhuthoo)\s*$", re.I | re.S)


# "make the signature Kunjumol Mary", "sign it as Kunjumol Mary", "the name at the end should be Kunjumol Mary"
_EN_SIGN = re.compile(r"(?:\bsign(?:ed|ature)?\b|name (?:at|in) the end|name at the bottom|last name line)\W*(?:\w+\W+){0,3}?(?:to|as|be|is|say|read|should be|should say|will be|:)\s+(?P<y>.+)$|"
                      r"\b(?:make|change|set)\s+(?:the\s+)?(?:signature|signed name|name (?:at|in) the end|name at the bottom)\s+(?P<y2>.+)$", re.I | re.S)


# "പേര് മേരി ജോസഫ് ആക്കൂ", "പേര് മാറ്റണം, മേരി ജോസഫ്", "മേരിയുടെ പേര് മേരി ജോസഫ് എന്ന് മാറ്റണം"; typed: "peru Mary Josef aakku": says WHAT the name should be, not what it was
_NAME_WORD = r"(?:പേരിനെ|പേരിൽ|പേര്|പേരു|പേരും)"
_CLOSE = r"(?:എന്നാക്കണം|എന്നാക്കൂ|എന്നാക്കി|എന്നാക്ക്|എന്നാകണം|എന്നാണ്|എന്ന് മാറ്റണം|എന്ന് മാറ്റൂ|എന്ന് മാറ്റുക|എന്ന് ആക്കൂ|എന്ന് ആക്കണം|എന്ന് എഴുതൂ|എന്ന് എഴുതണം|എന്ന് വേണം|എന്ന്|ആക്കൂ|ആക്കു|ആക്കണം|ആക്കുക|ആക്കി|ആക്കിയാൽ മതി|ആക്കിക്കോ|ആക്കിക്കോളൂ|ആയിരിക്കണം|ആകണം|ആണ്|മതി)"
_ML_NAME_AFTER = re.compile(r"^(?:ഇനി\s+|പക്ഷേ\s+|അപ്പോൾ\s+)?(?:\S+(?:യുടെ|ന്റെ|ടെ)\s+|എന്റെ\s+)?" + _NAME_WORD + r"\s*(?:മാറ്റണം|മാറ്റൂ|മാറ്റുക|മാറ്റി)?\s*[,:]?\s*(?P<y>.+?)\s*" + _CLOSE + r"(?:\s*(?:മാറ്റൂ|മാറ്റണം|മാറ്റുക|ആക്കൂ|ആക്കണം|എഴുതൂ|എഴുതണം))?\s*[.!]?$", re.S)
_ML_NAME_VERB = re.compile(r"^(?:\S+(?:യുടെ|ന്റെ|ടെ)\s+|എന്റെ\s+)?" + _NAME_WORD + r"\s*(?:മാറ്റണം|മാറ്റൂ|മാറ്റുക|മാറ്റി)\s*[,:]?\s*(?P<y>.+?)\s*[.!]?$", re.S)
_MG_NAME = re.compile(r"^(?:ini\s+|ente\s+|pensionerude\s+)*(?:peru|per|name)\s+(?:maattanam|maattu|maatti)?\s*(?P<y>.+?)\s+(?:ennu|ennaakku|enn|aakku|aakkanam|aakkoo|akku|aanu|maattu|maattanam|vendam)(?:\s+(?:maattu|maattanam|aakku|aakkanam|ezhuthu))?\s*[.!]?$", re.I | re.S)
_MG_NAME_VERB = re.compile(r"^(?:ente\s+|pensionerude\s+)?(?:peru|per)\s+(?:maattanam|maattu|maatti)\s*[,:]?\s*(?P<y>.+?)\s*[.!]?$", re.I | re.S)


# English: "change the name to Mary Joseph", "make the name Hima P", "my name is Hima", "the name should be Hima"
_EN_NAME_SET = re.compile(r"^(?:please\s+|can you\s+|could you\s+|i want(?: you)? to\s+|i'?d like(?: you)? to\s+)*(?:change|make|set|put|write|update|correct)\s+(?:the\s+|my\s+)?(?:name|signature)\s*(?:to|as|into|be|:)?\s*(?P<y>[A-Za-z][A-Za-z.' -]{0,40})$", re.I)
_EN_NAME_IS = re.compile(r"^(?:no,?\s*|sorry,?\s*|actually,?\s*|please\s+)*(?:my|the|his|her)?\s*(?:full\s+|correct\s+|real\s+)?name\s*(?:is|should be|must be|has to be|needs to be|will be|should say|should read|'s)\s+(?P<y>[A-Za-z][A-Za-z.' -]{0,40})$", re.I)
_NOT_A_NAME = re.compile(r"\b(from|instead|with|replace|to|and|wrong|incorrect|different|missing|mistake|mistaken|spelled|spelt|misspelled|not|correct|right|same|fine|ok|okay|there|here|this|that)\b", re.I)
# Malayalam: "ഒപ്പിന്റെ ഭാഗത്ത് ഹിമ എന്ന് മതി" (in the signature, Hima is enough)
_ML_SIGN = re.compile(r"^(?:ഒപ്പിന്റെ ഭാഗത്ത്|ഒപ്പിന്റെ സ്ഥാനത്ത്|ഒപ്പിൽ|ഒപ്പ്|അവസാനത്തെ പേര്|താഴെ പേര്)\s*[,:]?\s*(?P<y>.+?)\s*(?:എന്ന് മതി|എന്ന് ആക്കൂ|എന്ന് ആക്കണം|എന്ന് എഴുതൂ|എന്ന് വേണം|എന്നാക്കൂ|ആക്കൂ|ആക്കണം|എന്ന്|മതി)\s*[.!]?$")


_EN_END_TO = re.compile(r"^(?:please\s+|can you\s+|could you\s+|i want(?: you)? to\s+)*(?:change|make|set|put|write|update)\s+(?:it\s+)?(?:to|as|into)\s+(?P<y>[A-Za-z][A-Za-z.' -]{0,40})$", re.I)


def _en_name_fallback(t: str, at_end_said: bool) -> dict | None:
    """Last resort for English, after the reader that knows the letter's own values has had its turn (it replaces the name everywhere it appears)."""
    for rx in (_EN_NAME_SET, _EN_NAME_IS) + ((_EN_END_TO,) if at_end_said else ()):      # "change the name at the end to X": "the name at the end" was already cut out
        m = rx.search(t.strip())
        if m:
            y = _clean(m.group("y")).strip(_QUOTES)
            if y and 0 < len(y.split()) <= 4 and not _NOT_A_NAME.search(y):
                return {"x": "", "y": y, "at_end": True}
    return None


def _name_request(t: str, at_end_said: bool) -> dict | None:
    t = _END.sub(" ", t)
    t = re.sub(r"\s+", " ", t).strip(" ,;")
    for rx in (_ML_SIGN, _ML_NAME_AFTER, _ML_NAME_VERB, _MG_NAME, _MG_NAME_VERB):
        m = rx.search(t)
        if m:
            y = _clean(m.group("y")).strip(_QUOTES)
            y = re.sub(r"\s+(?:എന്ന്|ennu)$", "", y, flags=re.I).strip(_QUOTES)
            if y and 0 < len(y.split()) <= 5 and not re.search(_NAME_WORD, y) and not re.search(r"മാറ്റി|പകരം|എന്നത്|maatti", y):
                return {"x": "", "y": y, "at_end": True}
    return None


_VERBS = ("change", "replace", "correct", "edit", "update", "make", "fix", "instead", "signature")


def _fix_typos(t: str) -> str:
    """'chnage' -> 'change', 'replce' -> 'replace': people type fast, and speech recognition mishears. Only the instruction words are touched."""
    from rapidfuzz import fuzz
    out = []
    for w in re.split(r"(\s+)", t):
        lw = w.lower()
        if lw.isalpha() and lw.isascii() and len(lw) >= 4 and lw not in _VERBS:
            best = max(_VERBS, key=lambda v: fuzz.ratio(lw, v))
            if fuzz.ratio(lw, best) >= 80 and lw[0] == best[0] and lw not in ("chance", "charge", "mark", "made", "wake", "take"):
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


# Ordinary spoken sentences: "... instead of just Mary, I want it to be Mary Joseph", "I want it to be Mary Joseph instead of Mary",
# "it should say Mary Joseph not just Mary", "it says Mary but make it Mary Joseph".
_LEAD_Y = re.compile(r"^(?:.*\b(?:i want it to be|i want it|it to be|should say|should be|to say|make it|change it to|put|use|write)\s+|(?:i meant|i mean|i want|i'd like|it should be|please)\s+)", re.I)
_NAT = [
    re.compile(r"(?P<y>[^,.;]+?)\s+is (?:correct|right|the right one)[,;]?\s*(?:and\s+|but\s+)?(?P<x>[^,.;]+?)\s+is (?:not|wrong|incorrect|not right|not correct)\s*[.!]?$", re.I),
    re.compile(r"(?P<y>[^,.;]+?)\s+rather than\s+(?P<x>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"(?:you wrote|you put|you have|it says|it said)\s+(?P<x>[^,.;]+?)\s*[,;]?\s+(?:but|and)\s+(?:i meant|i mean|i said|i want|it should be)\s+(?P<y>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"\b(?:swap|substitute|exchange|switch)\s+(?P<x>[^,.;]+?)\s+(?:for|with|by|to)\s+(?P<y>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"\b(?:rather (?:have|use|write|say)|prefer|better to have)\s+(?P<y>[^,.;]+?)\s+(?:than|over|to)\s+(?P<x>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"\b(?:i do not|i don't|do not|don't) want (?:just |only )?(?P<x>[^,.;]+?)\s*[,;]\s*(?:i want|but|just|only|put|write|make it)?\s*(?P<y>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"\b(?:put|write|use)\s+(?P<y>[^,.;]+?)\s+(?:where it says|in place of|in the place of|in the place where it says)\s+(?P<x>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"instead of (?:just |only |simply )?(?P<x>[^,.;]+?)\s*[,.;]?\s+(?:and |but |so )?(?:i want it|i'd like it|i want this|i want|i'd like|make it|change it|it should|it to)\s*(?:to be|be|say|as)?\s+(?P<y>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"^(?:no,?\s+)?not (?:just |only )?(?P<x>[^,.;]+?)\s*[,;]\s*(?P<y>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"(?P<y>[^,.;]+?)\s+instead of (?:just |only |simply )?(?P<x>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"(?P<y>[^,.;]+?)[,;]?\s+(?:and )?not (?:just |only )?(?P<x>[^,.;]+?)\s*[.!]?$", re.I),
    re.compile(r"(?:it says|the letter says|letter says|currently it says|it now says|now it says|it is|it's)\s+(?P<x>[^,.;]+?)\s*[,;]?\s*(?:but|and|so)?\s*(?:make it|change it to|i want it to be|i want|it should be|it has been|it is|it's|actually|really|in fact|now it is)\s+(?P<y>[^,.;]+?)\s*[.!]?$", re.I),
]


# The last thing said after a "new value" cue: "... I want it to be Mary Joseph", "... make it four months", "... should say Mary Joseph".
_NEWCUE = re.compile(r"(?:^|[\s,;:])(?:i want it to be|i want it as|i want it|it to be|to be|should be|should say|should read|must be|has to be|needs to be|ought to be|written as|spelled as|spelt as|make it|sign it as|as|say|read|put|write|use|needs to have|needs|should have|must have|has to say|it's|its|i want)\s+(?P<y>[^.;]+?)\s*[.!]?$", re.I)


def _grounded(t: str, known: list[str] | None, at_end_said: bool) -> dict | None:
    """Letter-grounded reading: find which of the letter's own values the sentence mentions (that is X), and take what follows the last
    "new value" cue as Y. Works for any sentence shape, in either order of old and new."""
    found = None
    for k in sorted((k for k in (known or []) if k and len(str(k)) >= 2), key=lambda z: -len(str(z))):
        if re.search(r"(?<!\w)" + re.escape(str(k)) + r"(?!\w)", t, re.I):
            found = str(k)
            break
    clauses = [c for c in re.split(r"[,;]", t) if c.strip()]
    m = None
    for i in range(len(clauses) - 1, -1, -1):          # the last clause first: "it's wrong, three months is not right, it's four months"
        m = _NEWCUE.search(", ".join(clauses[i:]).strip())
        if m:
            break
    if not m:
        return None
    y = _clean(_tidy_new(m.group("y")))
    if not y or len(y.split()) > 6 or y.lower() in _GENERIC:
        return None
    if found and y.lower() != found.lower():
        return {"x": found, "y": y, "at_end": at_end_said, "loose": True}
    if at_end_said and not found:
        return {"x": "", "y": y, "at_end": True, "loose": True}
    return None


def _natural(t: str) -> dict | None:
    for rx in _NAT:
        m = rx.search(t)
        if not m:
            continue
        x, y = _clean_x(m.group("x")), m.group("y")
        y = _clean(_tidy_new(_LEAD_Y.sub("", y.strip())))
        if x and y and x.lower() != y.lower() and len(y.split()) <= 6 and len(x.split()) <= 6:
            return {"x": x, "y": y, "at_end": False}
    return None


# Words that lead into the new value without being part of it ("could you make that Mary Joseph", "it's four months", "my full name Mary Joseph").
_LEADIN = {"could", "you", "can", "would", "will", "please", "make", "that", "it's", "its", "it", "my", "full", "whole", "complete", "name", "the", "a", "an", "is",
           "should", "be", "say", "read", "no", "yes", "yeah", "well", "so", "i", "i'd", "id", "like", "want", "rather", "have", "use", "put", "write", "as", "to",
           "just", "only", "actually", "really", "simply", "now", "and", "but", "then", "mean", "meant", "i'm", "im", "let", "us", "we", "me", "better", "also",
           "oh", "ah", "hmm", "um", "okay", "ok", "sorry", "hey", "kindly", "think", "believe", "written", "spelled", "spelt", "typed"}
_TRAILING = re.compile(r"\s+(?:where|which|that says|that said|it says|it said|because|since|as it|so that|to appear|to show|to come|to be there|sorry|please|there|here)\b.*$", re.I)


def _tidy_new(y: str) -> str:
    """The new value without the words that lead into it and the clause that trails it."""
    y = _TRAILING.sub("", y.strip())
    w = y.split()
    while len(w) > 1 and w[0].lower().strip(".,'") in _LEADIN:
        w.pop(0)
    return " ".join(w)


_X_NOUN = re.compile(r"^(?:the |my )?(?:name|word|words|text|date|office|place|signature)\s+(?=\S)", re.I)
_X_TAIL = re.compile(r"\s+(?:sorry|please|actually|really)$", re.I)


def _clean_x(x: str) -> str:
    """The old value without "the name" in front of it or "sorry" after it."""
    x = _clean(x)
    x = re.sub(r"^(?:പേരിനെ|പേരിൽ|പേര്|പേരു)\s+", "", x)
    x = _X_TAIL.sub("", _X_NOUN.sub("", x)).strip()
    return x


def _clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip(_QUOTES)
    s = _FILLER.sub("", s)
    s = re.sub(r"^(?:the|a|an)\s+", "", s, flags=re.I)
    return s.strip(_QUOTES)


def parse(text: str, known: list[str] | None = None) -> dict | None:
    """-> {"x": old, "y": new, "at_end": bool} for a replace request, else None (then it is an ordinary note to add).
    `known` are the values the letter is built from (name, office, issue ...). They let the last-resort reader work out WHAT is being replaced from
    what the sentence mentions, whatever its shape."""
    t = (text or "").strip()
    if not t:
        return None
    t = t.replace("ൻറ", "ന്റ").replace("ൺട", "ണ്ട")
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
    nm = _name_request(t, at_end_said)
    if nm:
        return nm
    nat = _natural(t)
    if nat:
        nat["loose"] = True                      # a spoken guess: if X is not found in the letter it is treated as a note, not an error
        nat["at_end"] = at_end_said or nat["x"].lower() in _GENERIC
        if nat["x"].lower() in _GENERIC:
            nat["x"] = ""
        return nat
    for rx in (_EN_FROM, _EN_INSTEAD, _EN_PLAIN, _EN_BARE_FROM, _ML, _MANGLISH):
        m = rx.search(t)
        if not m:
            continue
        x, y = m.groupdict().get("x", ""), m.groupdict().get("y", "")
        at_end = at_end_said or bool(_END.search(t))
        # "...the name at the end from mary to kunjumol mary": the part before "from" is not X
        x = re.split(r"\bfrom\b", x, flags=re.I)[-1] if re.search(r"\bfrom\b", x, re.I) else x
        x, y = _clean_x(_END.sub("", x)), _clean(y)
        y = re.sub(r"\s+(?:at the end|in the end|please|pls|thanks|thank you)$", "", y, flags=re.I).strip(_QUOTES)
        if x.lower() in _GENERIC or not y or x.lower() == y.lower():
            continue
        return {"x": x, "y": y, "at_end": at_end}
    g = _grounded(t, known, at_end_said)
    if g:
        return g
    en = _en_name_fallback(t, at_end_said)
    if en:
        return en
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


# ------------------------------------------------------------------ additions: "also mention the birth date difference"
# With no language model a free line cannot be translated, so the common things people ask to add are written properly, in both languages.
_TOPICS = [
    ("dob", re.compile(r"ജനനത്തീയതി|ജനന\s*തീയതി|ജനനതീയതി|ജനന തിയതി|birth\s*-?\s*date|date of birth|\bdob\b|\bage\b|janana\s*thee?yathi|janmadinam", re.I),
     "ആധാറിലെയും പെൻഷൻ രേഖയിലെയും ജനനത്തീയതിയിലെ വ്യത്യാസവും കാരണമാകാം. ദയവായി അതുകൂടി പരിശോധിക്കണം.",
     "The difference in the birth date between my Aadhaar and my pension record may also be a reason. Please check that as well."),
    ("link", re.compile(r"ലിങ്ക്|ബന്ധിപ്പി|ബാങ്ക്\s*അക്കൗണ്ട്|link(?:ed|ing)?\b|bank account", re.I),
     "എന്റെ ആധാർ ബാങ്ക് അക്കൗണ്ടുമായി ബന്ധിപ്പിച്ചിട്ടുണ്ടോ എന്നും ദയവായി പരിശോധിക്കണം.",
     "Please also check whether my Aadhaar is linked to my bank account."),
    ("income", re.compile(r"ഏക\s*വരുമാനം|വരുമാനമില്ല|വേറെ വരുമാനം|only (?:source of )?income|no other income|only (?:means|support)", re.I),
     "ഈ പെൻഷൻ മാത്രമാണ് എന്റെ വരുമാനം.", "This pension is my only income."),
    ("medical", re.compile(r"അസുഖ|രോഗ|മരുന്ന്|ചികിത്സ|ആശുപത്രി|\b(?:ill|illness|sick|medicine|medicines|medical|treatment|hospital)\b", re.I),
     "ചികിത്സയ്ക്കും മരുന്നിനും എനിക്ക് ഈ പെൻഷൻ ആവശ്യമാണ്.", "I need this pension for my treatment and medicines."),
    ("urgent", re.compile(r"അടിയന്തര|പെട്ടെന്ന്|വേഗം|ഉടൻ|\b(?:urgent|urgently|quickly|soon|at once|immediately|asap)\b", re.I),
     "ഇത് അടിയന്തരമായി പരിഗണിക്കണമെന്ന് അപേക്ഷിക്കുന്നു.", "I request that this be looked at urgently."),
    ("reply", re.compile(r"എഴുതി(?:യ)? മറുപടി|രേഖാമൂലം|written reply|reply in writing|in writing|reference number|റഫറൻസ് നമ്പർ", re.I),
     "ദയവായി എനിക്ക് രേഖാമൂലം മറുപടി നൽകണം.", "Please send me a written reply."),
    ("docs", re.compile(r"രേഖകൾ|രേഖ\s*(?:ഉണ്ട്|ഹാജരാക്ക)|documents?|certificate|proof|attach", re.I),
     "ആവശ്യമായ രേഖകൾ ഞാൻ ഹാജരാക്കാൻ തയ്യാറാണ്.", "I am ready to produce any documents that are needed."),
]


def add_topics(text: str) -> dict | None:
    """-> {"ml","en"} when the line asks to mention something we can word properly in both languages, else None."""
    t = (text or "").strip()
    hits = [(ml, en) for _, rx, ml, en in _TOPICS if rx.search(t)]
    if not hits:
        return None
    return {"ml": " ".join(h[0] for h in hits), "en": " ".join(h[1] for h in hits)}
