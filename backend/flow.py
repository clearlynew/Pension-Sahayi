"""Dialogue engine for Pension Sahayi.

One server-side state machine; the browser only renders the `view` it returns.
Stages: consent, ask, confirm, idle, classify_confirm, cards, letter_offer, same_person,
letter_review, letter_change, queue_offer, proposal, case_pick, case_confirm,
check_steps, check_result, check_to_case, delete_confirm, declined.

Rules enforced here: every answer is shown as an editable chip and confirmed before the
next question; unconfirmed details are never acted on; one question per turn.
"""
from __future__ import annotations

import copy
import json
import os
import re
import uuid
from dataclasses import asdict
from datetime import date, timedelta

from . import db, edits, filing, letters, llm, mismatch, misreads, phrasebook, places, policy, telegram
from . import textutil as tu

# ------------------------------------------------------------------ constants
CASE_META = {
    "pension_stopped": ("പെൻഷൻ മുടങ്ങി", "Pension stopped"),
    "mustering_due": ("മസ്റ്ററിംഗ് വേണം", "Mustering due"),
    "doorstep_ended": ("വീട്ടിലെത്തുന്ന വിതരണം നിന്നു", "Doorstep delivery ended"),
    "document_due": ("രേഖ സമർപ്പിക്കണം", "Document due"),
    "pension_check": ("പെൻഷൻ വന്നോ?", "Has my pension come?"),
    "complaint": ("പരാതി", "Complaint"),
}
# What "done" means for each kind of case, so the button says what actually happened .
DONE_HOW = {
    "pension_stopped": [("received", "പെൻഷൻ കിട്ടി", "Pension received")],
    "pension_check": [("received", "പെൻഷൻ കിട്ടി", "Pension received")],
    "mustering_due": [("mustered", "മസ്റ്ററിംഗ് കഴിഞ്ഞു", "Mustering done")],
    "doorstep_ended": [("received", "പെൻഷൻ ബാങ്ക് അക്കൗണ്ടിൽ കിട്ടി", "Pension reaching my bank account"),
                       ("bedridden", "കിടപ്പിലായവർക്കുള്ള ഇളവ് ശരിയായി", "Bedridden exemption arranged")],
    "document_due": [("submitted", "രേഖ സമർപ്പിച്ചു", "Document submitted")],
    "complaint": [("fixed", "പ്രശ്നം പരിഹരിച്ചു", "Problem fixed")],
    "rti_request": [("received", "വിവരങ്ങൾ ലഭിച്ചു", "Information received")],
}
# The formal chain is finite (first appeal, second appeal, revision petition). After it, "Next steps" lists what is left outside the
# app instead. The authority at each level and these "what next" options are PLACEHOLDERS for a domain expert to confirm (see the review pack).
MAX_APPEAL_LEVEL = max(1, int(os.environ.get("APPEAL_MAX_LEVEL") or 3))
EXTRA_META = {"rti_request": ("വിവരാവകാശ അപേക്ഷ", "Information request (RTI)")}       # cases the person starts from "Next steps", not from the six situations
STATUS_ML = {"Drafted": "ഡ്രാഫ്റ്റ്", "Submitted": "സമർപ്പിച്ചു", "Waiting": "കാത്തിരിക്കുന്നു",
             "Escalated": "അപ്പീൽ നൽകി", "Resolved": "പരിഹരിച്ചു"}
GREETING = "നമസ്കാരം. പെൻഷനുമായി ബന്ധപ്പെട്ട് എന്താണ് പ്രശ്നം?"
GREETING_EN = "Hello. What is the problem with your pension?"
UNCLEAR_ML = "ക്ഷമിക്കണം, വ്യക്തമായില്ല. ഒന്നുകൂടി പറയാമോ?"
UNCLEAR_EN = "Sorry, that was not clear. Could you say it once more?"
APPROVE_Q = "ഇത് അയയ്ക്കട്ടെ? 'ശരി', 'മാറ്റണം', അല്ലെങ്കിൽ 'വേണ്ട' എന്ന് പറയൂ."
APPROVE_Q_EN = "Shall I send this? Say 'yes', 'change' or 'no'."
CONSENT_ML = ("നമസ്കാരം, ഞാൻ പെൻഷൻ സഹായി. നിങ്ങൾ പറയുന്ന പേര്, തദ്ദേശ സ്ഥാപനം, പെൻഷൻ വിവരങ്ങൾ, കത്തുകൾ എന്നിവ "
              "കത്തെഴുതാനും ഓർമ്മപ്പെടുത്താനും വേണ്ടി മാത്രം ഇവിടെ സൂക്ഷിക്കും. ആധാർ നമ്പറോ ഒടിപിയോ പാസ്‌വേഡോ ഞാൻ ചോദിക്കില്ല. "
              "നിങ്ങൾ തന്നാൽ കുടുംബത്തിലെ ഒരാളുടെ മൊബൈൽ നമ്പറും സൂക്ഷിക്കും, നിങ്ങളുടെ കത്തുകളെക്കുറിച്ച് അവരെ അറിയിക്കാൻ വേണ്ടി. "
              "'എന്റെ വിവരങ്ങൾ മായ്ക്കൂ' എന്ന് പറഞ്ഞാൽ എല്ലാം മായ്ച്ചുകളയും. ഇതിന് സമ്മതമാണോ? 'അതെ' എന്ന് പറയൂ.")
CONSENT_EN = ("Hello, I am Pension Sahayi. The name, local body, pension details and letters you tell me are saved here only to "
              "write letters and set reminders; if you give it, a family member's mobile number is saved too, so that they can be kept updated about your letters. I will never ask for your Aadhaar number, OTP or password. Say 'delete my data' "
              "and everything is erased. Do you agree? Say 'yes'.")
SECRET_WARN = ("ആധാർ നമ്പറോ ഒടിപിയോ പാസ്‌വേഡോ ഞാൻ ചോദിക്കുകയോ സൂക്ഷിക്കുകയോ ചെയ്യില്ല. ഇത് ആരോടും പറയരുത്.",
               "I never ask for or keep an Aadhaar number, OTP or password. Do not share them with anyone.")
PLANS = {
    "pension_stopped": ["pension_type", "aadhaar_name", "passbook_name", "month_stopped", "dob_aadhaar", "dob_passbook",
                        "@mismatch"],
    "mustering_due": ["akshaya_reach", "@mustering"],
    "doorstep_ended": ["aadhaar_linked", "bedridden", "@doorstep"],
    "document_due": ["document", "deadline", "@document"],
    "pension_check": ["@check"],
    "complaint": ["office", "issue", "since_when", "desired_action", "@complaint_letter"],
    "rti_request": ["@rti_letter"],               # started from Next steps (start_rti), never by a question plan
}
ONBOARD = ["role", "name", "local_body", "family_ok", "family_cc", "family_phone", "@greet"]
PROFILE_FIELDS = ["role", "name", "local_body", "family_ok", "family_cc", "family_phone"]
OPEN_STATUSES = ("Submitted", "Waiting", "Escalated")


def base_today() -> date:
    return date.fromisoformat(os.environ["PS_TODAY"]) if os.environ.get("PS_TODAY") else date.today()


# country names (English, Malayalam, typed Malayalam) people say instead of the code: where Kerala families live abroad
_COUNTRY_CODES = [
    (("india", "ഇന്ത്യ", "indya", "bharat"), "91"), (("uae", "u.a.e", "emirates", "dubai", "abu dhabi", "sharjah", "യുഎഇ", "ദുബായ്", "ദുബൈ", "അബുദാബി", "ഷാർജ"), "971"),
    (("saudi", "riyadh", "jeddah", "സൗദി", "റിയാദ്", "ജിദ്ദ"), "966"), (("qatar", "doha", "ഖത്തർ", "ദോഹ"), "974"), (("kuwait", "കുവൈത്ത്", "കുവൈറ്റ്"), "965"),
    (("oman", "muscat", "ഒമാൻ", "മസ്കറ്റ്"), "968"), (("bahrain", "ബഹ്റൈൻ", "ബഹ്‌റൈൻ"), "973"), (("singapore", "സിംഗപ്പൂർ"), "65"), (("malaysia", "മലേഷ്യ"), "60"),
    (("australia", "ഓസ്ട്രേലിയ"), "61"), (("new zealand", "ന്യൂസിലൻഡ്"), "64"), (("germany", "ജർമ്മനി"), "49"), (("italy", "ഇറ്റലി"), "39"),
    (("united kingdom", "england", "britain", "uk", "ബ്രിട്ടൻ", "ഇംഗ്ലണ്ട്", "യുകെ"), "44"), (("america", "usa", "united states", "അമേരിക്ക", "യുഎസ്"), "1"), (("canada", "കാനഡ"), "1"),
]


# ------------------------------------------------------------------ fields
class Field:
    def __init__(self, id, scope, kind, label, ask, choices=None, optional=False, validate=None):
        self.id, self.scope, self.kind, self.label, self.ask = id, scope, kind, label, ask
        self.choices, self.optional = choices or [], optional


def _c(key, ml, en, kw=None):
    return {"key": key, "ml": ml, "en": en, "kw": kw}


YESNO = [_c("yes", "അതെ", "Yes", "@yes"), _c("no", "ഇല്ല", "No", "@no")]

FIELDS: dict[str, Field] = {f.id: f for f in [
    Field("role", "profile", "choice", ("സംസാരിക്കുന്നത്", "Speaking"),
          ("ആരാണ് സംസാരിക്കുന്നത്? പെൻഷൻ വാങ്ങുന്ന ആൾ തന്നെയാണോ, അതോ സഹായിയാണോ?",
           "Who is speaking? The pensioner, or a caregiver?"),
          [_c("caregiver", "സഹായി / കുടുംബാംഗം", "Caregiver / family",
              [r"സഹായി", r"care ?giver", r"care ?taker", r"മകൻ", r"മകന", r"മകൾ", r"മകള", r"\bson\b", r"daughter", r"helper", r"helping", r"ബന്ധു", r"relative",
               r"family", r"കുടുംബ", r"അയൽ", r"on behalf", r"അവർക്ക് വേണ്ടി", r"വേണ്ടി സംസാരിക്ക", r"മറ്റൊരാൾ", r"someone else", r"അമ്മയ്",
               r"അച്ഛന", r"അമ്മ", r"ഭാര്യ", r"ഭർത്താവ്", r"makan", r"makal", r"sahayi", r"njan (his|her)"]),
           _c("pensioner", "പെൻഷൻകാരൻ", "Pensioner",
              [r"പെൻഷൻ ?കാര", r"(പെൻഷൻ|pension)\s*(വാങ്ങുന്ന|കിട്ടുന്ന|ഉള്ള)", r"(വാങ്ങുന്ന|കിട്ടുന്ന)\s*ആൾ", r"pension ?(holder|er|er)", r"pensioner",
              r"receiv", r"myself", r"\bme\b", r"ഞാൻ തന്നെ", r"ഞാൻ", r"njan", r"njaan", r"\bi am\b", r"\bi'?m\b", r"\bself\b", r"pensionkar",
              r"ഞാനാണ്", r"എനിക്ക് തന്നെ", r"എന്റെ പെൻഷൻ"])]),
    Field("name", "profile", "name", ("പെൻഷൻകാരുടെ പേര്", "Pensioner's name"),
          lambda S: (("നിങ്ങളുടെ പേര് എന്താണ്?", "What is your name?") if S.prof("role") != "caregiver" else
                     ("പെൻഷൻ വാങ്ങുന്ന ആളുടെ പേര് എന്താണ്?", "What is the pensioner's name?"))),
    Field("local_body", "profile", "text", ("തദ്ദേശ സ്ഥാപനം", "Local body"),
          ("ഏത് പഞ്ചായത്തിലോ നഗരസഭയിലോ ആണ് താമസിക്കുന്നത്?", "Which panchayat or municipality do you live in?")),
    Field("family_ok", "profile", "choice", ("കുടുംബത്തെ അറിയിക്കൽ", "Keep family updated"),
          ("നിങ്ങളുടെ മകനെയോ മകളെയോ വിവരങ്ങൾ അറിയിക്കട്ടെ?", "Can I keep your son or daughter updated?"),
          [_c("yes", "അതെ, അറിയിക്കാം", "Yes, keep them updated", "@yes"), _c("no", "വേണ്ട", "No", "@no")]),
    Field("family_cc", "profile", "countrycode", ("രാജ്യത്തിന്റെ കോഡ്", "Country code"),
          ("കുടുംബത്തിലെ ഒരാളെ അറിയിക്കാൻ അവരുടെ മൊബൈൽ നമ്പർ വേണം. ആദ്യം ആ നമ്പർ ഏത് രാജ്യത്തുള്ളതാണ്? രാജ്യത്തിന്റെ കോഡ് പറയൂ, ഇന്ത്യയ്ക്ക് 91. അല്ലെങ്കിൽ രാജ്യത്തിന്റെ പേര് പറഞ്ഞാലും മതി. വേണ്ടെങ്കിൽ 'വേണ്ട' എന്ന് പറയൂ.",
           "To keep a family member updated I need their mobile number. First, which country is it from? Tell me the country code, for example 91 for India, or just the country name. Say 'skip' if you would rather not."),
          optional=True),
    Field("family_phone", "profile", "phone", ("കുടുംബാംഗത്തിന്റെ നമ്പർ", "Family member's number"),
          lambda S: (("ഇനി മൊബൈൽ നമ്പർ പറയൂ, രാജ്യത്തിന്റെ കോഡ് ഇല്ലാതെ" + (". ഇന്ത്യയിലെ നമ്പറിന് പത്ത് അക്കം" if (S.ctx["profile"].get("family_cc") or {}).get("v") == "91" else "")
                      + ". വേണ്ടെങ്കിൽ 'വേണ്ട' എന്ന് പറയൂ.",
                      "Now the mobile number, without the country code" + (". An Indian number has ten digits" if (S.ctx["profile"].get("family_cc") or {}).get("v") == "91" else "")
                      + ". Say 'skip' if you would rather not.")),
          optional=True),
    Field("pension_type", "case", "choice", ("പെൻഷൻ", "Pension"),
          ("ഏത് പെൻഷനാണ് നിന്നുപോയത്? ഉദാഹരണം: വാർദ്ധക്യ, വിധവ, ഭിന്നശേഷി, ഫിഷറീസ്.",
           "Which pension has stopped? For example old age, widow, disability, fisheries."),
          [_c("fisheries", "ഫിഷറീസ് (മത്സ്യത്തൊഴിലാളി) പെൻഷൻ", "Fisheries pension", [r"ഫിഷറീസ്", r"മത്സ്യ", r"fisher", r"matsya", r"\bfish\b", r"\bmeen"]),
           _c("widow", "വിധവ പെൻഷൻ", "Widow pension", [r"വിധവ", r"widow", r"vidh?a[vw]a", r"widdow"]),
           _c("disability", "ഭിന്നശേഷി പെൻഷൻ", "Disability pension", [r"ഭിന്നശേഷി", r"വികലാംഗ", r"disab", r"handicap", r"bhinn?ash", r"vikalang"]),
           _c("agri_labour", "കർഷകത്തൊഴിലാളി പെൻഷൻ", "Agricultural labour pension", [r"കർഷക", r"agri", r"farm", r"karsh?aka", r"krishi"]),
           _c("unmarried", "അവിവാഹിത പെൻഷൻ", "Unmarried women pension", [r"അവിവാഹിത", r"unmarried", r"avivah"]),
           _c("old_age", "വാർദ്ധക്യ പെൻഷൻ", "Old age pension", [r"വാർദ്ധക്യ", r"വാർധക്യ", r"വയോജന", r"old age", r"\bage\b", r"va?ardh?a?kh?ya", r"vayojana", r"senior citizen", r"elderly"]),
           _c("welfare", "ക്ഷേമ പെൻഷൻ", "Welfare pension", [r"ക്ഷേമ", r"welfare", r"social security", r"സാമൂഹ്യ", r"kshema"]),
           _c("other", "മറ്റ് പെൻഷൻ", "Other pension", [r"മറ്റ്", r"other"])]),
    Field("aadhaar_name", "case", "name", ("ആധാറിലെ പേര്", "Name on Aadhaar"),
          ("ആധാർ കാർഡിലെ പേര് എന്താണ്?", "What is the name on your Aadhaar?")),
    Field("passbook_name", "case", "name", ("പാസ്ബുക്കിലെ പേര്", "Name on passbook"),
          ("പാസ്ബുക്കിലോ പെൻഷൻ രേഖയിലോ പേര് എങ്ങനെയാണ്?", "What is the name on your passbook or pension record?")),
    Field("month_stopped", "case", "month", ("നിന്ന മാസം", "Month it stopped"),
          ("ഏത് മാസം മുതലാണ് പെൻഷൻ കിട്ടാതായത്?", "From which month did the pension stop?")),
    Field("dob_aadhaar", "case", "dob", ("ആധാറിലെ ജനനത്തീയതി", "Birth date on Aadhaar"),
          ("ആധാറിൽ ജനനത്തീയതി എന്താണ്? അറിയില്ലെങ്കിൽ 'അറിയില്ല' എന്ന് പറയൂ.",
           "What is the birth date on Aadhaar? If you don't know, say 'don't know'."), optional=True),
    Field("dob_passbook", "case", "dob", ("പെൻഷൻ രേഖയിലെ ജനനത്തീയതി", "Birth date on pension record"),
          ("പെൻഷൻ രേഖയിൽ ജനനത്തീയതി എന്താണ്? അറിയില്ലെങ്കിൽ 'അറിയില്ല' എന്ന് പറയൂ.",
           "What is the birth date on the pension record? If you don't know, say 'don't know'."), optional=True),
    Field("akshaya_reach", "case", "choice", ("അക്ഷയ കേന്ദ്രത്തിൽ എത്താം", "Can reach Akshaya centre"),
          ("അടുത്തുള്ള അക്ഷയ കേന്ദ്രത്തിൽ നിങ്ങൾക്ക് എത്താൻ കഴിയുമോ?", "Can you reach the nearest Akshaya centre?"),
          [_c("yes", "അതെ, എത്താം", "Yes, I can", "@yes"), _c("no", "ഇല്ല, എത്താൻ കഴിയില്ല", "No, I cannot", "@no")]),
    Field("aadhaar_linked", "case", "choice", ("ആധാർ ബന്ധിത അക്കൗണ്ട്", "Aadhaar-linked account"),
          ("നിങ്ങളുടെ പെൻഷൻ ആധാറുമായി ബന്ധിപ്പിച്ച ബാങ്ക് അക്കൗണ്ടിൽ എത്തുന്നുണ്ടോ?",
           "Does your pension reach a bank account linked to Aadhaar?"),
          [_c("unsure", "അറിയില്ല", "Not sure", [r"അറിയില്ല", r"not sure", r"don'?t know", r"ഉറപ്പില്ല", r"arriyilla"]),
           _c("yes", "അതെ, എത്തുന്നുണ്ട്", "Yes, it reaches", "@yes"), _c("no", "ഇല്ല, എത്തുന്നില്ല", "No, it does not",
              ["@no", r"ബന്ധിപ്പിച്ചിട്ടില്ല", r"ബന്ധിപ്പിച്ചില്ല", r"ലിങ്ക് ചെയ്തിട്ടില്ല", r"ലിങ്ക് ചെയ്തില്ല", r"not linked", r"isn'?t linked", r"hasn'?t been linked", r"haven'?t linked", r"not yet linked"])]),
    Field("bedridden", "case", "choice", ("പൂർണ്ണമായും കിടപ്പിലാണ്", "Completely bedridden"),
          ("പെൻഷൻ വാങ്ങുന്ന ആൾ പൂർണ്ണമായും കിടപ്പിലാണോ?", "Is the pensioner completely bedridden?"),
          [_c("yes", "അതെ, കിടപ്പിലാണ്", "Yes, bedridden", "@yes"), _c("no", "അല്ല", "No", "@no")]),
    Field("document", "case", "text", ("രേഖ", "Document"),
          ("ഏത് രേഖയാണ് സമർപ്പിക്കേണ്ടത്? ഉദാഹരണം: വരുമാന സർട്ടിഫിക്കറ്റ്.",
           "Which document is due? For example an income certificate.")),
    Field("deadline", "case", "deadline", ("അവസാന തീയതി", "Deadline"),
          ("അവസാന തീയതി എപ്പോഴാണ്?", "What is the deadline?")),
    Field("office", "case", "text", ("ഓഫീസ്", "Office"),
          ("ഏത് ഓഫീസിനെക്കുറിച്ചാണ് പരാതി?", "Which office is the complaint about?")),
    Field("issue", "case", "text", ("പ്രശ്നം", "Issue"), ("എന്താണ് പ്രശ്നം?", "What is the issue?")),
    Field("since_when", "case", "text", ("എത്ര കാലമായി", "Since when"),
          ("എത്ര കാലമായി ഈ പ്രശ്നം ഉണ്ട്?", "Since when has this been a problem?")),
    Field("desired_action", "case", "text", ("ആവശ്യപ്പെടുന്ന നടപടി", "Action wanted"),
          ("ഓഫീസ് എന്ത് നടപടി എടുക്കണമെന്നാണ് ആഗ്രഹിക്കുന്നത്?", "What action do you want the office to take?")),
    Field("reference", "letter", "ref", ("റഫറൻസ് നമ്പർ", "Reference number"),
          ("K-SMART-ൽ അയച്ചപ്പോൾ കിട്ടിയ റഫറൻസ് നമ്പർ പറയൂ.", "Please tell me the reference number you got from K-SMART.")),
    Field("extra_note", "letter", "text", ("കത്തിൽ ചേർക്കേണ്ടത്", "To add to the letter"),
          ("കത്തിൽ എന്താണ് ചേർക്കേണ്ടത് അല്ലെങ്കിൽ മാറ്റേണ്ടത്? പറയൂ.", "What should be added or changed in the letter?")),
]}

_STOP_ML = {"എന്റെ", "പേര്", "പേരാണ്", "ആണ്", "ഞാൻ", "ആധാറിൽ", "ആധാർ", "പാസ്ബുക്കിൽ", "പാസ്ബുക്ക്", "ഉള്ളത്", "എന്നാണ്",
            "എന്നാണു", "പേരു", "ഇത്", "അത്", "രേഖയിൽ", "പെൻഷൻ", "കാർഡിൽ", "കാർഡ്"}
_STOP_EN = {"my", "name", "is", "it's", "its", "on", "the", "aadhaar", "aadhar", "passbook", "pass", "book", "in", "am", "i",
            "called", "card", "pension", "record", "mine", "this", "that"}


HINTS = {
    "role": ("ഫോണിൽ സംസാരിക്കുന്നത് പെൻഷൻ വാങ്ങുന്ന ആളാണോ, അതോ അവർക്ക് വേണ്ടി സഹായിക്കുന്ന ഒരാളാണോ എന്നാണ് ചോദിക്കുന്നത്.",
             "I am asking whether the pensioner is speaking, or someone helping them."),
    "name": ("പെൻഷൻ രേഖകളിലുള്ള ആളുടെ പേര് പറഞ്ഞാൽ മതി.", "Just tell me the name of the person who gets the pension."),
    "local_body": ("നിങ്ങളുടെ പഞ്ചായത്ത്, നഗരസഭ അല്ലെങ്കിൽ കോർപ്പറേഷന്റെ പേര് പറയൂ.", "Tell me the name of your panchayat, municipality or corporation."),
    "family_ok": ("കത്ത് അയയ്ക്കുമ്പോഴും ആവശ്യം തീരുമ്പോഴും മകനെയോ മകളെയോ ഞാൻ അറിയിക്കട്ടെ എന്നാണ് ചോദ്യം. അവർ അനുമതി നൽകില്ല, അറിയുക മാത്രം ചെയ്യും.",
                  "I am asking whether I may tell your son or daughter when a letter is sent or a case ends. They only get to know; they cannot approve."),
    "pension_type": ("ഏത് പെൻഷനാണ് കിട്ടാതായത് എന്ന് പറയൂ, ഉദാഹരണത്തിന് വാർദ്ധക്യ, വിധവ, ഭിന്നശേഷി, ഫിഷറീസ്.", "Tell me which pension it is, for example old age, widow, disability or fisheries."),
    "aadhaar_name": ("ആധാർ കാർഡിൽ അച്ചടിച്ചിരിക്കുന്ന പേര് അതേപടി പറയൂ. ആധാർ നമ്പർ പറയരുത്.", "Say the name exactly as printed on the Aadhaar card. Do not say the Aadhaar number."),
    "passbook_name": ("ബാങ്ക് പാസ്ബുക്കിലോ പെൻഷൻ രേഖയിലോ അച്ചടിച്ചിരിക്കുന്ന പേര് പറയൂ. രണ്ടും വ്യത്യസ്തമാണോ എന്ന് ഞാൻ നോക്കും.",
                      "Say the name printed on the bank passbook or pension record. I will check whether the two differ."),
    "month_stopped": ("പെൻഷൻ അവസാനമായി കിട്ടേണ്ടിയിരുന്ന മാസം പറയൂ, ഉദാഹരണത്തിന് 'രണ്ട് മാസം മുമ്പ്' അല്ലെങ്കിൽ 'സെപ്റ്റംബർ'.", "Tell me the month the pension stopped, for example 'two months ago' or 'September'."),
    "dob_aadhaar": ("ജനനത്തീയതി രണ്ട് രേഖയിലും ഒന്നാണോ എന്ന് നോക്കാനാണ്. അറിയില്ലെങ്കിൽ 'അറിയില്ല' എന്ന് പറഞ്ഞാൽ മതി.", "It helps me check that the birth date matches on both records. Say 'don't know' to skip."),
    "dob_passbook": ("ജനനത്തീയതി രണ്ട് രേഖയിലും ഒന്നാണോ എന്ന് നോക്കാനാണ്. അറിയില്ലെങ്കിൽ 'അറിയില്ല' എന്ന് പറഞ്ഞാൽ മതി.", "It helps me check that the birth date matches on both records. Say 'don't know' to skip."),
    "akshaya_reach": ("അക്ഷയ കേന്ദ്രത്തിൽ നേരിട്ട് പോകാൻ കഴിയുമോ എന്നാണ് ചോദ്യം. കഴിയില്ലെങ്കിൽ വീട്ടിൽ വന്ന് ചെയ്യാൻ ഞാൻ അപേക്ഷിക്കാം.", "I am asking whether you can go to the Akshaya centre. If not, I can request a home visit."),
    "aadhaar_linked": ("പെൻഷൻ പണം ആധാറുമായി ബന്ധിപ്പിച്ച ബാങ്ക് അക്കൗണ്ടിലേക്കാണോ വരുന്നത് എന്നാണ് ചോദ്യം. അറിയില്ലെങ്കിൽ അങ്ങനെ പറയാം.", "I am asking whether the pension money goes to a bank account linked to Aadhaar. You can say you are not sure."),
    "bedridden": ("ഒട്ടും എഴുന്നേറ്റ് നടക്കാൻ കഴിയാത്ത, പൂർണ്ണമായും കിടപ്പിലായ ആളാണോ എന്നാണ് ചോദ്യം. അങ്ങനെയുള്ളവർക്ക് മാത്രമാണ് വീട്ടിലെത്തിച്ചുള്ള പെൻഷൻ തുടരുന്നത്.",
                  "I am asking whether the person is completely bedridden. Only such people still get the pension delivered at home."),
    "document": ("സമർപ്പിക്കാനുള്ള രേഖയുടെ പേര് പറയൂ, ഉദാഹരണത്തിന് വരുമാന സർട്ടിഫിക്കറ്റ്.", "Tell me the name of the document, for example an income certificate."),
    "deadline": ("രേഖ സമർപ്പിക്കേണ്ട അവസാന തീയതി പറയൂ, ഉദാഹരണത്തിന് '15 ഡിസംബർ'.", "Tell me the last date to submit it, for example '15 December'."),
    "office": ("ഏത് ഓഫീസിനെക്കുറിച്ചാണ് പരാതി എന്ന് പറയൂ, ഉദാഹരണത്തിന് പഞ്ചായത്ത് ഓഫീസ്.", "Tell me which office the complaint is about, for example the panchayat office."),
    "issue": ("എന്താണ് സംഭവിച്ചത് എന്ന് ചുരുക്കി പറയൂ.", "Briefly tell me what went wrong."),
    "since_when": ("എത്ര കാലമായി ഈ പ്രശ്നം ഉണ്ടെന്ന് പറയൂ, ഉദാഹരണത്തിന് 'മൂന്ന് മാസം'.", "Tell me how long this has been a problem, for example 'three months'."),
    "desired_action": ("ഓഫീസ് എന്താണ് ചെയ്യണമെന്ന് നിങ്ങൾ ആഗ്രഹിക്കുന്നത് എന്ന് പറയൂ.", "Tell me what you want the office to do."),
    "reference": ("കത്ത് സമർപ്പിച്ചപ്പോൾ കിട്ടിയ റഫറൻസ് നമ്പർ പറയൂ.", "Tell me the reference number you were given when the letter was submitted."),
    "extra_note": ("കത്തിൽ ചേർക്കേണ്ടതോ മാറ്റേണ്ടതോ ആയ കാര്യം പറയൂ.", "Tell me what to add or change in the letter."),
}
_QUESTION = re.compile(r"\?|^\s*(what|how|why|which|who)\b|എന്നാൽ എന്ത|എന്നുവെച്ചാൽ|എന്താണ് (ഇത്|അർത്ഥം)|എന്നാണ് ഉദ്ദേശിക്കുന്നത്", re.I)

_SAME = re.compile(r"\bsame\b|ഒരേ|അതുതന്നെ|അതേ പേര്|ഒന്നുതന്നെ|രണ്ടും ഒന്ന്|aadhaar-?ലെ|ആധാറിലെ|ആധാറിൽ ഉള്ള", re.I)
_NOT_NAME = {"ഒരേ", "തന്നെ", "same", "ഒരു", "ഉള്ളൂ", "ഉള്ളു", "ഉണ്ട്", "അല്ല", "ഇല്ല", "മാത്രം", "എന്ന്", "ആയി", "പറ്റുമോ", "എങ്ങനെ", "എന്താ", "എന്ത്",
             "ആണോ", "ആയിരുന്നു", "വേണം", "വേണ്ട", "yes", "no", "only", "one", "what", "how", "why", "not", "there", "please"}


