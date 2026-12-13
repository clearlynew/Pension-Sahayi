"""The browser helper (extension/): explain a pension web page in plain words, and match the page's form fields to the person's saved details.

The page text comes from the person's own browser. Before any of it goes to the AI model, the person's saved names and places, every digit,
e-mail addresses, links and other likely names are taken out (misreads.scrub). Known statuses on the local mock portal are read by fixed
rules first, so the demo works the same with the AI off. Nothing on the page is ever submitted from here: the extension fills a field only
after the person says yes to it, and never touches passwords, codes or declarations."""
import re

from . import llm, misreads, translit_ml
from . import textutil as tu
from .flow import FIELDS, Sess, private_values, saved_details

MAX_TEXT = 6000

# Fixed readings for the statuses a pension page shows. First match wins, so the more specific ones come first.
RULES = [
    (r"under review", None,
     "പേര് തിരുത്താനുള്ള അപേക്ഷ ലഭിച്ചു; ഇപ്പോൾ പരിശോധനയിലാണ്. അംഗീകരിച്ചാൽ പെൻഷൻ വീണ്ടും തുടങ്ങും.",
     "Your name correction request has been received and is under review. Once it is approved, the pension starts again."),
    (r"does not match|name mismatch|mismatch", "pension_stopped",
     "നിങ്ങളുടെ പെൻഷൻ നിർത്തിവെച്ചിരിക്കുന്നു: ആധാറിലെ പേരും ബാങ്ക് അക്കൗണ്ടിലെ പേരും ഒന്നല്ല. പേര് തിരുത്താൻ അപേക്ഷ നൽകണം; അതിനുള്ള കത്ത് ഞാൻ എഴുതിത്തരാം.",
     "Your pension is on hold: the name on Aadhaar and the name on the bank account do not match. A name correction is needed; "
     "I can write the letter for it."),
    (r"mustering (is )?(pending|not done|due)|not mustered", "mustering_due",
     "മസ്റ്ററിംഗ് ഇതുവരെ ചെയ്തിട്ടില്ല. അക്ഷയ കേന്ദ്രത്തിൽ പോയി ചെയ്യണം; കിടപ്പിലാണെങ്കിൽ വീട്ടിൽ വന്ന് ചെയ്യാൻ അപേക്ഷിക്കാം.",
     "Mustering has not been done yet. It is done at an Akshaya centre; if the pensioner is bedridden, a home visit can be asked for."),
    (r"income certificate|certificate (is )?(due|pending|required)|document (is )?(due|pending|required)", "document_due",
     "ഒരു രേഖ സമർപ്പിക്കാനുണ്ട്. അവസാന തീയതിക്ക് മുമ്പ് പഞ്ചായത്തിലോ നഗരസഭയിലോ നൽകണം.",
     "A document has to be submitted. Give it to the panchayat or municipality before the last date."),
    (r"suspended|stopped|on hold|withheld", "pension_stopped",
     "നിങ്ങളുടെ പെൻഷൻ നിർത്തിവെച്ചിരിക്കുന്നു. കാരണം അറിയാനും തിരികെ കിട്ടാനും ഞാൻ സഹായിക്കാം.",
     "Your pension is on hold. I can help you find out why and get it started again."),
    (r"\bactive\b.*\b(paid|credited)|\b(paid|credited)\b", None,
     "പെൻഷൻ ശരിയായി വരുന്നുണ്ട്; ഈ പേജിൽ പ്രശ്നമൊന്നും കാണുന്നില്ല.",
     "The pension is being paid; this page shows no problem."),
]

# A form field is matched to a saved detail by its label. Fields that must stay with the person are never filled.
NEVER = re.compile(r"password|otp|one.time|captcha|code|declar|agree|consent|signature|pin\b", re.I)
MATCH = [
    (r"aadhaar|aadhar", "aadhaar_name"),
    (r"passbook|bank", "passbook_name"),
    (r"local body|panchayat|municipal|corporation", "local_body"),
    (r"pension (type|scheme)|type of pension|scheme", "pension_type"),
    (r"applicant|pensioner|full name|^name", "name"),
]


