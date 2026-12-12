"""Text helpers: Malayalam number/date words, digit-by-digit reading, input
sanitising (privacy), yes/no intent parsing, date/month parsing."""
from __future__ import annotations

import re
from datetime import date, timedelta

# ---------------------------------------------------------------- numbers
_UNITS = {1: "ഒന്ന്", 2: "രണ്ട്", 3: "മൂന്ന്", 4: "നാല്", 5: "അഞ്ച്", 6: "ആറ്", 7: "ഏഴ്", 8: "എട്ട്", 9: "ഒമ്പത്"}
# unit forms after a "-ത്തി" tens stem (vowel-initial ones take a യ glide)
_UNITS_JOINED = {1: "യൊന്ന്", 2: "രണ്ട്", 3: "മൂന്ന്", 4: "നാല്", 5: "യഞ്ച്", 6: "യാറ്", 7: "യേഴ്", 8: "യെട്ട്", 9: "യൊമ്പത്"}
_TEENS = {10: "പത്ത്", 11: "പതിനൊന്ന്", 12: "പന്ത്രണ്ട്", 13: "പതിമൂന്ന്", 14: "പതിനാല്", 15: "പതിനഞ്ച്",
          16: "പതിനാറ്", 17: "പതിനേഴ്", 18: "പതിനെട്ട്", 19: "പത്തൊമ്പത്"}
_TENS = {2: "ഇരുപത്", 3: "മുപ്പത്", 4: "നാല്പത്", 5: "അമ്പത്", 6: "അറുപത്", 7: "എഴുപത്", 8: "എൺപത്", 9: "തൊണ്ണൂറ്"}
_TENS_STEM = {2: "ഇരുപത്തി", 3: "മുപ്പത്തി", 4: "നാല്പത്തി", 5: "അമ്പത്തി", 6: "അറുപത്തി", 7: "എഴുപത്തി", 8: "എൺപത്തി",
              9: "തൊണ്ണൂറ്റി"}
DIGITS_ML = ["പൂജ്യം", "ഒന്ന്", "രണ്ട്", "മൂന്ന്", "നാല്", "അഞ്ച്", "ആറ്", "ഏഴ്", "എട്ട്", "ഒമ്പത്"]
DIGITS_EN = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
MONTHS_ML = ["ജനുവരി", "ഫെബ്രുവരി", "മാർച്ച്", "ഏപ്രിൽ", "മേയ്", "ജൂൺ", "ജൂലൈ", "ഓഗസ്റ്റ്", "സെപ്റ്റംബർ", "ഒക്ടോബർ",
             "നവംബർ", "ഡിസംബർ"]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December"]

# Malayalam names of Latin letters (used for initials and spelling out)
LETTER_NAMES = {
    "A": "എ", "B": "ബി", "C": "സി", "D": "ഡി", "E": "ഇ", "F": "എഫ്", "G": "ജി", "H": "എച്ച്", "I": "ഐ", "J": "ജെ",
    "K": "കെ", "L": "എൽ", "M": "എം", "N": "എൻ", "O": "ഒ", "P": "പി", "Q": "ക്യൂ", "R": "ആർ", "S": "എസ്", "T": "ടി",
    "U": "യു", "V": "വി", "W": "ഡബ്ല്യു", "X": "എക്സ്", "Y": "വൈ", "Z": "സെഡ്",
}
ML_LETTER_TO_LATIN = {v: k for k, v in LETTER_NAMES.items()}
ML_LETTER_TO_LATIN.update({"ഏ": "A", "ഈ": "E", "ജേ": "J", "കേ": "K", "ഓ": "O", "ഡബിൾയു": "W", "ക്യു": "Q", "സീ": "C",
                           "ബീ": "B", "ഡീ": "D", "ജീ": "G", "പീ": "P", "ടീ": "T", "വീ": "V", "എഛ്": "H"})


def ml_number(n: int) -> str:
    """0..9999 in Malayalam words (reading style used for dates/years)."""
    if n == 0:
        return DIGITS_ML[0]
    if n < 10:
        return _UNITS[n]
    if n < 20:
        return _TEENS[n]
    if n < 100:
        t, u = divmod(n, 10)
        return _TENS[t] if u == 0 else _TENS_STEM[t] + _UNITS_JOINED[u]
    if n < 1000:
        h, r = divmod(n, 100)
        if h == 1:
            head = "നൂറ്"
        elif h == 2:
            head = "ഇരുനൂറ്"
        else:
            head = _UNITS[h] + "നൂറ്"
        return head if r == 0 else head.replace("ൂറ്", "ൂറ്റി") + " " + ml_number(r)
    th, r = divmod(n, 1000)
    head = "ആയിരം" if th == 1 else (_UNITS[th] + "ായിരം").replace("ന്ന്ായിരം", "ന്നായിരം").replace("്ായിരം", "ായിരം")
    return head if r == 0 else head.replace("ായിരം", "ായിരത്തി").replace("ആയിരം", "ആയിരത്തി") + " " + ml_number(r)


def ml_year(y: int) -> str:
    if 2000 <= y < 2100:
        return "രണ്ടായിരത്തി" + (" " + ml_number(y - 2000) if y > 2000 else "")
    if 1900 <= y < 2000:
        return "ആയിരത്തി തൊള്ളായിരത്തി" + (" " + ml_number(y - 1900) if y > 1900 else "")
    return " ".join(DIGITS_ML[int(c)] for c in str(y))


def ml_date(d: date) -> str:
    return f"{ml_year(d.year)} {MONTHS_ML[d.month - 1]} {ml_number(d.day)}"


_EN_SMALL = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
             "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_EN_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_EN_ORD_IRREG = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth",
                 "nine": "ninth", "twelve": "twelfth"}


