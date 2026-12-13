"""The browser helper (extension/): explain a pension web page in plain words, and match the page's form fields to the person's saved details.

The page text comes from the person's own browser. Before any of it goes to the AI model, the person's saved names and places, every digit,
e-mail addresses, links and other likely names are taken out (misreads.scrub). Known statuses on the local mock portal are read by fixed
rules first, so the demo works the same with the AI off. Nothing on the page is ever submitted from here: the extension fills a field only
after the person says yes to it, and never touches passwords, codes or declarations."""
import re

from . import llm, misreads
from .flow import FIELDS, Sess, private_values, saved_details

MAX_TEXT = 6000

# Fixed readings for the statuses a pension page shows. First match wins, so the more specific ones come first.
RULES = [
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
