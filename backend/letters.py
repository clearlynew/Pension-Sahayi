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


# The formal appeal chain (Kerala Right to Public Service Act, 2025; authorities from the LSGD notification of 26 Jul 2024, see backend/policy.json):
#   level 1 = first appeal, level 2 = second appeal, level 3 = revision petition to the Commission.
# A separate route, "rejection", is the appeal against the rejection of a pension application (to the District Collector).
# Malayalam names below are for a native speaker / the department to confirm.
_AUTH_ML = {1: "ഡെപ്യൂട്ടി ഡയറക്ടർ, ജില്ലാ ജോയിന്റ് ഡയറക്ടറുടെ കാര്യാലയം, തദ്ദേശ സ്വയംഭരണ വകുപ്പ്",
            2: "അഡീഷണൽ ഡയറക്ടർ, പ്രിൻസിപ്പൽ ഡയറക്ടറുടെ കാര്യാലയം, തദ്ദേശ സ്വയംഭരണ വകുപ്പ്",
            3: "കേരള സ്റ്റേറ്റ് റൈറ്റ് ടു സർവീസ് കമ്മീഷൻ"}
_NAME_ML = {1: "ഒന്നാം അപ്പീൽ", 2: "രണ്ടാം അപ്പീൽ", 3: "റിവിഷൻ ഹർജി"}
_NAME_EN = {1: "first appeal", 2: "second appeal", 3: "revision petition"}
_RULE_OF_LEVEL = {1: "appeal_first", 2: "appeal_second", 3: "revision"}


def appeal_name_ml(level: int, route: str = "delay") -> str:
    return "അപ്പീൽ" if route == "rejection" else _NAME_ML.get(level, "അപ്പീൽ")


def appeal_name_en(level: int, route: str = "delay") -> str:
    return "appeal" if route == "rejection" else _NAME_EN.get(level, "appeal")


def appellate_ml(level: int, route: str = "delay", profile: dict | None = None) -> str:
    if route == "rejection":
        d = _district(profile)
        return f"ജില്ലാ കളക്ടർ{', ' + d['ml'] if d else ''}"
    return _AUTH_ML.get(level, _AUTH_ML[3])


def appellate_en(level: int, route: str = "delay", profile: dict | None = None) -> str:
    from . import policy
    if route == "rejection":
        d = _district(profile)
        return f"{policy.value('appeal_rejected_application', 'authority')}{', ' + d['en'] if d else ''}"
    rid = _RULE_OF_LEVEL.get(level, "revision")
    return policy.value(rid, "authority") or policy.value(rid, "body")


def _district(profile: dict | None) -> dict | None:
    from . import places
    return places.district_of((profile or {}).get("local_body", ""))


APPELLATE = appellate_ml(1)
_SUBJECT_ML = {"pension_stopped": "പെൻഷൻ മുടങ്ങിയത് സംബന്ധിച്ച്", "complaint": "പരാതി", "mustering_due": "വീട്ടിലെത്തി പെൻഷൻ മസ്റ്ററിംഗ് നടത്തുന്നതിനുള്ള അപേക്ഷ",
               "rti_request": "വിവരാവകാശ നിയമം, 2005 പ്രകാരമുള്ള അപേക്ഷ - സാമൂഹ്യസുരക്ഷാ പെൻഷൻ സംബന്ധിച്ച വിവരങ്ങൾ"}
_SUBJECT_EN = {"pension_stopped": "Regarding the stopped pension", "complaint": "Complaint", "mustering_due": "Request for pension mustering at home",
               "rti_request": "Application under the Right to Information Act, 2005: information about my social security pension"}
_ACT_ML, _ACT_EN = "കേരള റൈറ്റ് ടു പബ്ലിക് സർവീസ് ആക്ട്, 2025", "Kerala Right to Public Service Act, 2025"


def subject_ml(ctype: str, kind: str, level: int = 1, route: str = "delay") -> str:
    tail = {"initial": "", "followup": " - ഓർമ്മപ്പെടുത്തൽ"}.get(kind)
    if tail is None:
        tail = " - പെൻഷൻ അപേക്ഷ നിരസിച്ചതിനെതിരെ അപ്പീൽ" if route == "rejection" else f" - {appeal_name_ml(level)} ({_ACT_ML})"
    return _SUBJECT_ML[ctype] + tail


