"""Real family updates on Telegram (optional: only when TELEGRAM_BOT_TOKEN is set).

What the family member gets: the same updates as the simulated WhatsApp view (a draft is ready, a letter was filed, a case was resolved),
in English and Malayalam, and for a draft the Malayalam letter with its English meaning and a "Flag a mistake" button. They can flag,
never approve: only the pensioner's own yes sends a letter.

How a family member is linked: the pensioner (or a helper) opens the Family tab and shows a QR code. It opens the bot with a one-time code
that works once, for 15 minutes; pressing Start links that Telegram chat to this conversation. /stop in Telegram, "Stop Telegram updates"
in the app, turning family updates off, or "Delete my data" ends it.

How it talks to Telegram: long polling (getUpdates) from a background task, so no webhook and no public address are needed; the same code
runs on a laptop and on the server. Messages wait in a small outbox and are sent by that task, so a slow or failing Telegram never slows
the conversation. Two copies of the app must not poll the same bot at once (Telegram answers 409); the loop then waits and tries again.

Stored: the Telegram chat id per linked conversation, unsent outbox messages, and unused link codes. Nothing else from Telegram (no names,
no phone numbers). All of it is erased with the conversation."""
from __future__ import annotations

import logging
import os
import secrets
import time

import httpx

from . import db, metrics

log = logging.getLogger("pension_sahayi.telegram")

LINK_MINUTES = 15
NOTE_MINUTES = 10           # how long the bot waits for the note after "Flag a mistake" is tapped
MAX_TRIES = 5               # an outbox message is dropped after this many failed sends
POLL_S = 20                 # long-poll wait inside getUpdates
# The tables (tg_links, tg_chats, tg_outbox) are created with the others in backend/db.py.


class Conflict(Exception):
    """Another copy of the app is polling the same bot (Telegram answered 409)."""


def token() -> str:
    return os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()


def enabled() -> bool:
    return bool(token())


def _api(method: str, **params) -> dict:
    """One Bot API call. Raises on a network error or when Telegram says ok=false."""
    r = httpx.post(f"https://api.telegram.org/bot{token()}/{method}", json=params, timeout=POLL_S + 15 if method == "getUpdates" else 15)
    if r.status_code == 409:
        raise Conflict()
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram {method}: {str(data.get('description', ''))[:120]}")
    return data.get("result")


_username: str | None = None


def bot_username() -> str:
    global _username
    if not _username:
        _username = _api("getMe")["username"]
    return _username


# ------------------------------------------------------------------ linking
def new_link(c, sid: str) -> dict:
    """A one-time code for this conversation, as a t.me link and a QR grid (rows of "0"/"1") that the page draws."""
    import segno
    c.execute("DELETE FROM tg_links WHERE expires < ?", (time.time(),))
    code = secrets.token_urlsafe(12)
    c.execute("INSERT INTO tg_links VALUES (?,?,?)", (code, sid, time.time() + LINK_MINUTES * 60))
    url = f"https://t.me/{bot_username()}?start={code}"
    qr = ["".join("1" if px else "0" for px in row) for row in segno.make(url, error="m").matrix]
    return {"url": url, "qr": qr, "minutes": LINK_MINUTES, "bot": bot_username()}


def linked(c, sid: str) -> int:
    return c.execute("SELECT COUNT(*) FROM tg_chats WHERE session_id=?", (sid,)).fetchone()[0]


def unlink(c, sid: str) -> int:
    """The pensioner stops Telegram updates: each linked chat is told, then forgotten."""
    chats = [r[0] for r in c.execute("SELECT chat_id FROM tg_chats WHERE session_id=?", (sid,))]
    for chat in chats:
        _queue_to(c, sid, chat, "Telegram updates were stopped from the app. You will not get more messages about this case.\n"
                                "ആപ്പിൽ നിന്ന് ടെലിഗ്രാം അറിയിപ്പുകൾ നിർത്തി. ഈ കേസിനെക്കുറിച്ച് ഇനി സന്ദേശങ്ങൾ വരില്ല.")
    c.execute("DELETE FROM tg_chats WHERE session_id=?", (sid,))
    return len(chats)


def forget(c, sid: str) -> None:
    """Delete my data: everything Telegram-related for this conversation, unsent messages included."""
    for t in ("tg_links", "tg_chats", "tg_outbox"):
        c.execute(f"DELETE FROM {t} WHERE session_id=?", (sid,))


# ------------------------------------------------------------------ outgoing
def queue(c, sid: str, kind: str, ml: str, en: str, letter_id: int | None = None) -> None:
    """Called for every family-feed line (only written when family updates are on). Queued only if someone is linked."""
    if kind == "family_ack" or not enabled() or not linked(c, sid):
        return
    c.execute("INSERT INTO tg_outbox(session_id, text, letter_id, created) VALUES (?,?,?,?)",
              (sid, f"{en}\n{ml}", letter_id if kind == "draft" else None, time.time()))