def _en_cardinal(n: int) -> str:
    if n < 20:
        return _EN_SMALL[n]
    t, u = divmod(n, 10)
    return _EN_TENS[t] + ("-" + _EN_SMALL[u] if u else "")


def _en_ordinal(n: int) -> str:
    c = _en_cardinal(n)
    head, sep, last = c.rpartition("-")
    if last in _EN_ORD_IRREG:
        last = _EN_ORD_IRREG[last]
    elif last.endswith("y"):
        last = last[:-1] + "ieth"
    else:
        last += "th"
    return head + sep + last


def en_date(d: date) -> str:
    y = d.year
    yw = f"twenty {_en_cardinal(y - 2000)}" if 2010 <= y < 2100 else (
        "two thousand" + (f" {_en_cardinal(y - 2000)}" if y > 2000 else "")) if 2000 <= y < 2010 else (
        f"{_en_cardinal(y // 100)} {_en_cardinal(y % 100)}" if y % 100 else f"{_en_cardinal(y // 100)} hundred")
    return f"the {_en_ordinal(d.day)} of {MONTHS_EN[d.month - 1]}, {yw}"


def to_ascii_digits(s: str) -> str:
    return s.translate({0x0D66 + i: ord("0") + i for i in range(10)})


def spoken_ref(ref: str, lang: str = "ml") -> str:
    """A reference number read character by character, e.g. PGRG-00002312-2023."""
    out = []
    for ch in ref:
        if ch.isdigit():
            out.append((DIGITS_ML if lang == "ml" else DIGITS_EN)[int(ch)])
        elif ch.isalpha():
            out.append(LETTER_NAMES.get(ch.upper(), ch) if lang == "ml" else ch.upper())
        else:
            out.append(",")
    return " ".join(out).replace(" , ", ", ")


# ---------------------------------------------------------------- privacy
_OTP = re.compile(r"(\botp\b|ഒടിപി|ഒ\.?ടി\.?പി|password|pass\s?word|പാസ്‌?വേഡ്|പാസ്‌?വേർഡ്|\bpin\b|പിൻ നമ്പർ|\bcvv\b)", re.I)
_LONG_DIGITS = re.compile(r"(?<!\d)(?:\d[\s-]?){11}\d(?!\d)")
_OFFICIAL_REF = re.compile(r"\b[A-Za-z]{3,6}-\d{4,}(?:-\d{2,6})?\b")


def sanitize(text: str) -> tuple[str, list[str]]:
    """Mask full Aadhaar numbers to the last four digits and drop OTP/password
    utterances entirely. Returns (clean_text, warnings)."""
    warnings: list[str] = []
    t = to_ascii_digits(text or "")
    if _OTP.search(t):
        warnings.append("secret")
        return "", warnings

    def mask(m: re.Match) -> str:
        digits = re.sub(r"\D", "", m.group(0))
        warnings.append("aadhaar")
        return "XXXX XXXX " + digits[-4:]

    kept: list[str] = []                       # an official reference such as PGRG-00002312-2023 has 12 digits too: it is not an Aadhaar number
    t = _OFFICIAL_REF.sub(lambda m: (kept.append(m.group(0)), f"\x00{len(kept) - 1}\x00")[1], t)
    t = _LONG_DIGITS.sub(mask, t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], t)
    return t.strip(), warnings


# ---------------------------------------------------------------- intents
def _tokens(text: str) -> list[str]:
    return [t for t in re.split(r"[\s,.!?;:]+", text.lower()) if t]


NEG = ("അല്ല", "ഇല്ല", "വേണ്ട", "ശരിയല്ല", "തെറ്റ", "മാറ്റ", "no", "nope", "not", "cancel", "change", "wrong",
       "alla", "illa", "venda", "vendaa", "stop", "nah", "negative", "disagree", "can't", "cant", "cannot", "പറ്റുന്നില്ല")
POS = ("സമ്മതമ", "സമ്മതിക്ക", "സമ്മതിച്ച", "ആവാം", "ആകട്ടെ", "ശരിയാണ", "ഒകെ", "അയച്ചോ", "അയക്ക", "അയയ്ക്ക", "ചെയ്തോളൂ", "ആയിക്കോട്ടെ", "ആകാം", "സമ്മതം", "പോട്ടെ", "ayyicho", "ayakku",
       "ayakkoo", "sammatham", "aakam", "അതെ", "അതേ", "ശരി", "ഉവ്വ", "ഉണ്ട", "ഓക്കെ", "ഓകെ", "ഒക്കെ", "yes", "yeah", "yep", "ok", "okay", "correct",
       "right", "fine", "agree", "alright", "perfect", "absolutely", "definitely", "certainly", "yup", "yea", "sure", "യെസ്", "യേസ്", "സെൻഡ്", "ഒകെ", "athe", "sheri", "sari", "aanu", "ആണ്", "ആണ", "പറ്റും", "കഴിയും", "ചെയ്തു", "കഴിഞ്ഞു", "done", "finished", "ready")
SKIP = ("അറിയില്ല", "ഓർമ്മയില്ല", "skip", "dont know", "don't know", "unknown", "വേണ്ട", "ഇല്ല", "no", "arriyilla")
CHANGE = ("മാറ്റണം", "മാറ്റ", "change", "changes", "changing", "edit", "correct it", "തിരുത്ത", "ചേഞ്ച", "ചേഞ്ജ", "ചെയ്ഞ്ച", "ചെഞ്ച", "എഡിറ്റ്")


def fold(s) -> str:
    """Comparison form of a name or phrase: lower case, punctuation and extra spaces ignored ('K. Mary' == 'k mary')."""
    return re.sub(r"\s+", " ", re.sub(r"[.\-',]", " ", str(s or "").casefold())).strip()


