"""Phone-number login with a one-time code sent by SMS (Twilio), or a prototype mode where nothing is sent.

- OTP_MODE=auto (default): real SMS codes when TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN are set with either TWILIO_VERIFY_SID (Twilio
  Verify writes, sends and checks the code: the only way a trial account can send one) or TWILIO_FROM_NUMBER (our own message), else prototype.
  OTP_MODE=sms forces real codes; OTP_MODE=prototype forces prototype (no SMS, any 6 digits are accepted).
- A code is 6 random digits, kept only as an HMAC (never the digits), valid 5 minutes, 5 tries, then a new one is needed. A new code
  can be asked for after 30 seconds, at most 5 an hour per number.
- The phone number is never stored: only an HMAC of it (to recognise the person) and its last three digits (to show).
- The three made-up numbers (PROTOTYPE_ACCOUNTS) cannot receive an SMS: they always open their ready-made demo accounts with any
  6 digits, so a demo never depends on a phone.
- A successful login returns a random token (kept hashed on the server, valid 30 days) that the browser sends on every call.
"""
from __future__ import annotations

import hashlib
import hmac
import logging
import math
import os
import re
import secrets
import time

import httpx

from . import db
from .textutil import to_ascii_digits

log = logging.getLogger("pension_sahayi.auth")
TOKEN_TTL = 30 * 86400
PROTOTYPE_ACCOUNTS = {"9000000001": "mary", "9000000002": "rahul", "9000000003": "lakshmi"}


def _secret() -> bytes:
    env = os.environ.get("APP_SECRET")
    if env:
        return env.encode()
    path = db.DB_PATH.parent / ".secret"          # generated once, kept next to the database
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path.read_text().strip().encode()


CODE_TTL, MAX_TRIES, RESEND_AFTER, MAX_SENDS_HOUR = 300, 5, 30, 5
TWILIO_KEYS = ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER")


def _use_verify() -> bool:
    return bool(os.environ.get("TWILIO_VERIFY_SID"))


def verify_mode() -> str:
    mode = os.environ.get("OTP_MODE", "auto").lower()
    if mode == "prototype":
        return "prototype"
    keys = all(os.environ.get(k) for k in TWILIO_KEYS[:2]) and (_use_verify() or bool(os.environ.get("TWILIO_FROM_NUMBER")))
    return "sms" if keys else "prototype"


def _twilio_error(r) -> str:
    try:
        j = r.json()
    except ValueError:
        j = {}
    code, msg = j.get("code"), str(j.get("message", ""))
    log.warning("Twilio refused: HTTP %s, code %s: %s", r.status_code, code, msg[:160])
    if code == 60203:                                      # Verify: too many codes to this number
        return "limit"
    if code in (21608, 21610, 21614, 572002, 572006, 60410) or "verified" in msg.lower() or "trial" in msg.lower():
        return "trial"
    return "send"


def _verify(path: str, data: dict) -> tuple[int, dict | str]:
    """Twilio Verify. Returns (http status, json) or (0, "send") when it could not be reached."""
    sid, tok = os.environ.get("TWILIO_ACCOUNT_SID", ""), os.environ.get("TWILIO_AUTH_TOKEN", "")
    try:
        r = httpx.post(f"https://verify.twilio.com/v2/Services/{os.environ['TWILIO_VERIFY_SID']}/{path}", auth=(sid, tok), data=data, timeout=10)
    except httpx.HTTPError:
        return 0, "send"
    if r.status_code >= 300:
        return r.status_code, _twilio_error(r)
    return r.status_code, r.json()


def _send_sms(to: str, body: str) -> str | None:
    """Send one SMS through Twilio. Returns None when it was accepted, otherwise a short reason ("trial", "send")."""
    sid, tok, frm = (os.environ.get(k, "") for k in TWILIO_KEYS)
    try:
        r = httpx.post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json", auth=(sid, tok),
                       data={"To": "+91" + to, "From": frm, "Body": body}, timeout=10)
    except httpx.HTTPError:
        return "send"
    if r.status_code < 300:
        return None
    return _twilio_error(r)


def normalize_phone(raw: str) -> str | None:
    d = re.sub(r"\D", "", to_ascii_digits(raw or ""))
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    return d if re.fullmatch(r"[6-9]\d{9}", d) else None


def _h(label: str, value: str) -> str:
    return hmac.new(_secret(), f"{label}:{value}".encode(), hashlib.sha256).hexdigest()


def phone_key(phone: str) -> str:
    return _h("phone", phone)


