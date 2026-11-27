"""Prototype phone-number login.

This is a PROTOTYPE sign-in: it looks like phone number + SMS code, but no SMS is sent and ANY 6-digit code is accepted.
(Production would send a real one-time code through an SMS provider; that is deliberately not built here.)

- The phone number is never stored: only an HMAC of it (to recognise the person) and its last three digits (to show).
- Three fixed numbers open ready-made accounts with history (see PROTOTYPE_ACCOUNTS and the README); any other number
  gets a fresh, empty account.
- A successful login returns a random token (kept hashed on the server, valid 30 days) that the browser sends on every call.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import time

from . import db
from .textutil import to_ascii_digits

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


def verify_mode() -> str:
    return "prototype"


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


def request_code(c, phone: str) -> dict:
    """Prototype: nothing is sent."""
    return {"ok": True, "mode": "prototype"}


def verify_code(c, phone: str, code: str) -> dict:
    """Prototype: any 6 digits are accepted."""
    code = re.sub(r"\D", "", to_ascii_digits(code or ""))
    if len(code) != 6:
        return {"ok": False, "error": "wrong"}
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
