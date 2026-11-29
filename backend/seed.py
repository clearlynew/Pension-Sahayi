"""Ready-made PROTOTYPE accounts, so a judge can open three different people and see history without typing a thing.

Everything here is made by the app's own functions (the same ones a real conversation uses), with the simulated clock set to
a past day, so letters, references, reminders and the family feed look exactly like genuine use. All data is invented.
"""
from __future__ import annotations

import json
from datetime import timedelta

from . import db, flow, places
from .flow import Sess, _val

ACCOUNTS = {
    "mary": {"phone": "9000000001", "name_en": "Mary", "note": "pensioner; fisheries pension stopped, letter sent, follow-up due"},
    "rahul": {"phone": "9000000002", "name_en": "Rahul (caregiver for Kunjamma)", "note": "caregiver; mustering + a draft complaint"},
    "lakshmi": {"phone": "9000000003", "name_en": "Lakshmi Devi", "note": "pensioner; escalated complaint, one resolved case"},
}

YES = _val("yes", "അതെ, അറിയിക്കാം", "Yes, keep them updated")


def _profile(S: Sess, role: str, name: str, body: str) -> None:
    r = {"pensioner": _val("pensioner", "പെൻഷൻകാരൻ", "Pensioner"), "caregiver": _val("caregiver", "സഹായി / കുടുംബാംഗം", "Caregiver / family")}[role]
    S.ctx["profile"] = {"role": r, "name": _val(name), "local_body": places.value(body) or _val(body), "family_ok": YES}
    S.consent = json.dumps({"given": True, "at": S.today().isoformat(), "how": "prototype account"})


def _case(S: Sess, ctype: str, slots: dict) -> None:
    S.ctx["case"] = {"type": ctype, "slots": slots, "prefill": {}, "flags": [], "case_id": None}


def _send(S: Sess, kind: str, case_id: int | None = None) -> int:
    v = flow.create_letter(S, kind, case_id)
    flow.finalize(S, db.next_reference(S.c))
    return v["ui"]["letter"]["id"]


def _day(S: Sess, d: int) -> None:
    S.off = d


def _fisheries(S: Sess) -> dict:
    return {"pension_type": _val("fisheries", "ഫിഷറീസ് (മത്സ്യത്തൊഴിലാളി) പെൻഷൻ", "Fisheries pension"),
            "aadhaar_name": _val("Mary Joseph"), "passbook_name": _val("Mary Joseph"),
            "month_stopped": _val("2026-10", "ഒക്ടോബർ 2026", "October 2026")}


def _build(S: Sess, who: str) -> None:
    base = flow.base_today()
    if who == "mary":
        _profile(S, "pensioner", "Mary", "Kodungallur")
        _day(S, -19)
        _case(S, "pension_stopped", _fisheries(S))
        _send(S, "initial")                       # sent 19 days ago -> the day-15 follow-up is due now
        _day(S, -4)
        _case(S, "document_due", {"document": _val("income certificate", "വരുമാന സർട്ടിഫിക്കറ്റ്", "Income certificate"),
                                  "deadline": _val((base + timedelta(days=24)).isoformat())})
        flow.act_document(S)
    elif who == "rahul":
        _profile(S, "caregiver", "Kunjamma", "Thrissur")
        _day(S, -6)
        _case(S, "mustering_due", {"akshaya_reach": _val("no", "ഇല്ല, എത്താൻ കഴിയില്ല", "No, I cannot")})
        _send(S, "initial")                       # cannot reach the centre: the home-mustering request to the Secretary
        _day(S, -2)
        _case(S, "complaint", {"office": _val("Thrissur Corporation pension section", "തൃശ്ശൂർ കോർപ്പറേഷൻ പെൻഷൻ വിഭാഗം",
                                              "Thrissur Corporation pension section"),
                               "issue": _val("pension not received for two months", "രണ്ട് മാസമായി പെൻഷൻ ലഭിച്ചിട്ടില്ല", "pension not received for two months"),
                               "since_when": _val("two months", "രണ്ട് മാസമായി", "two months"),
                               "desired_action": _val("release the pending pension", "കുടിശ്ശിക പെൻഷൻ അനുവദിക്കണം", "release the pending pension")})
        flow.create_letter(S, "initial")          # left as a DRAFT: waiting for the pensioner's yes
    elif who == "lakshmi":
        _profile(S, "pensioner", "Lakshmi Devi", "Kozhikode")
        _day(S, -90)
        _case(S, "pension_stopped", {"pension_type": _val("widow", "വിധവ പെൻഷൻ", "Widow pension"),
                                     "aadhaar_name": _val("Lakshmi Devi"), "passbook_name": _val("Lakshmi Devi"),
                                     "month_stopped": _val("2026-07", "ജൂലൈ 2026", "July 2026")})
        old = _send(S, "initial")
        cid = db.row(S.c, "SELECT case_id FROM letters WHERE id=?", old)["case_id"]
        _day(S, -75)
        flow._set_status(S, cid, "Resolved", "പരിഹരിച്ചു - പെൻഷൻ പുനഃസ്ഥാപിച്ചു", "Resolved - pension restored")
        db.update(S.c, "cases", cid, replied=1)
        _day(S, -52)
        _case(S, "complaint", {"office": _val("Kozhikode Corporation", "കോഴിക്കോട് കോർപ്പറേഷൻ", "Kozhikode Corporation"),
                               "issue": _val("welfare pension is paid late every month", "ക്ഷേമ പെൻഷൻ എല്ലാ മാസവും വൈകിയാണ് കിട്ടുന്നത്", "welfare pension is paid late every month"),
                               "since_when": _val("four months", "നാല് മാസമായി", "four months"),
                               "desired_action": _val("pay on time", "കൃത്യസമയത്ത് നൽകണം", "pay on time")})
        _send(S, "initial")
        cid = db.row(S.c, "SELECT id FROM cases WHERE session_id=? AND type='complaint'", S.id)["id"]
        _day(S, -36)
        _send(S, "followup", cid)
        _day(S, -9)
        _send(S, "appeal", cid)


def build_session(c, user_id: int, who: str) -> str:
    """A fresh session for a prototype account, filled with that person's history."""
    sid = flow.new_session(c, user_id)
    S = Sess(c, sid)
    _build(S, who)
    S.off = 0
    S.ctx.update(case=None, plan=[], cur=None, cand=None, fails=0, letter_id=None, tick=False, hist=[], proposals=[])
    flow.process_time(S)
    v = flow.deliver_proposal(S) or flow.act_greet(S)
    S.ctx["last_view"] = v
    S.save()
    return sid