def request_code(c, phone: str, origin: str | None = None) -> dict:
    """Send a sign-in code by SMS (or, in prototype mode and for the made-up demo numbers, send nothing)."""
    if verify_mode() == "prototype" or phone in PROTOTYPE_ACCOUNTS:
        return {"ok": True, "mode": "prototype"}
    key, now = phone_key(phone), time.time()
    row = db.row(c, "SELECT sent_at, sends, window_start FROM auth_codes WHERE phone_key=?", key)
    if row and row["sent_at"] and now - row["sent_at"] < RESEND_AFTER:
        return {"ok": False, "error": "wait", "wait": max(1, math.ceil(RESEND_AFTER - (now - row["sent_at"])))}
    start, sends = (row["window_start"], row["sends"]) if row and row["window_start"] and now - row["window_start"] < 3600 else (now, 0)
    if sends >= MAX_SENDS_HOUR:
        return {"ok": False, "error": "limit"}
    if _use_verify():                                    # Twilio makes, sends and later checks the code; we keep only that one was sent
        st, out = _verify("Verifications", {"To": "+91" + phone, "Channel": "sms"})
        if isinstance(out, str):
            return {"ok": False, "error": out}
        c.execute("INSERT OR REPLACE INTO auth_codes(phone_key,code_hash,expires,tries,sent_at,sends,window_start) VALUES (?,?,?,?,?,?,?)",
                  (key, "verify", now + 600, 0, now, sends + 1, start))
        return {"ok": True, "mode": "sms", "last3": phone[-3:]}
    code = f"{secrets.randbelow(10**6):06d}"
    body = f"Pension Sahayi sign-in code: {code}\nValid for 5 minutes. Never share it with anyone."
    m = re.fullmatch(r"https://([a-z0-9.-]+)(:\d+)?", (origin or "").lower())
    if m:
        body += f"\n\n@{m[1]} #{code}"                    # lets Android Chrome offer to fill the code in (WebOTP)
    err = _send_sms(phone, body)
    if err:
        return {"ok": False, "error": err}
    c.execute("INSERT OR REPLACE INTO auth_codes(phone_key,code_hash,expires,tries,sent_at,sends,window_start) VALUES (?,?,?,?,?,?,?)",
              (key, _h("code", key + ":" + code), now + CODE_TTL, 0, now, sends + 1, start))
    return {"ok": True, "mode": "sms", "last3": phone[-3:]}


def _check_sms_code(c, phone: str, code: str) -> str | None:
    """None when the code is right (and then it is used up), else "wrong", "expired" or "tries"."""
    key = phone_key(phone)
    row = db.row(c, "SELECT code_hash, expires, tries FROM auth_codes WHERE phone_key=?", key)
    if not row or not row["code_hash"] or row["expires"] < time.time():
        return "expired"
    if row["tries"] >= MAX_TRIES:
        return "tries"
    if row["code_hash"] == "verify":
        st, out = _verify("VerificationCheck", {"To": "+91" + phone, "Code": code})
        if st == 404:                                     # Twilio no longer has it: expired, used, or too many tries
            c.execute("UPDATE auth_codes SET code_hash=NULL, expires=0 WHERE phone_key=?", (key,))
            return "expired"
        if isinstance(out, str):
            return "send" if out == "send" else "wrong"
        if out.get("status") == "approved":
            c.execute("UPDATE auth_codes SET code_hash=NULL, expires=0 WHERE phone_key=?", (key,))
            return None
        c.execute("UPDATE auth_codes SET tries=tries+1 WHERE phone_key=?", (key,))
        return "tries" if row["tries"] + 1 >= MAX_TRIES else "wrong"
    if not hmac.compare_digest(row["code_hash"], _h("code", key + ":" + code)):
        c.execute("UPDATE auth_codes SET tries=tries+1 WHERE phone_key=?", (key,))
        return "tries" if row["tries"] + 1 >= MAX_TRIES else "wrong"
    c.execute("UPDATE auth_codes SET code_hash=NULL, expires=0 WHERE phone_key=?", (key,))
    return None


def verify_code(c, phone: str, code: str) -> dict:
    """Check the code: in SMS mode against the one sent; in prototype mode (and for the demo numbers) any 6 digits."""
    code = re.sub(r"\D", "", to_ascii_digits(code or ""))
    if len(code) != 6:
        return {"ok": False, "error": "wrong"}
    if verify_mode() == "sms" and phone not in PROTOTYPE_ACCOUNTS:
        err = _check_sms_code(c, phone, code)
        if err:
            return {"ok": False, "error": err}
    key = phone_key(phone)
    u = db.row(c, "SELECT id FROM users WHERE phone_key=?", key)
    uid = u["id"] if u else db.insert(c, "users", phone_key=key, last3=phone[-3:], seed=PROTOTYPE_ACCOUNTS.get(phone))
    token = secrets.token_urlsafe(32)
    c.execute("INSERT INTO auth_tokens(token_hash,user_id,expires) VALUES (?,?,?)",
              (hashlib.sha256(token.encode()).hexdigest(), uid, time.time() + TOKEN_TTL))
    return {"ok": True, "token": token, "user_id": uid, "last3": phone[-3:]}


def create_demo_user(c, seed: str | None = None) -> dict:
    """A private, throw-away account for a demo card (no phone number, no code). Logs in like anyone else. With `seed` ("mary", "rahul",
    "lakshmi") it starts with that person's ready-made history, as its own copy, so visitors never share or disturb each other's demo."""
    uid = db.insert(c, "users", phone_key="demo:" + secrets.token_hex(12), last3="demo", seed=seed)
    token = secrets.token_urlsafe(32)
    c.execute("INSERT INTO auth_tokens(token_hash,user_id,expires) VALUES (?,?,?)",
              (hashlib.sha256(token.encode()).hexdigest(), uid, time.time() + 86400))
    return {"user_id": uid, "token": token}


def current_user(c, authorization: str | None) -> dict | None:
    m = re.match(r"Bearer\s+(\S+)$", authorization or "")
    if not m:
        return None
    t = db.row(c, "SELECT user_id, expires FROM auth_tokens WHERE token_hash=?", hashlib.sha256(m[1].encode()).hexdigest())
    if not t or t["expires"] < time.time():
        return None
    return db.row(c, "SELECT id, last3, seed FROM users WHERE id=?", t["user_id"])


def logout(c, authorization: str | None) -> None:
    m = re.match(r"Bearer\s+(\S+)$", authorization or "")
    if m:
        c.execute("DELETE FROM auth_tokens WHERE token_hash=?", (hashlib.sha256(m[1].encode()).hexdigest(),))
