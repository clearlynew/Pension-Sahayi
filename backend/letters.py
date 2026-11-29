"""Fixed Malayalam letter template for pension-stopped and complaint cases and their
follow-ups / appeals. Types 2-4 never produce letters."""
from __future__ import annotations

from datetime import date

import re

from .textutil import MONTHS_EN, MONTHS_ML, en_date, ml_date, ml_number, ml_year, num_date, spoken_ref

FISHERIES_OFFICE = "ജില്ലാ ഓഫീസർ, ഫിഷറീസ് ബോർഡ് ജില്ലാ ഓഫീസ്"
# Appeals can go on to further levels. The authority NAMES for level 2 and above are placeholders to be confirmed by someone who knows the
# Kerala local-government appeal chain (see the domain-expert pack); the app never claims more than "the next higher authority".
ORD_ML = {1: "ഒന്നാം", 2: "രണ്ടാം", 3: "മൂന്നാം", 4: "നാലാം", 5: "അഞ്ചാം"}
ORD_EN = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth"}


def ord_ml(n: int) -> str:
    return ORD_ML.get(n, f"{ml_number(n)}-ാം")


def ord_en(n: int) -> str:
    return ORD_EN.get(n, f"{n}th")


def appellate_ml(level: int) -> str:
    return {1: "ഒന്നാം അപ്പീൽ അധികാരി (First Appellate Authority)", 2: "രണ്ടാം അപ്പീൽ അധികാരി (Second Appellate Authority)"}.get(
        level, "ഉയർന്ന അപ്പീൽ അധികാരി (Higher Appellate Authority)")


def appellate_en(level: int) -> str:
    return {1: "First Appellate Authority", 2: "Second Appellate Authority"}.get(level, "Higher Appellate Authority")


APPELLATE = appellate_ml(1)
_SUBJECT_ML = {"pension_stopped": "പെൻഷൻ മുടങ്ങിയത് സംബന്ധിച്ച്", "complaint": "പരാതി"}
_SUBJECT_EN = {"pension_stopped": "Regarding the stopped pension", "complaint": "Complaint"}


def subject_ml(ctype: str, kind: str, level: int = 1) -> str:
    return _SUBJECT_ML[ctype] + {"initial": "", "followup": " - ഓർമ്മപ്പെടുത്തൽ", "appeal": f" - {ord_ml(level)} അപ്പീൽ"}[kind]


def subject_en(ctype: str, kind: str, level: int = 1) -> str:
    return _SUBJECT_EN[ctype] + {"initial": "", "followup": " - reminder", "appeal": f" - {ord_en(level)} appeal"}[kind]


def _note(extra, lang: str) -> str:
    """The extra note in one language. It is stored as {"ml":..,"en":..} (older letters hold a plain string)."""
    if isinstance(extra, dict):
        return (extra.get(lang) or extra.get("ml") or extra.get("en") or "").strip()
    return (extra or "").strip()


def val(slots: dict, key: str, lang: str = "ml") -> str:
    s = slots.get(key)
    if not s or s.get("v") is None:  # absent or skipped optional detail
        return ""
    if s.get("approx") and key in ("dob_aadhaar", "dob_passbook"):      # only the year (or an age) was known: write just the year
        return s["v"][:4]
    if key in ("dob_aadhaar", "dob_passbook", "deadline") and lang == "ml":
        return num_date(date.fromisoformat(s["v"]))
    return s.get(lang) or s.get("v") or ""


def base_office(ctype: str, slots: dict, profile: dict) -> str:
    if ctype == "complaint" and val(slots, "office"):
        return val(slots, "office")
    if ctype == "pension_stopped" and (slots.get("pension_type") or {}).get("v") == "fisheries":
        return FISHERIES_OFFICE
    return f"സെക്രട്ടറി, {profile.get('local_body_ml') or profile.get('local_body') or 'തദ്ദേശ സ്ഥാപനം'}"


def office_for(ctype: str, kind: str, slots: dict, profile: dict, level: int = 1) -> str:
    base = base_office(ctype, slots, profile)
    return f"{appellate_ml(level)}, {base}" if kind == "appeal" else base


