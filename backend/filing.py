"""The filing pack: everything a person (or a helper) needs to file a case's letter themselves, because the app files nothing with the
government. Where to file, the portal buttons, the details to copy in the order the K-SMART grievance form asks for them, the documents
to keep ready, and the place to save the reference number the portal gives back.

Every fact comes from backend/policy.json (with its source) or from what the person told the app. Nothing here is guessed: the ward
number, which the app never asks, is left for the person to fill in, and the document list says the office may ask for more."""
from __future__ import annotations

from . import places, policy

KSMART = "https://ksmart.lsgkerala.gov.in"                 # K-SMART, the local bodies' portal (grievances, RTI): Information Kerala Mission
STATUS_PORTAL = "https://" + policy.value("status_check", "url")
BOARDS = {"fisheries"}                                     # Welfare Fund Board pensions: the Board's own office, not the local body

_STOPPED = {"pension_stopped", "doorstep_ended"}


def _letter(case: dict) -> dict | None:
    """The letter to file: the newest one waiting to be filed or already sent, else the newest draft."""
    ls = [l for l in case.get("letters") or [] if l.get("status") != "cancelled"]
    for want in (("approved", "sent"), ("drafted", "changes_requested")):
        hit = [l for l in ls if l.get("status") in want]
        if hit:
            return hit[-1]
    return None


def _where(case: dict, lb: dict | None, letter: dict) -> dict:
    t, board = case["type"], (case["slots"].get("pension_type") or {}).get("v") in BOARDS
    if letter.get("kind") == "appeal":             # an appeal goes to the authority it is addressed to; no source says K-SMART's grievance form takes it
        return {"how": "appeal", "ml": "ഈ അപ്പീൽ കത്തിന്റെ മുകളിൽ പേരുള്ള ഓഫീസിലേക്ക് നേരിട്ടോ തപാലിലോ നൽകൂ. ഒരു പകർപ്പ് സൂക്ഷിക്കൂ, രസീത് ചോദിക്കൂ.",
                "en": "Take or post this appeal to the office named at the top of the letter. Keep a copy and ask for a receipt."}
    lbn = (lb or {}).get("ml") or "പഞ്ചായത്ത് / നഗരസഭ", (lb or {}).get("en") or "your panchayat or municipality"
    if t == "pension_stopped" and board:
        return {"how": "office", "ml": "ഫിഷറീസ് പെൻഷൻ ബോർഡിന്റേതാണ്, കെ-സ്മാർട്ട് വഴിയല്ല. ഈ കത്തും രേഖകളുമായി ഫിഷറീസ് ബോർഡ് ജില്ലാ ഓഫീസിൽ നേരിട്ട് നൽകൂ.",
                "en": "A fisheries pension belongs to the Fisheries Board, not K-SMART. Take this letter and the documents to the Fisheries Board district office in person."}
    if t in ("mustering_due", "document_due"):
        return {"how": "akshaya", "ml": "ഇത് അക്ഷയ കേന്ദ്രം വഴിയാണ് നൽകുന്നത്. ഈ കത്തും രേഖകളുമായി അടുത്തുള്ള അക്ഷയ കേന്ദ്രത്തിൽ പോകൂ.",
                "en": "This goes in through an Akshaya centre. Take this letter and the documents to the nearest Akshaya centre."}
    return {"how": "ksmart", "ml": f"കെ-സ്മാർട്ടിലെ പരാതി (PGR) വിഭാഗത്തിൽ ഓൺലൈനായി നൽകാം, അല്ലെങ്കിൽ {lbn[0]} ഓഫീസിലെ ഫ്രണ്ട് ഓഫീസിൽ നേരിട്ട് നൽകാം.",
            "en": f"File it online in K-SMART's grievance section (PGR), or hand it in at the front office of {lbn[1]}."}