def _queue_to(c, sid: str, chat: int, text: str) -> None:
    c.execute("INSERT INTO tg_outbox(session_id, chat_id, text, created) VALUES (?,?,?,?)", (sid, chat, text, time.time()))


def _message(c, row: dict) -> tuple[str, dict | None]:
    """The text to send, and the Flag button for a draft that can still be changed."""
    text = row["text"]
    if not row["letter_id"]:
        return text, None
    L = db.row(c, "SELECT body, body_en, status FROM letters WHERE id=? AND session_id=?", row["letter_id"], row["session_id"])
    if not L:
        return text, None
    text += ("\n\n— കത്ത് (ഓഫീസിനുള്ളത്) —\n" + (L["body"] or "") + "\n\n— English meaning —\n" + (L["body_en"] or "")
             + "\n\nSimulated: nothing is filed with any office from here. Only the pensioner can approve and send.")
    if L["status"] in ("sent", "cancelled", "approved"):
        return text, None
    return text, {"inline_keyboard": [[{"text": "Flag a mistake · തെറ്റ് ചൂണ്ടിക്കാട്ടുക", "callback_data": f"f:{row['letter_id']}"}]]}


def drain(limit: int = 30) -> int:
    """Send what is waiting. A message that keeps failing is dropped after MAX_TRIES. Returns how many were sent."""
    sent = 0
    with db.conn() as c:
        rows = db.rows(c, "SELECT * FROM tg_outbox ORDER BY id LIMIT ?", limit)
        for row in rows:
            chats = [row["chat_id"]] if row["chat_id"] else [r[0] for r in c.execute("SELECT chat_id FROM tg_chats WHERE session_id=?", (row["session_id"],))]
            text, buttons = _message(c, row)
            try:
                for chat in chats:
                    params = {"chat_id": chat, "text": text[:4000]}
                    if buttons:
                        params["reply_markup"] = buttons
                    _api("sendMessage", **params)
                    sent += 1
                c.execute("DELETE FROM tg_outbox WHERE id=?", (row["id"],))
                metrics.event("telegram: sent")
            except Exception as e:
                tries = row["tries"] + 1
                if tries >= MAX_TRIES:
                    c.execute("DELETE FROM tg_outbox WHERE id=?", (row["id"],))
                    metrics.event("telegram: dropped")
                else:
                    c.execute("UPDATE tg_outbox SET tries=? WHERE id=?", (tries, row["id"]))
                log.warning("Telegram send failed (%s), try %d", type(e).__name__, tries)
                break                       # Telegram is struggling: try the rest later
    return sent


# ------------------------------------------------------------------ incoming
WELCOME = ("Linked. You will get updates about {name}'s pension case here: drafts, filed letters and results. You can flag a mistake "
           "in a draft, but only {name} can approve or send a letter. Send /stop to stop.\n"
           "ബന്ധിപ്പിച്ചു. {name}-ന്റെ പെൻഷൻ കേസിന്റെ വിവരങ്ങൾ ഇവിടെ ലഭിക്കും. ഡ്രാഫ്റ്റിലെ തെറ്റ് ചൂണ്ടിക്കാട്ടാം; കത്ത് അംഗീകരിക്കാനും അയയ്ക്കാനും "
           "{name}-ന് മാത്രമേ കഴിയൂ. നിർത്താൻ /stop അയയ്ക്കൂ.")
EXPIRED = ("This link has expired or was already used. Ask for a new code in the app's Family tab.\n"
           "ഈ ലിങ്ക് കാലഹരണപ്പെട്ടു അല്ലെങ്കിൽ ഉപയോഗിച്ചു കഴിഞ്ഞു. ആപ്പിലെ കുടുംബം ടാബിൽ നിന്ന് പുതിയ കോഡ് എടുക്കൂ.")
HELP = ("This bot sends a family member updates about a pension case from the Pension Sahayi app. To link, scan the code in the app's "
        "Family tab. /stop ends the updates.\n"
        "പെൻഷൻ സഹായി ആപ്പിലെ കേസിന്റെ വിവരങ്ങൾ കുടുംബാംഗത്തിന് അയയ്ക്കുന്ന ബോട്ട്. ബന്ധിപ്പിക്കാൻ ആപ്പിലെ കുടുംബം ടാബിലെ കോഡ് സ്കാൻ ചെയ്യൂ. /stop അയച്ചാൽ നിർത്തും.")
STOPPED = "Stopped. You will not get more messages.\nനിർത്തി. ഇനി സന്ദേശങ്ങൾ വരില്ല."
ASK_NOTE = ("What should be changed? Reply with a short message, or send /skip to flag it without a note.\n"
            "എന്താണ് മാറ്റേണ്ടത്? ഒരു ചെറിയ സന്ദേശം അയയ്ക്കൂ, അല്ലെങ്കിൽ കുറിപ്പില്ലാതെ /skip അയയ്ക്കൂ.")