def subject_en(ctype: str, kind: str, level: int = 1, route: str = "delay") -> str:
    tail = {"initial": "", "followup": " - reminder"}.get(kind)
    if tail is None:
        tail = " - appeal against rejection of the pension application" if route == "rejection" else f" - {appeal_name_en(level)} ({_ACT_EN})"
    return _SUBJECT_EN[ctype] + tail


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
    if ctype == "rti_request":
        return f"സ്റ്റേറ്റ് പബ്ലിക് ഇൻഫർമേഷൻ ഓഫീസർ, {profile.get('local_body_ml') or profile.get('local_body') or 'തദ്ദേശ സ്ഥാപനം'}"
    if ctype == "complaint" and val(slots, "office"):
        return val(slots, "office")
    if ctype == "pension_stopped" and (slots.get("pension_type") or {}).get("v") == "fisheries":
        return FISHERIES_OFFICE
    return f"സെക്രട്ടറി, {profile.get('local_body_ml') or profile.get('local_body') or 'തദ്ദേശ സ്ഥാപനം'}"


def office_for(ctype: str, kind: str, slots: dict, profile: dict, level: int = 1, route: str = "delay") -> str:
    if kind == "appeal":                                   # an appeal goes to the appellate authority itself, not to the office that failed
        return appellate_ml(level, route, profile)
    return base_office(ctype, slots, profile)


def _body(ctype: str, kind: str, slots: dict, flags: list[dict], profile: dict, original: dict | None, level: int = 1, route: str = "delay") -> str:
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
            p.append("ആധാറും പെൻഷൻ രേഖയും തമ്മിലുള്ള വ്യത്യാസമാണ് കാരണമെന്ന് സംശയിക്കുന്നു: " + " ".join(f["ml"] for f in flags))
        ask = "ദയവായി രേഖകൾ പരിശോധിച്ച് പേര് ഒത്തുനോക്കി പെൻഷൻ ഉടൻ പുനരാരംഭിക്കണമെന്ന് അപേക്ഷിക്കുന്നു."
    elif ctype == "rti_request":
        p.append("എന്റെ സാമൂഹ്യസുരക്ഷാ പെൻഷനുമായി ബന്ധപ്പെട്ട് താഴെപ്പറയുന്ന വിവരങ്ങൾ വിവരാവകാശ നിയമം, 2005 പ്രകാരം ആവശ്യപ്പെടുന്നു:")
        p += ["1. എന്റെ പെൻഷന്റെ ഇപ്പോഴത്തെ അവസ്ഥ.",
              "2. എന്റെ പെൻഷൻ തടഞ്ഞുവയ്ക്കുകയോ നിർത്തുകയോ നിരസിക്കുകയോ ചെയ്തതിന്റെ ഉത്തരവുകളുടെയോ രേഖപ്പെടുത്തിയ കാരണങ്ങളുടെയോ സാക്ഷ്യപ്പെടുത്തിയ പകർപ്പുകൾ.",
              "3. എന്റെ പെൻഷനെതിരെ രേഖപ്പെടുത്തിയിട്ടുള്ള ബാക്കിയുള്ള രേഖകളെയോ പരിശോധനകളെയോ കുറിച്ചുള്ള വിവരങ്ങൾ.",
              "4. എന്റെ പെൻഷൻ പുനഃസ്ഥാപിക്കുന്നതിന് ബാധകമായ സർക്കാർ ഉത്തരവുകളുടെ പകർപ്പുകൾ.",
              "5. ഈ സേവനത്തിന്റെ ചുമതലയുള്ള നിയുക്ത ഉദ്യോഗസ്ഥരുടെയും അപ്പീൽ അധികാരികളുടെയും വിവരങ്ങൾ."]
        ask = "നിശ്ചിത അപേക്ഷാ ഫീസ് ഇതോടൊപ്പം അടയ്ക്കുന്നു. വിവരങ്ങൾ നിയമപ്രകാരമുള്ള സമയത്തിനകം നൽകണമെന്ന് അപേക്ഷിക്കുന്നു."
    elif ctype == "mustering_due":
        p.append("ഞാൻ സാമൂഹ്യസുരക്ഷാ പെൻഷൻ ഗുണഭോക്താവാണ്.")
        p.append("ആരോഗ്യപ്രശ്നങ്ങൾ കാരണം അക്ഷയ കേന്ദ്രത്തിൽ നേരിട്ട് എത്താൻ എനിക്ക് കഴിയില്ല.")
        ask = "അതിനാൽ എന്റെ യോഗ്യത സ്ഥിരീകരിച്ച്, അക്ഷയ കേന്ദ്രം വഴി വീട്ടിൽ വന്ന് മസ്റ്ററിംഗ് നടത്താൻ ക്രമീകരണം ചെയ്യണമെന്ന് അപേക്ഷിക്കുന്നു."
    else:
        p.append(f"വിഷയം: {val(slots, 'issue')}.")
        p.append(f"ഇത് {val(slots, 'since_when')} മുതൽ തുടരുന്നു.")
        ask = f"ആവശ്യം: {val(slots, 'desired_action')}."
    if kind == "followup" and original:
        p.insert(0, f"{original['date']} ന്{_ref_ml(original)} ഞാൻ നൽകിയ കത്തിന് ഇതുവരെ മറുപടി ലഭിച്ചിട്ടില്ല.")
    if kind == "appeal":
        from . import policy
        days = ml_number(policy.value("pension_authority", "service_days"))
        when = f"{original['date']} ന്{_ref_ml(original)} " if original else ""
        if route == "rejection":
            p.insert(0, f"{when}ഞാൻ നൽകിയ പെൻഷൻ അപേക്ഷ നിരസിക്കപ്പെട്ടു. ഇതിനെതിരെ ഈ അപ്പീൽ സമർപ്പിക്കുന്നു.")
            ask = "നിരസിച്ച നടപടി പുനഃപരിശോധിച്ച് പെൻഷൻ അനുവദിക്കണമെന്ന് അപേക്ഷിക്കുന്നു."
        elif level <= 1:
            p.insert(0, f"{when}ഞാൻ സെക്രട്ടറിക്ക് നൽകിയ അപേക്ഷയിൽ, വിജ്ഞാപനം ചെയ്ത {days} ദിവസത്തിനകം സേവനം ലഭിച്ചിട്ടില്ല. "
                        f"അതിനാൽ {_ACT_ML} പ്രകാരം ഈ ഒന്നാം അപ്പീൽ സമർപ്പിക്കുന്നു.")
            ask = "നിയുക്ത ഉദ്യോഗസ്ഥനോട് ഉടൻ സേവനം നൽകാൻ നിർദ്ദേശിക്കണമെന്ന് അപേക്ഷിക്കുന്നു."
        elif level == 2:
            p.insert(0, f"ഒന്നാം അപ്പീലിൽ നിശ്ചിത സമയത്തിനകം ഫലം ഉണ്ടായിട്ടില്ല. {_ACT_ML} പ്രകാരം ഈ രണ്ടാം അപ്പീൽ സമർപ്പിക്കുന്നു.")
            ask = "സേവനം നൽകാൻ നിയുക്ത ഉദ്യോഗസ്ഥനോട് നിർദ്ദേശിക്കണമെന്ന് അപേക്ഷിക്കുന്നു."
        else:
            p.insert(0, f"രണ്ടാം അപ്പീലിൽ നിശ്ചിത സമയത്തിനകം ഫലം ഉണ്ടായിട്ടില്ല. {_ACT_ML} പ്രകാരം ഈ റിവിഷൻ ഹർജി സമർപ്പിക്കുന്നു.")
            ask = "ഈ വിഷയത്തിൽ ഉടൻ തീരുമാനം എടുക്കണമെന്ന് അപേക്ഷിക്കുന്നു."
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
          original: dict | None = None, extra_note="", level: int = 1, route: str = "delay") -> tuple[str, str]:
    """Returns (to_office, full_letter_text)."""
    to = office_for(ctype, kind, slots, profile, level, route)
    body = _body(ctype, kind, slots, flags, profile, original, level, route)
    if _note(extra_note, "ml"):
        body += f"\nകൂടുതൽ വിവരം: {_note(extra_note, 'ml')}"
    name = profile.get("name", "")
    text = (
        f"സ്വീകർത്താവ്:\n{to}\n\n"
        f"തീയതി: {num_date(today)}\n"
        f"വിഷയം: {subject_ml(ctype, kind, level, route)}\n\n"
        "സർ / മാഡം,\n\n"
        f"{body}\n\n"
        "വിശ്വസ്തതയോടെ,\n"
        f"{name}\n{profile.get('local_body_ml') or profile.get('local_body', '')}"
    )
    return to, text