def _documents(case: dict, letter: dict | None) -> list[dict]:
    t, sl = case["type"], case["slots"]
    board = (sl.get("pension_type") or {}).get("v") in BOARDS
    out = []

    def add(key, ml, en):
        out.append({"key": key, "ml": ml, "en": en})
    if letter:
        add("letter", "ഈ കത്ത് (അച്ചടിച്ചതോ ഫോണിൽ സേവ് ചെയ്തതോ)", "This letter (printed, or saved on the phone)")
    add("aadhaar", "ആധാർ കാർഡ് (കാണിക്കാൻ; നമ്പർ ആരോടും പറയരുത്)", "Aadhaar card (to show; never tell anyone the number)")
    if t in _STOPPED or (t == "complaint"):
        add("passbook", "പെൻഷൻ വരുന്ന ബാങ്ക് അക്കൗണ്ടിന്റെ പാസ്ബുക്ക്", "Passbook of the bank account the pension is paid into")
    if t == "pension_stopped" and board:
        add("pension_passbook", "പെൻഷൻ പാസ്ബുക്ക്", "Pension passbook")
    if t == "pension_stopped" and (case.get("flags") or sl.get("aadhaar_name") and sl.get("passbook_name") and sl["aadhaar_name"].get("v") != sl["passbook_name"].get("v")):
        add("aadhaar_fixed", "പേര് തിരുത്തിയ ശേഷമുള്ള ആധാർ കാർഡ്", "The Aadhaar card after the name is corrected")
    if t == "document_due" and sl.get("document"):
        add("document", sl["document"]["ml"], sl["document"]["en"])
    if t == "rti_request":
        fee = policy.value("rti", "fee_inr")
        add("rti_fee", f"₹{fee} ഫീസ് (ബിപിഎൽ ആണെങ്കിൽ റേഷൻ കാർഡ് പോലെ തെളിവ്; ഫീസ് വേണ്ട)", f"The ₹{fee} fee (or proof of BPL, such as the ration card: no fee)")
    if letter and letter.get("kind") in ("appeal", "followup"):
        add("earlier", "ആദ്യത്തെ കത്തിന്റെ റഫറൻസ് നമ്പറോ അക്നോളജ്മെന്റോ", "The reference number or acknowledgement of the first letter")
    if t == "complaint":
        add("reply", "ഓഫീസിൽ നിന്ന് കിട്ടിയ മറുപടിയോ രസീതോ, ഉണ്ടെങ്കിൽ", "Any reply or receipt you got from the office")
    return out


def pack(case: dict, profile: dict, role: str | None) -> dict | None:
    """The filing pack for one case (a snapshot case: type, slots, letters, reference), or None when there is no letter to file."""
    letter = _letter(case)
    if not letter:
        return None
    lb_en = (profile.get("local_body") or {}).get("v") or (profile.get("local_body") or {}).get("en")
    lb = {"ml": (profile.get("local_body") or {}).get("ml") or lb_en, "en": lb_en} if lb_en else None
    d = places.district_of(lb_en) if lb_en else None
    name = (profile.get("name") or {}).get("en") or ""
    where = _where(case, lb, letter)
    ref = case.get("reference")
    official = ref if ref and not policy.is_internal_reference(ref) else None
    portals = []
    if where["how"] == "ksmart":
        portals.append({"key": "ksmart", "url": KSMART, "ml": "കെ-സ്മാർട്ട് തുറക്കൂ", "en": "Open K-SMART"})
    if case["type"] in _STOPPED and where["how"] != "office":          # the status site lists local-body pensions, not a Welfare Fund Board's
        portals.append({"key": "status", "url": STATUS_PORTAL, "ml": "പെൻഷൻ നില നോക്കൂ (Pension Thirachil)", "en": "Check the pension status (Pension Thirachil)"})
    fields = []
    if where["how"] == "ksmart":                   # in the order the K-SMART grievance form asks (K-SMART PGR user manual, policy "grievance_ksmart")
        g = policy.value("grievance_ksmart")
        other = role == "caregiver"

        def f(key, ml, en, val_ml, val_en=None, hint=None):
            fields.append({"key": key, "label": {"ml": ml, "en": en}, "value": {"ml": val_ml, "en": val_en if val_en is not None else val_ml}, "hint": hint})
        f("subject", "വിഷയം (തിരഞ്ഞെടുക്കൂ)", "Subject (choose)", g["internal_category"])
        f("description", "പരാതിയുടെ വിവരണം", "Describe the issue", letter.get("body") or "", letter.get("body_en") or letter.get("body") or "")
        if official:
            f("reference", "മുമ്പത്തെ അപേക്ഷയുടെ റഫറൻസ്", "Earlier application reference", official)
        f("applicant", "ആര് വേണ്ടി", "Applying as", g["applicant_types"][1 if other else 0])
        if other and name:
            f("for_whom", "പെൻഷൻകാരുടെ പേര്", "Pensioner's name", (profile.get("name") or {}).get("ml") or name, name)
        if d:
            f("district", "ജില്ല", "District", d["ml"], d["en"])
        if lb:
            f("local_body", "തദ്ദേശ സ്ഥാപനം", "Local body", lb["ml"], lb["en"])
        f("ward", "വാർഡ്", "Ward", "", "", {"ml": "ആപ്പിന് അറിയില്ല; പഞ്ചായത്ത് ഓഫീസിൽ ചോദിക്കാം.", "en": "The app does not know it; the panchayat office can tell you."})
        f("office", "ഓഫീസ് / വിഭാഗം", "Office / section", "ക്ഷേമ പെൻഷൻ വിഭാഗം", "Welfare pension section")
    return {"case_id": case["id"], "letter_id": letter["id"], "letter_status": letter.get("status"), "where": where, "portals": portals,
            "fields": fields, "documents": _documents(case, letter), "reference": official,
            "can_record": letter.get("status") in ("approved", "sent")}