def clean_name(text: str) -> str | None:
    t = tu.to_ascii_digits(text)
    if re.search(r"\d", t):
        return None
    toks = [w for w in re.split(r"[\s,]+", t.strip()) if w]
    toks = [w for w in toks if w.strip(".").lower() not in _STOP_EN and w.strip(".") not in _STOP_ML]
    out = []
    for w in toks:
        core = w.strip(".")
        if not core:
            continue
        if core.isascii() and core.isalpha():
            if len(core) == 1 and len(toks) > 1:
                out.append(core.upper() + ".")
                continue
            core = core.capitalize() if core.islower() or core.isupper() else core
            out.append(core + ("." if w.endswith(".") and len(core) == 1 else ""))
        elif core in tu.ML_LETTER_TO_LATIN and w.endswith("."):
            out.append(core + ".")
        else:
            out.append(core)
    if not out or len(out) > 5 or any(w.strip(".") in _NOT_NAME for w in out):
        return None   # a remark or sentence, not a name
    from .translit_ml import to_latin_name
    return to_latin_name(" ".join(out))          # names are always kept in English letters, even when said in Malayalam


def parse_spelled(text: str) -> str | None:
    """'എം, എ, ആർ, വൈ' / 'M A R Y' -> 'Mary'."""
    words, cur = [], []
    for tok in re.split(r"[\s,.-]+", text.strip()):
        if not tok:
            continue
        if tok.lower() in ("space", "സ്പേസ്", "next", "അടുത്തത്") and cur:
            words.append("".join(cur)); cur = []
            continue
        if tok.isascii() and len(tok) == 1 and tok.isalpha():
            cur.append(tok.lower())
        elif tok in tu.ML_LETTER_TO_LATIN:
            cur.append(tu.ML_LETTER_TO_LATIN[tok].lower())
        else:
            return None
    if cur:
        words.append("".join(cur))
    if not words or sum(len(w) for w in words) < 2:
        return None
    return " ".join(w.capitalize() for w in words)


def _val(v, ml=None, en=None):
    return {"v": v, "ml": ml if ml is not None else v, "en": en if en is not None else (ml if ml is not None else v)}


def parse_choice(f: Field, text: str) -> dict | None:
    t = text.lower()
    for c in f.choices:                                        # a choice's words may include "@yes" / "@no" (a plain yes or no) along with its own phrases
        if isinstance(c["kw"], list) and any(re.search(p, t) for p in c["kw"] if not p.startswith("@")):
            return _val(c["key"], c["ml"], c["en"])
    yn = tu.yes_no(text)
    for c in f.choices:
        marks = c["kw"] if isinstance(c["kw"], list) else [c["kw"]]
        if ("@yes" in marks and yn == "yes") or ("@no" in marks and yn == "no"):
            return _val(c["key"], c["ml"], c["en"])
    return None


_NAME_UNKNOWN = re.compile(r"(?:i )?(?:don'?t|do not|dont) know|not sure|no idea|skip|അറിയില്ല|എനിക്കറിയില്ല|ഒഴിവാക്കൂ|ariyilla")
_NOT_A_NAME = re.compile(r"(?:yes|yeah|yep|no|nope|ok|okay|correct|right|ശരി|അതെ|ഉവ്വ്|ഇല്ല|അല്ല|വേണ്ട|ഓകെ|ഓക്കെ|യെസ്|നോ)(?: (?:yes|no|ok|okay|ശരി|അതെ))?|"
                         r"(?:i )?(?:don'?t|do not|dont) know|not sure|no idea|skip|wait(?: what)?|what|huh|sorry|pardon|"
                         r"അറിയില്ല|എനിക്കറിയില്ല|ഒഴിവാക്കൂ|എന്താ|എന്ത്")


def parse_field(S, f: Field, text: str, spelled: bool = False):
    """-> value dict | {'error': (ml,en)} | None (unclear)."""
    text = text.strip()
    if not text:
        return None
    today = S.today()
    k = f.kind
    if f.optional and tu.is_skip(text):
        return _val(None, "ഒഴിവാക്കി", "Skipped")
    if k == "choice":
        # a typed/edit value may be the key itself
        for c in f.choices:
            if text == c["key"]:
                return _val(c["key"], c["ml"], c["en"])
        return parse_choice(f, text)
    if k == "name":
        a = (S.ctx.get("case") or {}).get("slots", {}).get("aadhaar_name")
        if f.id == "passbook_name" and a and _SAME.search(text):      # "same as Aadhaar"
            return dict(a)
        t = text.strip(" .,!?").lower()
        if _NAME_UNKNOWN.fullmatch(t):                                # "I don't know": say where to find it, instead of "say it once more"
            return {"error": ("ആധാർ കാർഡിലും പാസ്ബുക്കിലും ഫോട്ടോയുടെ അടുത്ത് പേര് അച്ചടിച്ചിട്ടുണ്ട്. കാർഡ് നോക്കി ആ പേര് പറയൂ, അല്ലെങ്കിൽ കയ്യിലുള്ളപ്പോൾ പിന്നീട് തുടരാം.",
                              "The name is printed on the Aadhaar card and in the passbook, next to the photo. Please look at it and say the name, "
                              "or come back when you have it with you.")}
        if _NOT_A_NAME.fullmatch(t):                                  # "yes" / "ശരി" / "no" to "what is the name?" is not a name ("Sheri" may be)
            return None
        n = parse_spelled(text) if spelled else None
        n = n or (parse_spelled(text) if len(text.split()) >= 3 and all(len(w.strip('.,')) <= 2 for w in text.split()) else None)
        n = n or clean_name(text)
        if not n and len(text.split()) >= 2:
            n = llm.extract_name(text)              # "ഇത് എന്റെ പേരാണ്, ... " style sentences
            n = clean_name(n) if n else None
        return _val(n) if n else None
    if f.id == "local_body":                               # the real, official name of the person's panchayat / municipality / corporation
        official = places.value(text)
        if official:
            return official
    if k == "text":
        t = re.sub(r"\s+", " ", text).strip(" .,")
        if len(t) < 2:
            return None
        if f.id in OPTIONS:
            return _opt_value(S, f.id, t) or _free_value(t)
        return _val(t)
    if k == "month":
        r = tu.parse_month(text, today)
        return _val(r[0], r[1], r[2]) if r else None
    if k in ("dob", "deadline"):
        if k == "dob" and tu.has_day_and_month_but_no_year(text):
            return {"error": ("ദിവസവും മാസവും കിട്ടി. ജനിച്ച വർഷം കൂടി പറയാമോ? വർഷം അറിയില്ലെങ്കിൽ ഏകദേശ പ്രായം പറഞ്ഞാലും മതി.",
                              "I have the day and month. Could you also tell me the year you were born? If you do not know it, your age is fine.")}
        d = tu.parse_date(text, today)
        if d and k == "dob" and d.year > today.year - 30 and d.year >= 2000 and not re.search(r"\d{4}", tu.to_ascii_digits(text)):
            d = d.replace(year=d.year - 100)                 # "30.4.50" / "30-4-03": a two-digit year for an older person means 19xx
        if not d and k == "dob":                             # only a year, or only an age: many older people know no more, and Aadhaar keeps just the year for them
            y = tu.parse_year_only(text, today)
            age = None if y else tu.parse_age(text, today)
            y = y or (today.year - age if age else None)
            if y and 1900 <= y <= today.year - 30:
                v = _val(f"{y}-01-01", f"{y} (വർഷം മാത്രം)", f"{y} (year only)")
                v["approx"] = True
                return v
            return None
        if not d:
            return None
        if k == "dob" and not (1900 <= d.year <= today.year - 30):
            return {"error": ("ആ ജനനത്തീയതി ശരിയാണെന്ന് തോന്നുന്നില്ല. ജനിച്ച വർഷം ഉൾപ്പെടെ ഒന്നുകൂടി പറയാമോ? ഉദാഹരണം: 12 മാർച്ച് 1950.",
                              "That birth date does not look right. Could you say it once more, with the year? For example 12 March 1950.")}
        if k == "deadline" and d < today:
            return {"error": ("ആ തീയതി കഴിഞ്ഞുപോയി. ഇനി വരുന്ന ഒരു തീയതി പറയൂ.", "That date has already passed. Please tell me a date that is still to come.")}
        return _val(d.isoformat(), tu.ml_date(d), tu.en_date(d))
    if k == "countrycode":
        t = text.lower()
        for names, code in _COUNTRY_CODES:
            if any(n in t for n in names):
                return _val(code, f"+{code}", f"+{code}")
        words = re.split(r"[\s,.\-+]+", tu.to_ascii_digits(text).strip())
        dmap = {w: str(i) for i, w in enumerate(tu.DIGITS_ML)}
        dmap.update({w: str(i) for i, w in enumerate(tu.DIGITS_EN)})
        digits = re.sub(r"\D", "", "".join(dmap.get(w.lower(), w) for w in words if w.lower() not in ("plus", "code", "country", "കോഡ്", "പ്ലസ്")))
        if re.fullmatch(r"[1-9]\d{0,2}", digits):
            return _val(digits, f"+{digits}", f"+{digits}")
        return {"error": ("രാജ്യത്തിന്റെ കോഡ് മനസ്സിലായില്ല. ഉദാഹരണത്തിന് ഇന്ത്യയ്ക്ക് 91, യുഎഇയ്ക്ക് 971. അല്ലെങ്കിൽ രാജ്യത്തിന്റെ പേര് പറയൂ.",
                          "I did not catch the country code. For example 91 for India, 971 for the UAE, or say the country name.")}
    if k == "phone":
        cc = (S.ctx["profile"].get("family_cc") or {}).get("v") or "91"
        words = re.split(r"[\s,.\-]+", tu.to_ascii_digits(text).strip())
        dmap = {w: str(i) for i, w in enumerate(tu.DIGITS_ML)}
        dmap.update({w: str(i) for i, w in enumerate(tu.DIGITS_EN)})
        digits = re.sub(r"\D", "", "".join(dmap.get(w.lower(), w) for w in words))
        digits = digits[1:] if digits.startswith("0") else digits           # a leading 0 is only the dialling prefix at home
        ok = bool(re.fullmatch(r"[6-9]\d{9}", digits)) if cc == "91" else 6 <= len(digits) <= 11
        if ok:
            shown = f"{digits[:5]} {digits[5:]}" if len(digits) == 10 else digits
            return _val(digits, shown, shown)
        return {"error": ("ഇത് ശരിയായ മൊബൈൽ നമ്പർ പോലെ തോന്നുന്നില്ല. രാജ്യത്തിന്റെ കോഡ് ഇല്ലാതെ, ഇന്ത്യയിലെ നമ്പറാണെങ്കിൽ പത്ത് അക്കം ഒന്നുകൂടി പറയാമോ? വേണ്ടെങ്കിൽ 'വേണ്ട' എന്ന് പറയൂ.",
                          "That does not look like a mobile number. Could you say it once more, without the country code (ten digits for India)? Say 'skip' if you would rather not.")}
    if k == "ref":
        words = re.split(r"[\s,]+", tu.to_ascii_digits(text).strip())
        dmap = {w: str(i) for i, w in enumerate(tu.DIGITS_ML)}
        dmap.update({w: str(i) for i, w in enumerate(tu.DIGITS_EN)})
        joined = "".join(dmap.get(w.lower(), w) for w in words)
        joined = re.sub(r"[^A-Za-z0-9/\-]", "", joined).upper()          # kept as the portal gave it: letters, digits, dashes and slashes
        if len(joined) >= 5 and sum(ch.isdigit() for ch in joined) >= 4 and not policy.is_internal_reference(joined):
            return _val(joined, tu.spoken_ref(joined), tu.spoken_ref(joined, "en"))
        return None
    return None


# ------------------------------------------------------------------ session wrapper
class Sess:
    def __init__(self, c, sid):
        self.c, self.id = c, sid
        r = db.row(c, "SELECT * FROM sessions WHERE id=?", sid)
        if not r:
            raise KeyError(sid)
        self.ctx = json.loads(r["ctx"])
        self.ctx.setdefault("hist", [])
        self.recent: list = []
        self.recovering = False
        self.off, self.mode, self.lang, self.consent = r["day_offset"], r["submit_mode"], r["lang"], r["consent"]

    def today(self) -> date:
        return base_today() + timedelta(days=self.off)

    def day_date(self, d: int) -> date:
        return base_today() + timedelta(days=d)

    def prof(self, k):
        v = self.ctx["profile"].get(k)
        return v["v"] if v else None

    def profile_flat(self) -> dict:
        p = self.ctx["profile"]
        lb = p.get("local_body") or {}
        return {"role": self.prof("role"), "name": self.prof("name") or "", "local_body": self.prof("local_body") or "",
                "local_body_ml": lb.get("ml") or self.prof("local_body") or "", "family_ok": self.prof("family_ok") == "yes"}

    @property
    def family(self) -> bool:
        return self.prof("family_ok") == "yes"

    def save(self):
        db.update(self.c, "sessions", self.id, ctx=json.dumps(self.ctx), day_offset=self.off, submit_mode=self.mode,
                  lang=self.lang, consent=self.consent)
        if not self.family and telegram.linked(self.c, self.id):
            telegram.unlink(self.c, self.id)                    # family updates turned off: Telegram stops too, and the family is told


def new_session(c, user_id: int | None = None) -> str:
    sid = uuid.uuid4().hex
    ctx = {"stage": "consent", "profile": {}, "plan": [], "cur": None, "cand": None, "fails": 0, "case": None,
           "queue": [], "proposals": [], "letter_id": None, "tick": False, "turns": 0, "spell": False,
           "detour": None, "last_view": None}
    db.insert(c, "sessions", id=sid, ctx=json.dumps(ctx), user_id=user_id)
    S = Sess(c, sid)
    _v(S, CONSENT_ML, CONSENT_EN, "consent", {"kind": "yesno"})
    S.save()
    return sid


# ------------------------------------------------------------------ view helpers
def _v(S: Sess, ml: str, en: str, stage: str | None = None, ui: dict | None = None, **extra) -> dict:
    if stage:
        S.ctx["stage"] = stage
    v = {"stage": S.ctx["stage"], "reply": {"ml": ml, "en": en}, "ui": ui or {"kind": "none"}, **extra}
    S.ctx["last_view"] = copy.deepcopy(v)
    return v


# ---- pick-lists: the most common answers first, five at a time ("none of these" shows the next five, "Other" is last).
# Every entry is written in BOTH languages so each letter can be entirely in its own language. The wording is for a native
# speaker / domain expert to confirm (see the review pack); the order is "most common first" and also needs confirming.
PAGE = 5
OPTIONS: dict[str, list[tuple[str, str, str]]] = {
    "office": [
        ("panchayat", "പഞ്ചായത്ത് ഓഫീസ്", "Panchayat office"),
        ("municipality", "നഗരസഭാ ഓഫീസ്", "Municipality office"),
        ("corporation", "കോർപ്പറേഷൻ ഓഫീസ്", "Corporation office"),
        ("village", "വില്ലേജ് ഓഫീസ്", "Village office"),
        ("akshaya", "അക്ഷയ കേന്ദ്രം", "Akshaya centre"),
        ("welfare_board", "ക്ഷേമനിധി ബോർഡ് ഓഫീസ്", "Welfare Fund Board office"),
        ("fisheries", "ഫിഷറീസ് ഓഫീസ്", "Fisheries office"),
        ("bank", "ബാങ്ക് / സഹകരണ ബാങ്ക്", "Bank / co-operative bank"),
        ("block", "ബ്ലോക്ക് പഞ്ചായത്ത് ഓഫീസ്", "Block panchayat office"),
        ("collectorate", "ജില്ലാ കളക്ടറേറ്റ്", "District Collectorate"),
    ],
    "issue": [
        ("late", "പെൻഷൻ സമയത്തിന് കിട്ടുന്നില്ല", "Pension is not coming on time"),
        ("no_reply", "അപേക്ഷയ്ക്ക് മറുപടി തരുന്നില്ല", "My application got no reply"),
        ("wrong_amount", "പെൻഷൻ തുക തെറ്റാണ്", "The pension amount is wrong"),
        ("details_wrong", "രേഖകളിൽ എന്റെ വിവരങ്ങൾ തെറ്റാണ്", "My details in the records are wrong"),
        ("rejected", "കാരണം പറയാതെ അപേക്ഷ നിരസിച്ചു", "My application was rejected without a reason"),
        ("document", "എന്റെ രേഖ സ്വീകരിക്കുന്നില്ല", "My document is not being accepted"),
        ("behaviour", "ഉദ്യോഗസ്ഥന്റെ പെരുമാറ്റം ശരിയല്ല", "The officer behaved badly"),
        ("mustering", "മസ്റ്ററിംഗ് സംബന്ധിച്ച പ്രശ്നം", "A problem with mustering"),
    ],
    "since_when": [
        ("1m", "ഒരു മാസമായി", "One month"), ("2m", "രണ്ട് മാസമായി", "Two months"), ("3m", "മൂന്ന് മാസമായി", "Three months"),
        ("6m", "ആറ് മാസമായി", "Six months"), ("1y", "ഒരു വർഷമായി", "One year"), ("1y+", "ഒരു വർഷത്തിലേറെയായി", "More than a year"),
    ],
    "desired_action": [
        ("release", "എന്റെ പെൻഷൻ ഉടൻ അനുവദിക്കണം", "Release my pension at once"),
        ("correct", "രേഖകളിലെ വിവരങ്ങൾ തിരുത്തണം", "Correct the details in the records"),
        ("reply", "എഴുതി മറുപടി നൽകണം", "Reply to me in writing"),
        ("inquire", "ഈ വിഷയത്തിൽ അന്വേഷണം നടത്തണം", "Look into this matter"),
        ("action", "ഉദ്യോഗസ്ഥനെതിരെ നടപടി എടുക്കണം", "Take action against the officer"),
        ("restart", "വീട്ടിൽ പെൻഷൻ വിതരണം പുനരാരംഭിക്കണം", "Restart home delivery of the pension"),
    ],
    "document": [
        ("income", "വരുമാന സർട്ടിഫിക്കറ്റ്", "Income certificate"), ("life", "ലൈഫ് സർട്ടിഫിക്കറ്റ്", "Life certificate"),
        ("no_remarry", "പുനർവിവാഹിതയല്ല എന്ന സർട്ടിഫിക്കറ്റ്", "Non-remarriage certificate"),
        ("disability", "ഭിന്നശേഷി സർട്ടിഫിക്കറ്റ്", "Disability certificate"), ("ration", "റേഷൻ കാർഡ് പകർപ്പ്", "Ration card copy"),
        ("bank", "ബാങ്ക് പാസ്ബുക്ക് പകർപ്പ്", "Bank passbook copy"),
    ],
}
DISTRICTS = places.DISTRICTS
_DONT_KNOW = re.compile(r"അറിയില്ല|ഓർമ്മയില്ല|ഓർമയില്ല|don'?t know|do not know|not sure|no idea|\bidk\b|ariyilla|ariyillaa", re.I)
_LB_ORDER = {"corporation": 0, "municipality": 1}


def _opt_all(S: Sess, fid: str) -> list[dict]:
    """Every option for this question, most common first. [] when the question has no pick-list."""
    o = S.ctx.get("opt") or {}
    if fid == "local_body" and o.get("fid") == "local_body":
        if o.get("district"):
            rows = [b for b in places.bodies() if b.get("district") == o["district"]]
            rows.sort(key=lambda b: (_LB_ORDER.get(b.get("type"), 2), b["en"]))
            return [{"value": b["full_en"], "ml": b["full_ml"], "en": b["full_en"]} for b in rows]
        return [{"value": "d:" + en, "ml": ml, "en": en} for en, ml in DISTRICTS]
    if fid in OPTIONS:
        return [{"value": k, "ml": ml, "en": en} for k, ml, en in OPTIONS[fid]]
    f = FIELDS.get(fid)
    if f and f.kind == "choice" and len(f.choices) > 3:
        return _choices_ui(f)
    return []


def options_ui(S: Sess, fid: str) -> dict | None:
    items = _opt_all(S, fid)
    if not items:
        return None
    o = S.ctx.get("opt") or {}
    page = o.get("page", 0) if o.get("fid") == fid else 0
    if page * PAGE >= len(items):
        page = 0
    chunk = items[page * PAGE:(page + 1) * PAGE]
    more = (page + 1) * PAGE < len(items)
    out = {"items": chunk, "page": page, "more": more, "total": len(items),
           "other": not more or fid == "local_body"}      # the last page ends with "Other"
    if fid == "local_body":
        out["stage"] = "body" if o.get("district") else "district"
        out["district"] = o.get("district")
    return out


def _opt_value(S: Sess, fid: str, key: str) -> dict | None:
    """The stored value for a tapped option (or typed text equal to an option)."""
    for it in _opt_all(S, fid):
        if key == it["value"] or tu.fold(key) in (tu.fold(it["ml"]), tu.fold(it["en"])):
            if fid == "local_body":
                return places.value(it["value"]) or _val(it["en"], it["ml"], it["en"])
            return _val(it["value"], it["ml"], it["en"])
    return None


def _free_value(text: str) -> dict:
    """"Other": the person's own words. With a language model the other language is translated; without one the text is kept as
    typed in both letters and flagged (raw) so the person is told."""
    t = re.sub(r"\s+", " ", text).strip(" .,")
    note, translated = make_note(t)
    v = _val(t, note["ml"], note["en"])
    if not translated:
        v["raw"] = True
    return v


def _choices_ui(f: Field) -> list[dict]:
    return [{"value": c["key"], "ml": c["ml"], "en": c["en"]} for c in f.choices]


def _lbl(f: Field, S: Sess):
    return f.label