def _details(S: Sess) -> dict:
    return saved_details(S)


# Words a pension page uses for its labels and statuses. A capitalised word NOT in this list may be a name or a place, so it is hidden.
KEEP = set("""status suspended active pending hold stopped withheld paid credited rejected approved reason details pension pensioner scheme
type id aadhaar bank account passbook name local body mustering annual last payment certificate income life document documents required due
widow old age disability fisheries agricultural labour unmarried women welfare social security board fund municipality corporation panchayat
village district office officer akshaya centre center request correction mobile number date amount submit check enter show please the a an
your you this that is not no yes of in on for to and or as per by with from at be has have was will until if done needed action home
visit bedridden practice simulated portal record records government department kerala india sanction order mock january february march
april may june july august september october november december dear sir madam note important new old more""".split())


def mask(S: Sess, text: str) -> str:
    """The page text as the AI model may see it: no saved names or places, no digits, no e-mail or links, and no other capitalised word
    that is not an everyday page word (it may be a name or a place)."""
    words: set[str] = set()
    for v in _details(S).values():
        for k in ("v", "ml", "en"):
            words |= {w for w in re.split(r"[\s,.]+", str(v.get(k) or "")) if len(w) >= 3}
    out = []
    for line in re.split(r"\n+", text[:MAX_TEXT]):
        t = " ".join(line.split())
        for w in sorted(words, key=len, reverse=True):
            t = re.sub(re.escape(w), misreads.GONE, t, flags=re.IGNORECASE)
        t = re.sub(r"\S+@\S+|https?://\S+|www\.\S+", misreads.GONE, t)
        t = re.sub(r"[0-9\u0d66-\u0d6f]+", "#", t)
        t = " ".join(tok if not re.fullmatch(r"[A-Z][A-Za-z'’-]+[.,:;!?]?", tok) or tok.rstrip(".,:;!?").lower() in KEEP else misreads.GONE
                     for tok in t.split(" "))
        if t.strip():
            out.append(t)
    return "\n".join(out)


def explain(S: Sess, page: dict) -> dict:
    tok = llm.private_source.set(lambda: private_values(S))
    try:
        return _explain(S, page)
    finally:
        llm.private_source.reset(tok)


def _explain(S: Sess, page: dict) -> dict:
    text = " ".join(str(page.get("text") or "").split())[:MAX_TEXT]
    low = text.lower()
    for pat, case, ml, en in RULES:
        if re.search(pat, low):
            return {"ml": ml, "en": en, "case_type": case, "source": "rules"}
    got = llm.explain_page(mask(S, str(page.get("text") or "")))
    if got:
        return {**got, "source": "model"}
    return {"ml": "ഈ പേജിൽ പെൻഷന്റെ നില വ്യക്തമായി കാണുന്നില്ല. പെൻഷൻ നില കാണിക്കുന്ന പേജ് തുറന്ന് വീണ്ടും ചോദിക്കൂ.",
            "en": "I cannot see a clear pension status on this page. Open the page that shows the pension status and ask again.",
            "case_type": None, "source": "none"}


def _value(v: dict, lang: str) -> str:
    return str(v.get("en") if lang == "en" else v.get("ml") or v.get("en") or v.get("v") or "").strip() or str(v.get("v") or "")


def fill(S: Sess, fields: list) -> list[dict]:
    """For each form field the page has, the saved detail that belongs in it (the value is shown and filled only after a yes)."""
    have, out, used = _details(S), [], set()
    for f in (fields or [])[:40]:
        if not isinstance(f, dict):
            continue
        label, key, typ = str(f.get("label") or "")[:120], str(f.get("key") or "")[:80], str(f.get("type") or "text").lower()
        if not key or typ in ("password", "hidden", "checkbox", "radio", "submit", "button", "file") or NEVER.search(label + " " + key):
            continue
        for pat, fid in MATCH:
            if fid in used or not re.search(pat, label.lower()) or fid not in have:
                continue
            used.add(fid)
            v = have[fid]
            out.append({"key": key, "label": label, "field": fid,
                        "saved": {"ml": FIELDS[fid].label[0], "en": FIELDS[fid].label[1]},
                        "value": {"ml": _value(v, "ml"), "en": _value(v, "en")}})
            break
    return out