def _hit(tok: str, words: tuple) -> bool:
    """Latin words must match exactly (so 'Suresh' is not 'sure'); Malayalam words
    match by prefix to allow inflections (അല്ലല്ലോ, ഇല്ലാ ...)."""
    for w in words:
        if w.isascii():
            if tok == w:
                return True
        elif tok.startswith(w):
            return True
    return False


# Spoken-Malayalam words typed in English letters ("Manglish"), and verbs people say to mean "go ahead". Spelling is never
# consistent (ezhudu / ezhuthu / ezhuthoo), so these are matched approximately - all offline, no model needed.
FUZZ_POS = ("athe", "aanu", "shari", "sheri", "ayyicho", "ayakku", "ayakkoo", "ezhuthu", "ezhudu", "ezhuthoo", "cheyyu", "cheyyoo",
            "cheyyam", "venam", "kollam", "pokam", "sammatham", "aakam", "okkey", "thudangu", "thudagam", "sheriyanu", "shariyanu")
FUZZ_CHANGE = ("maattanam", "maatanam", "mattanam", "maattam", "thiruttanam", "thiruthanam", "thirutanam", "thirutham")   # മാറ്റണം, തിരുത്തണം
FUZZ_NEG = ("illa", "alla", "venda", "vendaa", "thettu", "sheriyalla", "shariyalla")
STAGE_POS = ("എഴുത", "ചെയ്യൂ", "ചെയ്യൂ", "ചെയ്യാം", "പോകാം", "തുടങ്ങ", "വേണം", "കൊള്ളാം")


def _fuzzy(tok: str, words: tuple) -> bool:
    if not tok.isascii() or len(tok) < 4:
        return False
    from rapidfuzz import fuzz
    return any(fuzz.ratio(tok, w) >= 82 for w in words)


_NEGATED = re.compile(r"\b(?:don'?t|dont|doesn'?t|isn'?t|isnt|aren'?t|wasn'?t|not|never|cannot|can'?t|won'?t)\b", re.I)
_POSITIVE_NEGATION = re.compile(r"why not|of course not|not bad|no problem|no worries|not a problem|sure thing", re.I)
# plain ways of agreeing or refusing that no word list would otherwise catch
_YES_PHRASES = re.compile(r"^\s*(?:h?aa+|ആ+|ഹാ+|haan|haa+n?)\s*[.!]?\s*$|why not|uh ?huh|mm ?hm+|looks (good|fine|right)|all good|exactly|you got it|got it|right on|fine by me|works for me|sounds right|no problem|no worries", re.I)
_NO_PHRASES = re.compile(r"please don'?t|^\s*don'?t\b|changed my mind|forget it|not now|no thanks|not at all|isn'?t right|is not right|doesn'?t look right|call it off|drop it", re.I)


# Consent safety rule: a "yes" can send a letter, so it must be short and unambiguous. A hesitation or a contrast ("wait", "but",
# "actually", പക്ഷേ, ഒന്ന് നിൽക്കൂ) means the person is about to say something else; a long sentence that only contains a yes-like word
# ("I need to correct that") is not an answer. Both cases return None, so the app asks again instead of acting.
_HESITATION = re.compile(r"\b(wait|hold on|hang on|one (sec|second|moment|minute)|just a (sec|second|moment|minute)|but|actually|except|"
                         r"however|although|though|before (you|that|sending|it)|pakshe|nikku|nilkku)\b|"
                         r"പക്ഷ[േെ]|എന്നാൽ|നിൽക്ക|നിൽക്കൂ|നില്ക്ക|ഒരു മിനിറ്റ്|ഒന്ന് നിൽ", re.I)
YES_MAX_WORDS = 6        # a plain yes is a few words; anything longer must say it explicitly ("send it", "go ahead")


def yes_no(text: str) -> str | None:
    """'yes' | 'no' | 'change' | 'keep' | None. A 'yes' that is mixed with a hesitation, or that comes only from a yes-like word in
    a long sentence, is None (ask again): saying yes by accident must not send a letter."""
    got, explicit = _yes_no(text)
    if got != "yes":
        return got
    t = text.strip().lower()
    if _HESITATION.search(t):
        return None
    if not explicit and len(_tokens(t)) > YES_MAX_WORDS:
        return None
    return got


def _yes_no(text: str) -> tuple[str | None, bool]:
    """-> (answer, explicit): explicit is True when a whole phrase ("send it", "go ahead") gave the answer, not a single word."""
    got = _yes_no_raw(text)
    return got, got == "yes" and bool(_EXPLICIT_YES.search(text.strip().lower()))


_EXPLICIT_YES = re.compile(r"go ahead|send it|\bsend\b|sounds good|of course|please do\b(?!n)|\bdo it\b|go for it|that works|that'?s fine|"
                           r"അയച്ചോ|അയക്ക|അയയ്ക്ക", re.I)