def saved_chips(S: Sess) -> list[dict]:
    out = []
    items = [(k, S.ctx["profile"].get(k)) for k in PROFILE_FIELDS]
    case = S.ctx.get("case")
    if case:
        items += [(k, case["slots"].get(k)) for k in PLANS[case["type"]] if not k.startswith("@")]
    for k, v in items:
        if v is None or k == "@greet":
            continue
        f = FIELDS[k]
        shown = {"ml": v["ml"], "en": v["en"]}
        if f.kind in ("dob", "deadline") and isinstance(v.get("v"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v["v"]):
            d = date.fromisoformat(v["v"])           # a date is shown in numbers (the words are for speaking), like everywhere else on screen
            shown = {"ml": str(d.year) if v.get("approx") else _short(d), "en": str(d.year) if v.get("approx") else _short(d)}
        out.append({"field": k, "label": {"ml": f.label[0], "en": f.label[1]}, "value": shown,
                    "input": _input_type(f), "choices": _choices_ui(f) if f.kind == "choice" else None})
    return out


def _input_type(f: Field) -> str:
    return "choice" if f.kind == "choice" else "date" if f.kind in ("dob", "deadline") else "text"


def decorate(S: Sess, v: dict) -> dict:
    v = dict(v)
    v["saved"] = saved_chips(S)
    v["pending"] = len(S.ctx["proposals"])
    v["day"] = S.off
    v["today"] = {"iso": S.today().isoformat(), "ml": tu.ml_date(S.today()), "en": tu.en_date(S.today())}
    name = S.prof("name") or ""
    v["first_name"] = name.split()[0].strip(".") if name else ""
    v["role"] = S.prof("role")
    v["mode"] = S.mode
    v["stage"] = S.ctx["stage"]
    v["n"] = S.ctx["turns"]
    v["progress"] = _progress(S)
    v["fails"] = S.ctx.get("fails", 0)                      # failed answers in a row: the app offers help after one, more after two
    lb = S.prof("local_body")                                # for "Talk to someone": the person's own panchayat / municipality office
    v["local_body"] = {"ml": (S.ctx["profile"].get("local_body") or {}).get("ml") or lb, "en": lb} if lb else None
    d = places.district_of(lb) if lb else None                # its district, for the Akshaya centre list of that district
    v["district"] = {**d, "n": [e for e, _ in places.DISTRICTS].index(d["en"]) + 1} if d and d["en"] in dict(places.DISTRICTS) else None
    return v


def _progress(S: Sess) -> dict | None:
    """{"n": 3, "of": 6} while the questions of a case with three or more of them are asked; None otherwise."""
    case, cur = S.ctx.get("case"), S.ctx.get("cur")
    if S.ctx["stage"] not in ("ask", "confirm") or not case or S.ctx.get("detour"):
        return None
    qs = [x for x in PLANS.get(case.get("type"), []) if not x.startswith("@")]
    return {"n": qs.index(cur) + 1, "of": len(qs)} if cur in qs and len(qs) >= 3 else None


def _stage_brief(S: Sess) -> dict:
    st = S.ctx["stage"]
    lv = S.ctx.get("last_view") or {"reply": {"ml": ""}}
    if st == "ask":
        f = FIELDS[S.ctx["cur"]]
        exp = {"type": "a detail", "field": f.label[1], "optional": f.optional,
               "choices": [{"key": c["key"], "meaning": c["en"]} for c in f.choices] or None}
    elif st == "confirm":
        f = FIELDS[S.ctx["cur"]]
        exp = {"type": "yes/no to confirm the shown value, or a corrected value", "field": f.label[1], "shown": (S.ctx.get("cand") or {}).get("en")}
    elif st == "idle":
        exp = {"type": "describe a pension problem, or ask about their cases/letters"}
    else:
        exp = {"type": "yes / no / change"}
    return {"assistant_question": lv["reply"]["ml"][-300:], "expecting": exp}


def _short_letter(v: dict) -> dict:
    """A reply that only re-asks or explains while the letter stays on screen: the screen and the voice must NOT read the whole letter again."""
    if (v.get("ui") or {}).get("kind") == "letter":
        v["short"] = True
    return v


def _represent(S: Sess, prefix_ml: str, prefix_en: str) -> dict:
    """Say something, then put the same question back so the user can carry on."""
    lv = copy.deepcopy(S.ctx["last_view"])
    if (lv.get("ui") or {}).get("kind") == "letter":              # the question is "send / change / no", not the whole letter again
        return _short_letter(_v(S, f"{prefix_ml} {APPROVE_Q}".strip(), f"{prefix_en} {APPROVE_Q_EN}".strip(), None, lv["ui"]))
    base = lv.get("base") or lv["reply"]                          # the question itself, without an earlier side answer in front of it
    v = _v(S, f"{prefix_ml} {base['ml']}".strip(), f"{prefix_en} {base['en']}".strip(), None, lv["ui"])
    S.ctx["last_view"]["base"] = base
    return v


def smart_recover(S: Sess, heard: str) -> dict | None:
    """The word lists could not read this reply. Ask the LLM what the user meant (answer hidden in a sentence, a
    question, a change of topic, an indirect yes/no...) and carry it out through the normal, confirmed steps."""
    if S.recovering or not heard.strip():
        return None
    st = S.ctx["stage"]
    S.recovering = True
    try:
        u = llm.understand(heard, _stage_brief(S), memory_summary(S), S.recent)
        if not u:       # no LLM: a question about the current question still gets the built-in explanation
            if st in ("ask", "confirm", "letter_change") and _QUESTION.search(heard) and S.ctx.get("cur") in HINTS:
                return _represent(S, *HINTS[S.ctx["cur"]])
            return None
        it = u["intent"]
        n2 = {"text": "", "yn": None, "pick": None, "edit": None, "recent": S.recent}
        if it == "back" and st not in NO_BACK:
            return go_back(S)
        if it == "cancel" and st in CANCELLABLE:
            return abandon(S)
        if it == "question":
            h = HINTS.get(S.ctx.get("cur"))
            return _represent(S, *h) if h else None
        if it == "yes" and st == "letter_review":    # sending is never decided by the model's reading: it asks for a clear yes instead
            return _represent(S, "കത്ത് അയയ്ക്കാൻ 'ശരി' എന്ന് വ്യക്തമായി പറയൂ.", "To send the letter, please say 'yes' clearly.")
        if it in ("yes", "no", "change", "keep"):
            if it == "keep":
                if st == "letter_change":
                    return go_back(S)
                if st == "letter_review":
                    return letter_view(S, ("ശരി, കത്തിൽ മാറ്റമില്ല.", "Okay, no changes to the letter."))
                it = "no"
            if st == "ask":
                if FIELDS[S.ctx["cur"]].kind != "choice":
                    return None
                n2["text"] = it
            n2["yn"] = it
            return STAGE_HANDLERS[st](S, n2)
        if it == "answer" and u.get("value") and st in ("ask", "confirm", "letter_change"):
            n2["text"] = u["value"]
            return STAGE_HANDLERS[st](S, n2)
        if it in ("status", "help", "smalltalk"):
            if st == "idle":
                return run_interp(S, u)
            if it == "status":
                return _represent(S, *status_reply(S))
            if it == "help":
                return _represent(S, *HELP)
            return _represent(S, *DEFLECT_SHORT)
        if it == "new_problem" and u.get("case_type"):
            if st == "idle":
                return _confirm_class(S, u["case_type"], {}, heard)
            if u["case_type"] not in S.ctx["queue"] and (S.ctx.get("case") or {}).get("type") != u["case_type"]:
                S.ctx["queue"].append(u["case_type"])
            lab = CASE_META[u["case_type"]]
            return _represent(S, f"ശരി, '{lab[0]}' കൂടി നോക്കാം, ഇപ്പോഴത്തേത് കഴിഞ്ഞിട്ട്. ഇപ്പോൾ:",
                              f"Okay, we will look at '{lab[1]}' after this one. For now:")
        if it in ("open_letter", "mark_replied", "mark_resolved"):
            if st in ("idle", "letter_review", "letter_change", "queue_offer", "proposal"):
                return run_interp(S, u)
            return _represent(S, "ആദ്യം ഇപ്പോഴത്തേത് പൂർത്തിയാക്കാം; അല്ലെങ്കിൽ 'തുടക്കം മുതൽ' എന്ന് പറഞ്ഞ് നിർത്താം. ഇപ്പോൾ:",
                              "Let us finish this first, or say 'start over' to stop. For now:")
        return None
    finally:
        S.recovering = False


def _keep_misread(S: Sess, heard: str) -> None:
    """Opt-in "help improve the app": keep a sentence the app gave up on, scrubbed (backend/misreads.py). Off unless turned on."""
    if S.ctx.get("improve"):
        cur = S.ctx.get("cur")
        misreads.record(S.c, S.id, heard, S.ctx["stage"], cur, FIELDS[cur].kind if cur in FIELDS else None, S.lang,
                        S.ctx.get("profile") or {}, {k: f.kind for k, f in FIELDS.items()})


def _unclear(S: Sess, heard: str = "", extra: tuple | None = None, reason: str | None = None) -> dict:
    """Repeat what was heard + the standard apology; after two failures expose tap/text fallbacks."""
    if heard and reason is None and S.ctx["stage"] not in ("idle", "cards") and (q := _quick_answer(S, heard)):
        return _represent(S, *q)                                  # "what happens next?" on a yes/no screen: answer, then ask again
    if heard and reason is None:
        v = smart_recover(S, heard)
        if v is not None:
            return v
    S.ctx["fails"] += 1
    if heard and reason in (None, "", "language"):
        _keep_misread(S, heard)
    lv = copy.deepcopy(S.ctx.get("last_view") or {"ui": {"kind": "none"}})
    ml = UNCLEAR_ML
    en = UNCLEAR_EN
    if reason == "quiet":
        ml = "ശബ്ദം വളരെ കുറവാണ്. ഫോണിനോട് കുറച്ചുകൂടി അടുത്ത് വന്ന് പറയാമോ?"
        en = "I can hardly hear you. Could you come a little closer to the phone?"
    elif reason == "language":
        ml = "ഞാൻ മലയാളവും ഇംഗ്ലീഷും മാത്രമേ മനസ്സിലാക്കൂ. " + UNCLEAR_ML
        en = "I only understand Malayalam and English. " + UNCLEAR_EN
    elif reason == "error":
        ml = "ശബ്ദം എടുക്കാൻ കഴിയുന്നില്ല. ദയവായി ടൈപ്പ് ചെയ്യൂ."
        en = "I cannot pick up your voice. Please type instead."
    if heard and reason not in ("quiet", "error"):
        ml = f"ഞാൻ കേട്ടത്: '{heard}'. " + ml
        en = f"I heard: '{heard}'. " + en
    if extra:
        ml, en = extra[0] + " " + ml, extra[1] + " " + en
    ui = lv.get("ui") or {"kind": "none"}
    if S.ctx["fails"] >= 2 or reason == "error":
        ui["fallback"] = True
        if S.ctx["stage"] == "ask":
            f = FIELDS[S.ctx["cur"]]
            ui["choices"] = _choices_ui(f) if f.kind == "choice" else None
            if f.kind == "choice" and len(f.choices) > 3 and reason is None:     # spoken too: someone who cannot read the buttons
                ml += " ഇവയിൽ ഒന്ന് പറയൂ: " + ", ".join(c["ml"] for c in f.choices[:6]) + "."
                en += " Please say one of these: " + ", ".join(c["en"] for c in f.choices[:6]) + "."
        if S.ctx["stage"] in ("idle", "classify_confirm", "cards"):
            ui = {"kind": "cards", "cards": _cards(), "fallback": True}
            S.ctx["stage"] = "cards"
    if reason == "error":
        ui["force_text"] = True
    return _short_letter(_v(S, ml, en, None, ui))


def _quick_answer(S: Sess, text: str) -> tuple[str, str] | None:
    """A side question asked on a question screen. Answered the same with or without a model; the screen's question stays."""
    t = text.strip()
    if len(t.split()) > 10:
        return None
    if S.ctx["stage"] == "proposal" and (_RE_NEXT.search(t) or _RE_WHAT_IS_THIS.search(t)):
        return ("'അതെ' എന്ന് പറഞ്ഞാൽ ഞാൻ ഇപ്പോൾ കത്ത് എഴുതാം; അയയ്ക്കുന്നതിന് മുമ്പ് നിങ്ങൾ അത് കേട്ട് ഉറപ്പാക്കും. 'വേണ്ട' എന്ന് പറഞ്ഞാൽ പിന്നീടത്തേക്ക് വെക്കാം.",
                "If you say yes, I will write the letter now, and you hear it before anything is sent. Say no to leave it for later.")
    if S.ctx["stage"] in ("letter_review", "letter_change") and _RE_WHO_TO.search(t):
        L = db.row(S.c, "SELECT to_office AS office FROM letters WHERE id=?", S.ctx.get("letter_id")) if S.ctx.get("letter_id") else None
        if L and L["office"]:
            return (f"ഈ കത്ത് പോകുന്നത്: {L['office']}.", f"This letter goes to: {L['office']}.")
    if _RE_NEXT.search(t) and S.ctx.get("case") and S.ctx["stage"] in ("ask", "confirm"):    # in the middle of a case: this question is the next step
        return ("ആദ്യം കത്തിന് വേണ്ട കുറച്ച് വിവരങ്ങൾ: ഈ ചോദ്യത്തിന് മറുപടി പറഞ്ഞാൽ ഞാൻ കത്ത് എഴുതാം.",
                "First, a few details for your letter: answer this question and I will write it.")
    if _RE_NEXT.search(t):
        return next_reply(S)
    if _RE_STATUS.search(t):
        return status_reply(S)
    if _RE_WHO.search(t):
        return WHO
    if _RE_AMOUNT.search(t):
        return amount_reply()
    return None


_RE_WHAT_IS_THIS = re.compile(r"what is (this|that)|what does (this|that) mean|why\b|meaning|എന്താ(ണ്)? ഇത്|ഇത് എന്താണ്|എന്തിനാണ്", re.I)
_RE_WHO_TO = re.compile(r"who (is it|is this|does it|will it) (going |go |sent )?to|where (does|will) (it|this|the letter) go|which office|"
                        r"ആർക്കാണ്|ഏത് ഓഫീസ്|എങ്ങോട്ടാണ്", re.I)


def amount_reply() -> tuple[str, str]:
    amt, prev = policy.value("pension_amount", "amount_inr"), policy.value("pension_amount", "previous_inr")
    return (f"ക്ഷേമ പെൻഷൻ മാസം {amt} രൂപയാണ്, 2025 നവംബർ മുതൽ (മുമ്പ് {prev} രൂപ). ക്ഷേമനിധി ബോർഡ് പെൻഷനുകളിൽ തുക വ്യത്യസ്തമാകാം.",
            f"The welfare pension is {amt} rupees a month, from November 2025 (it was {prev} rupees). Welfare Fund Board pensions may differ.")


def _cards() -> list[dict]:
    return [{"value": k, "ml": v[0], "en": v[1]} for k, v in CASE_META.items()]


# ------------------------------------------------------------------ field engine
def ask_field(S: Sess, fid: str, prefix: tuple | None = None) -> dict:
    f = FIELDS[fid]
    S.ctx.update(cur=fid, fails=0, cand=None, spell=False)
    if (S.ctx.get("opt") or {}).get("fid") != fid:
        S.ctx["opt"] = {"fid": fid, "page": 0}
    case = S.ctx.get("case")
    raw = (case or {}).get("prefill", {}).pop(fid, None) if case else None
    if raw:
        val = parse_field(S, f, str(raw))
        if val and "error" not in val:
            return accept(S, fid, val, str(raw))
    ml, en = f.ask(S) if callable(f.ask) else f.ask
    if prefix:
        ml, en = prefix[0] + " " + ml, prefix[1] + " " + en
    ui = {"kind": "ask", "field": fid, "input": _input_type(f), "optional": f.optional}
    if f.kind == "choice" and len(f.choices) <= 3:
        ui["choices"] = _choices_ui(f)
    elif fid != "local_body" and (opts := options_ui(S, fid)):
        ui["options"] = opts
    if fid == "local_body":
        ui["dontknow"] = True
    return _v(S, ml, en, "ask", ui)


def accept(S: Sess, fid: str, val: dict, text: str = "") -> dict:
    """An answer that was understood. Confirm in proportion to risk: a pick from a short list (which pension, yes / no questions) is
    taken at once and said back ("Okay: Widow pension."), and stays editable on its chip and in the letter before anything is sent.
    Names, dates, numbers and free text, which go into a letter word for word, still get "is that right?". So does a choice
    heard inside a long sentence (more than 6 words), where a mixed answer ("yes, but wait...") is likelier."""
    f = FIELDS[fid]
    if f.kind != "choice" or len(text.split()) > 6:
        return confirm_candidate(S, fid, val)
    S.ctx.update(cur=fid, cand=val)
    v = commit(S)
    v["reply"]["ml"] = f"ശരി: {val['ml']}. " + v["reply"]["ml"]
    v["reply"]["en"] = f"Okay: {val['en']}. " + v["reply"]["en"]
    if S.ctx.get("last_view"):
        S.ctx["last_view"]["reply"] = v["reply"]
    return v


def confirm_candidate(S: Sess, fid: str, val: dict, prefix: tuple | None = None) -> dict:
    f = FIELDS[fid]
    S.ctx.update(cur=fid, cand=val, fails=0)
    if f.kind == "countrycode" and val.get("v"):
        ml, en = f"{f.label[0]}: പ്ലസ് {tu.spoken_ref(val['v'])}. ശരിയാണോ?", f"{f.label[1]}: plus {tu.spoken_ref(val['v'], 'en')}. Is that right?"
    elif f.kind == "phone" and val.get("v"):
        ml, en = f"{f.label[0]}: {tu.spoken_ref(val['v'])}. ശരിയാണോ?", f"{f.label[1]}: {tu.spoken_ref(val['v'], 'en')}. Is that right?"
    elif f.kind == "name":
        ml, en = f"{val['ml']}, ശരിയാണോ?", f"{val['en']}, is that right?"
    elif fid == "extra_note":
        ml, en = f"ഇത് കത്തിൽ ചേർക്കട്ടെ: '{val['ml']}'?", f"Shall I add this to the letter: '{val['en']}'?"
    else:
        ml = f"{f.label[0]}: {val['ml']}. ശരിയാണോ?"
        en = f"{f.label[1]}: {val['en']}. Is that right?"
    if prefix:
        ml, en = prefix[0] + " " + ml, prefix[1] + " " + en
    chip = {"field": fid, "label": {"ml": f.label[0], "en": f.label[1]}, "value": {"ml": val["ml"], "en": val["en"]},
            "input": _input_type(f), "choices": _choices_ui(f) if f.kind == "choice" else None}
    return _v(S, ml, en, "confirm", {"kind": "confirm", "chip": chip})


def _options_view(S: Sess, fid: str, prefix: tuple | None = None, other: bool = False) -> dict:
    """The question again, with the pick-list (or, for "Other", the typing box). local_body walks district -> local body."""
    f = FIELDS[fid]
    o = S.ctx.setdefault("opt", {"fid": fid, "page": 0})
    ml, en = f.ask(S) if callable(f.ask) else f.ask
    if fid == "local_body" and o.get("fid") == "local_body" and not other:
        d = o.get("district")
        dml = dict(DISTRICTS).get(d, d) if d else ""
        ml, en = ((f"{dml} ജില്ലയിൽ നിങ്ങളുടെ പഞ്ചായത്തോ നഗരസഭയോ ഏതാണ്?", f"Which local body in {d} district is yours?") if d else
                  ("സാരമില്ല, നമുക്ക് കണ്ടെത്താം. ഏത് ജില്ലയിലാണ് താമസിക്കുന്നത്?", "No problem, let us find it. Which district do you live in?"))
    if other:
        ml, en = "ശരി, ടൈപ്പ് ചെയ്യൂ.", "Okay, please type it."
    if prefix:
        ml, en = prefix[0] + " " + ml, prefix[1] + " " + en
    ui = {"kind": "ask", "field": fid, "input": "text", "optional": f.optional}
    if other:
        ui["other"] = True
    else:
        ui["options"] = options_ui(S, fid)
        if fid == "local_body":
            ui["options"] = options_ui(S, fid) or None
    return _v(S, ml, en, "ask", ui)


def _handle_pick(S: Sess, fid: str, pick: str) -> dict | None:
    """Taps on the pick-list. None when this is not a list action (the caller then treats it as an ordinary answer)."""
    o = S.ctx.setdefault("opt", {"fid": fid, "page": 0})
    if o.get("fid") != fid:
        o.clear(); o.update(fid=fid, page=0)
    if pick == "__more":
        o["page"] = o.get("page", 0) + 1
        return _options_view(S, fid)
    if pick == "__other":
        return _options_view(S, fid, other=True)
    if pick == "__back" and fid == "local_body":
        o.update(district=None, page=0)
        return _options_view(S, fid)
    if pick == "__dontknow" and fid == "local_body":
        o.update(district=None, page=0)
        return _options_view(S, fid)
    if fid == "local_body" and pick.startswith("d:"):
        o.update(district=pick[2:], page=0)
        return _options_view(S, fid)
    v = _opt_value(S, fid, pick)
    if v:                                  # an explicit tap needs no "is that right?" step
        S.ctx["cand"] = v
        return commit(S)
    return None


def on_ask(S: Sess, inp: dict) -> dict:
    fid = S.ctx["cur"]
    f = FIELDS[fid]
    if inp.get("pick") is not None:
        v = _handle_pick(S, fid, str(inp["pick"]))
        if v is not None:
            return v
        val = parse_field(S, f, str(inp["pick"]))
        return confirm_candidate(S, fid, val) if val and "error" not in val else _unclear(S)
    text = inp.get("text", "")
    if fid == "local_body" and text and _DONT_KNOW.search(text) and len(text.split()) <= 6:
        return _handle_pick(S, fid, "__dontknow")
    if fid == "local_body" and text and (d := places.district_in(text)):          # "I live in Thrissur district": show that district's offices
        return _handle_pick(S, fid, "d:" + d)
    if text and _QUESTION.search(text) and (q := _quick_answer(S, text)):   # "how much is the pension?" mid-question: answered, then asked again
        return _represent(S, *q)
    if text and _QUESTION.search(text) and fid in HINTS:          # a question is not an answer
        if _opt_all(S, fid):                                       # "what offices are there?" -> the list itself
            return _options_view(S, fid, HINTS[fid])
        return smart_recover(S, text) or _represent(S, *HINTS[fid])
    if f.kind in ("text", "name") and len(text.split()) >= 3 and llm.provider() and not S.recovering:
        v = smart_recover(S, text)      # a whole sentence: let the LLM pull out the answer, or notice it is something else
        if v is not None:
            return v
    if f.kind == "name" and re.search(r"spell|സ്പെല്ലിംഗ്|സ്പെല്ലിങ്|അക്ഷരം", text.lower()) and not parse_spelled(text):
        S.ctx["spell"] = True
        return _v(S, "ശരി. അക്ഷരം അക്ഷരമായി പറയൂ. ഉദാഹരണം: എം, എ, ആർ, വൈ.",
                  "Fine. Please say it letter by letter. For example: M, A, R, Y.", "ask",
                  {"kind": "ask", "field": fid, "input": "text", "optional": False})
    if tu.script_check(text) == "other":
        return _unclear(S, text, reason="language")
    val = parse_field(S, f, text, spelled=S.ctx.get("spell", False))
    if val and "error" in val:
        S.ctx["fails"] += 1
        return _unclear_msg(S, val["error"])
    if not val:
        return _unclear(S, text)
    return accept(S, fid, val, text)


def _unclear_msg(S, msg) -> dict:
    lv = copy.deepcopy(S.ctx["last_view"])
    ui = lv["ui"]
    if S.ctx["fails"] >= 2:
        ui["fallback"] = True
    return _short_letter(_v(S, msg[0], msg[1], None, ui))


_MONTH_CUE = re.compile(r"\b(from|since|in|stopped|month)\b|മുതൽ|മാസം|നിന്നു|^\S+$", re.I)


def _meant_other(S: Sess, fid: str, text: str) -> str | None:
    """On a name/text confirm, "no, it is widow pension" or "from August" answers another question of this case:
    that question is changed instead, and the name is not overwritten with "It Widow"."""
    if FIELDS[fid].kind not in ("name", "text") or not S.ctx.get("case"):
        return None
    known = set(S.ctx["case"].get("slots", {})) | set(S.ctx.get("plan") or []) | set(S.ctx.get("hist") or [])
    for other in ("pension_type", "month_stopped"):
        if other == fid or other not in known or (other == "month_stopped" and not _MONTH_CUE.search(text.strip())):
            continue
        val = parse_field(S, FIELDS[other], text)
        if val and "error" not in val:
            return other
    return None


def on_confirm(S: Sess, inp: dict) -> dict:
    fid, f = S.ctx["cur"], FIELDS[S.ctx["cur"]]
    yn = inp.get("yn")
    text = inp.get("text", "")
    if inp.get("edit") is not None:  # typed correction on the chip -> update and re-confirm
        val = parse_field(S, f, str(inp["edit"]))
        if val and "error" not in val:
            return confirm_candidate(S, fid, val, ("ശരി, മാറ്റി.", "Okay, changed."))
        return _unclear(S, str(inp["edit"]))
    if yn == "yes":
        return commit(S)
    if yn == "no" or yn == "change":
        rest = tu.strip_leading_polarity(text) if text else ""
        if rest and (hit := _meant_other(S, fid, rest)):
            return begin_edit(S, hit, rest)
        if rest:
            val = parse_field(S, f, rest)
            if val and "error" not in val:
                return confirm_candidate(S, fid, val, ("ശരി, മാറ്റി.", "Okay, changed."))
        return ask_field(S, fid, ("ശരി.", "Okay."))
    if text and _QUESTION.search(text) and (q := _quick_answer(S, text)):   # "how much is the pension?" mid-question: answered, then asked again
        return _represent(S, *q)
    if text and _QUESTION.search(text) and fid in HINTS:
        return smart_recover(S, text) or _represent(S, *HINTS[fid])
    if text:  # neither yes nor no: treat as a correction
        if tu.script_check(text) == "other":
            return _unclear(S, text, reason="language")
        if hit := _meant_other(S, fid, text):
            return begin_edit(S, hit, text)
        val = parse_field(S, f, text)
        if val and "error" not in val:
            return confirm_candidate(S, fid, val, ("ശരി, മാറ്റി.", "Okay, changed."))
    return _unclear(S, text)


def commit(S: Sess) -> dict:
    fid, val = S.ctx["cur"], S.ctx["cand"]
    f = FIELDS[fid]
    if f.scope == "profile":
        S.ctx["profile"][fid] = val
    elif f.scope == "case":
        S.ctx["case"]["slots"][fid] = val
    elif f.scope == "letter":
        return commit_letter_field(S, fid, val)
    S.ctx["cand"] = None
    if S.ctx.get("detour"):
        return end_detour(S)
    S.ctx["hist"].append(fid)
    return advance(S)


def begin_edit(S: Sess, fid: str, value: str) -> dict:
    """Tap on a saved chip: edit becomes a new unconfirmed candidate; resume afterwards."""
    f = FIELDS[fid]
    val = parse_field(S, f, value)
    if not val or "error" in val:
        return _unclear(S, value)
    if not S.ctx.get("detour"):
        S.ctx["detour"] = {"stage": S.ctx["stage"], "cur": S.ctx["cur"], "cand": S.ctx["cand"],
                           "last_view": copy.deepcopy(S.ctx["last_view"]), "plan": list(S.ctx["plan"])}
    return confirm_candidate(S, fid, val, ("ശരി, മാറ്റി.", "Okay, changed."))


def end_detour(S: Sess) -> dict:
    d = S.ctx.pop("detour")
    S.ctx.update(stage=d["stage"], cur=d["cur"], cand=d["cand"], plan=d["plan"])
    stage = d["stage"]
    if stage in ("letter_review", "letter_change"):
        rebuild_letter(S)
        return letter_view(S, ("ശരി, മാറ്റി. കത്ത് പുതുക്കിയിട്ടുണ്ട്.", "Changed. The letter is updated."))
    if stage in ("letter_offer", "same_person"):
        S.ctx["case"]["slots"]  # names/dates may have changed
        return run_mismatch(S, ("ശരി, മാറ്റി.", "Changed."))
    lv = d["last_view"]
    return _v(S, "ശരി, മാറ്റി. " + lv["reply"]["ml"], "Changed. " + lv["reply"]["en"], stage, lv["ui"])


STOPPED_INTRO = ("ചിലപ്പോൾ ഇത് സംസ്ഥാനത്താകെയുള്ള താമസമാകാം; 'പെൻഷൻ വന്നോ?' എന്ന് ചോദിച്ചാൽ നോക്കുന്ന വിധം കാണിക്കാം.",       # short: it is spoken
                 "Sometimes this is a statewide delay; ask 'Has my pension come?' and I will show you how to check.")


def advance(S: Sess) -> dict:
    plan = S.ctx["plan"]
    while plan:
        sid = plan.pop(0)
        if sid.startswith("@"):
            return ACTIONS[sid](S)
        f = FIELDS[sid]
        if f.scope == "profile" and S.ctx["profile"].get(sid):
            continue
        if sid in ("family_cc", "family_phone") and (S.ctx["profile"].get("family_ok") or {}).get("v") != "yes":
            continue                                       # nobody to keep updated: no number to ask for
        if sid == "family_phone" and not (S.ctx["profile"].get("family_cc") or {}).get("v"):
            continue                                       # no country code (skipped): no number either
        if sid == "dob_passbook" and (S.ctx["case"]["slots"].get("dob_aadhaar") or {}).get("v") is None:
            continue
        if f.scope == "case" and S.ctx["case"]["slots"].get(sid):
            continue
        if sid == "pension_type" and S.ctx["case"].get("type") == "pension_stopped" and not S.ctx["case"].get("intro"):
            S.ctx["case"]["intro"] = True                  # said once, before the first question of a stopped-pension case
            return ask_field(S, sid, STOPPED_INTRO)
        return ask_field(S, sid)
    return finish(S, ("", ""))


def _case_title(S: Sess, ctype: str, slots: dict) -> tuple[str, str]:
    ml, en = CASE_META.get(ctype) or EXTRA_META[ctype]
    pt = slots.get("pension_type")
    if ctype == "pension_stopped" and pt:
        return f"{pt['ml']} മുടങ്ങി", f"{pt['en']} stopped"
    if ctype == "complaint" and slots.get("office"):
        return f"പരാതി: {slots['office']['ml']}", f"Complaint: {slots['office']['en']}"
    if ctype == "document_due" and slots.get("document"):
        return f"രേഖ: {slots['document']['ml']}", f"Document: {slots['document']['en']}"
    return ml, en


def finish(S: Sess, statement: tuple[str, str]) -> dict:
    """End of a case: say what happens next and when; offer a queued second problem."""
    S.ctx.update(case=None, plan=[], cur=None, cand=None, fails=0, letter_id=None, tick=False, hist=[])
    ml, en = statement
    if S.ctx["queue"]:
        nxt = S.ctx["queue"].pop(0)
        S.ctx["queued_next"] = nxt
        lab = CASE_META[nxt]
        return _v(S, f"{ml} നിങ്ങൾ പറഞ്ഞ മറ്റൊരു പ്രശ്നം കൂടി ഉണ്ടല്ലോ: {lab[0]}. ഇനി അതിലേക്ക് കടക്കട്ടെ?".strip(),
                  f"{en} You also mentioned another problem: {lab[1]}. Shall we go to it now?".strip(), "queue_offer",
                  {"kind": "yesno"})
    return _v(S, ml or "ശരി.", en or "Okay.", "idle", {"kind": "idle"})


# ------------------------------------------------------------------ classification
_RE_REPLIED = re.compile(r"മറുപടി (വന്നു|കിട്ടി|ലഭിച്ചു)|they (have )?replied|replied|reply (came|arrived|received)", re.I)
_RE_RESOLVED = re.compile(r"പണം (വന്നു|കിട്ടി|എത്തി)|money (has )?(arrived|came|received)|issue (is )?(fixed|resolved)|"
                          r"പ്രശ്നം (തീർന്നു|പരിഹരിച്ചു)|\b(fixed|resolved)\b", re.I)
_RE_DELETE = re.compile(r"delete (all )?my data|erase (all )?my data|delete everything|"
                        r"(എന്റെ )?(വിവരങ്ങൾ|ഡാറ്റ)( എല്ലാം)? ?(മായ്ക്ക|ഡിലീറ്റ്|നീക്ക)|മായ്ച്ചു ?കള", re.I)


_RE_SEND_LETTER = re.compile(r"(കത്ത|letter).*(അയക്ക|അയയ്ക്ക|send)|(അയക്ക|അയയ്ക്ക|send).*(കത്ത|letter)|"
                             r"(previous|earlier|last|മുമ്പത്തെ|നേരത്തെ).*(letter|കത്ത)", re.I)


DEFLECT = ("ക്ഷമിക്കണം, അത് എനിക്ക് ചെയ്യാൻ കഴിയില്ല. ഞാൻ പെൻഷൻ കാര്യങ്ങളിൽ മാത്രമേ സഹായിക്കൂ. മറ്റ് കാര്യങ്ങൾക്ക് അടുത്തുള്ള അക്ഷയ കേന്ദ്രത്തിൽ ചോദിക്കൂ. "
           "പെൻഷൻ സംബന്ധിച്ച് എന്തെങ്കിലും പ്രശ്നമുണ്ടോ?",
           "Sorry, I cannot help with that. I only help with pension matters. For anything else, please ask at your nearest Akshaya centre. "
           "Is there a pension problem I can help with?")
DEFLECT_SHORT = ("അത് എനിക്ക് പറയാൻ കഴിയില്ല; നമുക്ക് പെൻഷൻ കാര്യം തുടരാം.", "I cannot help with that; let us carry on with your pension.")
THANKS = ("സന്തോഷം. പെൻഷൻ കാര്യത്തിൽ സഹായം വേണമെങ്കിൽ ഏത് സമയത്തും പറയൂ.", "You are welcome. Tell me any time you need help with your pension.")
_RE_GREET = re.compile(r"^\s*(നമസ്കാരം|ഹലോ|ഹായ്|hello|hi|hey|good (morning|afternoon|evening))(?=[\s.,!?]|$)", re.I)
_RE_THANKS = re.compile(r"നന്ദി|\bthanks?\b|thank you", re.I)

HELP = ("ഞാൻ ഇതിൽ സഹായിക്കും: പെൻഷൻ മുടങ്ങിയത്, മസ്റ്ററിംഗ്, വീട്ടിലെത്തുന്ന വിതരണം നിന്നത്, രേഖ സമർപ്പിക്കൽ, പെൻഷൻ വന്നോ എന്ന് നോക്കൽ, "
        "പരാതി. നിങ്ങളുടെ ആവശ്യങ്ങളുടെയും കത്തുകളുടെയും അവസ്ഥയും ചോദിക്കാം.",
        "I can help with: a stopped pension, mustering, doorstep delivery ending, a document due, checking whether the pension has come, "
        "and complaints. You can also ask how your cases and letters are going.")


def memory_summary(S: Sess) -> list[dict]:
    """What the assistant 'remembers': saved cases and letter ids/status. No transcripts are kept."""
    out = []
    for c in db.rows(S.c, "SELECT id,title_en,status FROM cases WHERE session_id=? ORDER BY id DESC LIMIT 8", S.id):
        ls = db.rows(S.c, "SELECT id,kind,status FROM letters WHERE case_id=? ORDER BY id", c["id"])
        out.append({"case_id": c["id"], "title": c["title_en"], "status": c["status"], "letters": ls})
    return out


def next_reply(S: Sess) -> tuple[str, str]:
    """The next step of each open case, the ones that need the person first, in the same words as the Cases page."""
    cases = [c for c in snapshot(S.c, S.id)["cases"] if c["status"] != "Resolved"]
    if not cases:
        return ("ഇപ്പോൾ തുറന്ന ആവശ്യങ്ങളൊന്നുമില്ല. പെൻഷനിൽ എന്ത് പ്രശ്നമാണെന്ന് പറഞ്ഞാൽ ഞാൻ തുടങ്ങാം.",
                "Nothing is open right now. Tell me what the problem with your pension is, and I will start.")
    cases.sort(key=lambda c: not c["next"]["needs_you"])
    ml = [f"{c['title_ml']}: {c['next']['ml']}" for c in cases[:3]]
    en = [f"{c['title_en']}: {c['next']['en']}" for c in cases[:3]]
    return " ".join(ml), " ".join(en)


def status_reply(S: Sess, case_id: int | None = None) -> tuple[str, str]:
    cs = db.rows(S.c, "SELECT * FROM cases WHERE session_id=? ORDER BY id DESC", S.id)
    if case_id:
        cs = [c for c in cs if c["id"] == case_id] or cs
    if not cs:
        return ("ഇതുവരെ ആവശ്യങ്ങളൊന്നുമില്ല. പ്രശ്നം പറഞ്ഞാൽ ഞാൻ തുടങ്ങാം.", "There are no cases yet. Tell me the problem and I will start.")
    ml, en = [], []
    for c in cs[:4]:
        ls = db.rows(S.c, "SELECT kind,status,reference FROM letters WHERE case_id=? AND status!='cancelled' ORDER BY id DESC", c["id"])
        extra_ml = extra_en = ""
        if ls and ls[0]["status"] != "sent":
            extra_ml, extra_en = " ഒരു കത്ത് ഡ്രാഫ്റ്റ് ആണ്, അയച്ചിട്ടില്ല.", " A letter is still a draft and not sent."
        elif ls:
            extra_ml, extra_en = f" കത്ത് അയച്ചു, റഫറൻസ് {tu.spoken_ref(ls[0]['reference'])}.", f" The letter was sent, reference {tu.spoken_ref(ls[0]['reference'], 'en')}."
        ml.append(f"{c['title_ml']}: {STATUS_ML[c['status']]}.{extra_ml}")
        en.append(f"{c['title_en']}: {c['status']}.{extra_en}")
    return " ".join(ml), " ".join(en)


def run_interp(S: Sess, act: dict) -> dict | None:
    """Carry out what the LLM understood, with ids checked against the user's own data. Anything that sends or
    changes something still goes through the normal confirm steps."""
    mem = memory_summary(S)
    case_ids = {m["case_id"] for m in mem}
    letter_ids = {l["id"] for m in mem for l in m["letters"]}
    a = act["action"]
    unsent = db.row(S.c, "SELECT id FROM letters WHERE session_id=? AND status!='sent' ORDER BY id DESC LIMIT 1", S.id)
    if a in ("open_letter", "continue"):
        lid = act.get("letter_id") if act.get("letter_id") in letter_ids else (unsent or {}).get("id")
        if lid:
            return open_letter(S, lid)
        return finish(S, status_reply(S))
    if a == "status":
        return finish(S, status_reply(S, act.get("case_id") if act.get("case_id") in case_ids else None))
    if a in ("mark_replied", "mark_resolved"):
        cs = _open_cases(S)
        pick = next((c for c in cs if c["id"] == act.get("case_id")), cs[0] if len(cs) == 1 else None)
        kind = "replied" if a == "mark_replied" else "resolved"
        if pick:
            return _confirm_case_event(S, pick, kind)
        return case_event_intent(S, kind)
    if a == "help":
        return finish(S, HELP)
    if a == "smalltalk":                       # chit-chat: never the LLM's own words (it must not pretend to be a person)
        return finish(S, DEFLECT)
    return None


_RE_CANCEL = re.compile(r"start over|start again|cancel (this|everything|it all)|forget it|never ?mind|"
                        r"നിർത്തൂ|നിർത്ത്|ഒന്നും വേണ്ട|ആദ്യം മുതൽ|ഒഴിവാക്കൂ", re.I)
CANCELLABLE = ("ask", "confirm", "letter_offer", "same_person", "letter_review", "letter_change", "classify_confirm", "cards",
               "check_steps", "check_result", "check_to_case", "queue_offer", "proposal", "case_pick", "case_confirm", "guide_steps")


def abandon(S: Sess) -> dict:
    kept = S.ctx["stage"] in ("letter_review", "letter_change") and S.ctx.get("letter_id")
    S.ctx.update(case=None, plan=[], cur=None, cand=None, fails=0, letter_id=None, tick=False, hist=[], detour=None)
    ml = "ശരി, നിർത്തി." + (" കത്ത് ഡ്രാഫ്റ്റായി സൂക്ഷിച്ചിട്ടുണ്ട്; പിന്നീട് 'എന്റെ കത്ത് അയയ്ക്കണം' എന്ന് പറയാം." if kept else "") + " ഇനി എന്താണ് വേണ്ടത്?"
    en = "Okay, stopped." + (" The letter is kept as a draft; later say 'send my letter'." if kept else "") + " What would you like to do now?"
    return _v(S, ml, en, "idle", {"kind": "idle"})


# Plain-rule versions of "how is my case going?" and "help", so they work with no AI key too.
_RE_STATUS = re.compile(r"\bstatus\b|how('s| is| are) (my|the) [\w ]{0,30}(going|doing|progress)|any (update|news|reply|progress)|what happened (to|with) my|"
                        r"where is my (letter|case|complaint|application)|എന്തായി|എന്തായി|അവസ്ഥ എന്ത|പുരോഗതി|\benthayi\b|\bennayi\b", re.I)
_RE_WHO = re.compile(r"who (made|built|created|designed) (you|this)|who are you|what are you|are you (chat ?gpt|a bot|a robot|a human|human|an? ai|real)|"
                     r"നിങ്ങൾ ആരാണ്|ആരാണ് നിങ്ങൾ|നീ ആരാ|നിങ്ങൾ ആരാ|ആരാ നിങ്ങൾ", re.I)
_RE_AMOUNT = re.compile(r"how much (is|will|do|does)\b.{0,20}pension|pension amount|amount of (the |my )?pension|how much money|"
                        r"പെൻഷൻ തുക|എത്ര രൂപ|എത്രയാണ് പെൻഷൻ|പെൻഷൻ എത്ര|\bethra roopa", re.I)
WHO = ("ഞാൻ പെൻഷൻ സഹായി, ക്ഷേമ പെൻഷൻ പ്രശ്നങ്ങളിൽ സഹായിക്കുന്ന ഒരു മാതൃകാ സഹായി. നിങ്ങൾ പറയുന്നത് മനസ്സിലാക്കാൻ ഒരു AI മോഡൽ സഹായിക്കുന്നു; "
       "നിയമങ്ങളും കത്തുകളും ഉറവിടമുള്ള ഒരു നിശ്ചിത നിയമ ഫയലിൽ നിന്നാണ്. പെൻഷനിൽ എന്താണ് പ്രശ്നം?",
       "I am Pension Sahayi, a prototype assistant for welfare pension problems. An AI model helps me understand what you say; "
       "the rules and letters come from a fixed, sourced rules file. What is the problem with your pension?")
_RE_NEXT = re.compile(r"what (should|do|can|shall|must) i do( now| next)|what('s| is)? next|^\s*what now|next steps?\b|what happens next|what do i do now|"
                      r"ഇനി എന്ത്|ഇനി എന്താ|ഇനിയെന്ത്|\bini (enthu|entha|enth)\b", re.I)
_RE_SHOW_LETTER = re.compile(r"\b(show|open|read|see)\b.{0,12}\b(letter|draft)\b|കത്ത് (കാണിക്കൂ|കാണണം|വായിക്കൂ|തുറക്കൂ)|ഡ്രാഫ്റ്റ് (കാണിക്കൂ|നോക്കൂ)", re.I)
_RE_HELP = re.compile(r"^\s*(help( me)?|what can you do|what do you do|how does this work|how do i use this|സഹായം|ഹെൽപ്പ്|ഹെൽപ്|എന്തെല്ലാം ചെയ്യാൻ കഴിയും|എന്ത് ചെയ്യാൻ പറ്റും)\s*[?.!]*\s*$", re.I)
REDIRECT = ("ക്ഷമിക്കണം, അത് എനിക്ക് മനസ്സിലായില്ല. ഞാൻ പെൻഷൻ കാര്യങ്ങളിൽ മാത്രമേ സഹായിക്കൂ. എന്താണ് സംഭവിച്ചതെന്ന് പറയൂ, അല്ലെങ്കിൽ താഴെയുള്ള ഒരു ബട്ടണിൽ തൊടൂ.",
            "Sorry, I did not understand that. I can only help with pension matters. Tell me what happened, or tap one of the buttons below.")


def on_idle(S: Sess, inp: dict) -> dict:
    text = inp.get("text", "")
    if inp.get("pick") in CASE_META:                   # the person tapped one of the six situation cards instead of speaking
        return start_case(S, inp["pick"], {}, "")
    if not text:
        return _unclear(S)
    if _RE_GREET.search(text) and len(text.split()) <= 3:
        return _v(S, GREETING, GREETING_EN, "idle", {"kind": "idle"})
    if _RE_THANKS.search(text) and len(text.split()) <= 4:
        return finish(S, THANKS)
    if _RE_HELP.search(text):
        return finish(S, HELP)
    if _RE_WHO.search(text) and len(text.split()) <= 8:          # asked often, and answered at once, with or without a model
        return finish(S, WHO)
    if _RE_AMOUNT.search(text) and len(text.split()) <= 10:
        return finish(S, amount_reply())
    if _RE_SHOW_LETTER.search(text) and not _RE_SEND_LETTER.search(text):
        L = db.row(S.c, "SELECT * FROM letters WHERE session_id=? AND status NOT IN ('sent','cancelled') ORDER BY id DESC LIMIT 1", S.id)
        if L:
            return open_letter(S, L["id"])                 # "show me the letter": the draft that is waiting
        if db.row(S.c, "SELECT id FROM letters WHERE session_id=? AND status='sent' LIMIT 1", S.id):
            return finish(S, ("എല്ലാ കത്തുകളും അയച്ചുകഴിഞ്ഞു. 'ആവശ്യങ്ങൾ' പേജിൽ ഓരോ കത്തും വീണ്ടും വായിക്കാം.",
                              "All your letters are sent. You can read each one again on the Cases page."))
    if _RE_NEXT.search(text) and len(text.split()) <= 9:
        return finish(S, next_reply(S))                    # "what should I do next?": what each open case needs, most urgent first
    if _RE_STATUS.search(text) and not _RE_SEND_LETTER.search(text):
        return finish(S, status_reply(S))                  # "how is my complaint going?" is a question about a case, not a new complaint
    if _RE_SEND_LETTER.search(text):
        L = db.row(S.c, "SELECT * FROM letters WHERE session_id=? AND status!='sent' ORDER BY id DESC LIMIT 1", S.id)
        if L:
            return open_letter(S, L["id"])
        sent = db.row(S.c, "SELECT reference FROM letters WHERE session_id=? AND status='sent' ORDER BY id DESC LIMIT 1", S.id)
        if sent:
            return finish(S, (f"ആ കത്ത് ഇതിനകം അയച്ചു. റഫറൻസ് നമ്പർ: {tu.spoken_ref(sent['reference'])}.",
                              f"That letter was already sent. Reference number: {tu.spoken_ref(sent['reference'], 'en')}."))
        return finish(S, ("അയയ്ക്കാൻ ഡ്രാഫ്റ്റ് കത്തുകളൊന്നുമില്ല. പുതിയ കത്തിന് പ്രശ്നം പറയൂ.",
                          "There is no draft letter to send. Tell me the problem to write a new one."))
    if tu.script_check(text) == "other":
        return _unclear(S, text, reason="language")
    if _RE_RESOLVED.search(text):
        return case_event_intent(S, "resolved")
    if _RE_REPLIED.search(text):
        return case_event_intent(S, "replied")
    res = llm.classify(text)
    ctype, conf = res["case_type"], res["confidence"]
    if ctype == "unsupported":                      # not a new problem: maybe a question about earlier cases/letters
        act = llm.interpret(text, memory_summary(S), inp.get("recent") or [])
        v = run_interp(S, act) if act else None
        if v:
            return v
    if ctype == "unsupported" and conf >= 0.75 and not res["unclear"]:
        return finish(S, DEFLECT)
    if ctype == "unsupported":
        v = smart_recover(S, text)
        if v is not None:
            return v
        if len(text.split()) >= 3:                        # a whole sentence about something else: say what the app is for, don't ask to repeat it
            _keep_misread(S, text)
            return finish(S, REDIRECT)
        return _unclear(S, text, reason="")
    if conf >= 0.75 and not res["unclear"]:
        return start_case(S, ctype, res["slots"], text)
    return _confirm_class(S, ctype, res["slots"], text)


def _confirm_class(S: Sess, ctype: str, slots: dict, heard: str) -> dict:
    S.ctx["pending_class"] = {"type": ctype, "slots": slots, "heard": heard}
    lab = CASE_META[ctype]
    chip = {"field": "case_type", "label": {"ml": "വിഷയം", "en": "Topic"}, "value": {"ml": lab[0], "en": lab[1]},
            "input": "choice", "choices": _cards()}
    return _v(S, f"ഇത് {lab[0]} സംബന്ധിച്ചാണോ?", f"Is this about: {lab[1]}?", "classify_confirm",
              {"kind": "confirm", "chip": chip})


def on_classify_confirm(S: Sess, inp: dict) -> dict:
    pc = S.ctx.get("pending_class") or {}
    if inp.get("pick") in CASE_META:
        return start_case(S, inp["pick"], pc.get("slots", {}), pc.get("heard", ""))
    yn = inp.get("yn")
    if yn == "yes":
        return start_case(S, pc["type"], pc.get("slots", {}), pc.get("heard", ""))
    if yn in ("no", "change"):
        return _v(S, "ക്ഷമിക്കണം. ഇതിൽ ഏതാണ് നിങ്ങളുടെ പ്രശ്നം? ഒന്നിൽ തൊടൂ.",
                  "Sorry. Which of these is your problem? Please tap one.", "cards", {"kind": "cards", "cards": _cards()})
    return on_idle(S, inp) if inp.get("text") else _unclear(S)


def on_cards(S: Sess, inp: dict) -> dict:
    if inp.get("pick") in CASE_META:
        pc = S.ctx.get("pending_class") or {}
        return start_case(S, inp["pick"], pc.get("slots", {}) if pc.get("type") == inp["pick"] else {}, "")
    if inp.get("text"):
        return on_idle(S, inp)
    return _unclear(S)


def start_case(S: Sess, ctype: str, slots: dict, heard: str = "") -> dict:
    pre: dict = {}
    for k, v in (slots or {}).items():
        if k in FIELDS and isinstance(v, str) and v.strip():
            if FIELDS[k].kind == "choice":
                # a pick from a list (which pension...) is taken without "is that right?", so the model's guess counts only if the
                # person's own words name it: "my pension stopped" must not become "Welfare pension" and send the letter to the wrong office
                own = parse_field(S, FIELDS[k], heard) if heard else None
                if not own or "error" in own:
                    continue
                v = heard
            pre[k] = v
    if heard and ctype == "pension_stopped":
        pre.setdefault("pension_type", heard)
        pre.setdefault("month_stopped", heard)
    queued = (slots or {}).get("_queued") or []
    if heard and not queued:
        second = [k for k, p in llm._KW.items() if k != ctype and not (ctype == "doorstep_ended" and k == "pension_stopped")      # "home delivery stopped" is not a second problem
                  and sum(1 for x in p if re.search(x, heard.lower())) > 0]
        queued = second[:1] if ctype in CASE_META and second and llm.rule_classify(heard)["case_type"] == ctype else []
    for q in queued:
        if q in CASE_META and q != ctype and q not in S.ctx["queue"]:
            S.ctx["queue"].append(q)
    # keep only parseable prefill values (they are still confirmed one by one)
    S.ctx["case"] = {"type": ctype, "slots": {}, "prefill": pre, "flags": [], "case_id": None}
    S.ctx["hist"] = []
    S.ctx["plan"] = list(PLANS[ctype])
    S.ctx.pop("pending_class", None)
    return advance(S)


# ------------------------------------------------------------------ consent / delete
def on_consent(S: Sess, inp: dict) -> dict:
    yn = inp.get("yn")
    if yn == "yes":
        S.consent = json.dumps({"given": True, "at": S.today().isoformat(), "how": inp.get("how", "voice"),
                                "wording": "spoken or tapped yes to the saved-data notice"})
        S.ctx["plan"] = list(ONBOARD)
        if inp.get("who") and not S.ctx["profile"].get("role"):           # already answered on the home screen: not asked again
            c = next(c for c in FIELDS["role"].choices if c["key"] == inp["who"])
            S.ctx["profile"]["role"] = _val(c["key"], c["ml"], c["en"])
        return advance(S)
    if yn in ("no", "change"):
        return _v(S, "ശരി, ഒന്നും സൂക്ഷിക്കില്ല. സമ്മതമാണെങ്കിൽ എപ്പോൾ വേണമെങ്കിലും വീണ്ടും വരൂ.",
                  "Okay, nothing will be saved. Come back whenever you agree.", "declined",
                  {"kind": "buttons", "buttons": [{"value": "again", "ml": "ഒന്നുകൂടി കേൾക്കട്ടെ", "en": "Hear the notice again"}]})
    return _unclear(S, inp.get("text", ""))


def on_declined(S: Sess, inp: dict) -> dict:
    return _v(S, CONSENT_ML, CONSENT_EN, "consent", {"kind": "yesno"})


def ask_delete(S: Sess) -> dict:
    S.ctx["after_delete"] = {"stage": S.ctx["stage"], "view": copy.deepcopy(S.ctx["last_view"])}
    return _v(S, "ഇത് ചെയ്താൽ നിങ്ങളുടെ എല്ലാ വിവരങ്ങളും കത്തുകളും ഓർമ്മപ്പെടുത്തലുകളും എന്നെന്നേക്കുമായി മായും. മായ്ക്കട്ടെ?",
              "This will erase all your details, letters and reminders for good. Shall I erase everything?", "delete_confirm",
              {"kind": "yesno"})


def on_delete_confirm(S: Sess, inp: dict) -> dict:
    yn = inp.get("yn")
    if yn == "yes":
        db.erase_session(S.c, S.id)
        return {"stage": "deleted", "deleted": True, "ui": {"kind": "none"},
                "reply": {"ml": "എല്ലാ വിവരങ്ങളും മായ്ച്ചു. ഇനി ഒന്നും സൂക്ഷിച്ചിട്ടില്ല. നന്ദി.",
                          "en": "Everything has been erased. Nothing is kept. Thank you."}}
    if yn in ("no", "change"):
        prev = S.ctx.pop("after_delete", None)
        if prev:
            lv = prev["view"]
            return _v(S, "ശരി, ഒന്നും മായ്ക്കുന്നില്ല. " + lv["reply"]["ml"], "Okay, nothing is erased. " + lv["reply"]["en"],
                      prev["stage"], lv["ui"])
    return _unclear(S, inp.get("text", ""))


# ------------------------------------------------------------------ cases, reminders, family feed
def _ensure_case(S: Sess, status: str) -> int:
    case = S.ctx["case"]
    slots = dict(case["slots"])
    slots["_flags"] = case.get("flags", [])
    title = _case_title(S, case["type"], case["slots"])
    if case.get("case_id"):
        db.update(S.c, "cases", case["case_id"], slots=json.dumps(slots), title_ml=title[0], title_en=title[1])
        return case["case_id"]
    cid = db.insert(S.c, "cases", session_id=S.id, type=case["type"], status=status, slots=json.dumps(slots),
                    title_ml=title[0], title_en=title[1], created_day=S.off)
    case["case_id"] = cid
    _event(S, cid, status, "ആവശ്യം തുടങ്ങി", "Case started")
    return cid


def _event(S: Sess, cid: int, status: str, ml: str, en: str):
    db.insert(S.c, "case_events", case_id=cid, day=S.off, status=status, note_ml=ml, note_en=en)


def _set_status(S: Sess, cid: int, status: str, ml: str, en: str):
    db.update(S.c, "cases", cid, status=status)
    _event(S, cid, status, ml, en)


def _feed(S: Sess, kind: str, ml: str, en: str, letter_id: int | None = None):
    if S.family:
        db.insert(S.c, "feed", session_id=S.id, day=S.off, kind=kind, text_ml=ml, text_en=en, letter_id=letter_id)
        telegram.queue(S.c, S.id, kind, ml, en, letter_id)          # the same line, for real, to any linked Telegram chat


def _reminder(S: Sess, cid: int, due_day: int, ml: str, en: str):
    db.insert(S.c, "reminders", session_id=S.id, case_id=cid, due_day=due_day, text_ml=ml, text_en=en)


def _w(S: Sess, d: date) -> tuple[str, str]:
    return tu.ml_date(d), tu.en_date(d)


# ------------------------------------------------------------------ type 1: mismatch
def _iso(slot):
    return date.fromisoformat(slot["v"]) if slot and slot.get("v") else None


def run_mismatch(S: Sess, prefix: tuple | None = None) -> dict:
    sl = S.ctx["case"]["slots"]
    approx = bool((sl.get("dob_aadhaar") or {}).get("approx") or (sl.get("dob_passbook") or {}).get("approx"))
    flags = mismatch.check(sl["aadhaar_name"]["v"], sl["passbook_name"]["v"], _iso(sl.get("dob_aadhaar")),
                           _iso(sl.get("dob_passbook")), year_only=approx)
    S.ctx["case"]["flags"] = [asdict(f) for f in flags]
    return mismatch_view(S, prefix)


def _office_short(S: Sess) -> tuple[str, str]:
    sl = S.ctx["case"]["slots"]
    if (sl.get("pension_type") or {}).get("v") == "fisheries":
        return "ഫിഷറീസ് ബോർഡ് ജില്ലാ ഓഫീസിന്", "the Fisheries Board district office"
    lb = S.prof("local_body") or "തദ്ദേശ സ്ഥാപനം"
    return f"{lb} സെക്രട്ടറിക്ക്", f"the Secretary of {lb}"


def _fix_steps(S: Sess) -> tuple[str, str]:
    """How a name that differs between Aadhaar and the records is really put right: Aadhaar first, then the bank; for fisheries, in person at the Fisheries office."""
    if (S.ctx["case"]["slots"].get("pension_type") or {}).get("v") == "fisheries":
        return ("തിരുത്തിയ ആധാർ കാർഡും പെൻഷൻ പാസ്ബുക്കുമായി അടുത്തുള്ള ഫിഷറീസ് ഡിപ്പാർട്ട്മെന്റ് ഓഫീസിൽ നേരിട്ട് പോകൂ. "
                "പെൻഷൻ നൽകുന്നത് ഫിഷറീസ് ബോർഡാണ്; അത് വീണ്ടും തുടങ്ങാൻ ആവശ്യപ്പെടുന്നതാണ് ഈ കത്ത്.",
                "Take the corrected Aadhaar card and the pension passbook to the nearest Fisheries Department office in person. "
                "The letter goes to the Fisheries Board, which pays the pension, asking it to restart.")
    return ("ആദ്യം ആധാർ എൻറോൾമെന്റ്/അപ്ഡേറ്റ് കേന്ദ്രത്തിൽ ആധാർ തിരുത്തണം, അതിനുശേഷം ബാങ്ക് രേഖയും.",
            "First correct the Aadhaar at an enrolment or update centre, then the bank record.")


def mismatch_view(S: Sess, prefix: tuple | None = None) -> dict:
    flags = S.ctx["case"]["flags"]
    o = _office_short(S)
    if flags and flags[0]["ask_same_person"]:
        f = flags[0]
        ml, en = f"{f['ml']} ഇത് ഒരേ ആളുടെ പേരാണോ?", f"{f['en']} Is this the same person?"
        stage = "same_person"
    elif flags:
        f = flags[0]
        how = _fix_steps(S)
        more_ml = "".join(f" കൂടാതെ: {g['ml']}" for g in flags[1:] if not g["ask_same_person"])
        more_en = "".join(f" Also: {g['en']}" for g in flags[1:] if not g["ask_same_person"])
        ml = f"{f['ml']}{more_ml} {f['fix_ml']} {how[0]} {o[0]} കത്തെഴുതട്ടെ?"
        en = f"{f['en']}{more_en} {f['fix_en']} {how[1]} Shall I write to {o[1]}?"
        stage = "letter_offer"
    else:
        ml = f"രണ്ട് രേഖയിലെയും പേരുകൾ ഒത്തുപോകുന്നു, അതിനാൽ വേറെ കാരണമുണ്ടാകാം. {o[0]} കത്തെഴുതി കാരണം ചോദിക്കട്ടെ?"
        en = f"The names on both records match, so there may be another reason. Shall I write to {o[1]} to ask?"
        stage = "letter_offer"
    if prefix:
        ml, en = prefix[0] + " " + ml, prefix[1] + " " + en
    return _v(S, ml, en, stage, {"kind": "yesno"})


def on_same_person(S: Sess, inp: dict) -> dict:
    yn = inp.get("yn")
    if yn == "yes":
        S.ctx["case"]["flags"][0]["ask_same_person"] = False
        return mismatch_view(S)
    if yn in ("no", "change"):
        return finish(S, ("അങ്ങനെയെങ്കിൽ ഈ പെൻഷൻ രേഖ മറ്റൊരാളുടെ പേരിലായിരിക്കാം. ഇത് അക്ഷയ കേന്ദ്രത്തിലോ പെൻഷൻ ഓഫീസിലോ "
                          "നേരിട്ട് കാണിക്കൂ. ഞാൻ കത്ത് എഴുതുന്നില്ല.",
                          "Then this pension record may belong to someone else. Please show it at the Akshaya centre or pension "
                          "office. I will not write a letter."))
    return _unclear(S, inp.get("text", ""))


def on_letter_offer(S: Sess, inp: dict) -> dict:
    yn = inp.get("yn")
    if yn == "yes":
        return create_letter(S, "initial")
    if yn in ("no", "change"):
        return finish(S, ("ശരി, കത്ത് എഴുതുന്നില്ല. ആവശ്യമെങ്കിൽ ഏത് സമയത്തും 'പെൻഷൻ മുടങ്ങി' എന്ന് പറഞ്ഞ് വീണ്ടും തുടങ്ങാം.",
                          "Okay, I will not write a letter. You can start again at any time by telling me the pension has stopped."))
    return _unclear(S, inp.get("text", ""))


# ------------------------------------------------------------------ letters
def _flags_for(S: Sess) -> list[dict]:
    return [f for f in S.ctx["case"].get("flags", []) if not f.get("ask_same_person")] if S.ctx.get("case") else []


def _original_info(S: Sess, cid: int) -> dict | None:
    r = db.row(S.c, "SELECT * FROM letters WHERE case_id=? AND kind='initial' AND status='sent' ORDER BY id LIMIT 1", cid)
    if not r:
        return None
    return {"date": tu.num_date(S.day_date(r["sent_day"] or 0)), "reference": r["reference"]}


def create_letter(S: Sess, kind: str, case_id: int | None = None, route: str = "delay") -> dict:
    if case_id:  # follow-up / appeal on an existing case
        c = db.row(S.c, "SELECT * FROM cases WHERE id=?", case_id)
        slots = json.loads(c["slots"])
        flags = slots.pop("_flags", [])
        S.ctx["case"] = {"type": c["type"], "slots": slots, "prefill": {}, "flags": flags, "case_id": case_id}
        ctype = c["type"]
    else:
        ctype = S.ctx["case"]["type"]
        case_id = _ensure_case(S, "Drafted")
        slots, flags = S.ctx["case"]["slots"], _flags_for(S)
    original = _original_info(S, case_id) if kind != "initial" else None
    level = 0
    if kind != "appeal":
        route = "delay"
    if kind == "appeal" and route == "delay":                # first appeal, second appeal, revision petition
        level = (db.row(S.c, "SELECT level FROM cases WHERE id=?", case_id)["level"] or 0) + 1
    flags_ok = [f for f in flags if not f.get("ask_same_person")]
    to, body = letters.build(ctype, kind, slots, flags_ok, S.profile_flat(), S.today(), original, level=max(level, 1), route=route)
    body_en = letters.build_en(ctype, kind, slots, flags_ok, S.profile_flat(), S.today(), original, level=max(level, 1), route=route)
    lid = db.insert(S.c, "letters", case_id=case_id, session_id=S.id, kind=kind, body=body, body_en=body_en, to_office=to,
                    status="drafted", created_day=S.off, level=level, route=route)
    S.ctx.update(letter_id=lid, tick=False)
    db.update(S.c, "cases", case_id, office=to)
    kind_ml = {"initial": "കത്ത്", "followup": "ഓർമ്മപ്പെടുത്തൽ കത്ത്", "appeal": "അപ്പീൽ കത്ത്"}[kind]
    _feed(S, "draft", f"{S.prof('name')}-ന്റെ {kind_ml} ഡ്രാഫ്റ്റ് തയ്യാറായി. പെൻഷൻകാരന്റെ അനുമതിക്കായി കാത്തിരിക്കുന്നു.",
          f"Draft {kind} letter for {S.prof('name')} is ready. Waiting for the pensioner's yes.", lid)
    return letter_view(S, None)


def make_note(text: str) -> tuple[dict, bool]:
    """A free-text addition for the letter, as {"ml","en"}. With a language model set, the other language is translated;
    without one the line is kept exactly as typed in both letters (translated=False so the person is told)."""
    text = text.strip()
    topics = edits.add_topics(text)           # "mention the birth date difference": worded properly in both languages, no model needed
    if topics:
        return topics, True
    has_ml = bool(re.search(r"[\u0d00-\u0d7f]", text))
    src, dst = ("ml", "en") if has_ml else ("en", "ml")
    other = llm.translate(text, dst)
    note = {src: text, dst: other or text}
    return note, bool(other)


def _note_load(raw):
    """extra_note is stored as JSON {"ml","en"}; older rows hold plain text."""
    if not raw:
        return ""
    try:
        d = json.loads(raw)
        if isinstance(d, dict):
            return d
    except (TypeError, ValueError):
        pass
    return raw


def rebuild_letter(S: Sess):
    lid = S.ctx["letter_id"]
    L = db.row(S.c, "SELECT * FROM letters WHERE id=?", lid)
    ctype = S.ctx["case"]["type"]
    cid = L["case_id"]
    S.ctx["case"]["case_id"] = cid
    _ensure_case(S, "Drafted")
    original = _original_info(S, cid) if L["kind"] != "initial" else None
    note = _note_load(L["extra_note"])
    lvl, route = max(L["level"] or 0, 1), L.get("route") or "delay"
    to, body = letters.build(ctype, L["kind"], S.ctx["case"]["slots"], _flags_for(S), S.profile_flat(), S.today(), original, note, level=lvl, route=route)
    body_en = letters.build_en(ctype, L["kind"], S.ctx["case"]["slots"], _flags_for(S), S.profile_flat(), S.today(), original, note, level=lvl, route=route)
    db.update(S.c, "letters", lid, body=body, body_en=body_en, to_office=to)


def letter_view(S: Sess, prefix: tuple | None = None) -> dict:
    L = db.row(S.c, "SELECT * FROM letters WHERE id=?", S.ctx["letter_id"])
    ml = letters.spoken(L["body"]) + "\n\n" + APPROVE_Q   # read aloud with dates in words; the shown letter keeps numerals
    if L.get("body_en"):      # English mode: say what the Malayalam letter says, so someone who cannot read Malayalam can decide
        en = ("Here is what the letter says, in English. The letter that will actually be sent is written in Malayalam.\n\n"
              + letters.spoken_en(L["body_en"]) + "\n\n" + APPROVE_Q_EN)
    else:
        en = "Here is the letter (it is written in Malayalam). " + APPROVE_Q_EN
    if prefix:
        ml, en = prefix[0] + "\n" + ml, prefix[1] + "\n" + en
    needs_tick = S.prof("role") == "caregiver"
    # A line-by-line reading plan, so the screen can light up the line being read (and "read again / slowly" works per line).
    # lines[i] is the spoken form of line i of the shown letter ("" for blank lines).
    notice_ml, notice_en = (prefix[0] + " ", prefix[1] + " ") if prefix else ("", "")
    read = {"ml": {"intro": notice_ml.strip(), "lines": [letters.spoken(x) if x.strip() else "" for x in L["body"].split("\n")], "outro": APPROVE_Q},
            "en": {"intro": (notice_en + "Here is what the letter says, in English. The letter that will actually be sent is written in Malayalam.").strip(),
                   "lines": [letters.spoken_en(x) if x.strip() else "" for x in (L.get("body_en") or "").split("\n")] if L.get("body_en") else [],
                   "outro": APPROVE_Q_EN}}
    ui = {"kind": "letter", "letter": {"id": L["id"], "body": L["body"], "body_en": L.get("body_en"), "to": L["to_office"], "kind": L["kind"],
                                        "status": L["status"], "flag_note": L["flag_note"], "read": read, "level": L.get("level") or 0,
                                        "route": L.get("route") or "delay"},
          "needs_tick": needs_tick, "ticked": S.ctx["tick"]}
    return _v(S, ml, en, "letter_review", ui, **({"notice": {"ml": prefix[0], "en": prefix[1]}} if prefix else {}))


_RE_ADD = re.compile(r"\s*(?:please |pls |also |and )*(?:add|mention|include|put in|write(?: down)?|say)(?: in the letter| to the letter)?"
                     r"(?: that| this:?)?(?: also)?\s+", re.I)
_RE_AA = re.compile(r"\s*(?:h?aa+|ആ+|ഹാ+)\s*[.!]?\s*")
_RE_WAIT = re.compile(r"wait|hold on|one (sec|second|minute)|just a (sec|second|minute)|നിൽക്കൂ|ഒരു മിനിറ്റ്|ഒന്ന് നിൽക്കൂ|nilkku")
_RE_LATER = re.compile(r"later|(maybe )?later|not yet|send (it )?later|afterwards|പിന്നെ|പിന്നീട്|പിന്നെ മതി|പിന്നീട് മതി|കുറച്ച് കഴിഞ്ഞ്|pinne|pinneed|pinne mathi")


def on_letter_review(S: Sess, inp: dict) -> dict:
    txt0 = (inp.get("text") or "").strip()
    if (m := _RE_ADD.match(txt0)) and len(txt0[m.end():].split()) >= 2:     # "add that I am 78 and cannot walk": an edit, not a "no"
        change_prompt(S)                                                 # (the "not" in "cannot" must not throw the letter away)
        return on_letter_change(S, {"text": txt0[m.end():].strip(" ,.:")})
    if txt0 and _RE_AA.fullmatch(txt0.lower()):                          # a bare "aa" may be a hesitation: never sends a letter alone
        return _represent(S, "", "")
    yn = inp.get("yn")
    if yn == "yes":
        if S.prof("role") == "caregiver" and not S.ctx["tick"]:
            lv = letter_view(S, ("അയയ്ക്കുന്നതിന് മുമ്പ് 'പെൻഷൻകാരൻ സമ്മതിക്കുന്നു' എന്ന ബോക്സിൽ ടിക്ക് ചെയ്യൂ.",
                                 "Before sending, please tick 'The pensioner agrees'."))
            lv["reply"]["ml"] = "അയയ്ക്കുന്നതിന് മുമ്പ് 'പെൻഷൻകാരൻ സമ്മതിക്കുന്നു' എന്ന ബോക്സിൽ ടിക്ക് ചെയ്യൂ."
            lv["reply"]["en"] = "Before sending, please tick 'The pensioner agrees'."
            lv["ui"]["tick_needed"] = True
            S.ctx["last_view"] = copy.deepcopy(lv)
            lv["short"] = True                                      # say only "please tick the box", do not read the letter again
            return lv
        return approve_letter(S)
    if yn == "change":
        return change_prompt(S)
    if yn == "no":                         # not sent, but kept: it stays a draft, with a "Review draft" button on the case card
        return finish(S, ("ശരി, കത്ത് അയയ്ക്കുന്നില്ല. ഡ്രാഫ്റ്റ് സൂക്ഷിച്ചിട്ടുണ്ട്. അയയ്ക്കാൻ തോന്നുമ്പോൾ 'ആവശ്യങ്ങൾ' എന്ന പേജിൽ നിന്ന് തുറക്കാം.",
                          "Okay, I will not send it. The draft is kept; open it from the Cases page whenever you like."))
    txt = inp.get("text") or ""
    if _RE_WAIT.fullmatch(txt.strip(" .,!?").lower()):          # "wait": the letter stays on screen until they are ready
        return _represent(S, "ശരി, സമയമെടുത്തോളൂ.", "Okay, take your time.")
    if _RE_LATER.fullmatch(txt.strip(" .,!?").lower()):         # "later": kept as a draft, the same as the model would do
        return finish(S, ("ശരി, കത്ത് ഡ്രാഫ്റ്റ് ആയി സൂക്ഷിച്ചു. പിന്നീട് 'എന്റെ കത്ത് അയയ്ക്കൂ' എന്ന് പറഞ്ഞാൽ മതി.",
                          "Okay, the letter is kept as a draft. Later, say 'send my letter'."))
    if txt and edits.parse(txt, _letter_values(S)[0]):          # "my name is Hima", "change X to Y", said while the letter is on screen
        return on_letter_change(S, inp)
    return _unclear(S, inp.get("text", ""))


def change_prompt(S: Sess, note: str | None = None) -> dict:
    L = db.row(S.c, "SELECT * FROM letters WHERE id=?", S.ctx["letter_id"])
    note = note or L["flag_note"]
    nm = (S.prof("name") or "").strip()
    parts = nm.split()
    if len(parts) >= 2:                      # an example made from THIS person's own name, never someone else's
        ml = f"എന്താണ് മാറ്റേണ്ടത്? ഉദാഹരണത്തിന് '{parts[0]} മാറ്റി {nm} ആക്കൂ' എന്ന് പറയാം, അല്ലെങ്കിൽ ചേർക്കാനുള്ളത് പറയൂ."
        en = f"What should be changed? For example say 'change the name at the end from {parts[0]} to {nm}', or tell me something to add."
    else:
        ml = "എന്താണ് മാറ്റേണ്ടത്? ഉദാഹരണത്തിന് 'മൂന്ന് മാസം മാറ്റി നാല് മാസം ആക്കൂ' എന്ന് പറയാം, അല്ലെങ്കിൽ ചേർക്കാനുള്ളത് പറയൂ."
        en = "What should be changed? For example say 'change three months to four months', or tell me something to add."
    if note:
        ml = f"കുടുംബം ഒരു തിരുത്ത് ചൂണ്ടിക്കാട്ടി: '{note}'. " + ml
        en = f"Your family flagged a mistake: '{note}'. " + en
    S.ctx.update(cur="extra_note", cand=None, fails=0)
    ui = {"kind": "ask", "field": "extra_note", "input": "text", "optional": False, "show_letter": True,        # the letter stays on screen
          "letter": {"id": L["id"], "body": L["body"], "body_en": L.get("body_en"), "to": L["to_office"], "kind": L["kind"],
                     "status": L["status"], "flag_note": L["flag_note"], "level": L.get("level") or 0, "route": L.get("route") or "delay"},
          "buttons": [{"value": "keep", "ml": "മാറ്റം വേണ്ട - കത്ത് വായിക്കൂ", "en": "No change - read the letter"}]}
    return _v(S, ml, en, "letter_change", ui)


_MLRX = re.compile(r"[\u0d00-\u0d7f]")


def _mlform(s: str) -> str:
    """A name in Malayalam script with no spaces, so 'Lakshmi Devi', 'ലക്ഷ്മി ദേവി' and 'ലക്ഷ്മിദേവി' compare equal."""
    from .translit_ml import to_malayalam
    return re.sub(r"\s+", "", to_malayalam(str(s or "")).casefold())


def _name_match(x: str, v: str, partial: bool = False) -> bool:
    """Is what the person said (in either script) the name we hold? Spoken edits arrive in Malayalam script while the stored name is
    usually Latin letters, so compare both forms."""
    if tu.fold(x) == tu.fold(v) or (partial and tu.fold(x) and tu.fold(x) in tu.fold(v)):
        return True
    if not (_MLRX.search(str(x)) or _MLRX.search(str(v))):
        return False
    from rapidfuzz import fuzz
    a, b = _mlform(x), _mlform(v)
    return bool(a) and (a == b or fuzz.ratio(a, b) >= 88 or (partial and a in b))


def _localize_name(y: str, old: str) -> str:
    """A new name said in Malayalam script, for a person whose name is held in Latin letters: reuse the Latin word for every word that
    matches a word of the old name (Lakshmi Devi -> ലക്ഷ്മി gives Lakshmi); other words stay as said."""
    if not _MLRX.search(y) or _MLRX.search(old) or not old.strip():
        return y
    from rapidfuzz import fuzz
    toks, out = old.split(), []
    for w in y.split():
        best = max(toks, key=lambda t: fuzz.ratio(_mlform(w), _mlform(t)), default=None)
        out.append(best if best and fuzz.ratio(_mlform(w), _mlform(best)) >= 88 else w)
    return " ".join(out)


def apply_letter_edit(S: Sess, req: dict) -> list[str]:
    """Carry out "replace X with Y" on the details the letter is built from. Returns what was changed (empty = nothing found).
    "At the end" means the signature (the pensioner's name), nothing else; otherwise X is replaced wherever it is the whole value of a
    name, a place or an office, or a word inside the free-text details (issue, duration, action wanted)."""
    x, y, at_end = req["x"], req["y"], req["at_end"]
    done: list[str] = []
    prof, slots = S.ctx["profile"], S.ctx["case"]["slots"]
    name = prof.get("name") or {}
    looks_like_name = (not x) or _name_match(x, str(name.get("v", "")), partial=True) or at_end
    newname = (clean_name(y) or y) if looks_like_name else y
    newname = _localize_name(newname, str(name.get("v", "")))

    def whole(v) -> bool:
        return isinstance(v, dict) and isinstance(v.get("v"), str) and _name_match(x, v["v"])

    if at_end or not x:
        if not x or _name_match(x, str(name.get("v", "")), partial=True):
            prof["name"] = _val(newname)
            done.append(f"the name at the end is now '{newname}'")
        return done
    def one_word(v):
        """"Change Mary to Hima" for the name "Mary Thomas": the one word that was said is replaced and the rest of the name stays."""
        if isinstance(v, dict) and isinstance(v.get("v"), str) and len(v["v"].split()) > 1 and len(x.split()) == 1:
            toks = v["v"].split()
            for i, t in enumerate(toks):
                if _name_match(x, t):
                    toks[i] = newname
                    return _val(" ".join(toks))
        return None

    for fid in ("aadhaar_name", "passbook_name"):                       # names: the whole name, or one word of it
        new = _val(newname) if whole(slots.get(fid)) else one_word(slots.get(fid))
        if new:
            slots[fid] = new; done.append(f"{fid.replace('_', ' ')} is now '{new['v']}'")
    new = _val(newname) if whole(name) else one_word(name)
    if new:
        prof["name"] = new; done.append(f"the name at the end is now '{new['v']}'")
    lb = prof.get("local_body")
    if isinstance(lb, dict) and (whole(lb) or (places.resolve(x) or {}).get("body", {}).get("full_en") == lb.get("v")):
        new = places.value(y) or _val(y)
        prof["local_body"] = new; done.append(f"the place is now '{new['en']}'")
    for fid in ("office", "issue", "since_when", "desired_action"):     # free text: a word or phrase inside it
        v = slots.get(fid)
        if isinstance(v, dict) and v.get("v"):
            new = {k: (letters_replace(v[k], x, y) if isinstance(v.get(k), str) else v.get(k)) for k in ("v", "ml", "en")}
            if new["v"] != v["v"] or new.get("ml") != v.get("ml") or new.get("en") != v.get("en"):
                slots[fid] = new; done.append(f"{fid.replace('_', ' ')} now says '{new['en'] or new['v']}'")
    return done


def letters_replace(text: str, x: str, y: str) -> str:
    return edits.replace_word(text, x, y)[0]


def _letter_values(S: Sess) -> tuple[list[str], dict]:
    """What the letter is built from (name, place, office, issue ...): the reader of a spoken change uses these to work out WHAT is being
    replaced, and the language model is shown them too."""
    known: list[str] = []
    details: dict = {}

    def add(label: str, v):
        if not isinstance(v, dict):
            return
        for k in ("en", "ml", "v"):
            t = v.get(k)
            if isinstance(t, str) and 2 <= len(t) <= 80 and not re.fullmatch(r"[\d\-: ]+", t) and t not in known:
                known.append(t)
        if v.get("en") or v.get("v"):
            details[label] = v.get("en") or v.get("v")
    prof = S.ctx.get("profile") or {}
    add("name", prof.get("name"))
    add("local_body", prof.get("local_body"))
    for k, v in ((S.ctx.get("case") or {}).get("slots") or {}).items():
        if not k.startswith("_"):
            add(k, v)
    return known, details


_KEEP = re.compile(r"\b(nothing|no changes?|no more|fine|good|ok|okay|correct|perfect|all right|alright|that'?s all|leave it|keep it|no need|looks right)\b|"
                  r"ഒന്നുമില്ല|ഒന്നും വേണ്ട|മാറ്റമില്ല|മാറ്റം വേണ്ട|കുഴപ്പമില്ല|ശരിയാണ്|ഒക്കെ|ഓക്കേ|ശരിയാ", re.I)
_SEND = re.compile(r"\b(send|submit)\b|അയയ്ക്ക|അയക്ക|സബ്മിറ്റ്", re.I)


def _keep_or_send(text: str) -> str | None:
    """At "what should be changed?": "nothing", "it's fine", "letter is fine, send it" mean no change (and the last one means send), not text to add."""
    t = (text or "").strip()
    if not t or len(t.split()) > 9:
        return None
    if _SEND.search(t) and (_KEEP.search(t) or re.fullmatch(r"(?i)\s*(?:please\s+)?(?:send|submit)(?: it| the letter)?(?: now| please)?\s*[.!]?", t)):
        return "send"
    if _KEEP.search(t) and not re.search(r"\b(change|replace|add|instead)\b|മാറ്റി|ചേർക്ക", t, re.I):
        return "keep"
    return None


def on_letter_change(S: Sess, inp: dict) -> dict:
    if inp.get("pick") == "keep" or (inp.get("yn") == "no" and not inp.get("text", "").strip("വേണ്ട nNoO .")):
        return letter_view(S)
    known, details = _letter_values(S)
    req = edits.parse(inp.get("text") or "", known)
    if not req:
        k = _keep_or_send(inp.get("text") or "")
        if k == "send":
            return on_letter_review(S, {"yn": "yes", "text": inp.get("text", "")})
        if k == "keep":
            return letter_view(S, ("ശരി, കത്തിൽ മാറ്റമില്ല.", "Okay, no change to the letter."))
    if not req and inp.get("text") and len(inp["text"].split()) >= 2:
        lr = llm.letter_request(inp["text"], details)         # the model reads what they want: a replacement, or something to add
        if lr and lr["op"] == "add":
            ml = lr["ml"] or (edits.add_topics(inp["text"] + " " + lr["en"]) or {}).get("ml")     # the model's Malayalam was unusable: our own wording, if it is a known topic
            note = {"ml": ml or lr["en"], "en": lr["en"]}
            db.update(S.c, "letters", S.ctx["letter_id"], extra_note=json.dumps(note, ensure_ascii=False), flag_note=None, status="drafted")
            rebuild_letter(S)
            S.ctx["tick"] = False
            if not ml:
                return letter_view(S, ("ശരി, ഇത് കത്തിൽ ചേർത്തു. ഇംഗ്ലീഷിൽ എഴുതിയ വരി മലയാളത്തിൽ ആക്കിയിട്ടില്ല. കത്ത് ഒന്നുകൂടി നോക്കൂ.",
                                       "Done, I added this to the letter: " + note["en"] + " It is in English in the Malayalam letter, not translated. Please check the letter again."))
            return letter_view(S, ("ശരി, ഇത് കത്തിൽ ചേർത്തു: " + note["ml"] + " കത്ത് ഒന്നുകൂടി നോക്കൂ.",
                                   "Done, I added this to the letter: " + note["en"] + " Please check the letter again."))
        req = lr if lr and lr["op"] == "replace" else None
    req = req or (llm.parse_edit(inp["text"], details) if inp.get("text") and len(inp["text"].split()) >= 3 else None)
    if req:                                           # "change X to Y": do it, instead of pasting the sentence into the letter
        done = apply_letter_edit(S, req)
        if not done and req.get("loose"):             # "X മാറ്റി Y" with no closing verb was only a guess: treat it as a note
            req = None
    if req:
        if done:
            lid = S.ctx["letter_id"]
            db.update(S.c, "letters", lid, flag_note=None, status="drafted")
            rebuild_letter(S)
            S.ctx["tick"] = False
            what = "; ".join(done)
            return letter_view(S, (f"ശരി, മാറ്റി: {req['y']}. കത്ത് ഒന്നുകൂടി നോക്കൂ.", f"Done: {what}. Please check the letter again."))
        what = f"'{req['x']}'" if req["x"] else "that"
        S.ctx.update(cur="extra_note", cand=None, fails=0)
        v = change_prompt(S)
        v["reply"]["ml"] = f"ക്ഷമിക്കണം, കത്തിൽ {what} കണ്ടില്ല. കത്തിൽ എഴുതിയിരിക്കുന്ന അതേ വാക്ക് പറയൂ, അല്ലെങ്കിൽ ചേർക്കാനുള്ള കാര്യം പറയൂ."
        v["reply"]["en"] = (f"Sorry, I could not find {what} in the letter. Say the words exactly as they are written in it, "
                            "or tell me something to add.")
        S.ctx["last_view"] = copy.deepcopy(v)
        return v
    return on_ask(S, inp) if inp.get("text") or inp.get("pick") else _unclear(S)


def commit_letter_field(S: Sess, fid: str, val: dict) -> dict:
    lid = S.ctx["letter_id"]
    if fid == "extra_note":
        note, translated = make_note(val["v"])
        db.update(S.c, "letters", lid, extra_note=json.dumps(note, ensure_ascii=False), flag_note=None, status="drafted")
        rebuild_letter(S)
        S.ctx["tick"] = False
        if translated:
            return letter_view(S, ("ശരി, കത്തിൽ ചേർത്തു. രണ്ട് ഭാഷയിലും ഉണ്ട്.", "Done, added to the letter in both languages."))
        return letter_view(S, ("ശരി, കത്തിൽ ചേർത്തു. ഈ വരി ഞാൻ പറഞ്ഞതുപോലെ തന്നെയാണ് ചേർത്തത്; വിവർത്തനം ചെയ്തിട്ടില്ല.",
                               "Done, added to the letter. That line is exactly as you said it; it was not translated."))
    if fid == "reference":
        return finalize(S, val["v"])
    raise ValueError(fid)


def approve_letter(S: Sess) -> dict:
    lid = S.ctx["letter_id"]
    by = "caregiver" if S.prof("role") == "caregiver" else "pensioner"
    db.update(S.c, "letters", lid, status="approved", approved_by=by, approved_day=S.off)
    L0 = db.row(S.c, "SELECT case_id FROM letters WHERE id=?", lid)
    case0 = db.row(S.c, "SELECT status FROM cases WHERE id=?", L0["case_id"]) if L0 else None
    if case0:                                   # the record of who said yes: a caregiver's tick is a declaration, so it is kept and shown
        nm = S.prof("name") or ""
        if by == "caregiver":
            ml = f"കത്ത് അംഗീകരിച്ചത്: ഒരു സഹായി, {nm} സമ്മതിക്കുന്നു എന്ന് ടിക്ക് ചെയ്ത്." if nm else "കത്ത് അംഗീകരിച്ചത്: ഒരു സഹായി, പെൻഷൻകാരൻ സമ്മതിക്കുന്നു എന്ന് ടിക്ക് ചെയ്ത്."
            en = f"Letter approved by a caregiver, who ticked that {nm} agrees." if nm else "Letter approved by a caregiver, who ticked that the pensioner agrees."
        else:
            ml = f"കത്ത് അംഗീകരിച്ചത്: {nm} തന്നെ." if nm else "കത്ത് അംഗീകരിച്ചത്: പെൻഷൻകാരൻ തന്നെ."
            en = f"Letter approved by {nm} (the pensioner)." if nm else "Letter approved by the pensioner."
        _event(S, L0["case_id"], case0["status"], ml, en)
    ctype = S.ctx["case"]["type"] if S.ctx.get("case") else ""
    if S.mode == "guided" and ctype in ("pension_stopped", "complaint"):
        S.ctx.update(cur="reference", cand=None, fails=0)
        return _v(S, "ശരി. ഈ കത്ത് K-SMART പോർട്ടലിൽ നിങ്ങൾ സമർപ്പിക്കൂ. അവിടെ നിന്ന് കിട്ടിയ റഫറൻസ് നമ്പർ പറയൂ.",
                  "Okay. Please submit this letter on the K-SMART portal yourself, then tell me the reference number you get.",
                  "ask", {"kind": "ask", "field": "reference", "input": "text", "optional": False,
                          "buttons": [{"value": "later", "ml": "പിന്നീട് പറയാം", "en": "I'll tell you later"}],
                          "filing": db.row(S.c, "SELECT case_id FROM letters WHERE id=?", lid)["case_id"]})
    ref = db.next_reference(S.c)        # the app's own case ID: this simulated send produces no government reference
    return finalize(S, ref)


def record_reference(S: Sess, case_id: int, text: str) -> dict:
    """The reference number the portal gave, typed into the filing pack. A letter waiting to be filed (guided mode) is marked sent with it;
    a letter the app already sent (simulated) keeps its history and gets the real number added. Kept exactly as the portal gave it."""
    c = db.row(S.c, "SELECT * FROM cases WHERE id=? AND session_id=?", case_id, S.id)
    lv = copy.deepcopy(S.ctx.get("last_view") or {"ui": {"kind": "none"}})
    keep = lambda ml, en: _v(S, ml, en, None, lv.get("ui"))                 # answer without leaving the current question
    val = parse_field(S, FIELDS["reference"], text) if c else None
    if not val or "error" in val:
        return keep("ഇത് ഒരു റഫറൻസ് നമ്പർ പോലെ തോന്നുന്നില്ല. പോർട്ടലിൽ കാണുന്നതുപോലെ തന്നെ ടൈപ്പ് ചെയ്യൂ.",
                    "That does not look like a reference number. Type it exactly as the portal shows it.")
    ref = val["v"]
    pending = db.row(S.c, "SELECT * FROM letters WHERE case_id=? AND status='approved' ORDER BY id DESC LIMIT 1", case_id)
    if pending:
        if S.ctx["stage"] not in ("idle", "cards") and not (S.ctx["stage"] == "ask" and S.ctx.get("cur") == "reference"):
            return keep("ആദ്യം ഇപ്പോഴത്തെ ചോദ്യം പൂർത്തിയാക്കൂ; പിന്നെ റഫറൻസ് നമ്പർ ചേർക്കാം.", "Finish the current question first, then add the reference number.")
        S.ctx["letter_id"] = pending["id"]
        return finalize(S, ref)
    sent = db.row(S.c, "SELECT * FROM letters WHERE case_id=? AND status='sent' ORDER BY id DESC LIMIT 1", case_id)
    if not sent:
        return keep("ഈ ആവശ്യത്തിന് അയയ്ക്കാനുള്ള കത്ത് ഇതുവരെ ഇല്ല.", "There is no letter to file for this case yet.")
    db.update(S.c, "letters", sent["id"], reference=ref)
    db.update(S.c, "cases", case_id, reference=ref)
    _event(S, case_id, c["status"], f"ഔദ്യോഗിക റഫറൻസ് നമ്പർ ചേർത്തു: {ref}", f"Official reference number added: {ref}")
    return keep(f"റഫറൻസ് നമ്പർ സൂക്ഷിച്ചു: {ref}.", f"Reference number saved: {ref}.")   # shown exactly as the portal gave it, to compare


def finalize(S: Sess, ref: str) -> dict:
    """Letter has been sent (simulated): reference stored, status moves, family told."""
    lid = S.ctx["letter_id"]
    L = db.row(S.c, "SELECT * FROM letters WHERE id=?", lid)
    cid = L["case_id"]
    db.update(S.c, "letters", lid, status="sent", reference=ref, sent_day=S.off)
    case = db.row(S.c, "SELECT * FROM cases WHERE id=?", cid)
    kind = L["kind"]
    official = not policy.is_internal_reference(ref)
    spoken = (tu.spoken_ref(ref), tu.spoken_ref(ref, "en"))
    shown = ref if official else ("സിമുലേറ്റഡ്", "simulated")                  # what goes in the timeline: a real reference, or just "simulated"
    shown_ml, shown_en = (shown, shown) if official else shown
    sub_day = case["submitted_day"] if case["submitted_day"] is not None else S.off
    if kind == "initial" and case["type"] == "mustering_due":       # a request to arrange mustering at home: not chased with appeals
        db.update(S.c, "cases", cid, reference=ref, submitted_day=S.off)
        _set_status(S, cid, "Submitted", f"അപേക്ഷ സമർപ്പിച്ചു ({shown_ml})", f"Request submitted ({shown_en})")
        _set_status(S, cid, "Waiting", "സെക്രട്ടറിയുടെ സ്ഥിരീകരണത്തിനായി കാത്തിരിക്കുന്നു", "Waiting for the Secretary to verify")
        due = S.off + 7
        _reminder(S, cid, due, "വീട്ടിലെ മസ്റ്ററിംഗ് ക്രമീകരിച്ചോ എന്ന് ചോദിക്കാൻ സമയമായി.", "Time to ask whether home mustering has been arranged.")
        nml, nen = _w(S, S.day_date(due))
        fee = policy.value("home_mustering", "home_fee_inr")
        tail = (f"ഇനി അക്ഷയ കേന്ദ്രത്തിൽ ചെന്ന് വീട്ടിലെ മസ്റ്ററിംഗിന് ബുക്ക് ചെയ്യൂ. വീട്ടിലെ മസ്റ്ററിംഗിന് ₹{tu.ml_number(fee)} ആണ് ഫീസ്. {nml}-ന് ഞാൻ വീണ്ടും ചോദിക്കും.",
                f"Next, go to an Akshaya centre and book the home mustering. The fee for home mustering is ₹{fee}. I will check back on {nen}.")
    elif kind == "initial" and case["type"] == "rti_request":
        r = policy.value("rti")
        db.update(S.c, "cases", cid, reference=ref, submitted_day=S.off)
        _set_status(S, cid, "Submitted", f"അപേക്ഷ സമർപ്പിച്ചു ({shown_ml})", f"Application submitted ({shown_en})")
        _set_status(S, cid, "Waiting", "വിവരങ്ങൾക്കായി കാത്തിരിക്കുന്നു", "Waiting for the information")
        due = S.off + r["reply_within_days"]
        _reminder(S, cid, due, "വിവരാവകാശ അപേക്ഷയുടെ മറുപടി കിട്ടേണ്ട സമയമായി.", "The reply to the RTI application is now due.")
        nml, nen = _w(S, S.day_date(due))
        tail = (f"ഫീസ് ₹{tu.ml_number(r['fee_inr'])} ആണ് (ബിപിഎൽ വിഭാഗക്കാർക്ക് തെളിവ് സഹിതം ഒഴിവ്). {tu.ml_number(r['reply_within_days'])} ദിവസത്തിനകം മറുപടി കിട്ടണം. കിട്ടിയില്ലെങ്കിൽ "
                f"{tu.ml_number(r['first_appeal_days'])} ദിവസത്തിനകം സൗജന്യമായി ഒന്നാം അപ്പീൽ നൽകാം; രണ്ടാം അപ്പീൽ {tu.ml_number(r['second_appeal_days'])} ദിവസത്തിനകം കേരള സ്റ്റേറ്റ് ഇൻഫർമേഷൻ കമ്മീഷനിൽ. "
                f"തദ്ദേശ സ്ഥാപനത്തിനുള്ള വിവരാവകാശ അപേക്ഷകൾ കെ-സ്മാർട്ട് വഴിയാണ്. {nml}-ന് ഞാൻ വീണ്ടും ചോദിക്കും.",
                f"The fee is ₹{r['fee_inr']} (free for BPL applicants with proof). The reply is due within {r['reply_within_days']} days. If it does not come, you can file a free first appeal within "
                f"{r['first_appeal_days']} days, and a second appeal within {r['second_appeal_days']} days to the Kerala State Information Commission. RTI applications to a local body go through K-SMART. I will check back on {nen}.")
    elif kind == "initial":
        db.update(S.c, "cases", cid, reference=ref, submitted_day=S.off)
        _set_status(S, cid, "Submitted", f"കത്ത് സമർപ്പിച്ചു ({shown_ml})", f"Letter submitted ({shown_en})")
        _set_status(S, cid, "Waiting", "മറുപടിക്കായി കാത്തിരിക്കുന്നു", "Waiting for a reply")
        nxt = S.today() + timedelta(days=15)
        nml, nen = _w(S, nxt)
        tail = (f"{nml}-ന് ഞാൻ വീണ്ടും നോക്കും. അതിനിടയിൽ മറുപടി വന്നാൽ 'മറുപടി വന്നു' എന്ന് പറയൂ.",
                f"I will check back on {nen}. If a reply comes before that, say 'they replied'.")
    elif kind == "followup":
        _event(S, cid, "Waiting", f"ഓർമ്മപ്പെടുത്തൽ കത്ത് അയച്ചു ({shown_ml})", f"Follow-up sent ({shown_en})")
        nxt = S.day_date(sub_day + 30)
        nml, nen = _w(S, nxt)
        tail = ((f"{nml}-ന് മറുപടി ഇല്ലെങ്കിൽ 'ഇനി എന്ത് ചെയ്യാം?' തൊടൂ.",
                 f"If there is still no reply by {nen}, tap 'Next steps'.") if is_board(case) else
                (f"{nml}-ന് മറുപടി ഇല്ലെങ്കിൽ ഞാൻ അപ്പീൽ കത്ത് നിർദ്ദേശിക്കും.",
                 f"If there is still no reply on {nen}, I will suggest an appeal letter."))
    else:
        route = L.get("route") or "delay"
        lvl = max(L["level"] or 1, 1)
        nm_ml, nm_en = letters.appeal_name_ml(lvl, route), letters.appeal_name_en(lvl, route)
        if route == "delay":
            db.update(S.c, "cases", cid, level=lvl, level_day=S.off, level_proposed=0, replied=0)
        _set_status(S, cid, "Escalated", f"{nm_ml} അയച്ചു ({shown_ml})", f"{nm_en.capitalize()} sent ({shown_en})")
        if route == "rejection":
            tail = ("ജില്ലാ കളക്ടറുടെ തീരുമാനത്തിനായി കാത്തിരിക്കുന്നു. മറുപടി വന്നാൽ 'മറുപടി വന്നു' എന്ന് പറയൂ.",
                    "Now waiting for the District Collector's decision. If a reply comes, say 'they replied'.")
        elif lvl < MAX_APPEAL_LEVEL:
            nx_ml, nx_en = letters.appeal_name_ml(lvl + 1), letters.appeal_name_en(lvl + 1)
            tail = (f"ഈ അപ്പീലിന്റെ തീരുമാനത്തിനായി കാത്തിരിക്കുന്നു. 30 ദിവസത്തിനകം ഫലമില്ലെങ്കിൽ {nx_ml} നൽകാം. മറുപടി വന്നാൽ 'മറുപടി വന്നു' എന്ന് പറയൂ.",
                    f"Now waiting for the decision. If there is no result within 30 days, the {nx_en} is next. If a reply comes, say 'they replied'.")
        else:
            tail = ("റിവിഷൻ ഹർജി നൽകി. ഇനിയുള്ള വഴികൾ അറിയാൻ 'ഇനി എന്ത് ചെയ്യണം?' എന്ന് ചോദിക്കൂ.",
                    "The revision petition is sent. Ask 'what should I do next?' for the next options.")
    fam = ("കുടുംബത്തെ അറിയിച്ചിട്ടുണ്ട്." if S.family else "", "Your family has been told." if S.family else "")
    if official:
        _feed(S, "submitted", f"{S.prof('name')}-ന്റെ കത്ത് അയച്ചു. റഫറൻസ്: {ref}", f"{S.prof('name')}'s letter was sent. Reference: {ref}", lid)
        ml = f"കത്ത് അയച്ചു. റഫറൻസ് നമ്പർ: {spoken[0]}. {tail[0]} {fam[0]}".strip()
        en = f"The letter is sent. Reference number: {spoken[1]}. {tail[1]} {fam[1]}".strip()
    else:                                  # simulated send: the app's own case ID, shown on screen, not read out, and not a government reference
        _feed(S, "submitted", f"{S.prof('name')}-ന്റെ കത്ത് അയച്ചു (സിമുലേറ്റഡ്). കേസ് ഐഡി: {ref}",
              f"{S.prof('name')}'s letter was sent (simulated). Case ID: {ref}", lid)
        ml = f"കത്ത് അയച്ചു. ഇത് സിമുലേറ്റഡ് ആണ്; കേസ് ഐഡി സ്ക്രീനിൽ കാണാം, ഇത് സർക്കാർ റഫറൻസ് അല്ല. {tail[0]} {fam[0]}".strip()
        en = f"The letter is sent. This is simulated; the case ID is on the screen and is not a government reference. {tail[1]} {fam[1]}".strip()
    v = finish(S, (ml, en))
    v["reference"] = ref
    S.ctx["last_view"]["reference"] = ref
    return v


# ------------------------------------------------------------------ types 2-6
def _save_request(S: Sess, status="Submitted") -> int:
    cid = _ensure_case(S, status)
    db.update(S.c, "cases", cid, submitted_day=S.off)
    if status != "Drafted":
        _set_status(S, cid, "Submitted", "അപേക്ഷ സേവ് ചെയ്തു (സിമുലേറ്റഡ്)", "Request saved (simulated)")
    return cid


def _mustering_drive(S: Sess) -> tuple[str, str]:
    """What to say about the 2026 mustering drive, from today's date."""
    end = date.fromisoformat(policy.value("mustering_2026", "end"))
    nml, nen = _w(S, end)
    if S.today() <= end:
        return f"ഈ വർഷത്തെ മസ്റ്ററിംഗ് {nml} വരെയാണ്.", f"This year's mustering runs until {nen}."
    return (f"ഈ വർഷത്തെ മസ്റ്ററിംഗ് {nml}-ന് അവസാനിച്ചു. കഴിഞ്ഞിട്ടില്ലെങ്കിൽ ഇനി എന്ത് ചെയ്യണമെന്ന് നിങ്ങളുടെ പെൻഷൻ വിഭാഗത്തോടോ അക്ഷയ കേന്ദ്രത്തോടോ ചോദിക്കൂ.",
            f"This year's mustering ended on {nen}. If yours is not done, ask your pension section or Akshaya centre what to do now.")


def act_mustering(S: Sess) -> dict:
    yes = S.ctx["case"]["slots"]["akshaya_reach"]["v"] == "yes"
    if not yes:                      # cannot reach the centre: a request to the Secretary to verify eligibility and arrange mustering at home
        return create_letter(S, "initial")
    cid = _save_request(S)
    due = S.off + 7
    d = S.day_date(due)
    _reminder(S, cid, due, "മസ്റ്ററിംഗ് കഴിഞ്ഞോ എന്ന് ചോദിക്കാൻ സമയമായി.", "Time to ask whether mustering is done.")
    fee = policy.value("home_mustering", "normal_fee_inr")
    _feed(S, "submitted", f"{S.prof('name')}-ന്റെ അക്ഷയ കേന്ദ്രത്തിലെ മസ്റ്ററിംഗ് സ്ലോട്ടിനുള്ള അപേക്ഷ സമർപ്പിച്ചു (സിമുലേറ്റഡ്).",
          f"{S.prof('name')}'s Akshaya centre mustering slot request was submitted (simulated).")
    nml, nen = _w(S, d)
    dr = _mustering_drive(S)
    return finish_with_guide(
        S, (f"മസ്റ്ററിംഗ് ചെയ്യാനുള്ള വഴി ഘട്ടം ഘട്ടമായി പറഞ്ഞുതരാം. സാധാരണ ഫീസ് ₹{tu.ml_number(fee)} ആണ്. {dr[0]}",
            f"I will take you through mustering one step at a time. The usual fee is ₹{fee}. {dr[1]}"),
        [{"ml": "ആധാർ കാർഡും ആധാറുമായി ബന്ധിപ്പിച്ച ഫോണും എടുത്തുവെക്കൂ.", "en": "Get your Aadhaar card and your Aadhaar-linked phone ready."},
         {"ml": "അടുത്തുള്ള അക്ഷയ കേന്ദ്രത്തിൽ പോകൂ.", "en": "Go to the nearest Akshaya centre."},
         {"ml": f"വിരലടയാളം കൊണ്ട് മസ്റ്ററിംഗ് ചെയ്യൂ, ഫീസ് ₹{tu.ml_number(fee)} നൽകൂ.", "en": f"Do the fingerprint mustering and pay the fee of ₹{fee}."}],
        (f"നന്നായി! ഏഴ് ദിവസം കഴിഞ്ഞ് {nml}-ന് ഞാൻ വീണ്ടും ചോദിക്കും.", f"Well done! I will check back with you on {nen}."))


def act_doorstep(S: Sess) -> dict:
    sl = S.ctx["case"]["slots"]
    linked, bed = sl["aadhaar_linked"]["v"], sl["bedridden"]["v"] == "yes"
    end = date.fromisoformat(policy.value("doorstep_delivery", "ended"))
    eml, een = _w(S, end)
    why = (f"{eml}-ലെ ഉത്തരവ് പ്രകാരം വീട്ടിലെത്തിച്ചുള്ള പെൻഷൻ വിതരണം നിർത്തി; ഇപ്പോൾ പെൻഷൻ ആധാറുമായി ബന്ധിപ്പിച്ച ബാങ്ക് അക്കൗണ്ടിലേക്കാണ് വരുന്നത്. പൂർണ്ണമായും കിടപ്പിലായവർക്ക് മാത്രമാണ് ഇളവ്.",
           f"By the order of {een}, doorstep delivery of the pension has ended; the pension now goes to the Aadhaar-linked bank account. Only people who are completely bedridden are exempt.")
    if bed:                          # the exemption: the pension section decides and says what it needs
        cid = _save_request(S)
        due = S.off + 7
        _reminder(S, cid, due, "ഇളവിനെക്കുറിച്ച് പെൻഷൻ വിഭാഗത്തിൽ ചോദിക്കാൻ സമയമായി.", "Time to ask the pension section about the exemption.")
        nml, nen = _w(S, S.day_date(due))
        return finish(S, (f"{why[0]} കിടപ്പിലായ ആൾക്കുള്ള ഇളവ് കിട്ടുമോ എന്നും എന്ത് രേഖ വേണമെന്നും നിങ്ങളുടെ പഞ്ചായത്ത്/നഗരസഭ/കോർപ്പറേഷനിലെ പെൻഷൻ വിഭാഗത്തോട് ചോദിക്കൂ. {nml}-ന് ഞാൻ വീണ്ടും ചോദിക്കും.",
                          f"{why[1]} Ask the pension section of your Panchayat, Municipality or Corporation whether you qualify for the bedridden exemption and what document they need. I will check back on {nen}."))
    if linked == "yes":
        return finish(S, (f"{why[0]} നിങ്ങളുടെ അക്കൗണ്ട് ആധാറുമായി ബന്ധിപ്പിച്ചതിനാൽ പെൻഷൻ ബാങ്കിൽ വരും. വന്നില്ലെങ്കിൽ 'പെൻഷൻ വന്നോ?' എന്ന് ചോദിക്കൂ.",
                          f"{why[1]} Your account is linked to Aadhaar, so the pension will reach your bank. If it does not, ask 'Has my pension come?'."))
    cid = _save_request(S)
    due = S.off + 7
    _reminder(S, cid, due, "ബാങ്ക് ശാഖയിൽ പോകാൻ സമയമായി: ആധാറും പാസ്ബുക്കും ഫോണും കൊണ്ടുപോകൂ.",
              "Time for the bank visit: take Aadhaar, passbook and the bank-linked phone.")
    d = S.day_date(due)
    nml, nen = _w(S, d)
    items = [{"ml": "ആധാർ കാർഡ്", "en": "Aadhaar card"}, {"ml": "ബാങ്ക് പാസ്ബുക്ക്", "en": "Bank passbook"},
             {"ml": "ബാങ്കുമായി ബന്ധിപ്പിച്ച മൊബൈൽ ഫോൺ", "en": "Bank-linked mobile phone"},
             {"ml": "ബാങ്ക് ശാഖയിൽ പോകൽ", "en": "Visit the bank branch"}]
    _feed(S, "submitted", f"{S.prof('name')}-ന് ബാങ്ക് സന്ദർശന ഓർമ്മപ്പെടുത്തൽ സെറ്റ് ചെയ്തു ({nml}).",
          f"A bank visit reminder was set for {S.prof('name')} ({nen}).")
    ml = (f"{why[0]} അതിനാൽ അക്കൗണ്ട് ആധാറുമായി ബന്ധിപ്പിക്കണം. ഇതിന് ഈ നാല് കാര്യങ്ങൾ വേണം: ആധാർ കാർഡ്, ബാങ്ക് പാസ്ബുക്ക്, ബാങ്കുമായി ബന്ധിപ്പിച്ച മൊബൈൽ ഫോൺ, പിന്നെ ബാങ്ക് ശാഖയിലേക്കുള്ള യാത്ര. "
          f"ഏഴ് ദിവസം കഴിഞ്ഞ് {nml}-ന് ഞാൻ ബാങ്കിൽ പോകാൻ ഓർമ്മിപ്പിക്കും.")
    en = (f"{why[1]} So the account must be linked to Aadhaar. You need four things: Aadhaar card, bank passbook, the bank-linked mobile phone, and a visit to the bank branch. "
          f"I will remind you to go on {nen}.")
    steps = [{"ml": f"{x['ml']} എടുത്തുവെക്കൂ." if i < 3 else "ബാങ്ക് ശാഖയിൽ പോയി അക്കൗണ്ട് ആധാറുമായി ബന്ധിപ്പിക്കാൻ പറയൂ.",
              "en": f"Get your {x['en'].lower()} ready." if i < 3 else "Go to the bank branch and ask them to link the account to Aadhaar."} for i, x in enumerate(items)]
    return finish_with_guide(S, (ml, en), steps, ("നന്നായി! അക്കൗണ്ട് ബന്ധിപ്പിച്ചു കഴിഞ്ഞാൽ പെൻഷൻ ബാങ്കിൽ വരും. വന്നില്ലെങ്കിൽ 'പെൻഷൻ വന്നോ?' എന്ന് ചോദിക്കൂ.",
                                                    "Well done! Once the account is linked, the pension will reach your bank. If it does not, ask 'Has my pension come?'."))


def act_document(S: Sess) -> dict:
    sl = S.ctx["case"]["slots"]
    dl = date.fromisoformat(sl["deadline"]["v"])
    doc = sl["document"]["ml"]
    cid = _save_request(S)
    made = []
    for n in (14, 3):
        d = dl - timedelta(days=n)
        if d >= S.today():
            due = (d - base_today()).days
            _reminder(S, cid, due, f"{doc} സമർപ്പിക്കാൻ {tu.ml_number(n)} ദിവസം കൂടി മാത്രം.",
                      f"Only {n} days left to submit: {sl['document']['en']}.")
            made.append((n, d))
    _feed(S, "submitted", f"{S.prof('name')}-ന് {doc} സമർപ്പിക്കാനുള്ള ഓർമ്മപ്പെടുത്തൽ സെറ്റ് ചെയ്തു.",
          f"Reminders set for {S.prof('name')} to submit {sl['document']['en']}.")
    if (sl["document"].get("v") == "income"):         # the income certificate pensioners were asked for: how it is really done
        who_ml = "2019 ഡിസംബർ 31-നോ അതിനു മുമ്പോ പെൻഷൻ പട്ടികയിൽ ഉണ്ടായിരുന്ന, വരുമാന സർട്ടിഫിക്കറ്റ് ഇല്ലാത്തവരോടാണ് ഇത് ചോദിച്ചത്. "
        who_en = "This was asked from pensioners who were on the list by 31 December 2019 and had no income certificate on record. "
        late_ml = "പെൻഷൻ ഇതിനകം മുടങ്ങിയെങ്കിൽ 'പെൻഷൻ മുടങ്ങി' എന്ന് പറയൂ; പുനഃസ്ഥാപിക്കാനും അർഹമായ കുടിശ്ശിക പരിഗണിക്കാനും ഞാൻ സെക്രട്ടറിക്ക് കത്തെഴുതാം."
        late_en = "If the pension has already stopped, say 'my pension stopped' and I will write to the Secretary to restore it and consider any arrears due."
        rem_ml = (" " + " ".join(f"{tu.ml_number(n)} ദിവസം മുമ്പ്, {tu.ml_date(d)}-ന് ഞാൻ ഓർമ്മിപ്പിക്കും." for n, d in made)) if made else ""
        rem_en = (" " + " ".join(f"I will remind you {n} days before, on {tu.en_date(d)}." for n, d in made)) if made else ""
        return finish_with_guide(S, (who_ml + late_ml + rem_ml, who_en + late_en + rem_en),
                                 [{"ml": "വില്ലേജ് ഓഫീസിൽ പോയി വരുമാന സർട്ടിഫിക്കറ്റ് വാങ്ങൂ.", "en": "Go to the Village Office and get the income certificate."},
                                  {"ml": "അക്ഷയ കേന്ദ്രം വഴി അത് സമർപ്പിക്കൂ.", "en": "Submit it through an Akshaya centre."},
                                  {"ml": "welfarepension.lsgkerala.gov.in-ൽ 'Pension Thirachil' നോക്കി സമർപ്പിച്ചത് കാണുന്നുണ്ടോ എന്ന് ഉറപ്പാക്കൂ.",
                                   "en": "On welfarepension.lsgkerala.gov.in, open 'Pension Thirachil' and check that it shows as submitted."}],
                                 ("നന്നായി! രേഖ സമർപ്പിച്ചു. ഇനി പ്രശ്നമൊന്നും ഇല്ല; ഞാൻ ഓർമ്മപ്പെടുത്തൽ അയയ്ക്കും.", "Well done! The document is submitted. Nothing more to do; I will still send the reminders."))
    if made:
        parts_ml = " ".join(f"{tu.ml_number(n)} ദിവസം മുമ്പ്, {tu.ml_date(d)}-ന്." for n, d in made)
        parts_en = " ".join(f"{n} days before, on {tu.en_date(d)}." for n, d in made)
        return finish(S, (f"ഓർമ്മപ്പെടുത്തൽ സേവ് ചെയ്തു. ഞാൻ ഓർമ്മിപ്പിക്കും: {parts_ml}",
                          f"Reminders saved. I will remind you: {parts_en}"))
    return finish(S, ("അവസാന തീയതി വളരെ അടുത്താണ്, അതിനാൽ ഇപ്പോൾ തന്നെ രേഖയുമായി ബന്ധപ്പെട്ട ഓഫീസിൽ പോകൂ.",
                      "The deadline is very close, so please go to the office with the document right now."))


CHECK_STEPS = [
    ("ഫോണിലെ ബ്രൗസർ തുറന്ന് welfarepension.lsgkerala.gov.in എന്ന സൈറ്റിൽ പോകൂ. കഴിഞ്ഞാൽ 'കഴിഞ്ഞു' എന്ന് പറയൂ.",
     "Open the browser on your phone and go to welfarepension.lsgkerala.gov.in. Say 'done' when you are there."),
    ("അതിൽ 'Pension Thirachil' എന്ന ടാബ് തൊടൂ. കഴിഞ്ഞാൽ 'കഴിഞ്ഞു' എന്ന് പറയൂ.",
     "Tap the 'Pension Thirachil' tab. Say 'done' when it opens."),
    ("'ആധാർ നമ്പർ' എന്ന ബോക്സിൽ ടിക്ക് ചെയ്യൂ. കഴിഞ്ഞാൽ 'കഴിഞ്ഞു' എന്ന് പറയൂ.",
     "Tick the box next to 'Aadhaar number'. Say 'done' when finished."),
    ("ആധാർ നമ്പറും സ്ക്രീനിലെ കോഡും ടൈപ്പ് ചെയ്ത് 'സെർച്ച്' തൊടൂ. ആധാർ നമ്പർ എന്നോട് പറയരുത്, പോർട്ടലിൽ മാത്രം ടൈപ്പ് ചെയ്യൂ. കഴിഞ്ഞാൽ 'കഴിഞ്ഞു' എന്ന് പറയൂ.",
     "Type the Aadhaar number and the code shown on the screen, then tap 'Search'. Do not tell me the Aadhaar number; type it on the portal only. Say 'done' when finished."),
    ("നിങ്ങളുടെ പെൻഷൻ വിവരങ്ങളും സമർപ്പിച്ച രേഖകളും ഇപ്പോൾ സ്ക്രീനിൽ കാണാം. കഴിഞ്ഞാൽ 'കഴിഞ്ഞു' എന്ന് പറയൂ.",
     "Your pension details, including the documents submitted, now appear on the screen. Say 'done' when you can see them."),
]


def act_check(S: Sess) -> dict:
    S.ctx["check_i"] = 0
    return check_step_view(S)


def check_step_view(S: Sess) -> dict:
    i = S.ctx["check_i"]
    ml, en = CHECK_STEPS[i]
    ml = f"ഘട്ടം {tu.ml_number(i + 1)}. {ml}"
    en = f"Step {i + 1}. {en}"
    return _v(S, ml, en, "check_steps", {"kind": "yesno", "yes": {"ml": "കഴിഞ്ഞു", "en": "Done"},
                                        "no": {"ml": "പറ്റുന്നില്ല", "en": "I can't"}, "link": "https://welfarepension.lsgkerala.gov.in"})


def on_check_steps(S: Sess, inp: dict) -> dict:
    yn = inp.get("yn")
    if yn == "yes":
        S.ctx["check_i"] += 1
        if S.ctx["check_i"] < len(CHECK_STEPS):
            return check_step_view(S)
        return _v(S, "ഇനി വിവരങ്ങൾ നോക്കൂ. ഈ മാസത്തെ പെൻഷൻ 'വിതരണം ചെയ്തു' എന്ന് കാണുന്നുണ്ടോ?",
                  "Now look at the details. Does it show this month's pension as paid?", "check_result", {"kind": "yesno"})
    if yn in ("no", "change"):
        return finish(S, ("സാരമില്ല. ഒരു കുടുംബാംഗത്തിന്റെ സഹായത്തോടെയോ അക്ഷയ കേന്ദ്രത്തിൽ പോയോ ഇത് നോക്കാം. "
                          "ഏത് സമയത്തും എന്നോട് വീണ്ടും ചോദിക്കൂ.",
                          "That is fine. A family member or the Akshaya centre can check this with you. Ask me again at any time."))
    return _new_problem_during_steps(S, inp) or _unclear(S, inp.get("text", ""))


def on_check_result(S: Sess, inp: dict) -> dict:
    yn = inp.get("yn")
    if yn == "yes":
        return finish(S, ("നന്നായി! പെൻഷൻ അനുവദിച്ചിട്ടുണ്ട്. ബാങ്ക് അക്കൗണ്ടിൽ പണം വന്നില്ലെങ്കിൽ പറയൂ; അതുവരെ ഒന്നും ചെയ്യേണ്ടതില്ല.",
                          "Good! The pension is shown as paid. If the money does not show in your bank, tell me; until then nothing to do."))
    if yn in ("no", "change"):
        return _v(S, "ശരി. എങ്കിൽ ഇത് പെൻഷൻ മുടങ്ങിയ പ്രശ്നമായി എടുത്ത് കത്തെഴുതാൻ തുടങ്ങട്ടെ?",
                  "Okay. Shall I treat this as a stopped pension and start preparing a letter?", "check_to_case", {"kind": "yesno"})
    return _unclear(S, inp.get("text", ""))


def on_check_to_case(S: Sess, inp: dict) -> dict:
    yn = inp.get("yn")
    if yn == "yes":
        return start_case(S, "pension_stopped", {}, "")
    if yn in ("no", "change"):
        return finish(S, ("ശരി. ഒരാഴ്ച കഴിഞ്ഞ് വീണ്ടും പരിശോധിക്കൂ; അപ്പോഴും വന്നില്ലെങ്കിൽ എന്നോട് പറയൂ.",
                          "Okay. Check again in a week; if it has still not come, tell me."))
    return _unclear(S, inp.get("text", ""))


def act_complaint_letter(S: Sess) -> dict:
    return create_letter(S, "initial")


def act_greet(S: Sess) -> dict:
    return _v(S, GREETING, GREETING_EN, "idle", {"kind": "idle"})


ACTIONS = {"@mismatch": run_mismatch, "@mustering": act_mustering, "@doorstep": act_doorstep, "@document": act_document,
           "@check": act_check, "@complaint_letter": act_complaint_letter, "@greet": act_greet}


# ------------------------------------------------------------------ queue / resolve / replied
def on_queue_offer(S: Sess, inp: dict) -> dict:
    yn = inp.get("yn")
    nxt = S.ctx.pop("queued_next", None)
    if yn == "yes" and nxt:
        return start_case(S, nxt, {}, "")
    if yn in ("no", "change") or not nxt:
        S.ctx["queue"] = []
        return _v(S, "ശരി. ആവശ്യമുണ്ടെങ്കിൽ പിന്നീട് പറഞ്ഞാൽ മതി.", "Okay. Tell me later if you need it.", "idle", {"kind": "idle"})
    if nxt:
        S.ctx["queued_next"] = nxt
    return _unclear(S, inp.get("text", ""))


def _open_cases(S: Sess) -> list[dict]:
    return db.rows(S.c, f"SELECT * FROM cases WHERE session_id=? AND status IN ({','.join('?' * len(OPEN_STATUSES))}) "
                        "ORDER BY id DESC", S.id, *OPEN_STATUSES)


def case_event_intent(S: Sess, kind: str) -> dict:
    cs = _open_cases(S)
    if not cs:
        return finish(S, ("ഇപ്പോൾ തുറന്നിരിക്കുന്ന ആവശ്യങ്ങളൊന്നുമില്ല.", "There are no open cases right now."))
    if len(cs) == 1:
        return _confirm_case_event(S, cs[0], kind)
    S.ctx["pending_event"] = kind
    return _v(S, "ഏത് ആവശ്യത്തെക്കുറിച്ചാണ്? ഒന്നിൽ തൊടൂ.", "Which case is this about? Please tap one.", "case_pick",
              {"kind": "cards", "cards": [{"value": str(c["id"]), "ml": c["title_ml"], "en": c["title_en"]} for c in cs]})


def _confirm_case_event(S: Sess, c: dict, kind: str) -> dict:
    S.ctx["pending_event"] = {"case_id": c["id"], "kind": kind}
    ml = (f"'{c['title_ml']}' ആവശ്യത്തിൽ മറുപടി വന്നതായി രേഖപ്പെടുത്തട്ടെ?" if kind == "replied" else
          f"'{c['title_ml']}' പരിഹരിച്ചതായി രേഖപ്പെടുത്തട്ടെ?")
    en = (f"Shall I note that a reply came for '{c['title_en']}'?" if kind == "replied" else
          f"Shall I mark '{c['title_en']}' as resolved?")
    return _v(S, ml, en, "case_confirm", {"kind": "yesno"})


def on_case_pick(S: Sess, inp: dict) -> dict:
    pe = S.ctx.get("pending_event")
    if inp.get("pick") and isinstance(pe, str):
        c = db.row(S.c, "SELECT * FROM cases WHERE id=? AND session_id=?", int(inp["pick"]), S.id)
        if c:
            return _confirm_case_event(S, c, pe)
    return _unclear(S)


def on_case_confirm(S: Sess, inp: dict) -> dict:
    pe = S.ctx.get("pending_event")
    yn = inp.get("yn")
    if yn == "yes" and isinstance(pe, dict):
        return apply_case_event(S, pe["case_id"], pe["kind"])
    if yn in ("no", "change"):
        return finish(S, ("ശരി, ഒന്നും മാറ്റിയില്ല.", "Okay, nothing was changed."))
    return _unclear(S, inp.get("text", ""))


def apply_case_event(S: Sess, cid: int, kind: str, how: str | None = None) -> dict:
    c = db.row(S.c, "SELECT * FROM cases WHERE id=? AND session_id=?", cid, S.id)
    if not c:
        return finish(S, ("ആ ആവശ്യം കണ്ടെത്താനായില്ല.", "I could not find that case."))
    if kind == "replied":
        db.update(S.c, "cases", cid, replied=1)
        _event(S, cid, c["status"], "മറുപടി വന്നു", "A reply came")
        S.ctx["proposals"] = [p for p in S.ctx["proposals"] if not (p.get("case_id") == cid and p["kind"] in ("followup", "appeal"))]
        return finish(S, ("ശരി, മറുപടി വന്നതായി രേഖപ്പെടുത്തി. ഇനി ഓർമ്മപ്പെടുത്തൽ കത്ത് ചോദിക്കില്ല. പണം എത്തിയാൽ 'പണം വന്നു' എന്ന് പറയൂ.",
                          "Noted that a reply came. I will not suggest follow-up letters now. When the money arrives, say 'money arrived'."))
    lab = next(((ml, en) for k, ml, en in DONE_HOW.get(c["type"], []) if k == how), None)
    _set_status(S, cid, "Resolved", f"പരിഹരിച്ചു: {lab[0]}" if lab else "പരിഹരിച്ചു", f"Resolved: {lab[1]}" if lab else "Resolved")
    S.c.execute("UPDATE reminders SET fired=1 WHERE case_id=?", (cid,))
    S.ctx["proposals"] = [p for p in S.ctx["proposals"] if p.get("case_id") != cid]
    _feed(S, "resolved", f"സന്തോഷവാർത്ത: '{c['title_ml']}' പരിഹരിച്ചു.", f"Good news: '{c['title_en']}' is resolved.")
    fam = (" കുടുംബത്തെ അറിയിച്ചിട്ടുണ്ട്.", " Your family has been told.") if S.family else ("", "")
    return finish(S, (f"വളരെ സന്തോഷം. ആവശ്യം പരിഹരിച്ചതായി രേഖപ്പെടുത്തി.{fam[0]} ഇനി ഒന്നും ചെയ്യേണ്ടതില്ല.",
                      f"Wonderful. The case is marked resolved.{fam[1]} Nothing more to do."))


# ------------------------------------------------------------------ time travel & proposals
def process_time(S: Sess) -> list[dict]:
    """Called after the simulated clock moves: due reminders and day-15 / day-30 proposals."""
    events = []
    for c in db.rows(S.c, "SELECT * FROM cases WHERE session_id=? AND type IN ('pension_stopped','complaint') "
                          "AND status IN ('Waiting','Submitted') AND replied=0 AND submitted_day IS NOT NULL", S.id):
        el = S.off - c["submitted_day"]
        if el >= 15 and not c["followup_proposed"]:
            db.update(S.c, "cases", c["id"], followup_proposed=1)
            S.ctx["proposals"].append({"kind": "followup", "case_id": c["id"], "days": el})
            events.append({"kind": "followup", "case_id": c["id"]})
        if el >= policy.value("pension_authority", "service_days") and not c["appeal_proposed"] and not is_board(c):      # the notified service time (40 days) has passed
            db.update(S.c, "cases", c["id"], appeal_proposed=1)
            S.ctx["proposals"].append({"kind": "appeal", "case_id": c["id"], "days": el})
            events.append({"kind": "appeal", "case_id": c["id"]})
    for c in db.rows(S.c, "SELECT * FROM cases WHERE session_id=? AND type IN ('pension_stopped','complaint') "
                          "AND status='Escalated' AND replied=0 AND level_day IS NOT NULL AND level_proposed=0 AND level<?", S.id, MAX_APPEAL_LEVEL):
        el = S.off - c["level_day"]
        if el >= policy.value(letters._RULE_OF_LEVEL.get(c["level"], "revision"), "decided_within_days", 30):
            db.update(S.c, "cases", c["id"], level_proposed=1)
            S.ctx["proposals"].append({"kind": "appeal", "case_id": c["id"], "days": el})
            events.append({"kind": "appeal", "case_id": c["id"]})
    said: set = set()
    for r in db.rows(S.c, "SELECT * FROM reminders WHERE session_id=? AND fired=0 AND due_day<=?", S.id, S.off):
        db.update(S.c, "reminders", r["id"], fired=1)
        text_ml, text_en = r["text_ml"], r["text_en"]
        dl = _document_deadline(S, r["case_id"])
        if dl:                                          # a "3 days left" reminder read after the deadline must not still say "3 days left"
            text_ml, text_en = _deadline_text(S, *dl)
            db.update(S.c, "reminders", r["id"], text_ml=text_ml, text_en=text_en)
            S.ctx.setdefault("deadline_told", [])
            if (r["case_id"], text_en) in said:
                continue                                # two reminders that now say the same thing: say it once
            said.add((r["case_id"], text_en))
            if dl[2] < S.today():
                S.ctx["deadline_told"] = list(set(S.ctx["deadline_told"]) | {r["case_id"]})
        S.ctx["proposals"].append({"kind": "reminder", "text_ml": text_ml, "text_en": text_en, "case_id": r["case_id"]})
        events.append({"kind": "deadline" if dl and dl[2] < S.today() else "reminder", "case_id": r["case_id"]})
    for c in db.rows(S.c, "SELECT * FROM cases WHERE session_id=? AND type='document_due' AND status!='Resolved'", S.id):
        dl = _document_deadline(S, c["id"])
        told = S.ctx.setdefault("deadline_told", [])
        if dl and dl[2] < S.today() and c["id"] not in told:       # the date went by without a reminder to say so: say it now
            told.append(c["id"])
            ml, en = _deadline_text(S, *dl)
            S.ctx["proposals"].append({"kind": "reminder", "text_ml": ml, "text_en": en, "case_id": c["id"]})
            events.append({"kind": "deadline", "case_id": c["id"]})
    return events


def _document_deadline(S: Sess, case_id) -> tuple | None:
    """(document, ...) for a document-due case: its name in both languages and the deadline date, else None."""
    c = db.row(S.c, "SELECT type, slots FROM cases WHERE id=?", case_id) if case_id else None
    if not c or c["type"] != "document_due":
        return None
    sl = json.loads(c["slots"] or "{}")
    try:
        return sl["document"], sl["deadline"], date.fromisoformat(sl["deadline"]["v"])
    except (KeyError, ValueError, TypeError):
        return None


def _deadline_text(S: Sess, doc: dict, _dl: dict, d: date) -> tuple[str, str]:
    """What is true today about a document's deadline, in both languages."""
    left = (d - S.today()).days
    if left > 0:
        return (f"{doc['ml']} സമർപ്പിക്കാൻ {tu.ml_number(left)} ദിവസം കൂടി മാത്രം.", f"Only {left} days left to submit: {doc['en']}.")
    if left == 0:
        return (f"{doc['ml']} സമർപ്പിക്കാനുള്ള അവസാന ദിവസം ഇന്നാണ്.", f"Today is the last day to submit: {doc['en']}.")
    return (f"{doc['ml']} സമർപ്പിക്കാനുള്ള അവസാന തീയതി ({_short(d)}) കഴിഞ്ഞു. സമർപ്പിച്ചിട്ടുണ്ടെങ്കിൽ 'രേഖ സമർപ്പിച്ചു' തൊടൂ; ഇല്ലെങ്കിൽ ഉടൻ ഓഫീസിൽ പോയി ഇനി എന്ത് ചെയ്യണമെന്ന് ചോദിക്കൂ.",
            f"The deadline to submit {doc['en']} ({_short(d)}) has passed. If you have submitted it, tap 'Document submitted'; if not, go to the office now and ask what to do.")


def time_summary(S: Sess, days: int, events: list[dict]) -> dict:
    """One short note after the demo clock moves: how far, and everything that became due, so nothing happens silently."""
    d = _short(S.today())
    ml = [f"{tu.ml_number(days)} ദിവസം കഴിഞ്ഞു ({d})."]
    en = [f"{days} day{'s' if days != 1 else ''} later ({d})."]
    for e in events:
        c = db.row(S.c, "SELECT title_ml, title_en FROM cases WHERE id=?", e.get("case_id")) if e.get("case_id") else None
        if not c:
            if e["kind"] == "reminder":
                ml.append("ഒരു ഓർമ്മപ്പെടുത്തൽ വന്നു."); en.append("A reminder came.")
            continue
        if e["kind"] == "reminder":
            ml.append(f"'{c['title_ml']}': ഓർമ്മപ്പെടുത്തൽ വന്നു."); en.append(f"'{c['title_en']}': a reminder came.")
        elif e["kind"] == "followup":
            ml.append(f"'{c['title_ml']}': ഓർമ്മപ്പെടുത്തൽ കത്ത് എഴുതാൻ സമയമായി."); en.append(f"'{c['title_en']}': time for a follow-up letter.")
        elif e["kind"] == "appeal":
            ml.append(f"'{c['title_ml']}': ഔപചാരിക അപ്പീൽ തുറന്നു."); en.append(f"'{c['title_en']}': the formal appeal is open.")
        elif e["kind"] == "deadline":
            ml.append(f"'{c['title_ml']}': അവസാന തീയതി കഴിഞ്ഞു."); en.append(f"'{c['title_en']}': the deadline has passed.")
    if len(en) == 1:
        ml.append("പുതുതായി ഒന്നും ചെയ്യാനായിട്ടില്ല."); en.append("Nothing new is due yet.")
    return {"ml": " ".join(ml), "en": " ".join(en)}


def deliver_proposal(S: Sess) -> dict | None:
    if S.ctx["stage"] != "idle" or not S.ctx["proposals"]:
        return None
    p = S.ctx["proposals"].pop(0)
    S.ctx["cur_proposal"] = p
    if p["kind"] == "flag":
        return open_letter(S, p["letter_id"])
    if p["kind"] == "reminder":
        return _v(S, "ഓർമ്മപ്പെടുത്തൽ: " + p["text_ml"], "Reminder: " + p["text_en"], "idle", {"kind": "idle"})
    c = db.row(S.c, "SELECT * FROM cases WHERE id=?", p["case_id"])
    if not c or c["status"] == "Resolved" or (c["status"] == "Escalated" and p["kind"] == "appeal" and c["replied"]):
        return deliver_proposal(S)
    nd = tu.ml_number(p["days"])
    if p["kind"] == "followup":
        return _v(S, f"'{c['title_ml']}' കത്ത് അയച്ചിട്ട് {nd} ദിവസമായി. മറുപടി വന്നതായി പറഞ്ഞിട്ടില്ല. ഒരു ഓർമ്മപ്പെടുത്തൽ കത്ത് എഴുതട്ടെ?",
                  f"It has been {p['days']} days since the letter about '{c['title_en']}', and you have not said a reply came. "
                  "Shall I write a follow-up letter?", "proposal", {"kind": "yesno"})
    nl = (c["level"] or 0) + 1
    return _v(S, f"'{c['title_ml']}' കത്ത് അയച്ചിട്ട് {nd} ദിവസമായിട്ടും മറുപടി വന്നിട്ടില്ല. {letters.appeal_name_ml(nl)} തയ്യാറാക്കട്ടെ?",
              f"It has been {p['days']} days with no reply about '{c['title_en']}'. Shall I prepare the {letters.appeal_name_en(nl)}?",
              "proposal", {"kind": "yesno"})


def on_proposal(S: Sess, inp: dict) -> dict:
    p = S.ctx.get("cur_proposal")
    yn = inp.get("yn")
    if yn == "yes" and p:
        return create_letter(S, p["kind"], p["case_id"])
    if yn in ("no", "change"):
        S.ctx["stage"] = "idle"
        v = deliver_proposal(S)
        return v or finish(S, ("ശരി, ഇപ്പോൾ എഴുതുന്നില്ല. 'ആവശ്യങ്ങൾ' പേജിൽ നിന്ന് എപ്പോൾ വേണമെങ്കിലും ഈ കത്ത് എഴുതിക്കാം.",
                               "Okay, not now. You can ask for this letter from the Cases page at any time."))
    return _unclear(S, inp.get("text", ""))


def family_flag(S: Sess, letter_id: int, note: str, live: bool = True) -> dict | None:
    """A family member flags a mistake in a draft. live=False (a flag from Telegram, while the pensioner's screen may be open on
    something else) never changes the conversation's step: the flag waits as a proposal, like any other news."""
    note, _ = tu.sanitize(note)
    L = db.row(S.c, "SELECT * FROM letters WHERE id=? AND session_id=?", letter_id, S.id)
    if not L or L["status"] in ("sent", "cancelled"):
        return None
    note = note or "ഒരു തിരുത്ത് വേണം"
    db.update(S.c, "letters", letter_id, flag_note=note[:300], status="changes_requested")
    _feed(S, "flag", f"തെറ്റ് ചൂണ്ടിക്കാട്ടി: {note[:300]}", f"Flagged a mistake: {note[:300]}", letter_id)
    if live and S.ctx["stage"] in ("letter_review", "letter_change") and S.ctx.get("letter_id") == letter_id:
        S.ctx["tick"] = False
        return change_prompt(S, note[:300])
    S.ctx["proposals"].append({"kind": "flag", "letter_id": letter_id, "case_id": L["case_id"]})
    return None


def open_letter(S: Sess, letter_id: int) -> dict:
    L = db.row(S.c, "SELECT * FROM letters WHERE id=? AND session_id=?", letter_id, S.id)
    if not L or L["status"] in ("sent",):
        return finish(S, ("ഈ കത്ത് ഇതിനകം അയച്ചു.", "This letter has already been sent."))
    c = db.row(S.c, "SELECT * FROM cases WHERE id=?", L["case_id"])
    slots = json.loads(c["slots"])
    flags = slots.pop("_flags", [])
    S.ctx["case"] = {"type": c["type"], "slots": slots, "prefill": {}, "flags": flags, "case_id": c["id"]}
    S.ctx["letter_id"], S.ctx["tick"] = letter_id, False
    db.update(S.c, "letters", letter_id, status="changes_requested" if L["flag_note"] else "drafted")
    if L["status"] == "approved" and S.mode == "guided":
        return approve_letter(S)
    if L["flag_note"]:
        return change_prompt(S)
    return letter_view(S)


def start_letter(S: Sess, case_id: int, kind: str, route: str = "delay") -> dict:
    return create_letter(S, kind, case_id, route)


_BOARD_RE = re.compile(r"fisher|welfare\s*fund|ക്ഷേമനിധി|ഫിഷറീസ്|മത്സ്യ", re.I)


def is_board(c: dict) -> bool:
    """A Welfare Fund Board pension (fisheries), or a complaint to a Board or Fisheries office. The Board's own rules apply there, not the
    local-body appeal chain under the Right to Public Service Act (policy: welfare_fund_boards), so no LSGD appeal is offered or dated."""
    sl = c.get("slots") or {}
    if isinstance(sl, str):
        sl = json.loads(sl or "{}")
    if (sl.get("pension_type") or {}).get("v") == "fisheries":
        return True
    o = sl.get("office") or {}
    return o.get("v") in ("welfare_board", "fisheries") or bool(_BOARD_RE.search(" ".join(str(o.get(k) or "") for k in ("v", "ml", "en"))))


BOARD_NOTE = ("ഈ പെൻഷൻ ഒരു ക്ഷേമനിധി ബോർഡിന്റേതാണ്. ബോർഡിന് സ്വന്തം ചട്ടങ്ങളുണ്ട്; തദ്ദേശ സ്ഥാപനങ്ങളുടെ അപ്പീൽ വഴി ഇതിന് ബാധകമല്ല.",
              "This pension is paid by a Welfare Fund Board, which has its own rules: the local-body appeal chain does not apply to it.")


def appeal_window(S: Sess, c: dict) -> tuple[bool, int | None]:
    """Can the next formal appeal be written yet, and on which day does it open? The first appeal opens when the notified service time
    (40 days) has passed since the letter; each later one when the previous appeal's decision time (30 days) has passed. If the person
    has said a reply came, it is open at once (a refusal or a bad answer is itself a reason to appeal). Never for a Board pension."""
    if is_board(c):
        return False, None
    if c["replied"]:
        return True, None
    lvl = c["level"] or 0
    if lvl == 0:
        base, need = c["submitted_day"], policy.value("pension_authority", "service_days")
    else:
        base, need = c["level_day"], policy.value(letters._RULE_OF_LEVEL.get(lvl, "revision"), "decided_within_days", 30)
    if base is None:
        return False, None
    return S.off >= base + need, base + need


# ------------------------------------------------------------------ going back / undoing
BACK_IDLE = ("ശരി. പ്രശ്നം ഏതാണെന്ന് ഒന്നുകൂടി പറയാമോ?", "Okay. Could you tell me the problem again?")
NO_BACK = ("consent", "declined", "idle", "delete_confirm")


def _drop_slot(S: Sess, fid: str):
    S.ctx["profile"].pop(fid, None)
    if S.ctx.get("case"):
        S.ctx["case"]["slots"].pop(fid, None)


def _reask_previous(S: Sess, final_step: str | None) -> dict:
    """Step back one confirmed answer: forget it and ask that question again."""
    hist = S.ctx["hist"]
    if not hist:
        if S.ctx.get("case"):
            S.ctx.update(case=None, plan=[], cur=None, cand=None, fails=0, letter_id=None)
            return _v(S, *BACK_IDLE, "idle", {"kind": "idle"})
        lv = S.ctx["last_view"]
        return _v(S, "ഇതാണ് ആദ്യത്തെ ചോദ്യം. " + lv["reply"]["ml"], "This is the first question. " + lv["reply"]["en"],
                  None, lv["ui"])
    prev = hist.pop()
    cur = S.ctx.get("cur")
    S.ctx["plan"] = ([cur] if cur and cur in FIELDS and FIELDS[cur].scope != "letter" else []) + \
                    ([final_step] if final_step else []) + S.ctx["plan"]
    _drop_slot(S, prev)
    S.ctx["case"] and S.ctx["case"].update(flags=[]) if final_step else None
    return ask_field(S, prev, ("ശരി, പിന്നോട്ട് പോകാം.", "Okay, going back."))


def go_back(S: Sess) -> dict:
    st = S.ctx["stage"]
    if st == "letter_change" or (st in ("ask", "confirm") and S.ctx.get("cur") in ("extra_note", "reference")):
        return letter_view(S, ("ശരി, കത്തിൽ മാറ്റമില്ല.", "Okay, no change to the letter."))
    if st in ("ask", "confirm"):
        if S.ctx.get("detour"):            # abandon a chip edit
            d = S.ctx.pop("detour")
            S.ctx.update(stage=d["stage"], cur=d["cur"], cand=d["cand"], plan=d["plan"])
            lv = d["last_view"]
            return _v(S, "ശരി, ഒന്നും മാറ്റിയില്ല. " + lv["reply"]["ml"], "Okay, nothing changed. " + lv["reply"]["en"], d["stage"], lv["ui"])
        return _reask_previous(S, None)
    if st in ("letter_offer", "same_person"):
        return _reask_previous(S, "@mismatch")
    if st == "letter_review":              # withdraw the draft and go back to the last question
        lid = S.ctx.get("letter_id")
        if lid:
            db.update(S.c, "letters", lid, status="cancelled")
            _feed(S, "flag", "ഡ്രാഫ്റ്റ് പിൻവലിച്ചു.", "The draft was withdrawn.", lid)
        S.ctx["tick"] = False
        return _reask_previous(S, S.ctx["case"] and PLANS[S.ctx["case"]["type"]][-1])
    if st == "guide_steps" and S.ctx.get("guide"):
        g = S.ctx["guide"]
        if g["i"] > 0:
            g["i"] -= 1
            return guide_view(S)
        S.ctx["guide"] = None
        if S.ctx.get("ns_case"):
            return next_steps_view(S, S.ctx["ns_case"])
    if st in ("check_steps",) and S.ctx.get("check_i", 0) > 0:
        S.ctx["check_i"] -= 1
        return check_step_view(S)
    S.ctx.update(case=None, plan=[], cur=None, cand=None, fails=0)
    return _v(S, *BACK_IDLE, "idle", {"kind": "idle"})


def case_undo(S: Sess, cid: int, what: str) -> dict:
    c = db.row(S.c, "SELECT * FROM cases WHERE id=? AND session_id=?", cid, S.id)
    if not c:
        return finish(S, ("ആ ആവശ്യം കണ്ടെത്താനായില്ല.", "I could not find that case."))
    if what == "replied":
        db.update(S.c, "cases", cid, replied=0)
        _event(S, cid, c["status"], "'മറുപടി വന്നു' എന്നത് പിൻവലിച്ചു", "'A reply came' was undone")
        return finish(S, ("ശരി, 'മറുപടി വന്നു' എന്നത് പിൻവലിച്ചു.", "Okay, I undid 'they replied'."))
    prev = db.row(S.c, "SELECT status FROM case_events WHERE case_id=? AND status!='Resolved' ORDER BY id DESC LIMIT 1", cid)
    back_to = prev["status"] if prev else "Waiting"
    db.update(S.c, "cases", cid, status=back_to)
    _event(S, cid, back_to, "പരിഹരിച്ചു എന്നത് പിൻവലിച്ചു, ആവശ്യം വീണ്ടും തുറന്നു", "Resolved was undone, case reopened")
    _feed(S, "flag", f"തിരുത്ത്: '{c['title_ml']}' പരിഹരിച്ചു എന്നത് അബദ്ധത്തിൽ രേഖപ്പെടുത്തിയതാണ്. ആവശ്യം വീണ്ടും തുറന്നു.",
          f"Correction: '{c['title_en']}' was marked resolved by mistake. The case is open again.")
    return finish(S, ("ശരി, ആവശ്യം വീണ്ടും തുറന്നു.", "Okay, the case is open again."))


# ------------------------------------------------------------------ main entry
LLM_YN = {"consent", "letter_review", "letter_offer", "same_person", "queue_offer", "proposal", "case_confirm", "check_steps",
          "check_result", "check_to_case", "classify_confirm", "guide_steps"}
STAGE_HANDLERS = {
    "consent": on_consent, "declined": on_declined, "ask": on_ask, "confirm": on_confirm, "idle": on_idle,
    "classify_confirm": on_classify_confirm, "cards": on_cards, "letter_offer": on_letter_offer,
    "same_person": on_same_person, "letter_review": on_letter_review, "letter_change": on_letter_change,
    "queue_offer": on_queue_offer, "proposal": on_proposal, "case_pick": on_case_pick, "case_confirm": on_case_confirm,
    "check_steps": on_check_steps, "check_result": on_check_result, "check_to_case": on_check_to_case,
    "delete_confirm": on_delete_confirm,
}


def saved_details(S: Sess) -> dict:
    """Everything saved for this person: the profile, every case's answers, then the case being asked about. Later values win."""
    out = {k: v for k, v in S.ctx["profile"].items() if isinstance(v, dict)}
    for r in db.rows(S.c, "SELECT slots FROM cases WHERE session_id=? ORDER BY id", S.id):
        try:
            out.update({k: v for k, v in json.loads(r["slots"] or "{}").items() if isinstance(v, dict)})
        except ValueError:
            pass
    case = S.ctx.get("case") or {}
    out.update({k: v for k, v in (case.get("slots") or {}).items() if isinstance(v, dict)})
    return out


# Saved answers that identify the person. Before any text goes to the AI model they are swapped for placeholders ([NAME1], [PLACE1] ...)
# and put back into its answer (backend/llm.py, Private), so the model never sees them. Pension type, dates of a problem and so on stay.
PRIVATE_KINDS = {"name": "NAME", "aadhaar_name": "NAME", "passbook_name": "NAME", "local_body": "PLACE", "office": "PLACE",
                 "dob_aadhaar": "DATE", "dob_passbook": "DATE", "family_phone": "NUM", "reference": "NUM"}


def private_values(S: Sess) -> list[tuple[str, str]]:
    out = []
    for k, v in saved_details(S).items():
        kind = PRIVATE_KINDS.get(k)
        if kind:
            out += [(kind, str(v.get(x)).strip()) for x in ("v", "ml", "en") if v.get(x) and len(str(v.get(x)).strip()) >= 3]
    return out


def turn(c, sid: str, inp: dict) -> dict:
    S = Sess(c, sid)
    tok = llm.private_source.set(lambda: private_values(S))       # read when the model is asked, so details saved this turn count too
    try:
        return _turn(S, c, sid, inp)
    finally:
        llm.private_source.reset(tok)


def _turn(S: Sess, c, sid: str, inp: dict) -> dict:
    ctx = S.ctx
    ctx["turns"] += 1
    action = inp.get("action")
    n: dict = {"text": "", "yn": None, "pick": None, "edit": None}
    warn = None
    text, warns = tu.sanitize(inp.get("text") or "")
    if warns:
        warn = SECRET_WARN
    n["text"] = text
    n["recent"] = [{"role": "user" if r.get("role") == "user" else "assistant", "text": tu.sanitize(str(r.get("text", ""))[:200])[0]}
                   for r in (inp.get("recent") or [])[-6:] if isinstance(r, dict)]
    S.recent = n["recent"]
    n["yn"] = tu.yes_no(text) if text else None
    if inp.get("who") in ("pensioner", "caregiver"):                     # the home screen's "Who is using this?" tap (an explicit choice)
        n["who"] = inp["who"]

    # ---- explicit taps -------------------------------------------------
    if action == "answer":
        n["yn"] = inp.get("value")
        n["how"] = "tap"
    elif action == "pick":
        n["pick"] = inp.get("value")
    elif action == "edit":
        n["edit"] = inp.get("value")
    elif action == "later":
        v = finish(S, ("ശരി, പിന്നീട് പറഞ്ഞാൽ മതി. കത്ത് 'ആവശ്യങ്ങൾ' പേജിൽ ഉണ്ട്.",
                       "Okay, tell me later. The letter is on the Cases page."))
        S.save()
        return decorate(S, v)
    elif action == "tick":
        ctx["tick"] = bool(inp.get("value"))
        lv = copy.deepcopy(ctx["last_view"])
        if lv["ui"].get("kind") == "letter":
            lv["ui"]["ticked"] = ctx["tick"]
            lv["ui"].pop("tick_needed", None)
        ctx["last_view"] = lv
        S.save()
        return decorate(S, lv)
    elif action == "set_reference" and inp.get("case_id") is not None:
        v = record_reference(S, int(inp["case_id"]), str(inp.get("value") or ""))
        S.save()
        return decorate(S, v)
    elif action == "enable_family":
        if S.ctx["stage"] != "idle":                  # not in the middle of a question or a letter
            lv = copy.deepcopy(S.ctx["last_view"])
            lv["reply"] = {"ml": "ആദ്യം ഇപ്പോഴത്തെ കാര്യം പൂർത്തിയാക്കൂ, എന്നിട്ട് ഇത് ഓണാക്കാം.", "en": "Please finish what we are doing first, then turn this on."}
            return decorate(S, lv)
        S.ctx["profile"]["family_ok"] = _val("yes", "അതെ, അറിയിക്കാം", "Yes, keep them updated")
        S.ctx["plan"] = ["family_cc", "family_phone"]     # whatever is already known is skipped
        v = advance(S)
        S.save()
        return decorate(S, v)
    elif action == "edit_saved":
        v = begin_edit(S, inp["field"], str(inp.get("value", "")))
        S.save()
        return decorate(S, v)
    elif action in ("case_replied", "case_resolved"):
        v = apply_case_event(S, int(inp["case_id"]), "replied" if action == "case_replied" else "resolved", inp.get("how"))
        S.save()
        return decorate(S, v)
    elif action == "case_undo_replied" or action == "case_reopen":
        v = case_undo(S, int(inp["case_id"]), "replied" if action == "case_undo_replied" else "reopen")
        S.save()
        return decorate(S, v)
    elif action == "open_letter":
        v = open_letter(S, int(inp["letter_id"]))
        S.save()
        return decorate(S, v)
    elif action == "discard_letter":
        L = db.row(S.c, "SELECT * FROM letters WHERE id=? AND session_id=?", int(inp["letter_id"]), S.id)
        if L and L["status"] != "sent":
            db.update(S.c, "letters", L["id"], status="cancelled")
            _feed(S, "flag", "ഡ്രാഫ്റ്റ് ഒഴിവാക്കി.", "The draft was discarded.", L["id"])
        v = finish(S, ("ശരി, ഡ്രാഫ്റ്റ് ഒഴിവാക്കി.", "Okay, the draft is discarded."))
        S.save()
        return decorate(S, v)
    elif action in ("next_steps", "ladder_info"):
        v = next_steps_view(S, int(inp["case_id"]))
        S.save()
        return decorate(S, v)
    elif action == "start_letter":
        c0 = db.row(S.c, "SELECT * FROM cases WHERE id=? AND session_id=?", int(inp["case_id"]), S.id)
        route = inp.get("route") if inp.get("route") in ("delay", "rejection") else "delay"
        if inp.get("kind") == "appeal" and c0 and route == "delay":       # enforced here too, not only by what the buttons show
            if (c0["level"] or 0) >= MAX_APPEAL_LEVEL:
                v = next_steps_view(S, c0["id"])
                S.save()
                return decorate(S, v)
            ok, day = appeal_window(S, c0)
            if not ok and is_board(c0):
                v = finish(S, (BOARD_NOTE[0] + " ഓഫീസിനെ ഓർമ്മിപ്പിക്കാം, അല്ലെങ്കിൽ 'ഇനി എന്ത് ചെയ്യാം?' തൊടൂ.",
                               BOARD_NOTE[1] + " You can remind the office, or tap 'Next steps'."))
                S.save()
                return decorate(S, v)
            if not ok:
                d = _short(S.day_date(day)) if day is not None else ""
                v = finish(S, (f"ഔപചാരിക അപ്പീൽ {d}-ന് തുറക്കും. അതുവരെ ഓഫീസിനെ ഓർമ്മിപ്പിക്കുകയോ പരാതി നൽകുകയോ ചെയ്യാം.",
                               f"The formal appeal opens on {d}. Until then you can remind the office or file a complaint."))
                S.save()
                return decorate(S, v)
        v = start_letter(S, int(inp["case_id"]), inp["kind"], route)
        S.save()
        return decorate(S, v)
    elif action == "next_proposal":
        v = deliver_proposal(S) or ctx["last_view"]
        S.save()
        return decorate(S, v)
    elif action == "delete_request":
        v = ask_delete(S)
        S.save()
        return decorate(S, v)
    elif action == "no_speech":
        v = _unclear(S, reason=inp.get("reason", "empty") if inp.get("reason") in ("quiet", "error") else None)
        S.save()
        return decorate(S, v)

    # ---- global voice commands ---------------------------------------------
    if text and _RE_DELETE.search(text) and ctx["stage"] != "delete_confirm":
        v = ask_delete(S)
        S.save()
        return decorate(S, v)
    if warns and not text:  # OTP / password said aloud: drop it and warn
        lv = copy.deepcopy(ctx["last_view"])
        v = _v(S, SECRET_WARN[0] + " " + lv["reply"]["ml"], SECRET_WARN[1] + " " + lv["reply"]["en"], None, lv["ui"])
        S.save()
        return decorate(S, v)

    stage = ctx["stage"]
    if text and stage in CANCELLABLE and (_RE_CANCEL.search(text) or phrasebook.matches("cancel", text)):
        v = abandon(S)
        S.save()
        return decorate(S, v)
    back = action == "back" or bool(text and stage not in NO_BACK and tu.is_back(text))
    v = None
    if not back and n["yn"] == "keep":                                   # "I don't want any changes"
        if stage == "letter_change":
            back = True
        elif stage == "letter_review":
            v = letter_view(S, ("ശരി, കത്തിൽ മാറ്റമില്ല.", "Okay, no changes to the letter."))
        else:
            n["yn"] = "no"
    if back:
        v = go_back(S)
    elif v is None:
        if action == "answer" and n["yn"] == "again" or (stage == "declined" and n["pick"] == "again"):
            v = on_declined(S, n)
        else:
            v = STAGE_HANDLERS[stage](S, n)
    if v.get("deleted"):
        return v
    if warn:
        v["reply"]["ml"] = warn[0] + " " + v["reply"]["ml"]
        v["reply"]["en"] = warn[1] + " " + v["reply"]["en"]
        S.ctx["last_view"]["reply"] = v["reply"]
    S.save()
    return decorate(S, v)


DEMOS = {
    "pension_stopped": "My fisheries pension stopped two months ago.",
    "mustering": "മസ്റ്ററിംഗ് ചെയ്യാനുണ്ട്, എന്താണ് ചെയ്യേണ്ടത്?",
    "document": "I need to submit my income certificate before the deadline.",
    "complaint": "I want to make a complaint about the panchayat office.",
}


def new_demo_session(c, user_id: int, scenario: str) -> tuple[str, dict, str]:
    """Quick demo: an example pensioner (Mary, Kodungallur) is filled in, consent is recorded as a demo, and the first sentence of
    the chosen situation has already been said. Returns (session_id, view, that sentence)."""
    text = DEMOS.get(scenario, DEMOS["pension_stopped"])
    sid = new_session(c, user_id)
    S = Sess(c, sid)
    S.consent = json.dumps({"given": True, "at": S.today().isoformat(), "how": "quick demo"})
    S.ctx["profile"] = {"role": _val("pensioner", "പെൻഷൻകാരൻ", "Pensioner"), "name": _val("Mary"), "local_body": places.value("Kodungallur") or _val("Kodungallur"),
                        "family_ok": _val("yes", "അതെ, അറിയിക്കാം", "Yes, keep them updated")}
    S.ctx["demo"] = scenario
    act_greet(S)
    S.save()
    return sid, turn(c, sid, {"text": text}), text


def new_fresh_demo_session(c, user_id: int) -> tuple[str, dict]:
    """The "Example · Mary" demo card: an example pensioner (Mary, Kodungallur) with consent given and no history, waiting for the problem."""
    sid = new_session(c, user_id)
    S = Sess(c, sid)
    S.consent = json.dumps({"given": True, "at": S.today().isoformat(), "how": "demo"})
    S.ctx["profile"] = {"role": _val("pensioner", "പെൻഷൻകാരൻ", "Pensioner"), "name": _val("Mary"), "local_body": places.value("Kodungallur") or _val("Kodungallur"),
                        "family_ok": _val("yes", "അതെ, അറിയിക്കാം", "Yes, keep them updated")}
    act_greet(S)
    S.save()
    return sid, resume(c, sid)


def stt_mode(c, sid: str) -> str:
    """Names and places are transcribed in one script (Malayalam) so one name is not half Malayalam, half English letters.
    Everything else keeps 'codemix', which leaves English words in English."""
    try:
        S = Sess(c, sid)
    except KeyError:
        return "codemix"
    cur = S.ctx.get("cur")
    if S.ctx.get("stage") in ("ask", "confirm") and cur in FIELDS and (FIELDS[cur].kind == "name" or cur == "local_body"):
        return "transcribe"
    return "codemix"


def resume(c, sid: str) -> dict:
    S = Sess(c, sid)
    lv = copy.deepcopy(S.ctx["last_view"])
    if S.ctx["turns"] > 0:
        lv["reply"]["ml"] = "നമുക്ക് നിർത്തിയിടത്തുനിന്ന് തുടരാം. " + lv["reply"]["ml"]
        lv["reply"]["en"] = "Let us continue where we stopped. " + lv["reply"]["en"]
        lv["resumed"] = True
    return decorate(S, lv)


def _short(d: date) -> str:
    return f"{d.day:02d}/{d.month:02d}/{d.year}"


def next_step(S: Sess, cs: dict, rem: list[dict]) -> dict:
    """What happens next for one case, in plain words (both languages), and whether it needs the person now."""
    st, kinds = cs["status"], [l["kind"] for l in cs["letters"] if l["status"] == "sent"]
    waiting_letter = any(l["status"] in ("drafted", "approved", "changes_requested") for l in cs["letters"])
    out = lambda ml, en, needs=False: {"ml": ml, "en": en, "needs_you": needs}
    if st == "Resolved":
        return out("പരിഹരിച്ചു. ഇനി ഒന്നും ചെയ്യാനില്ല.", "Resolved. Nothing more to do.")
    if waiting_letter:
        return out("ഒരു കത്ത് നിങ്ങളുടെ 'ശരി'ക്കായി കാത്തിരിക്കുന്നു. 'കത്ത് കാണിക്കൂ' എന്ന് പറയൂ.", "A letter is waiting for your yes. Say 'show me the letter'.", True)
    if cs["replied"]:
        return out("മറുപടി വന്നതായി രേഖപ്പെടുത്തി. പ്രശ്നം തീർന്നാൽ 'പ്രശ്നം തീർന്നു' എന്ന് പറയൂ.", "A reply came. When the problem is fixed, say 'it is fixed'.")
    if st == "Escalated":
        n = cs.get("level") or 0
        if n == 0:                      # only an appeal against a rejection has been sent
            return out("അപ്പീൽ അയച്ചു. ജില്ലാ കളക്ടറുടെ തീരുമാനത്തിനായി കാത്തിരിക്കുന്നു.", "Appeal sent. Waiting for the District Collector's decision.")
        if n < MAX_APPEAL_LEVEL:
            d = _short(S.day_date((cs.get("level_day") or S.off) + 30))
            return out(f"{letters.appeal_name_ml(n)} അയച്ചു. {d}-നകം ഫലമില്ലെങ്കിൽ {letters.appeal_name_ml(n + 1)} നൽകാം.",
                       f"{letters.appeal_name_en(n).capitalize()} sent. If there is no result by {d}, the {letters.appeal_name_en(n + 1)} is next.")
        return out("റിവിഷൻ ഹർജി അയച്ചു. കമ്മീഷന്റെ തീരുമാനത്തിനായി കാത്തിരിക്കുന്നു; ഇനിയുള്ള വഴികൾക്ക് 'ഇനി എന്ത് ചെയ്യാം?' തൊടൂ.",
                   "Revision petition sent. Waiting for the Commission's decision; tap 'Next steps' for the next options.")
    if cs["type"] in ("pension_stopped", "complaint") and cs["submitted_day"] is not None:
        el = S.off - cs["submitted_day"]
        svc = policy.value("pension_authority", "service_days")
        opens = _short(S.day_date(cs["submitted_day"] + svc))
        if is_board(cs):                                   # a Board pension: follow-up, then Next steps; no LSGD appeal date
            if el >= 15 and "followup" not in kinds:
                return out(f"{tu.ml_number(el)} ദിവസമായിട്ടും മറുപടിയില്ല. ഒരു ഓർമ്മപ്പെടുത്തൽ കത്ത് എഴുതാൻ തയ്യാറാണ്.",
                           f"No reply after {el} days. A follow-up letter is ready to write.", True)
            if "followup" in kinds:
                return out("ഓർമ്മപ്പെടുത്തൽ കത്ത് അയച്ചു. ഇനിയും മറുപടിയില്ലെങ്കിൽ 'ഇനി എന്ത് ചെയ്യാം?' തൊടൂ.",
                           "Follow-up sent. If there is still no reply, tap 'Next steps'.")
        elif el >= svc and "appeal" not in kinds:
            return out(f"{tu.ml_number(el)} ദിവസമായിട്ടും മറുപടിയില്ല. ഔപചാരിക ഒന്നാം അപ്പീൽ തയ്യാറാക്കാം.", f"No reply after {el} days. The formal first appeal is ready to prepare.", True)
        elif el >= 15 and "followup" not in kinds:
            return out(f"{tu.ml_number(el)} ദിവസമായിട്ടും മറുപടിയില്ല. ഒരു ഓർമ്മപ്പെടുത്തൽ കത്ത് എഴുതാൻ തയ്യാറാണ്. ഔപചാരിക അപ്പീൽ {opens}-ന് തുറക്കും.",
                       f"No reply after {el} days. A follow-up letter is ready to write. The formal appeal opens on {opens}.", True)
        elif "followup" in kinds:
            return out(f"ഓർമ്മപ്പെടുത്തൽ കത്ത് അയച്ചു. ഔപചാരിക ഒന്നാം അപ്പീൽ {opens}-ന് തുറക്കും.", f"Follow-up sent. The formal first appeal opens on {opens}.")
        d = _short(S.day_date(cs["submitted_day"] + 15))
        return out(f"മറുപടിക്കായി കാത്തിരിക്കുന്നു. {d}-ന് ഞാൻ വീണ്ടും നോക്കും.", f"Waiting for a reply. I will check again on {d}.")
    if cs["type"] == "document_due":
        dl = _document_deadline(S, cs["id"])
        if dl and dl[2] < S.today():
            ml, en = _deadline_text(S, *dl)
            return out(ml, en, True)
    coming = sorted((r for r in rem if r["case_id"] == cs["id"] and not r["fired"]), key=lambda r: r["due_day"])
    if coming:
        r = coming[0]; d = _short(S.day_date(r["due_day"]))
        return out(f"അടുത്ത ഓർമ്മപ്പെടുത്തൽ {d}-ന്: {r['text_ml']}", f"Next reminder on {d}: {r['text_en']}")
    return out("സേവ് ചെയ്തു. ഇപ്പോൾ മറ്റൊന്നും ചെയ്യേണ്ടതില്ല.", "Saved. Nothing more is needed right now.")


# ------------------------------------------------------------------ next steps: what else can be done (always available on a chased case)
_GRIEVANCE_STEPS_ML = [
    "മൊബൈൽ നമ്പർ ഉപയോഗിച്ച് കെ-സ്മാർട്ടിൽ ലോഗിൻ ചെയ്യൂ.",
    "'PGR & Complaints' തുറന്ന് പ്ലസ് (+) ബട്ടൺ അമർത്തൂ.",
    "വിഷയവും ഉപവിഭാഗവും തിരഞ്ഞെടുക്കൂ ('സാമൂഹ്യ സുരക്ഷാ പെൻഷൻ').",
    "പ്രശ്നം വിവരിക്കൂ; അപേക്ഷയുടെ റഫറൻസ് ഉണ്ടെങ്കിൽ നൽകൂ.",
    "'Applying Self' അല്ലെങ്കിൽ 'Applying for other Person' തിരഞ്ഞെടുക്കൂ.",
    "ജില്ല, തദ്ദേശ സ്ഥാപനം, വാർഡ്, ഓഫീസ് എന്നിവ നൽകൂ.",
    "രേഖകൾ അപ്‌ലോഡ് ചെയ്യൂ.",
    "പരിശോധിച്ച് പ്രഖ്യാപനം പൂർത്തിയാക്കൂ.",
    "സമർപ്പിച്ച് കിട്ടുന്ന അക്നോളജ്മെന്റ് സൂക്ഷിക്കൂ."]


def finish_with_guide(S: Sess, statement: tuple, steps: list, outro: tuple) -> dict:
    """End a case by explaining what happens next, then walking through the practical steps one at a time ("Done?"), not as a tick list.
    If another problem is waiting in the queue, that offer comes first and the steps are only mentioned in the explanation."""
    v = finish(S, statement)
    if v["stage"] != "idle":
        return v
    return start_guide(S, [(x["ml"], x["en"]) for x in steps], (statement[0], statement[1]), outro)


def start_guide(S: Sess, steps: list, intro: tuple, outro: tuple) -> dict:
    """Walk through a list of instructions one at a time and ask "Done?" after each (the same way the status check does), instead of a tick list."""
    S.ctx["guide"] = {"steps": steps, "i": 0, "intro": list(intro), "outro": list(outro)}
    return guide_view(S)


def guide_view(S: Sess) -> dict:
    g = S.ctx["guide"]
    i, n = g["i"], len(g["steps"])
    ml, en = g["steps"][i]
    pre_ml, pre_en = (g["intro"][0] + " ", g["intro"][1] + " ") if i == 0 else ("", "")
    ml = f"{pre_ml}ഘട്ടം {tu.ml_number(i + 1)} / {tu.ml_number(n)}. {ml} കഴിഞ്ഞാൽ 'കഴിഞ്ഞു' എന്ന് പറയൂ."
    en = f"{pre_en}Step {i + 1} of {n}. {en.rstrip('.')}. Say 'done' when you have finished."
    return _v(S, ml, en, "guide_steps", {"kind": "yesno", "yes": {"ml": "കഴിഞ്ഞു", "en": "Done"}, "no": {"ml": "പറ്റുന്നില്ല", "en": "I can't"},
                                         "progress": {"i": i + 1, "n": n}})


def _new_problem_during_steps(S: Sess, inp: dict) -> dict | None:
    """Someone in the middle of a step-by-step guide types a different problem instead of "Done": leave the guide and start that problem."""
    text = inp.get("text", "")
    if not text or len(text.split()) < 2:
        return None
    res = llm.classify(text)
    if res["case_type"] != "unsupported" and res["confidence"] >= 0.75 and not res["unclear"]:
        S.ctx["guide"] = None
        return start_case(S, res["case_type"], res["slots"], text)
    return None


def on_guide_steps(S: Sess, inp: dict) -> dict:
    g = S.ctx.get("guide")
    yn = inp.get("yn")
    if not g:
        return _unclear(S, inp.get("text", ""))
    if yn == "yes":
        g["i"] += 1
        if g["i"] < len(g["steps"]):
            return guide_view(S)
        S.ctx["guide"] = None
        return finish(S, tuple(g["outro"]))
    if yn in ("no", "change"):
        S.ctx["guide"] = None
        return finish(S, ("സാരമില്ല. ഒരു കുടുംബാംഗത്തിന്റെ സഹായത്തോടെയോ അക്ഷയ കേന്ദ്രത്തിൽ പോയോ ഇത് ചെയ്യാം. ഏത് സമയത്തും 'ഇനി എന്ത് ചെയ്യാം?' എന്നതിൽ നിന്ന് വീണ്ടും തുടങ്ങാം.",
                          "That is fine. A family member or the Akshaya centre can help you with this. You can start again any time from 'Next steps'."))
    return _new_problem_during_steps(S, inp) or _unclear(S, inp.get("text", ""))


def next_steps_view(S: Sess, cid: int) -> dict:
    """What can be done next on a chased case: the formal appeal when its time has come, an appeal against a rejection, a grievance,
    an RTI application, free legal help. Always reachable, so nobody is left without a next move."""
    c = db.row(S.c, "SELECT * FROM cases WHERE id=? AND session_id=?", cid, S.id)
    if not c:
        return finish(S, ("ആ ആവശ്യം കണ്ടെത്താനായില്ല.", "I could not find that case."))
    S.ctx["ns_case"] = cid
    lvl = c["level"] or 0
    btns: list[dict] = []
    note_ml = note_en = ""
    letters_rows = db.rows(S.c, "SELECT kind,status,route FROM letters WHERE case_id=?", cid)
    pending = any(l["status"] in ("drafted", "approved", "changes_requested") for l in letters_rows)
    board = is_board(c)
    if board:
        note_ml, note_en = " " + BOARD_NOTE[0], " " + BOARD_NOTE[1]
    elif lvl >= MAX_APPEAL_LEVEL:
        note_ml, note_en = " ഔപചാരിക അപ്പീലിന്റെ എല്ലാ ഘട്ടങ്ങളും കഴിഞ്ഞു.", " Every step of the formal appeal chain has been used."
    elif not pending:
        ok, day = appeal_window(S, c)
        if ok:
            nm = {0: ("ഒന്നാം അപ്പീൽ", "first appeal"), 1: ("രണ്ടാം അപ്പീൽ", "second appeal")}.get(lvl, ("റിവിഷൻ ഹർജി", "revision petition"))
            btns.append({"value": "appeal", "ml": f"ഔപചാരിക {nm[0]} നൽകൂ", "en": f"File the formal {nm[1]}"})
        elif day is not None:
            d = _short(S.day_date(day))
            note_ml, note_en = f" ഔപചാരിക അപ്പീൽ {d}-ന് തുറക്കും.", f" The formal appeal opens on {d}."
    if board:
        btns.append({"value": "cm", "ml": "മുഖ്യമന്ത്രിയുടെ പരാതി സംവിധാനം", "en": "Chief Minister's grievance system"})
    elif not pending and not any(l["kind"] == "appeal" and l["route"] == "rejection" and l["status"] == "sent" for l in letters_rows):
        btns.append({"value": "rejection", "ml": "അപേക്ഷ നിരസിച്ചോ? കളക്ടർക്ക് അപ്പീൽ നൽകൂ", "en": "Application rejected? Appeal to the District Collector"})
    btns += ([] if board else [{"value": "grievance", "ml": "പരാതി സമർപ്പിക്കുക", "en": "File a grievance"}]) + [
             {"value": "rti", "ml": "വിവരാവകാശ അപേക്ഷ", "en": "Request official information (RTI)"},
             {"value": "legal", "ml": "നിയമസഹായം നേടുക", "en": "Get legal assistance"}]
    if board:
        ml, en = "ഇനി ചെയ്യാവുന്ന വഴികൾ ഇവയാണ്." + note_ml, "Here is what you can do next." + note_en
    else:
        ml = ("ഇനി ചെയ്യാവുന്ന വഴികൾ ഇവയാണ്. പരാതിയോ വിവരാവകാശ അപേക്ഷയോ നൽകുന്നത് ഔപചാരിക അപ്പീലിന്റെ സമയപരിധി നീട്ടില്ല എന്ന് ഓർക്കണം." + note_ml)
        en = ("Here is what you can do next. Remember that filing a grievance or an RTI application does not extend the deadline for a formal appeal." + note_en)
    return _v(S, ml, en, "next_steps", {"kind": "buttons", "buttons": btns})


def on_next_steps(S: Sess, inp: dict) -> dict:
    pick, cid = inp.get("pick"), S.ctx.get("ns_case")
    if not cid or pick is None:
        return _unclear(S, inp.get("text", ""))
    if pick == "appeal":
        c = db.row(S.c, "SELECT * FROM cases WHERE id=? AND session_id=?", cid, S.id)
        if c and (c["level"] or 0) < MAX_APPEAL_LEVEL and appeal_window(S, c)[0]:
            return create_letter(S, "appeal", cid, "delay")
        return next_steps_view(S, cid)
    c = db.row(S.c, "SELECT * FROM cases WHERE id=? AND session_id=?", cid, S.id)
    if pick in ("rejection", "grievance") and c and is_board(c):     # local-body routes: not for a Board pension
        return next_steps_view(S, cid)
    if pick == "rejection":
        return create_letter(S, "appeal", cid, "rejection")
    if pick == "cm":
        g = policy.value("grievance_cm")
        return finish(S, (f"മുഖ്യമന്ത്രിയുടെ പൊതുജന പരാതി പരിഹാര സംവിധാനത്തിൽ പരാതി നൽകാം: cmo.kerala.gov.in വഴി ഓൺലൈനായി, അല്ലെങ്കിൽ ഹെൽപ്പ്ലൈൻ "
                          f"{tu.spoken_ref(g['helpline'])} വിളിച്ച്. ഏകദേശം {tu.ml_number(g['decided_within_days'])} ദിവസത്തിനുള്ളിൽ തീരുമാനമാകും; "
                          "ഡോക്കറ്റ് നമ്പറും രജിസ്റ്റർ ചെയ്ത മൊബൈൽ നമ്പറും ഉപയോഗിച്ച് നില അറിയാം.",
                          f"You can complain to the Chief Minister's Public Grievance Redressal System: online at cmo.kerala.gov.in, or by calling the helpline "
                          f"{g['helpline']}. It decides in about {g['decided_within_days']} days, and you can track it with the docket number and the registered mobile number."))
    if pick == "grievance":
        g = policy.value("grievance_cm")
        steps = [(ml, en[:1].upper() + en[1:]) for ml, en in zip(_GRIEVANCE_STEPS_ML, policy.value("grievance_ksmart", "steps"))]
        intro = ("കെ-സ്മാർട്ടിലെ പൊതുജന പരാതി പരിഹാര സംവിധാനത്തിൽ (PGR) പരാതി നൽകാൻ ഞാൻ ഓരോ ഘട്ടമായി പറഞ്ഞുതരാം. മകനോ മകളോ ആണ് നൽകുന്നതെങ്കിൽ 'Applying for other Person' തിരഞ്ഞെടുക്കാം.",
                 "I will take you through filing a grievance on K-SMART Public Grievance Redressal (PGR), one step at a time. If a son or daughter files it, choose 'Applying for other Person'.")
        outro = ("പരാതി സമർപ്പിച്ചു, നന്നായി! കിട്ടിയ അക്നോളജ്മെന്റ് സൂക്ഷിക്കൂ. "
                 f"ഇതിന് പുറമെ മുഖ്യമന്ത്രിയുടെ പൊതുജന പരാതി പരിഹാര സംവിധാനത്തിലും പരാതി നൽകാം: ഏകദേശം {tu.ml_number(g['decided_within_days'])} ദിവസത്തിനകം തീരുമാനം ഉണ്ടാകും, "
                 f"ഡോക്കറ്റ് നമ്പറും രജിസ്റ്റർ ചെയ്ത മൊബൈൽ നമ്പറും ഉപയോഗിച്ച് നില അറിയാം, ഹെൽപ്പ്ലൈൻ {tu.spoken_ref(g['helpline'])}. തൃപ്തിയില്ലെങ്കിൽ അതേ ഹെൽപ്പ്ലൈനിൽ വിളിച്ച് ഇനി എന്ത് ചെയ്യാമെന്ന് ചോദിക്കാം.",
                 "The grievance is filed, well done! Keep the acknowledgement you received. "
                 f"You can also use the Chief Minister's Public Grievance Redressal System: it decides in about {g['decided_within_days']} days, you can track it with the docket number and the registered mobile number, "
                 f"and the helpline is {g['helpline']}. If you are not satisfied, call the same helpline and ask what you can do next.")
        return start_guide(S, steps, intro, outro)
    if pick == "legal":
        la = policy.value("legal_aid")
        return finish(S, (f"മുതിർന്ന പൗരന്മാർക്കായി കേരള സ്റ്റേറ്റ് ലീഗൽ സർവീസസ് അതോറിറ്റിക്ക് 'വയോനന്മ' എന്ന പദ്ധതിയുണ്ട്. നിങ്ങളുടെ ജില്ലാ ലീഗൽ സർവീസസ് അതോറിറ്റിയോട് അതിനെക്കുറിച്ച് ചോദിക്കാം. "
                          f"ദേശീയ നിയമസഹായ ഹെൽപ്പ്ലൈൻ {tu.spoken_ref(la['national_helpline'])} ആണ്. അർഹതയുണ്ടോ എന്ന് അതോറിറ്റിയാണ് തീരുമാനിക്കുന്നത്.",
                          f"For senior citizens the Kerala State Legal Services Authority has a programme called Vayonanma. Ask your District Legal Services Authority about it. "
                          f"The national legal aid helpline is {la['national_helpline']}. The authority decides whether you qualify."))
    if pick == "rti":
        return start_rti(S, cid)
    return _unclear(S, inp.get("text", ""))


STAGE_HANDLERS["next_steps"] = on_next_steps
STAGE_HANDLERS["guide_steps"] = on_guide_steps


def start_rti(S: Sess, parent_cid: int) -> dict:
    """A new case of its own: an RTI application about the pension, written from what the app already knows."""
    p = db.row(S.c, "SELECT * FROM cases WHERE id=? AND session_id=?", parent_cid, S.id)
    slots = {}
    if p:
        ps = json.loads(p["slots"] or "{}")
        if ps.get("pension_type"):
            slots["pension_type"] = ps["pension_type"]
    S.ctx["case"] = {"type": "rti_request", "slots": slots, "prefill": {}, "flags": [], "case_id": None}
    return create_letter(S, "initial")


def case_actions(S: Sess, cs: dict) -> list[dict]:
    """The buttons a case card shows, decided here so the wording fits the situation. `do` is what the client sends back."""
    st, cid = cs["status"], cs["id"]
    sent = [l["kind"] for l in cs["letters"] if l["status"] == "sent"]
    out: list[dict] = []

    def add(key, ml, en, do, primary=False, confirm=False):
        out.append({"key": key, "ml": ml, "en": en, "do": do, "primary": primary, "confirm": confirm})
    for l in cs["letters"]:
        if l["status"] in ("drafted", "approved", "changes_requested"):
            add("review", "ഡ്രാഫ്റ്റ് നോക്കൂ", "Review draft", {"action": "open_letter", "letter_id": l["id"]}, True)
            add("discard", "ഡ്രാഫ്റ്റ് ഒഴിവാക്കൂ", "Discard draft", {"action": "discard_letter", "letter_id": l["id"]}, confirm=True)
    if st == "Drafted" and not cs["letters"] and cs["type"] in ("pension_stopped", "complaint", "rti_request"):
        # the draft was discarded (or never finished): a new letter can be written from the details already saved
        add("write", "കത്ത് തയ്യാറാക്കൂ", "Write the letter", {"action": "start_letter", "case_id": cid, "kind": "initial"}, True)
    if st == "Resolved":
        add("reopen", "വീണ്ടും തുറക്കൂ", "Reopen", {"action": "case_reopen", "case_id": cid})
        return out
    chase = cs["type"] in ("pension_stopped", "complaint") and "initial" in sent
    pending_letter = any(l["status"] in ("drafted", "approved", "changes_requested") for l in cs["letters"])
    if chase and not cs["replied"]:
        add("replied", "മറുപടി വന്നു", "A reply came", {"action": "case_replied", "case_id": cid}, confirm=True)
    if cs["replied"]:
        add("undo_replied", "മറുപടി വന്നില്ല", "Undo: no reply yet", {"action": "case_undo_replied", "case_id": cid})
    if chase and st in ("Submitted", "Waiting") and "followup" not in sent and not pending_letter and not cs["replied"]:
        add("followup", "ഓഫീസിനെ ഓർമ്മിപ്പിക്കൂ (ഓർമ്മപ്പെടുത്തൽ കത്ത്)", "Remind the office (follow-up letter)", {"action": "start_letter", "case_id": cid, "kind": "followup"})
    lvl = cs.get("level") or 0
    if chase and not pending_letter and lvl < MAX_APPEAL_LEVEL and appeal_window(S, cs)[0]:      # the formal appeal, once its time has come
        add("appeal", {0: "ഒന്നാം അപ്പീൽ നൽകൂ", 1: "രണ്ടാം അപ്പീൽ നൽകൂ"}.get(lvl, "റിവിഷൻ ഹർജി നൽകൂ"),
            {0: "File the first appeal", 1: "File the second appeal"}.get(lvl, "File the revision petition"),
            {"action": "start_letter", "case_id": cid, "kind": "appeal"}, primary=False)
    if chase and not pending_letter:                     # always there: appeal on a rejection, grievance, RTI and legal help
        add("next_steps", "ഇനി എന്ത് ചെയ്യാം?", "Next steps", {"action": "next_steps", "case_id": cid}, primary=lvl >= MAX_APPEAL_LEVEL)
    for k, ml, en in DONE_HOW.get(cs["type"], []):
        add("done_" + k, ml, en, {"action": "case_resolved", "case_id": cid, "how": k}, confirm=True)
    if cs["type"] not in DONE_HOW:                       # a kind of case with no specific wording still needs a way to be closed
        add("done", "പൂർത്തിയായി എന്ന് രേഖപ്പെടുത്തൂ", "Mark as done", {"action": "case_resolved", "case_id": cid}, confirm=True)
    return out


def snapshot(c, sid: str) -> dict:
    S = Sess(c, sid)
    cases = db.rows(c, "SELECT * FROM cases WHERE session_id=? ORDER BY id DESC", sid)
    for cs in cases:
        cs["slots"] = json.loads(cs["slots"] or "{}")
        cs["flags"] = cs["slots"].pop("_flags", None) or []
        cs["status_ml"] = STATUS_ML[cs["status"]]
        cs["events"] = db.rows(c, "SELECT * FROM case_events WHERE case_id=? ORDER BY id", cs["id"])
        for e in cs["events"]:
            e["date"] = {"iso": S.day_date(e["day"] or 0).isoformat(), "ml": tu.ml_date(S.day_date(e["day"] or 0)), "en": tu.en_date(S.day_date(e["day"] or 0))}
        cs["letters"] = db.rows(c, "SELECT id,kind,status,reference,flag_note,level,route,body,body_en,created_day,sent_day,approved_by,approved_day FROM letters WHERE case_id=? AND status!='cancelled' ORDER BY id", cs["id"])
        for l in cs["letters"]:             # every letter of the case, sent or draft, so the person can read it again any time
            d = S.day_date((l["sent_day"] if l["sent_day"] is not None else l["created_day"]) or 0)
            l["date"] = {"iso": d.isoformat(), "ml": tu.ml_date(d), "en": tu.en_date(d)}
            if l["approved_day"] is not None:
                a = S.day_date(l["approved_day"])
                l["approved"] = {"by": l["approved_by"], "iso": a.isoformat(), "ml": tu.ml_date(a), "en": tu.en_date(a)}
    rem = db.rows(c, "SELECT * FROM reminders WHERE session_id=? ORDER BY due_day", sid)
    for r in rem:
        r["date"] = {"iso": S.day_date(r["due_day"]).isoformat(), "ml": tu.ml_date(S.day_date(r["due_day"])), "en": tu.en_date(S.day_date(r["due_day"]))}
    attention = []
    for cs in cases:
        cs["next"] = next_step(S, cs, rem)
        cs["actions"] = case_actions(S, cs)
        cs["filing"] = filing.pack(cs, S.ctx["profile"], S.prof("role"))     # how to file it yourself: portal, details to copy, documents
        cs["level"] = cs.get("level") or 0
        if cs["next"]["needs_you"]:
            attention.append({"case_id": cs["id"], "ml": cs["next"]["ml"], "en": cs["next"]["en"]})
    feed = db.rows(c, "SELECT * FROM feed WHERE session_id=? ORDER BY id", sid)
    for f in feed:
        f["date"] = {"iso": S.day_date(f["day"] or 0).isoformat(), "ml": tu.ml_date(S.day_date(f["day"] or 0)), "en": tu.en_date(S.day_date(f["day"] or 0))}
        if f["letter_id"]:
            L = db.row(c, "SELECT id,body,body_en,status,flag_note FROM letters WHERE id=?", f["letter_id"])
            f["letter"] = L
    return {"cases": cases, "reminders": rem, "attention": attention, "feed": feed, "family": S.family, "mode": S.mode, "improve": bool(S.ctx.get("improve")), "ai_off": bool(S.ctx.get("ai_off")),
            "ai": llm.provider() is not None or bool(S.ctx.get("ai_off")), "day": S.off,
            "telegram": {"on": telegram.enabled(), "linked": telegram.linked(c, sid)},
            "today": {"iso": S.today().isoformat(), "ml": tu.ml_date(S.today()), "en": tu.en_date(S.today())}}