# ---------------------------------------------------------------- the guided walk-through ("Guide me")
# Each page is turned into a list of small steps the helper speaks one at a time: offer a saved detail (yes / no), ask the person to say a
# value (it is read back before it is filled), point at something only the person may do (a file, a declaration, a code, a button), or
# offer to open the next page. Fixed rules only, no AI: the steps never depend on the model, and nothing on the page is sent anywhere.
# The portal pages say which step they are (<body data-step=...>); any other page is guided from its fields alone.

def _t(ml: str, en: str) -> dict:
    return {"ml": ml, "en": en}


OTHER = [                                   # fields with no saved detail: what to call them, and how a spoken answer is read
    (r"pension id|pension number|ppo", "pension_id", _t("പെൻഷൻ ഐഡി", "pension ID")),
    (r"mobile|phone", "phone", _t("മൊബൈൽ നമ്പർ", "mobile number")),
    (r"reason|purpose|details of", "text", _t("തിരുത്താനുള്ള കാരണം", "reason")),
]
SELF = {
    "file": _t("ആധാർ കാർഡിന്റെ ഫോട്ടോ നിങ്ങൾ തന്നെ ചേർക്കണം: ‘Choose file’ തൊടൂ. പരിശീലന പോർട്ടലിൽ ഇത് ഒഴിവാക്കാം.",
               "Attach a photo of your Aadhaar card yourself: tap ‘Choose file’. On this practice portal you can leave it out."),
    "checkbox": _t("പ്രസ്താവന വായിക്കൂ. ശരിയാണെങ്കിൽ ആ ബോക്സ് നിങ്ങൾ തന്നെ ടിക്ക് ചെയ്യൂ. അത് ഞാൻ ചെയ്യില്ല.",
                   "Read the declaration. If it is true, tick the box yourself. I never tick it for you."),
    "code": _t("നിങ്ങളുടെ മൊബൈലിലേക്ക് ഒരു കോഡ് വന്നിട്ടുണ്ട്. അത് നിങ്ങൾ തന്നെ ടൈപ്പ് ചെയ്യൂ. കോഡ് ഞാൻ വായിക്കുകയോ ചേർക്കുകയോ ഇല്ല; ആരോടും പറയരുത്.",
               "A code has been sent to your mobile. Type it yourself. I never read or type codes, and never tell it to anyone."),
}
SKIP_WORDS = re.compile(r"\bskip\b|leave it|ozhivak|ഒഴിവാക്ക")
YES_WORDS = re.compile(r"^(yes|yeah|yep|ok|okay|sure|fill|fill it|open|open it|go|go on|next|sari|shari|athe|ate|aa+|ശരി|അതെ|ആ|ഉം|ചേർക്കൂ|തുറക്കൂ)$")


def _button(page: dict, *words: str) -> dict | None:
    for b in page.get("buttons") or []:
        if isinstance(b, dict) and any(w in str(b.get("text") or "").lower() for w in words):
            return b
    return None


def _press(page: dict, words: tuple, ml: str, en: str) -> dict:
    b = _button(page, *words)
    return {"kind": "press", "key": (b or {}).get("key"), "say": _t(ml, en)}