FLAGGED = ("Flagged. {name} will see it in the app before anything is sent.\n"
           "ചൂണ്ടിക്കാട്ടി. അയയ്ക്കുന്നതിന് മുമ്പ് {name} ഇത് ആപ്പിൽ കാണും.")
NOT_OPEN = ("This letter can no longer be changed (it was already sent or withdrawn).\n"
            "ഈ കത്ത് ഇനി മാറ്റാനാവില്ല (അയച്ചു അല്ലെങ്കിൽ പിൻവലിച്ചു).")


def _name(c, sid: str) -> str:
    import json
    r = db.row(c, "SELECT ctx FROM sessions WHERE id=?", sid)
    try:
        prof = json.loads(r["ctx"]).get("profile", {}) if r else {}
        v = prof.get("name")
        name = (v.get("v") if isinstance(v, dict) else v) or ""
    except Exception:
        name = ""
    return (name.split() or ["the pensioner"])[0]


def handle(update: dict, flag) -> None:
    """One update from getUpdates. `flag(sid, letter_id, note)` records a flag the same way the app's Flag button does; returns False
    if the letter can no longer be changed."""
    msg, cb = update.get("message"), update.get("callback_query")
    with db.conn() as c:
        if cb:
            chat = ((cb.get("message") or {}).get("chat") or {}).get("id")
            data = str(cb.get("data") or "")
            try:
                _api("answerCallbackQuery", callback_query_id=cb.get("id"))
            except Exception:
                pass
            if not chat or not data.startswith("f:") or not data[2:].isdigit():
                return
            lid = int(data[2:])
            row = db.row(c, "SELECT t.session_id FROM tg_chats t JOIN letters l ON l.session_id=t.session_id WHERE t.chat_id=? AND l.id=?", chat, lid)
            if not row:
                return
            c.execute("UPDATE tg_chats SET pending_letter=?, pending_until=? WHERE chat_id=? AND session_id=?",
                      (lid, time.time() + NOTE_MINUTES * 60, chat, row["session_id"]))
            _queue_to(c, row["session_id"], chat, ASK_NOTE)
            return
        if not msg or (msg.get("chat") or {}).get("type") != "private":
            return                                  # groups and channels are ignored: updates are for one person
        chat, text = msg["chat"]["id"], str(msg.get("text") or "").strip()
        if text.startswith("/start"):
            code = text[6:].strip()
            link = db.row(c, "SELECT * FROM tg_links WHERE code=?", code) if code else None
            if not link or link["expires"] < time.time():
                if link:
                    c.execute("DELETE FROM tg_links WHERE code=?", (code,))
                _send_now(chat, EXPIRED if code else HELP)
                return
            c.execute("DELETE FROM tg_links WHERE code=?", (code,))
            c.execute("INSERT OR REPLACE INTO tg_chats(chat_id, session_id, linked) VALUES (?,?,?)", (chat, link["session_id"], time.time()))
            metrics.event("telegram: linked")
            _queue_to(c, link["session_id"], chat, WELCOME.format(name=_name(c, link["session_id"])))
            return
        if text.startswith("/stop"):
            n = c.execute("DELETE FROM tg_chats WHERE chat_id=?", (chat,)).rowcount
            _send_now(chat, STOPPED if n else HELP)
            return
        pend = db.row(c, "SELECT session_id, pending_letter FROM tg_chats WHERE chat_id=? AND pending_letter IS NOT NULL AND pending_until>? "
                         "ORDER BY pending_until DESC LIMIT 1", chat, time.time())
        if pend and text:
            c.execute("UPDATE tg_chats SET pending_letter=NULL, pending_until=NULL WHERE chat_id=?", (chat,))
            sid, lid = pend["session_id"], pend["pending_letter"]
            note = "" if text.startswith("/skip") else text[:300]
        elif text:
            _send_now(chat, HELP)
            return
        else:
            return
    ok = flag(sid, lid, note)                       # outside the connection above: flag() opens its own, under the session's lock
    with db.conn() as c:
        _queue_to(c, sid, chat, FLAGGED.format(name=_name(c, sid)) if ok else NOT_OPEN)


def _send_now(chat: int, text: str) -> None:
    """Replies to someone who is not (or no longer) linked to any conversation, so there is no session to queue under."""
    try:
        _api("sendMessage", chat_id=chat, text=text)
    except Exception as e:
        log.warning("Telegram reply failed (%s)", type(e).__name__)


def poll_once(offset: int, flag) -> int:
    """One long poll. Returns the next offset. Each update is handled on its own, so one bad update cannot block the others."""
    updates = _api("getUpdates", offset=offset, timeout=POLL_S, allowed_updates=["message", "callback_query"]) or []
    for u in updates:
        offset = max(offset, int(u.get("update_id", 0)) + 1)
        try:
            handle(u, flag)
        except Exception as e:
            log.warning("Telegram update skipped (%s)", type(e).__name__)
    return offset