def _yes_no_raw(text: str) -> str | None:
    """'yes' | 'no' | 'change' | 'keep' | None. Negatives win ('ശരിയല്ല' starts with 'ശരി')."""
    t = text.strip().lower()
    toks = _tokens(t)
    if not toks:
        return None
    if re.search(r"ശരിയല്ല|ശരിയാവില്ല|not (right|correct)|that'?s wrong|don'?t send|do not send|അയ(യ്)?ക്ക\u0d47?ണ്ട", t):
        return "no"
    if re.search(r"മാറ്റ\u0d47?ണ്ട|മാറ്റം വേണ്ട|മാറ്റമൊന്നും വേണ്ട|\bno changes?\b|(don'?t|do not) (want|need)( to)?( any)? change|"
                 r"without (any )?changes?|keep it (as is|the same)", t):
        return "keep"
    if re.search(r"go ahead|send it|\bsend\b|sounds good|of course|please do\b(?!n)|\bdo it\b|go for it|that works|that'?s fine", t):
        return "yes"
    if re.search(r"never ?mind|(don'?t|do not) want (that|it|this)|\b(don'?t|do not) do (that|it)\b|\bgo on\b(?!.*\bno\b)", t):
        return "no" if not re.search(r"\bgo on\b", t) else "yes"
    if _NO_PHRASES.search(t):
        return "no"
    if _YES_PHRASES.search(t):
        return "yes"
    from . import phrasebook as pb                    # regional phrases confirmed by native speakers (only verified ones count)
    if pb.matches("keep", t):
        return "keep"
    if any(_hit(tok, CHANGE) for tok in toks) or pb.matches("change", t):
        return "change"
    if any(_hit(tok, NEG) for tok in toks) or pb.matches("no", t):
        return "no"
    if any(_hit(tok, POS) for tok in toks) or pb.matches("yes", t):
        if _NEGATED.search(t) and not _POSITIVE_NEGATION.search(t):          # "that isn't right", "please don't": a positive word that is negated
            return "no"
        return "yes"
    if any(_fuzzy(tok, FUZZ_CHANGE) for tok in toks):
        return "change"
    if any(_fuzzy(tok, FUZZ_NEG) for tok in toks):
        return "no"
    if any(_fuzzy(tok, FUZZ_POS) for tok in toks) or any(tok.startswith(STAGE_POS) for tok in toks):
        return "yes"
    return None


_BACK = re.compile(r"\b(go back|back|undo|previous)\b|തിരികെ|തിരിച്ച് ?പോ|തിരിച്ചു ?പോ|പിന്നോട്ട്|പിറകോട്ട്|മുമ്പത്തേ", re.I)


def is_back(text: str) -> bool:
    from . import phrasebook as pb
    return bool(_BACK.search(text or "")) or pb.matches("back", text or "")


def num_date(d: date) -> str:
    """Numeric style for letters, e.g. '23 നവംബർ 2026'."""
    return f"{d.day} {MONTHS_ML[d.month - 1]} {d.year}"


def strip_leading_polarity(text: str) -> str:
    """'അല്ല, കുഞ്ഞുമോൾ മേരി' -> 'കുഞ്ഞുമോൾ മേരി'."""
    toks = re.split(r"(\s+)", text.strip())
    i = 0
    while i < len(toks):
        w = toks[i].strip(" ,.!?").lower()
        if toks[i].isspace() or w == "" or _hit(w, NEG + POS):
            i += 1
        else:
            break
    return "".join(toks[i:]).strip()


def is_skip(text: str) -> bool:
    t = text.strip().lower()
    return any(t.startswith(s) for s in SKIP)