def _field_tasks(S: Sess, page: dict) -> list[dict]:
    have, tasks, used = _details(S), [], set()
    for f in (page.get("fields") or [])[:40]:
        if not isinstance(f, dict) or not f.get("key"):
            continue
        label, key, typ = str(f.get("label") or "")[:160], str(f["key"])[:80], str(f.get("type") or "text").lower()
        low = label.lower() + " " + key.lower()
        if typ in ("hidden", "submit", "button", "radio"):
            continue
        if typ == "file":
            tasks.append({"kind": "self", "key": key, "label": label, "say": SELF["file"]})
            continue
        if typ == "checkbox" or re.search(r"declar|agree|consent", low):
            if not f.get("checked"):
                tasks.append({"kind": "self", "key": key, "label": label, "say": SELF["checkbox"]})
            continue
        if typ == "password" or NEVER.search(low):
            tasks.append({"kind": "self", "key": key, "label": label, "say": SELF["code"]})
            continue
        if f.get("filled"):
            continue
        opts = [str(o) for o in (f.get("options") or []) if str(o).strip() and str(o).lower() != "choose"][:30]
        fid = next((fid for pat, fid in MATCH if fid not in used and fid in have and re.search(pat, label.lower())), None)
        if fid:
            used.add(fid)
            v = have[fid]
            name = {"ml": FIELDS[fid].label[0], "en": FIELDS[fid].label[1]}
            val = {"ml": _value(v, "ml"), "en": _value(v, "en")}
            longer = have.get("aadhaar_name")
            if fid == "name" and "full" in label.lower() and longer and len(_value(longer, "en")) > len(val["en"]):
                val = {"ml": _value(longer, "ml"), "en": _value(longer, "en")}          # a "full name" box gets the whole name, not the short one
            fmt = "choice" if opts else ("name" if FIELDS[fid].kind == "name" else "text")
            tasks.append({"kind": "offer", "key": key, "label": label, "name": name, "value": val, "format": fmt, "options": opts,
                          "say": _t(f"{name['ml']}: {val['ml']}. ഇത് ചേർക്കട്ടെ?", f"{name['en']}: {val['en']}. Shall I fill it in?"),
                          "ask": _t(f"എങ്കിൽ {name['ml']} പറയൂ.", f"Then say the {name['en'].lower()}.")})
            continue
        fmt, name = next(((fmt, nm) for pat, fmt, nm in OTHER if re.search(pat, low)), ("choice" if opts else "text", _t(label, label)))
        task = {"kind": "speak", "key": key, "label": label, "name": name, "format": fmt, "options": opts,
                "say": _t(f"{name['ml']} പറയൂ, ഞാൻ ഇവിടെ ചേർക്കാം.", f"Say the {name['en'].lower()}, and I will fill it in.")}
        reason = _reason(have) if fmt == "text" and re.search(r"reason", low) else None
        if reason:
            task.update(kind="offer", value=reason, ask=task["say"],
                        say=_t(f"കാരണമായി ഇങ്ങനെ എഴുതാം: {reason['ml']} ഇത് ചേർക്കട്ടെ?", f"For the reason I can write: {reason['en']} Shall I fill it in?"))
        tasks.append(task)
    return tasks


def _reason(have: dict) -> dict | None:
    a, b = have.get("aadhaar_name"), have.get("passbook_name")
    if not a:
        return None
    an, bn = _value(a, "en"), _value(b, "en") if b else ""
    en = (f"The name on my Aadhaar ({an}) and the name in my bank account ({bn}) are not the same. " if bn and bn.lower() != an.lower() else
          f"My name on Aadhaar is {an}, but the pension record does not match it. ")
    en += "Please correct my name in the pension record and restart my pension."
    ml = "ആധാറിലെ പേരും ബാങ്ക് രേഖയിലെ പേരും ഒന്നല്ല. പെൻഷൻ രേഖയിൽ പേര് തിരുത്തി പെൻഷൻ പുനരാരംഭിക്കണം."
    return {"ml": ml, "en": en}


def _rows(page: dict) -> list[tuple[str, str]]:
    return [(str(r[0])[:80], str(r[1])[:200]) for r in (page.get("rows") or [])[:20] if isinstance(r, (list, tuple)) and len(r) == 2]