# ---------------------------------------------------------------- the same letter in English (for people who cannot read Malayalam)
FISHERIES_OFFICE_EN = "District Officer, Fisheries Board District Office"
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


def office_en(ctype: str, kind: str, slots: dict, profile: dict, level: int = 1, route: str = "delay") -> str:
    if kind == "appeal":
        return appellate_en(level, route, profile)
    if ctype == "rti_request":
        return f"The State Public Information Officer, {profile.get('local_body') or 'the local body'}"
    if ctype == "complaint" and _val_en(slots, "office"):
        base = _val_en(slots, "office")
    elif ctype == "pension_stopped" and (slots.get("pension_type") or {}).get("v") == "fisheries":
        base = FISHERIES_OFFICE_EN
    else:
        base = f"Secretary, {profile.get('local_body') or 'the local body'}"
    return base


def _body_en(ctype: str, kind: str, slots: dict, flags: list[dict], profile: dict, original: dict | None, level: int = 1, route: str = "delay") -> str:
    original = _original_en(original)
    p: list[str] = []
    if ctype == "pension_stopped":
        p.append(f"I am a beneficiary of the {_val_en(slots, 'pension_type')}. I have not received my pension since {_val_en(slots, 'month_stopped')}.")
        p.append(f"My name is '{_val_en(slots, 'aadhaar_name')}' on Aadhaar and '{_val_en(slots, 'passbook_name')}' on the passbook / pension record.")
        d1, d2 = _val_en(slots, "dob_aadhaar"), _val_en(slots, "dob_passbook")
        if d1 or d2:
            p.append("Date of birth: " + "; ".join(x for x in (f"{d1} on Aadhaar" if d1 else "", f"{d2} on the pension record" if d2 else "") if x) + ".")
        if flags:
            p.append("I suspect the difference between my Aadhaar and my pension record is the cause: " + " ".join(f["en"] for f in flags))
        ask = "I request you to check the records, match the names and restart my pension at once."
    elif ctype == "rti_request":
        p.append("Under the Right to Information Act, 2005, I request the following information about my social security pension:")
        p += ["1. The current status of my pension.",
              "2. Certified copies of any orders or recorded reasons for withholding, suspending or rejecting my pension.",
              "3. Details of any pending documents or verification requirements recorded against my pension.",
              "4. Copies of the government orders that apply to the restoration of my pension.",
              "5. Details of the designated officers and appellate authorities responsible for this service."]
        ask = "The prescribed application fee is enclosed. I request that the information be provided within the time allowed by law."
    elif ctype == "mustering_due":
        p.append("I am a beneficiary of a social security pension.")
        p.append("Because of health problems I am unable to reach an Akshaya centre in person.")
        ask = "I therefore request you to verify my eligibility and arrange for mustering to be done at my home through an Akshaya centre."
    else:
        p.append(f"Subject: {_val_en(slots, 'issue')}.")
        p.append(f"This has been going on since {_val_en(slots, 'since_when')}.")
        ask = f"Request: {_val_en(slots, 'desired_action')}."
    if kind == "followup" and original:
        p.insert(0, f"I have not yet received a reply to the letter I submitted on {original['date']}{_ref_en(original)}.")
    if kind == "appeal":
        from . import policy
        days = policy.value("pension_authority", "service_days")
        when = f"On {original['date']}{_ref_en(original)}, " if original else ""
        if route == "rejection":
            p.insert(0, f"{when}my pension application was rejected. I submit this appeal against the rejection.")
            ask = "I request you to review the rejection and sanction my pension."
        elif level <= 1:
            p.insert(0, f"{when}I applied to the Secretary, and the service was not delivered within the notified {days} days. "
                        f"I therefore submit this first appeal under the {_ACT_EN}.")
            ask = "I request you to direct the designated officer to deliver the service at once."
        elif level == 2:
            p.insert(0, f"There has been no result on my first appeal within the stipulated time. I submit this second appeal under the {_ACT_EN}.")
            ask = "I request you to direct the designated officer to deliver the service."
        else:
            p.insert(0, f"There has been no result on my second appeal within the stipulated time. I submit this revision petition under the {_ACT_EN}.")
            ask = "I request an early decision on this matter."
    p.append(ask)
    if profile.get("role") == "caregiver":
        p.append("This is written by a helper on behalf of the pensioner, with the pensioner's knowledge and consent.")
    return "\n".join(p)