def script_check(text: str) -> str:
    """'ok' for Malayalam/English/mixed, 'other' when mostly another Indic script, 'empty'."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "empty"
    ml = sum(1 for c in letters if "ഀ" <= c <= "ൿ")
    lat = sum(1 for c in letters if c.isascii())
    if (ml + lat) / len(letters) >= 0.5:
        return "ok"
    return "other"


# ---------------------------------------------------------------- dates
_MONTH_KEYS = {
    1: ("january", "jan", "janavari", "januvari", "ജനുവരി", "ജനു"), 2: ("february", "feb", "pharavari", "februvari", "ഫെബ്രുവരി", "ഫെബ്"),
    3: ("march", "mar", "മാർച്ച", "മാർച്"), 4: ("april", "apr", "eppril", "epril", "aprl", "ഏപ്രിൽ", "ഏപ്രില", "ഏപ്രി"),
    5: ("may", "mey", "മേയ്", "മെയ്", "മേയ", "മെയ"), 6: ("june", "jun", "joon", "ജൂൺ", "ജൂണ"),
    7: ("july", "jul", "julai", "julay", "ജൂലൈ", "ജൂലായ്", "ജൂലായ"), 8: ("august", "aug", "agast", "agasthu", "ogast", "ഓഗസ്റ്റ്", "ആഗസ്റ്റ്", "ഓഗസ്റ"),
    9: ("september", "sep", "sept", "septhambar", "septambar", "sepmbar", "സെപ്റ്റംബർ", "സെപ്തംബർ", "സെപ്റ്റ", "സെപ്തം"),
    10: ("october", "oct", "okthobar", "oktobar", "okto", "ഒക്ടോബർ", "ഒക്ടോ", "ഒക്ടോബ"),
    11: ("november", "nov", "nombar", "novambar", "നവംബർ", "നവം", "നവംബ"), 12: ("december", "dec", "disambar", "decambar", "ഡിസംബർ", "ഡിസം", "ഡിസംബ"),
}
_OLD_CHILLU = (("ന്\u200d", "ൻ"), ("ല്\u200d", "ൽ"), ("ര്\u200d", "ർ"), ("ള്\u200d", "ൾ"), ("ണ്\u200d", "ൺ"))


def _plain_ml(w: str) -> str:
    """The old way of writing a chillu (consonant + virama + ZWJ) -> the one-character form, and no joiners: the same word is typed several ways."""
    for a, b in _OLD_CHILLU:
        w = w.replace(a, b)
    return w.replace("\u200d", "").replace("\u200c", "")


_EN_MONTH_ENDS = ("il", "ilu", "ile", "l", "inu", "u")     # Manglish endings: "augustil", "junil". Not "Mary" (March) or "Augustine"


def month_of(word: str) -> int | None:
    w = _plain_ml(word.lower().strip(" ,."))
    for m, keys in _MONTH_KEYS.items():
        if any(w.startswith(k) if not k.isascii() else w == k or w.startswith(k) and w[len(k):] in _EN_MONTH_ENDS for k in keys):
            return m
    return None


def _year(y: int) -> int:
    return y + (1900 if y > 30 else 2000) if y < 100 else y


def _mk(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


# ---- dates said in number words: "thirty April two thousand three", "nineteen fifty", "മുപ്പത് ഏപ്രിൽ രണ്ടായിരത്തി മൂന്ന്"
_NW_UNIT = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                                       "seventeen eighteen nineteen".split())}
_NW_UNIT["oh"] = 0
_NW_TENS = {w: 20 + 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
_NW_ORD = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10,
           "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14, "fifteenth": 15, "sixteenth": 16, "seventeenth": 17,
           "eighteenth": 18, "nineteenth": 19, "twentieth": 20, "thirtieth": 30}


def _en_run(tokens: list[str]) -> int | None:
    """One run of English number words -> a number. 'nineteen fifty' and 'twenty twenty six' are read as years, as people say them."""
    vals = [(_NW_UNIT.get(w) if w in _NW_UNIT else _NW_TENS.get(w) if w in _NW_TENS else _NW_ORD.get(w)) for w in tokens if w != "and"]
    toks = [w for w in tokens if w != "and"]
    if not toks or any(v is None for v in vals if False):
        return None
    big = [w for w in toks if w in ("hundred", "thousand")]
    if not big and len(toks) >= 2 and (toks[0] == "nineteen" or (toks[0] == "twenty" and (toks[1] in _NW_TENS or toks[1] in ("oh",) or
                                                                                               (toks[1] in _NW_UNIT and _NW_UNIT[toks[1]] >= 10)))):
        rest = _en_small(toks[1:])
        if rest is not None:
            return (19 if toks[0] == "nineteen" else 20) * 100 + rest
    total = cur = 0
    for w in toks:
        if w in _NW_UNIT or w in _NW_TENS or w in _NW_ORD:
            cur += _NW_UNIT.get(w, _NW_TENS.get(w, _NW_ORD.get(w)))
        elif w == "hundred":
            cur = (cur or 1) * 100
        elif w == "thousand":
            total += (cur or 1) * 1000
            cur = 0
        else:
            return None
    return total + cur


def _en_small(toks: list[str]) -> int | None:
    """0..99 from words: 'fifty', 'twenty six', 'oh five', 'five'."""
    if toks and toks[0] == "oh":
        toks = toks[1:]
    if not toks:
        return None
    n = 0
    for w in toks:
        v = _NW_UNIT.get(w, _NW_TENS.get(w, _NW_ORD.get(w)))
        if v is None:
            return None
        n += v
    return n if n < 100 else None


_ML_PHRASES: dict[str, int] | None = None
_ML_FIX = [("ഒൻപത്", "ഒമ്പത്"), ("തൊള്ളായിരത്തി", "ഒമ്പത്നൂറ്റി"), ("തൊള്ളായിരം", "ഒമ്പത്നൂറ്"), ("ഒമ്പത് നൂറ്റി", "ഒമ്പത്നൂറ്റി"),
           ("ഒമ്പത് നൂറ്", "ഒമ്പത്നൂറ്"), ("രണ്ടു", "രണ്ട്"), ("മൂന്നു", "മൂന്ന്"), ("നാലു", "നാല്"), ("അഞ്ചു", "അഞ്ച്"), ("ആറു", "ആറ്"), ("ഒരു", "ഒന്ന്")]
_ML_UNGLUE = {"യഞ്ച്": "അഞ്ച്", "യൊന്ന്": "ഒന്ന്", "യേഴ്": "ഏഴ്", "യെട്ട്": "എട്ട്", "യാറ്": "ആറ്", "യൊമ്പത്": "ഒമ്പത്"}


_ML_SUFFIX = ("ാം", "ാമത്തെ", "ിന്", "ിനാണ്", "ിൽ", "ിലാണ്", "ാണ്", "ാണ", "ആണ്")          # the 30th, on the 30th, in 1950, it is 30


def _ml_phrases() -> dict[str, int]:
    global _ML_PHRASES
    if _ML_PHRASES is None:
        d: dict[str, int] = {"പൂജ്യം": 0}
        for n in range(1, 2101):
            w = ml_number(n)
            d[w] = n
            for glued, plain in _ML_UNGLUE.items():           # "ഇരുപത്തിയഞ്ച്" is also said as two words, "ഇരുപത്തി അഞ്ച്"
                if "ത്തി" + glued in w:
                    d[w.replace("ത്തി" + glued, "ത്തി " + plain)] = n
        _short_units = {1: "ത്തൊന്ന്", 2: "ത്തിരണ്ട്", 3: "ത്തിമൂന്ന്", 4: "ത്തിനാല്", 5: "ത്തഞ്ച്", 6: "ത്താറ്", 7: "ത്തേഴ്", 8: "ത്തെട്ട്", 9: "ത്തൊമ്പത്"}
        short_of = {t_ * 10 + u_: tw[:-2] + sw for t_, tw in _TENS.items() if t_ <= 8 for u_, sw in _short_units.items()}
        for n in range(21, 2101):                             # the shortened way people say it: 25 "ഇരുപത്തഞ്ച്", 55 "അമ്പത്തഞ്ച്", 31 "മുപ്പത്തൊന്ന്", also at the end of a year
            if n % 100 in short_of:
                full, last = ml_number(n), ml_number(n % 100)
                if full.endswith(last):
                    d.setdefault(full[:-len(last)] + short_of[n % 100], n)
        for w, n in list(d.items()):                          # "മുപ്പതാം തീയതി", "മുപ്പതിന്", "1950-ൽ" / "അമ്പതിൽ": the number word with an ending
            if w and (w[-1] == "്" or w[-1] in "ൽൺൻർൾ") and n <= 2100:
                stem = w[:-1]
                for suf in _ML_SUFFIX:
                    d.setdefault(stem + suf, n)
        _ML_PHRASES = d
    return _ML_PHRASES


# English number words written in Malayalam letters ("തേർട്ടി", "ട്വന്റി", "നൈൻറ്റീൻ ഫിഫ്റ്റി"): mapped to English and read as English.
_ML_EN_NUM = {"സീറോ": "zero", "വൺ": "one", "ടൂ": "two", "ത്രീ": "three", "ഫോർ": "four", "ഫൈവ്": "five", "സിക്സ്": "six", "സെവൻ": "seven",
              "എയ്റ്റ്": "eight", "നൈൻ": "nine", "ടെൻ": "ten", "ഇലവൻ": "eleven", "ട്വൽവ്": "twelve", "തേർട്ടീൻ": "thirteen",
              "ഫോർട്ടീൻ": "fourteen", "ഫിഫ്റ്റീൻ": "fifteen", "സിക്സ്റ്റീൻ": "sixteen", "സെവന്റീൻ": "seventeen", "സെവൻറ്റീൻ": "seventeen",
              "എയ്റ്റീൻ": "eighteen", "നൈന്റീൻ": "nineteen", "നൈൻറ്റീൻ": "nineteen", "നൈൻറീൻ": "nineteen", "ട്വന്റി": "twenty", "ട്വെന്റി": "twenty",
              "തേർട്ടി": "thirty", "ഫോർട്ടി": "forty", "ഫിഫ്റ്റി": "fifty", "സിക്സ്റ്റി": "sixty", "സെവന്റി": "seventy", "സെവൻറ്റി": "seventy",
              "എയ്റ്റി": "eighty", "നൈന്റി": "ninety", "നൈൻറ്റി": "ninety", "ഹണ്ട്രഡ്": "hundred", "തൗസൻഡ്": "thousand", "തൗസന്റ്": "thousand",
              "ഫസ്റ്റ്": "first", "സെക്കൻഡ്": "second", "തേർഡ്": "third", "ഓ": "oh"}

# Malayalam said in English letters ("muppathu", "randayirathi moonnu"): the common number words, so a typed or transliterated date is read too.
_MG_UNIT = {1: ("onnu", "onn"), 2: ("rendu", "randu", "irandu"), 3: ("moonnu", "moonu", "munnu"), 4: ("naalu", "nalu"), 5: ("anchu", "anju", "aanchu"),
            6: ("aaru", "aru"), 7: ("ezhu",), 8: ("ettu",), 9: ("ombathu", "onpathu", "ombadu"), 10: ("pathu", "padu")}
_MG_TEEN = {11: ("pathinonnu", "pathinoonnu"), 12: ("panthrandu", "pandrandu", "panthrendu"), 13: ("pathimoonnu", "pathimoonu", "pathimunnu"),
            14: ("pathinaalu", "pathinalu"), 15: ("pathinanchu", "pathinanju"), 16: ("pathinaaru", "pathinaru"), 17: ("pathinezhu",),
            18: ("pathinettu",), 19: ("pathombathu", "pathonpathu")}
_MG_TENS = {20: ("irupathu", "irubathu", "irupadu"), 30: ("muppathu", "muppadu"), 40: ("naalpathu", "nalpathu", "naalpadu"),
            50: ("anpathu", "ambathu", "anpadu"), 60: ("arupathu", "arupadu"), 70: ("ezhupathu", "ezhupadu"), 80: ("enpathu", "embathu", "enpadu"),
            90: ("thonnooru", "thonnuru", "thonnoor")}
_MG_BIG = {100: ("nooru", "nootri", "noorru"), 200: ("irunooru", "irunootri"), 300: ("munnooru", "munnootri"), 400: ("naanooru", "naanootri"),
           500: ("anjooru", "anjootri"), 600: ("aarunooru", "aarunootri"), 700: ("ezhunooru", "ezhunootri"), 800: ("ettunooru", "ettunootri"),
           900: ("thollayiram", "thollayirathi", "ombathunooru", "ombathunootri", "onpathunootri"),
           1000: ("aayiram", "ayiram", "aayirathi", "ayirathi"), 2000: ("randayiram", "randayirathi", "irandayiram", "irandayirathi")}
_MG_STEM = {20: "irupathi", 30: "muppathi", 40: "naalpathi", 50: "anpathi", 60: "arupathi", 70: "ezhupathi", 80: "enpathi", 90: "thonnoori"}


def _mg_words() -> dict[str, int]:
    d: dict[str, int] = {"pooja": 0, "poojyam": 0, "zero": 0}
    for table in (_MG_UNIT, _MG_TEEN, _MG_TENS, _MG_BIG):
        for n, forms in table.items():
            for f in forms:
                d[f] = n
    for tens, stem in _MG_STEM.items():
        for u in range(1, 10):
            for uf in _MG_UNIT[u]:
                for glue in ("", "y"):
                    d[stem + glue + uf] = tens + u
    return d


_MG: dict[str, int] | None = None


def numwords_to_digits(text: str) -> str:
    """Replace spoken numbers (English, Malayalam, English words in Malayalam letters, or Malayalam in English letters) with digits.
    A run of single digits said one by one ("three zero zero four ...") becomes one number. Everything else is left alone."""
    global _MG
    t = text.lower()
    for a, b in _ML_FIX:
        t = t.replace(a, b)
    toks = re.findall(r"[\u0d00-\u0d7f]+|[a-z]+|\d+|[^\sa-z\d\u0d00-\u0d7f]+", t.replace("-", " "))
    toks = [_ML_EN_NUM.get(w, w) for w in toks]
    if _MG is None:
        _MG = _mg_words()
    ph, out, i = _ml_phrases(), [], 0
    en_words = set(_NW_UNIT) | set(_NW_TENS) | set(_NW_ORD) | {"hundred", "thousand", "and"}
    while i < len(toks):
        w = toks[i]
        hit = None
        if re.match(r"[\u0d00-\u0d7f]", w):
            for k in range(min(4, len(toks) - i), 0, -1):                 # longest Malayalam number phrase first
                key = " ".join(toks[i:i + k])
                if key in ph:
                    hit = (ph[key], k)
                    break
        elif w in _MG:                                                    # Malayalam in English letters: add the parts of one number
            j, total = i, 0
            while j < len(toks) and toks[j] in _MG:
                total += _MG[toks[j]]
                j += 1
            hit = (total, j - i)
        elif w in en_words and w != "and":
            j = i
            while j < len(toks) and toks[j] in en_words:
                j += 1
            run = toks[i:j]
            while run and run[-1] == "and":
                run.pop()
            if len(run) >= 4 and all(x in _NW_UNIT and _NW_UNIT[x] < 10 for x in run):      # digits one by one
                hit = (int("".join(str(_NW_UNIT[x]) for x in run)), len(run))
            else:
                v = _en_run(run) if run else None
                if v is not None:
                    hit = (v, len(run))
        if hit:
            out.append(str(hit[0]))
            i += hit[1]
        else:
            out.append(w)
            i += 1
    merged, k = [], 0                                                     # digits said one by one, in Malayalam or typed Malayalam
    while k < len(out):
        run = k
        while run < len(out) and re.fullmatch(r"\d", out[run]):
            run += 1
        if run - k >= 4:
            merged.append("".join(out[k:run]))
            k = run
        else:
            merged.append(out[k])
            k += 1
    return " ".join(merged)


def parse_date(text: str, today: date | None = None) -> date | None:
    """Digits, or number words ("thirty April two thousand three"); see _parse_date_digits."""
    return _parse_date_digits(text, today) or (_parse_date_digits(numwords_to_digits(text), today) if re.search(r"[^\W\d_]", text) else None)


def parse_year_only(text: str, today: date | None = None) -> int | None:
    """"1950", "1950-ൽ", "in nineteen fifty", "ആയിരത്തി തൊള്ളായിരത്തി അമ്പത്": a birth YEAR with no day or month (many older people only know this,
    and Aadhaar itself keeps just the year for them)."""
    today = today or date.today()
    t = numwords_to_digits(to_ascii_digits(text))
    found = re.findall(r"(?<!\d)(1[89]\d{2}|20\d{2})(?!\d)", t)
    if len(found) == 1 and not re.search(r"\d{1,2}\s*[-/.]\s*\d{1,2}", to_ascii_digits(text)):
        y = int(found[0])
        return y if 1900 <= y <= today.year else None
    return None


def parse_age(text: str, today: date | None = None) -> int | None:
    """"75 years old", "എനിക്ക് 75 വയസ്സ്", "seventy five years", "എഴുപത്തിയഞ്ച് വയസ്സായി": an age instead of a birth date."""
    t = numwords_to_digits(to_ascii_digits(text)).lower()
    m = re.search(r"(?<!\d)(\d{2,3})(?!\d)\s*(?:years?|yrs?|yr|vayass?|vayasu|വയസ|വയസ്സ|വയസു|വയസ്)", t) or \
        re.search(r"(?:age|aged|വയസ|വയസ്സ്)\D{0,12}(?<!\d)(\d{2,3})(?!\d)", t)
    if m:
        age = int(m[1])
        return age if 18 <= age <= 120 else None
    return None


def has_day_and_month_but_no_year(text: str) -> bool:
    t = numwords_to_digits(to_ascii_digits(text)).lower()
    words = re.findall(r"[\u0d00-\u0d7f]+|[^\W\d_]+|\d+", t)
    has_month = any(not w.isdigit() and (month_of(w)) for w in words)
    nums = [w for w in words if w.isdigit()]
    return has_month and bool(nums) and not any(len(n) == 4 for n in nums)


def _parse_date_digits(text: str, today: date | None = None) -> date | None:
    """A date in whatever order or style it is said or typed; None if unclear.
    ISO (2003-04-30, which is also what the date picker sends), 30-04-2003, 04/30/2003 (month first is recognised when the first number
    is above 12), 30.4.03, 30042003, '30 April 2003', 'April 30, 2003', '30th of April 2003', '2003 April 30', Malayalam month names and
    digits, and for deadlines '15 December' (the next one), 'tomorrow', 'in 10 days'. When both numbers could be the day or the month
    (03/04/2003) it is day first, as in India."""
    t = to_ascii_digits(text).lower().strip()
    today = today or date.today()
    t = re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", t)                   # 3rd, 30th
    m = re.search(r"(?<!\d)(\d{4})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})(?!\d)", t)      # year first (ISO): checked before anything else
    if m:
        y, a, b = int(m[1]), int(m[2]), int(m[3])
        return _mk(y, a, b) or _mk(y, b, a)                           # yyyy-mm-dd, else yyyy-dd-mm
    m = re.search(r"(?<!\d)(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{4}|\d{2})(?!\d)", t)
    if m:
        a, b, y = int(m[1]), int(m[2]), _year(int(m[3]))
        if a > 12 and b <= 12:
            return _mk(y, b, a)                                       # 30-04-2003
        if b > 12 and a <= 12:
            return _mk(y, a, b)                                       # 04-30-2003 (month first)
        return _mk(y, b, a)                                           # ambiguous or plain: day first
    m = re.fullmatch(r"\D*(\d{2})(\d{2})(\d{4})\D*", t.replace(" ", ""))                      # 30042003
    if m:
        a, b, y = int(m[1]), int(m[2]), int(m[3])
        return _mk(y, b, a) if b <= 12 else _mk(y, a, b)
    words = re.findall(r"[\u0d00-\u0d7f]+|[^\W\d_]+|\d+", t)
    mo = next((month_of(w) for w in words if not w.isdigit() and month_of(w)), None)
    nums = [w for w in words if w.isdigit()]
    if mo and nums:
        four = [int(n) for n in nums if len(n) == 4]
        small = [int(n) for n in nums if len(n) <= 2]
        if four and small:
            return _mk(four[0], mo, small[0])
        if four and not small:
            return None                                              # "March 1950": no day
        if len(small) >= 2:                                          # "15 December 26": the last number is a two-digit year
            return _mk(_year(small[1]), mo, small[0]) if 1 <= small[0] <= 31 else None
        if small and 1 <= small[0] <= 31:                            # deadline without a year: the next such date
            for y in (today.year, today.year + 1):
                c = _mk(y, mo, small[0])
                if c is None:
                    return None
                if c >= today:
                    return c
    if re.search(r"day after tomorrow|മറ്റന്നാൾ", t):
        return today + timedelta(days=2)
    if re.search(r"tomorrow|നാളെ", t):
        return today + timedelta(days=1)
    if re.search(r"\btoday\b|ഇന്ന്", t):
        return today
    m = re.search(r"(\d+)\s*(days?|ദിവസം|weeks?|ആഴ്ച)", t)
    if m:
        n = int(m[1]) * (7 if m[2].startswith(("week", "ആഴ്ച")) else 1)
        return today + timedelta(days=n)
    return None


_NUM_WORDS = {"ഒന്ന്": 1, "ഒരു": 1, "one": 1, "രണ്ട്": 2, "രണ്ടു": 2, "two": 2, "മൂന്ന്": 3, "മൂന്നു": 3, "three": 3,
              "നാല്": 4, "നാലു": 4, "four": 4, "അഞ്ച്": 5, "അഞ്ചു": 5, "five": 5, "ആറ്": 6, "ആറു": 6, "six": 6,
              "ഏഴ്": 7, "seven": 7, "എട്ട്": 8, "eight": 8, "ഒമ്പത്": 9, "nine": 9, "പത്ത്": 10, "ten": 10}


def parse_month(text: str, today: date | None = None) -> tuple[str, str, str] | None:
    """'two months ago' / 'രണ്ട് മാസം മുമ്പ്' / 'September' -> (iso 'YYYY-MM', ml label, en label)."""
    today = today or date.today()
    t = to_ascii_digits(text).lower()
    n = None
    m = re.search(r"(\d+)\s*(months?|മാസ)", t)
    if m:
        n = int(m[1])
    else:
        for w, v in _NUM_WORDS.items():
            if re.search(rf"(?<!\w){re.escape(w)}\s*(months?|മാസ)", t):
                n = v
                break
    if n is None and re.search(r"last month|കഴിഞ്ഞ മാസം|കഴിഞ്ഞമാസം", t):
        n = 1
    if n is not None and 0 < n <= 36:
        y, mo = today.year, today.month - n
        while mo <= 0:
            mo += 12
            y -= 1
        return f"{y}-{mo:02d}", f"{MONTHS_ML[mo - 1]} {y}", f"{MONTHS_EN[mo - 1]} {y}"
    if re.search(r"this month|current month|ee ?masam|ഈ ?മാസം|ഇപ്പോഴത്തെ മാസം", t):
        mo = today.month
        return f"{today.year}-{mo:02d}", f"{MONTHS_ML[mo - 1]} {today.year}", f"{MONTHS_EN[mo - 1]} {today.year}"
    m = re.search(r"(?<!\d)(1[0-2]|0?[1-9])\s*[/\-.]\s*(20\d\d)(?!\d)", t)                 # "3/2026", "03-2026"
    if m:
        mo, y = int(m[1]), int(m[2])
        return f"{y}-{mo:02d}", f"{MONTHS_ML[mo - 1]} {y}", f"{MONTHS_EN[mo - 1]} {y}"
    words = re.findall(r"[^\s\d,./:;!?()\-+']+", _plain_ml(t))                                  # whole words: Malayalam vowel signs are not word breaks
    mo = next((month_of(w) for w in words if month_of(w)), None)
    if mo:
        ym = re.search(r"(20\d\d)", t)
        y = int(ym[1]) if ym else (today.year if mo <= today.month else today.year - 1)
        return f"{y}-{mo:02d}", f"{MONTHS_ML[mo - 1]} {y}", f"{MONTHS_EN[mo - 1]} {y}"
    return None


_DMY = re.compile(r"(?<!\d)(\d{1,2})/(\d{1,2})/(20\d\d)(?!\d)")


def dates_in_words(text: str, lang: str = "ml") -> str:
    """'28/12/2026' -> '28 December 2026' / '2026 ഡിസംബർ 28' for the voice: a voice reading slashes and digits is hard to follow."""
    def words(m):
        d, mo, y = int(m[1]), int(m[2]), m[3]
        if not (1 <= mo <= 12 and 1 <= d <= 31):
            return m[0]
        return f"{d} {MONTHS_EN[mo - 1]} {y}" if lang == "en" else f"{y} {MONTHS_ML[mo - 1]} {d}"
    return _DMY.sub(words, text or "")