def guide(S: Sess, page: dict) -> dict:
    """The steps for the page that is open. Never sends page text to the AI."""
    text = " ".join(str(page.get("text") or "").split())[:MAX_TEXT]
    low, step = text.lower(), str(page.get("step") or "")
    if not step:
        step = "form" if any(isinstance(f, dict) and f.get("type") not in ("hidden", "submit", "button") for f in page.get("fields") or []) else "read"
    tasks: list[dict] = []
    intro = None

    if step == "status":
        intro = _t("ഇത് പെൻഷൻ നില നോക്കുന്ന പേജാണ്.", "This page shows the status of a pension.")
        tasks = _field_tasks(S, page)
        tasks.append(_press(page, ("show", "status", "search"), "ഇനി ‘Show status’ ബട്ടൺ നിങ്ങൾ തന്നെ അമർത്തൂ.", "Now press ‘Show status’ yourself."))
    elif step == "result":
        got = _explain(S, page)
        tasks.append({"kind": "info", "say": _t(got["ml"], got["en"]), "case_type": got.get("case_type")})
        link = next((ln for ln in page.get("links") or [] if isinstance(ln, dict) and re.search(r"correction|request|apply", str(ln.get("text") or "").lower())), None)
        if link and "under review" not in low:
            tasks.append({"kind": "link", "key": link.get("key"), "href": link.get("href"),
                          "say": _t("ഇത് ശരിയാക്കാൻ അടുത്തത് പേര് തിരുത്താനുള്ള അപേക്ഷയാണ്. ആ പേജ് തുറക്കട്ടെ?",
                                    "To fix this, the next step is the name correction request. Shall I open that page?")})
    elif step == "form":
        intro = _t("ഇത് പേര് തിരുത്താനുള്ള അപേക്ഷയാണ്. ഓരോന്നായി ചേർക്കാം; ഓരോന്നിനും ഞാൻ ചോദിക്കും.",
                   "This is the name correction request. Let us fill it one box at a time; I will ask before each one.") if "correction" in low else \
            _t("ഈ ഫോം ഓരോന്നായി പൂരിപ്പിക്കാം; ഓരോന്നിനും ഞാൻ ചോദിക്കും.", "Let us fill this form one box at a time; I will ask before each one.")
        tasks = _field_tasks(S, page)
        tasks.append(_press(page, ("continue", "next", "submit", "save"), "എല്ലാം ഒന്നുകൂടി നോക്കൂ. എന്നിട്ട് ‘Continue’ നിങ്ങൾ തന്നെ അമർത്തൂ.",
                            "Check everything once more. Then press ‘Continue’ yourself."))
    elif step == "review":
        rows = _rows(page)
        said = ". ".join(f"{k}: {v}" for k, v in rows)
        tasks.append({"kind": "info", "say": _t("നിങ്ങൾ നൽകിയ വിവരങ്ങൾ: " + said + ".", "Please check what you entered. " + said + ".")})
        tasks.append(_press(page, ("confirm", "send code", "submit"), "എല്ലാം ശരിയാണെങ്കിൽ ‘Confirm and send code’ നിങ്ങൾ തന്നെ അമർത്തൂ. മാറ്റണമെങ്കിൽ ‘Edit’ അമർത്തൂ.",
                            "If everything is right, press ‘Confirm and send code’ yourself. To change something, press ‘Edit’."))
    elif step == "otp":
        tasks = [{"kind": "self", "key": (next((f for f in page.get("fields") or [] if isinstance(f, dict)), {}) or {}).get("key"), "say": SELF["code"]}]
        tasks.append(_press(page, ("verify", "submit"), "എന്നിട്ട് ‘Verify’ അമർത്തൂ.", "Then press ‘Verify’."))
    elif step == "done":
        m = re.search(r"\b[A-Z]{2,8}(?:-[A-Z]{2,8})?-\d{3,}\b", text)
        ref = m.group(0) if m else ""
        tasks.append({"kind": "info", "say": _t(
            "അപേക്ഷ ലഭിച്ചു." + (f" റഫറൻസ് നമ്പർ: {tu.spoken_ref(ref, 'ml')}. ഇത് എഴുതി വെക്കൂ." if ref else "") + " പതിനഞ്ച് ദിവസത്തിനകം തീരുമാനമുണ്ടാകണം.",
            "Your request has been received." + (f" Your reference number is {tu.spoken_ref(ref, 'en')}. Please write it down." if ref else "")
            + " The office should decide within fifteen days.")})
        tasks.append({"kind": "start", "case_type": "pension_stopped", "say": _t(
            "ഇതിന്റെ തുടർനടപടി പെൻഷൻ സഹായി ഓർമ്മിപ്പിക്കും. ആപ്പിൽ തുറക്കട്ടെ?",
            "Pension Sahayi can follow this up and remind you. Shall I open it in the app?")})
    else:
        got = _explain(S, page)
        tasks.append({"kind": "info", "say": _t(got["ml"], got["en"]), "case_type": got.get("case_type")})
    return {"step": step, "intro": intro, "tasks": tasks}