def _body(ctype: str, kind: str, slots: dict, flags: list[dict], profile: dict, original: dict | None, level: int = 1) -> str:
    who = profile.get("name", "")
    p: list[str] = []
    if ctype == "pension_stopped":
        ptype = val(slots, "pension_type")
        month = val(slots, "month_stopped")
        p.append(f"ഞാൻ {ptype} ഗുണഭോക്താവാണ്. {month} മുതൽ എന്റെ പെൻഷൻ ലഭിക്കുന്നില്ല.")
        an, pn = val(slots, "aadhaar_name"), val(slots, "passbook_name")
        p.append(f"ആധാറിൽ എന്റെ പേര് '{an}' എന്നും പാസ്ബുക്ക്/പെൻഷൻ രേഖയിൽ '{pn}' എന്നുമാണ്.")
        d1, d2 = val(slots, "dob_aadhaar"), val(slots, "dob_passbook")
        if d1 or d2:
            p.append("ജനനത്തീയതി: " + "; ".join(x for x in (f"ആധാറിൽ {d1}" if d1 else "", f"പെൻഷൻ രേഖയിൽ {d2}" if d2 else "") if x) + ".")
        if flags:
            p.append("പേരുകൾ തമ്മിലുള്ള വ്യത്യാസമാണ് കാരണമെന്ന് സംശയിക്കുന്നു: " + " ".join(f["ml"] for f in flags))
        ask = "ദയവായി രേഖകൾ പരിശോധിച്ച് പേര് ഒത്തുനോക്കി പെൻഷൻ ഉടൻ പുനരാരംഭിക്കണമെന്ന് അപേക്ഷിക്കുന്നു."
    else:
        p.append(f"വിഷയം: {val(slots, 'issue')}.")
        p.append(f"ഇത് {val(slots, 'since_when')} മുതൽ തുടരുന്നു.")
        ask = f"ആവശ്യം: {val(slots, 'desired_action')}."
    if kind == "followup" and original:
        p.insert(0, f"{original['date']} ന്{_ref_ml(original)} ഞാൻ നൽകിയ കത്തിന് ഇതുവരെ മറുപടി ലഭിച്ചിട്ടില്ല.")
    if kind == "appeal" and original:
        what = "അപേക്ഷയിൽ" if level <= 1 else f"{ord_ml(level - 1)} അപ്പീലിൽ"
        p.insert(0, f"{original['date']} ന്{_ref_ml(original)} നൽകിയ {what} മുപ്പത് ദിവസമായിട്ടും "
                    f"നടപടി ഉണ്ടായിട്ടില്ല. അതിനാൽ ഈ {ord_ml(level)} അപ്പീൽ സമർപ്പിക്കുന്നു.")
        ask = "ദയവായി വിഷയം പുനഃപരിശോധിച്ച് ഉടൻ നടപടി എടുക്കണമെന്ന് അപേക്ഷിക്കുന്നു."
    p.append(ask)
    if profile.get("role") == "caregiver":
        p.append("ഇത് പെൻഷൻകാരന്റെ അറിവോടും സമ്മതത്തോടും കൂടി അവർക്ക് വേണ്ടി സഹായി എഴുതുന്നതാണ്.")
    return "\n".join(p)


def _official(original: dict | None) -> str:
    """The official reference of the earlier letter, only if there is one. The app's own case ID (APP-LOCAL-...) is not a government
    reference and is never written into a letter."""
    from . import policy
    ref = (original or {}).get("reference")
    return "" if not ref or policy.is_internal_reference(ref) else str(ref)


def _ref_ml(original: dict | None) -> str:
    r = _official(original)
    return f" (റഫറൻസ് നമ്പർ {r})" if r else ""


def _ref_en(original: dict | None) -> str:
    r = _official(original)
    return f" (reference number {r})" if r else ""


_NUM_DATE = re.compile(r"(\d{1,2}) (" + "|".join(MONTHS_ML) + r") (\d{4})")
_REF = re.compile(r"\b[A-Z]{3,6}-\d{4,}(?:-\d{2,6})?\b")                    # an official reference such as PGRG-00002312-2023


def spoken(body: str) -> str:
    """The letter as read aloud: dates in words and reference numbers digit by digit
    (the written letter itself keeps numerals)."""
    body = _NUM_DATE.sub(lambda m: f"{ml_year(int(m[3]))} {m[2]} {ml_number(int(m[1]))}", body)
    return _REF.sub(lambda m: spoken_ref(m[0]), body)


def build(ctype: str, kind: str, slots: dict, flags: list[dict], profile: dict, today: date,
          original: dict | None = None, extra_note="", level: int = 1) -> tuple[str, str]:
    """Returns (to_office, full_letter_text)."""
    to = office_for(ctype, kind, slots, profile, level)
    body = _body(ctype, kind, slots, flags, profile, original, level)
    if _note(extra_note, "ml"):
        body += f"\nകൂടുതൽ വിവരം: {_note(extra_note, 'ml')}"
    name = profile.get("name", "")
    text = (
        f"സ്വീകർത്താവ്:\n{to}\n\n"
        f"തീയതി: {num_date(today)}\n"
        f"വിഷയം: {subject_ml(ctype, kind, level)}\n\n"
        "സർ / മാഡം,\n\n"
        f"{body}\n\n"
        "വിശ്വസ്തതയോടെ,\n"
        f"{name}\n{profile.get('local_body_ml') or profile.get('local_body', '')}"
    )
    return to, text


# ---------------------------------------------------------------- the same letter in English (for people who cannot read Malayalam)
FISHERIES_OFFICE_EN = "District Officer, Fisheries Board District Office"
APPELLATE_EN = "First Appellate Authority"
def _en_num_date(d: date) -> str:
    return f"{d.day} {MONTHS_EN[d.month - 1]} {d.year}"


