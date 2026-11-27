"""Text helpers: Malayalam number/date words, digit-by-digit reading, input
sanitising (privacy), yes/no intent parsing, date/month parsing."""
from __future__ import annotations

import re
import unicodedata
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
    """Reference number read character by character, e.g. KSMART-2026-004812."""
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

    t = _LONG_DIGITS.sub(mask, t)
    return t.strip(), warnings


# ---------------------------------------------------------------- intents
def _tokens(text: str) -> list[str]:
    return [t for t in re.split(r"[\s,.!?;:]+", text.lower()) if t]


NEG = ("അല്ല", "ഇല്ല", "വേണ്ട", "ശരിയല്ല", "തെറ്റ", "മാറ്റ", "no", "nope", "not", "cancel", "change", "wrong",
       "alla", "illa", "venda", "vendaa", "stop", "can't", "cant", "cannot", "പറ്റുന്നില്ല")
POS = ("സമ്മതമ", "സമ്മതിക്ക", "സമ്മതിച്ച", "ആവാം", "ആകട്ടെ", "ശരിയാണ", "ഒകെ", "അയച്ചോ", "അയക്ക", "അയയ്ക്ക", "ചെയ്തോളൂ", "ആയിക്കോട്ടെ", "ആകാം", "സമ്മതം", "പോട്ടെ", "ayyicho", "ayakku",
       "ayakkoo", "sammatham", "aakam", "അതെ", "അതേ", "ശരി", "ഉവ്വ", "ഉണ്ട", "ഓക്കെ", "ഓകെ", "ഒക്കെ", "yes", "yeah", "yep", "ok", "okay", "correct",
       "right", "sure", "യെസ്", "യേസ്", "സെൻഡ്", "ഒകെ", "athe", "sheri", "sari", "aanu", "ആണ്", "ആണ", "പറ്റും", "കഴിയും", "ചെയ്തു", "കഴിഞ്ഞു", "done", "finished", "ready")
SKIP = ("അറിയില്ല", "ഓർമ്മയില്ല", "skip", "dont know", "don't know", "unknown", "വേണ്ട", "ഇല്ല", "no", "arriyilla")
CHANGE = ("മാറ്റണം", "മാറ്റ", "change", "edit", "correct it", "തിരുത്ത", "ചേഞ്ച", "ചേഞ്ജ", "ചെയ്ഞ്ച", "ചെഞ്ച", "എഡിറ്റ്")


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


def yes_no(text: str) -> str | None:
    """'yes' | 'no' | 'change' | None. Negatives win ('ശരിയല്ല' starts with 'ശരി')."""
    t = text.strip().lower()
    toks = _tokens(t)
    if not toks:
        return None
    if re.search(r"ശരിയല്ല|ശരിയാവില്ല|not (right|correct)|that'?s wrong|don'?t send|do not send|അയ(യ്)?ക്ക\u0d47?ണ്ട", t):
        return "no"
    if re.search(r"മാറ്റ\u0d47?ണ്ട|മാറ്റം വേണ്ട|മാറ്റമൊന്നും വേണ്ട|\bno changes?\b|(don'?t|do not) (want|need)( to)?( any)? change|"
                 r"without (any )?changes?|keep it (as is|the same)", t):
        return "keep"
    if re.search(r"go ahead|send it|\bsend\b", t):
        return "yes"
    from . import phrasebook as pb                    # regional phrases confirmed by native speakers (only verified ones count)
    if pb.matches("keep", t):
        return "keep"
    if any(_hit(tok, CHANGE) for tok in toks) or pb.matches("change", t):
        return "change"
    if any(_hit(tok, NEG) for tok in toks) or pb.matches("no", t):
        return "no"
    if any(_hit(tok, POS) for tok in toks) or pb.matches("yes", t):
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
    1: ("january", "jan", "ജനുവരി", "ജനു"), 2: ("february", "feb", "ഫെബ്രുവരി", "ഫെബ്"), 3: ("march", "mar", "മാർച്ച്", "മാർച്"),
    4: ("april", "apr", "ഏപ്രിൽ", "ഏപ്രില"), 5: ("may", "മേയ്", "മെയ്", "മേയ"), 6: ("june", "jun", "ജൂൺ"),
    7: ("july", "jul", "ജൂലൈ", "ജൂലായ്"), 8: ("august", "aug", "ഓഗസ്റ്റ്", "ആഗസ്റ്റ്", "ഓഗസ്റ"),
    9: ("september", "sep", "sept", "സെപ്റ്റംബർ", "സെപ്തംബർ", "സെപ്റ്റ"), 10: ("october", "oct", "ഒക്ടോബർ", "ഒക്ടോ"),
    11: ("november", "nov", "നവംബർ", "നവം"), 12: ("december", "dec", "ഡിസംബർ", "ഡിസം"),
}


def month_of(word: str) -> int | None:
    w = word.lower().strip(" ,.")
    for m, keys in _MONTH_KEYS.items():
        if any(w.startswith(k) if len(k) > 3 or not k.isascii() else w == k or w.startswith(k) and len(w) <= 4 for k in keys):
            return m
    return None


def parse_date(text: str, today: date | None = None) -> date | None:
    """dd-mm-yyyy, dd/mm/yy, '12 March 1950', 'മാർച്ച് 12 1950', 'tomorrow'. None if unclear."""
    t = to_ascii_digits(text).lower().strip()
    today = today or date.today()
    m = re.search(r"(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{2,4})", t)
    if m:
        d_, mo, y = int(m[1]), int(m[2]), int(m[3])
        y = y + (1900 if y > 30 else 2000) if y < 100 else y
        try:
            return date(y, mo, d_)
        except ValueError:
            return None
    m = re.search(r"(\d{4})\s*[-/]\s*(\d{1,2})\s*[-/]\s*(\d{1,2})", t)
    if m:
        try:
            return date(int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    words = re.findall(r"[^\W\d_]+|\d+", t)
    mo = next((month_of(w) for w in words if not w.isdigit() and month_of(w)), None)
    nums = [int(w) for w in words if w.isdigit()]
    if mo and nums:
        yr = next((n for n in nums if n > 31), None)
        dy = next((n for n in nums if 1 <= n <= 31), None)
        if dy and yr:
            try:
                return date(yr, mo, dy)
            except ValueError:
                return None
        if dy and not yr:  # deadline without a year: the next such date
            for y in (today.year, today.year + 1):
                try:
                    c = date(y, mo, dy)
                except ValueError:
                    return None
                if c >= today:
                    return c
    if re.search(r"tomorrow|നാളെ", t):
        return today + timedelta(days=1)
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
    words = re.findall(r"[^\W\d_]+", t)
    mo = next((month_of(w) for w in words if month_of(w)), None)
    if mo:
        ym = re.search(r"(20\d\d)", t)
        y = int(ym[1]) if ym else (today.year if mo <= today.month else today.year - 1)
        return f"{y}-{mo:02d}", f"{MONTHS_ML[mo - 1]} {y}", f"{MONTHS_EN[mo - 1]} {y}"
    return None