def _choice(text: str, options: list) -> str | None:
    said = tu.fold(translit_ml.to_latin_name(text) if re.search(r"[ഀ-ൿ]", text) else text)
    best = None
    for o in options:
        words = [w for w in re.findall(r"[a-z]+", str(o).lower()) if len(w) >= 4 and w != "pension"]
        if words and any(w[:5] in said for w in words):
            if best is None or len(str(o)) < len(best):
                best = str(o)
    return best


def heard(task: dict, text: str) -> dict:
    """What a spoken answer means for the step being asked: {"answer": yes|no|skip|None} for a question, or {"value": ...} for a value to fill
    (read back before it is used). A spoken code or password is dropped."""
    text = " ".join(str(text or "").split())[:300]
    kind, fmt = str(task.get("kind") or ""), str(task.get("format") or "text")
    plain = text.lower().strip(" .!?,")
    if not text:
        return {"answer": None}
    if tu.sanitize(text)[1].count("secret"):
        return {"answer": None, "secret": True}
    if kind != "speak":
        if SKIP_WORDS.search(plain):
            return {"answer": "skip"}
        yn = "yes" if YES_WORDS.match(plain) else tu.yes_no(text)
        return {"answer": yn if yn in ("yes", "no") else None}
    if tu.is_skip(text) and len(plain.split()) <= 3:
        return {"answer": "skip"}
    digits = re.sub(r"\D", "", tu.to_ascii_digits(tu.numwords_to_digits(text)))
    if fmt == "phone":
        digits = digits[-10:] if len(digits) >= 10 else digits
        if len(digits) != 10:
            return {"answer": None, "retry": _t("പത്ത് അക്ക മൊബൈൽ നമ്പർ പറയൂ.", "Please say the ten-digit mobile number.")}
        return _readback(digits, " ".join(digits))
    if fmt == "pension_id":
        letters = re.findall(r"[A-Za-z]{2,}", translit_ml.to_latin_name(text))
        if not digits:
            return {"answer": None, "retry": _t("പെൻഷൻ ഐഡിയിലെ അക്കങ്ങൾ പറയൂ.", "Please say the numbers in the pension ID.")}
        v = f"{letters[0].upper()}-{digits}" if letters else digits
        return _readback(v, tu.spoken_ref(v, "en"))
    if fmt == "choice":
        v = _choice(text, task.get("options") or [])
        if not v:
            return {"answer": None, "retry": _t("ഏത് എന്ന് മനസ്സിലായില്ല. ഒന്നുകൂടി പറയൂ.", "I did not catch which one. Please say it again.")}
        return _readback(v, v)
    if fmt == "name":
        v = " ".join(w[:1].upper() + w[1:] for w in translit_ml.to_latin_name(text).strip(" .").split())
        return _readback(v, v)
    return _readback(text.strip(), text.strip())


def _readback(value: str, spoken: str) -> dict:
    return {"value": value, "say": _t(f"{spoken}. ഇത് ശരിയാണോ?", f"I heard: {spoken}. Is that right?")}