def _val_en(slots: dict, key: str) -> str:
    s = slots.get(key)
    if not s or s.get("v") is None:
        return ""
    if s.get("approx") and key in ("dob_aadhaar", "dob_passbook"):
        return s["v"][:4]
    if key in ("dob_aadhaar", "dob_passbook", "deadline"):
        return _en_num_date(date.fromisoformat(s["v"]))
    return s.get("en") or s.get("v") or ""


def _original_en(original: dict | None) -> dict | None:
    """The 'original letter' date comes in Malayalam numeric style ('23 നവംബർ 2026'); show it in English."""
    if not original:
        return None
    m = _NUM_DATE.fullmatch(original["date"])
    return {**original, "date": f"{m[1]} {MONTHS_EN[MONTHS_ML.index(m[2])]} {m[3]}" if m else original["date"]}


def office_en(ctype: str, kind: str, slots: dict, profile: dict, level: int = 1) -> str:
    if ctype == "complaint" and _val_en(slots, "office"):
        base = _val_en(slots, "office")
    elif ctype == "pension_stopped" and (slots.get("pension_type") or {}).get("v") == "fisheries":
        base = FISHERIES_OFFICE_EN
    else:
        base = f"Secretary, {profile.get('local_body') or 'the local body'}"
    return f"{appellate_en(level)}, {base}" if kind == "appeal" else base


def _body_en(ctype: str, kind: str, slots: dict, flags: list[dict], profile: dict, original: dict | None, level: int = 1) -> str:
    original = _original_en(original)
    p: list[str] = []
    if ctype == "pension_stopped":
        p.append(f"I am a beneficiary of the {_val_en(slots, 'pension_type')}. I have not received my pension since {_val_en(slots, 'month_stopped')}.")
        p.append(f"My name is '{_val_en(slots, 'aadhaar_name')}' on Aadhaar and '{_val_en(slots, 'passbook_name')}' on the passbook / pension record.")
        d1, d2 = _val_en(slots, "dob_aadhaar"), _val_en(slots, "dob_passbook")
        if d1 or d2:
            p.append("Date of birth: " + "; ".join(x for x in (f"{d1} on Aadhaar" if d1 else "", f"{d2} on the pension record" if d2 else "") if x) + ".")
        if flags:
            p.append("I suspect the difference between the names is the cause: " + " ".join(f["en"] for f in flags))
        ask = "I request you to check the records, match the names and restart my pension at once."
    else:
        p.append(f"Subject: {_val_en(slots, 'issue')}.")
        p.append(f"This has been going on since {_val_en(slots, 'since_when')}.")
        ask = f"Request: {_val_en(slots, 'desired_action')}."
    if kind == "followup" and original:
        p.insert(0, f"I have not yet received a reply to the letter I submitted on {original['date']}{_ref_en(original)}.")
    if kind == "appeal" and original:
        what = "application made" if level <= 1 else f"{ord_en(level - 1)} appeal submitted"
        p.insert(0, f"No action has been taken in thirty days on the {what} on {original['date']}{_ref_en(original)}. "
                    f"I therefore submit this {ord_en(level)} appeal.")
        ask = "I request you to review the matter and take action at once."
    p.append(ask)
    if profile.get("role") == "caregiver":
        p.append("This is written by a helper on behalf of the pensioner, with the pensioner's knowledge and consent.")
    return "\n".join(p)


def build_en(ctype: str, kind: str, slots: dict, flags: list[dict], profile: dict, today: date,
             original: dict | None = None, extra_note="", level: int = 1) -> str:
    """English meaning of the letter, in the same order and with the same details. It is for understanding only; the Malayalam letter is the one sent."""
    body = _body_en(ctype, kind, slots, flags, profile, original, level)
    if _note(extra_note, "en"):
        body += f"\nAdditional information: {_note(extra_note, 'en')}"
    return (f"To:\n{office_en(ctype, kind, slots, profile, level)}\n\nDate: {_en_num_date(today)}\nSubject: {subject_en(ctype, kind, level)}\n\n"
            f"Sir / Madam,\n\n{body}\n\nYours faithfully,\n{profile.get('name', '')}\n{profile.get('local_body', '')}")


_EN_DATE = re.compile(r"(\d{1,2}) (" + "|".join(MONTHS_EN) + r") (\d{4})")


def spoken_en(body: str) -> str:
    """The English letter as read aloud: dates in words, reference numbers character by character, line breaks as pauses."""
    body = _EN_DATE.sub(lambda m: en_date(date(int(m[3]), MONTHS_EN.index(m[2]) + 1, int(m[1]))), body)
    body = _REF.sub(lambda m: spoken_ref(m[0], "en"), body)
    return re.sub(r"\n+", " ", re.sub(r"([^.!?:])\n+", r"\1. ", body))