def build_en(ctype: str, kind: str, slots: dict, flags: list[dict], profile: dict, today: date,
             original: dict | None = None, extra_note="", level: int = 1, route: str = "delay") -> str:
    """English meaning of the letter, in the same order and with the same details. It is for understanding only; the Malayalam letter is the one sent."""
    body = _body_en(ctype, kind, slots, flags, profile, original, level, route)
    if _note(extra_note, "en"):
        body += f"\nAdditional information: {_note(extra_note, 'en')}"
    return (f"To:\n{office_en(ctype, kind, slots, profile, level, route)}\n\nDate: {_en_num_date(today)}\nSubject: {subject_en(ctype, kind, level, route)}\n\n"
            f"Sir / Madam,\n\n{body}\n\nYours faithfully,\n{profile.get('name', '')}\n{profile.get('local_body', '')}")


_EN_DATE = re.compile(r"(\d{1,2}) (" + "|".join(MONTHS_EN) + r") (\d{4})")


def spoken_en(body: str) -> str:
    """The English letter as read aloud: dates in words, reference numbers character by character, line breaks as pauses."""
    body = _EN_DATE.sub(lambda m: en_date(date(int(m[3]), MONTHS_EN.index(m[2]) + 1, int(m[1]))), body)
    body = _REF.sub(lambda m: spoken_ref(m[0], "en"), body)
    return re.sub(r"\n+", " ", re.sub(r"([^.!?:])\n+", r"\1. ", body))
