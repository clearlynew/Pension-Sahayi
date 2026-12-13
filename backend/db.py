"""SQLite storage. Only confirmed details are stored - never raw transcripts,
audio, full Aadhaar numbers, OTPs or passwords (a sign-in code is kept only as a keyed hash, for 5 minutes, see backend/auth.py). (One opt-in exception: misread sentences, scrubbed, see backend/misreads.py.)
For Telegram family updates only the linked chat id is kept (backend/telegram.py)."""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.environ.get("PS_DB", Path(__file__).resolve().parent.parent / "data" / "pension.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(
  id TEXT PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, consent TEXT, ctx TEXT NOT NULL,
  day_offset INTEGER DEFAULT 0, submit_mode TEXT DEFAULT 'direct', lang TEXT DEFAULT 'ml', user_id INTEGER REFERENCES users(id));
-- The phone number itself is never stored: only a keyed hash (to recognise the person) and the last three digits (to show).
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT, phone_key TEXT UNIQUE NOT NULL, last3 TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, seed TEXT);
CREATE TABLE IF NOT EXISTS auth_tokens(token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), expires REAL);
CREATE TABLE IF NOT EXISTS auth_codes(phone_key TEXT PRIMARY KEY, code_hash TEXT, expires REAL, tries INTEGER DEFAULT 0, sent_at REAL, sends INTEGER DEFAULT 0, window_start REAL);
CREATE TABLE IF NOT EXISTS cases(
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(id), type TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('Drafted','Submitted','Waiting','Escalated','Resolved')),
  slots TEXT DEFAULT '{}', title_ml TEXT, title_en TEXT, office TEXT, reference TEXT,
  replied INTEGER DEFAULT 0, submitted_day INTEGER, followup_proposed INTEGER DEFAULT 0,
  appeal_proposed INTEGER DEFAULT 0, created_day INTEGER DEFAULT 0, simulated INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS case_events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, case_id INTEGER NOT NULL REFERENCES cases(id), day INTEGER, status TEXT, note_ml TEXT, note_en TEXT);
CREATE TABLE IF NOT EXISTS letters(
  id INTEGER PRIMARY KEY AUTOINCREMENT, case_id INTEGER NOT NULL REFERENCES cases(id), session_id TEXT NOT NULL REFERENCES sessions(id),
  kind TEXT NOT NULL CHECK (kind IN ('initial','followup','appeal')),
  body TEXT, body_en TEXT, to_office TEXT, status TEXT DEFAULT 'drafted', reference TEXT, flag_note TEXT, extra_note TEXT,
  created_day INTEGER DEFAULT 0, sent_day INTEGER, approved_by TEXT, approved_day INTEGER);
CREATE TABLE IF NOT EXISTS reminders(
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(id), case_id INTEGER, due_day INTEGER,
  text_ml TEXT, text_en TEXT, fired INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS feed(
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(id), day INTEGER, kind TEXT,
  text_ml TEXT, text_en TEXT, letter_id INTEGER);
-- Opt-in only (backend/misreads.py): sentences the app could not understand, scrubbed of digits and names, kept 90 days.
CREATE TABLE IF NOT EXISTS misreads(
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP, stage TEXT, field TEXT,
  lang TEXT, text TEXT NOT NULL);
-- Telegram family updates (backend/telegram.py): unused one-time link codes, linked chats (only the chat id), unsent messages.
CREATE TABLE IF NOT EXISTS tg_links(code TEXT PRIMARY KEY, session_id TEXT NOT NULL, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS tg_chats(
  chat_id INTEGER NOT NULL, session_id TEXT NOT NULL, linked REAL, pending_letter INTEGER, pending_until REAL,
  PRIMARY KEY (chat_id, session_id));
CREATE TABLE IF NOT EXISTS tg_outbox(
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, chat_id INTEGER, text TEXT NOT NULL, letter_id INTEGER,
  tries INTEGER DEFAULT 0, created REAL);
CREATE TABLE IF NOT EXISTS ref_counter(k INTEGER PRIMARY KEY CHECK (k=1), n INTEGER);
INSERT OR IGNORE INTO ref_counter VALUES (1, 4811);
-- Indexes on the columns every screen filters by (without them each request scans whole tables).
CREATE INDEX IF NOT EXISTS ix_sessions_user ON sessions(user_id, created);
CREATE INDEX IF NOT EXISTS ix_tokens_user ON auth_tokens(user_id);
CREATE INDEX IF NOT EXISTS ix_cases_session ON cases(session_id, id);
CREATE INDEX IF NOT EXISTS ix_events_case ON case_events(case_id, id);
CREATE INDEX IF NOT EXISTS ix_letters_case ON letters(case_id, id);
CREATE INDEX IF NOT EXISTS ix_letters_session ON letters(session_id);
CREATE INDEX IF NOT EXISTS ix_reminders_session ON reminders(session_id, fired, due_day);
CREATE INDEX IF NOT EXISTS ix_feed_session ON feed(session_id, id);
CREATE INDEX IF NOT EXISTS ix_misreads_session ON misreads(session_id);
CREATE INDEX IF NOT EXISTS ix_tg_chats_session ON tg_chats(session_id);
CREATE INDEX IF NOT EXISTS ix_tg_links_session ON tg_links(session_id);
"""

_TABLES = ("case_events", "letters", "reminders", "feed", "cases", "sessions")


_ready: set[str] = set()


@contextmanager
def conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        c.execute("PRAGMA foreign_keys=ON")                   # the database itself refuses orphaned rows
        if str(DB_PATH) not in _ready:                        # set-up and migrations run once per process, not on every request
            c.execute("PRAGMA journal_mode=WAL")              # readers do not block the writer
            c.executescript(SCHEMA)
            if "user_id" not in [r[1] for r in c.execute("PRAGMA table_info(sessions)")]:   # databases from before logins existed
                c.execute("ALTER TABLE sessions ADD COLUMN user_id INTEGER")
            if "seed" not in [r[1] for r in c.execute("PRAGMA table_info(users)")]:
                c.execute("ALTER TABLE users ADD COLUMN seed TEXT")
            if "body_en" not in [r[1] for r in c.execute("PRAGMA table_info(letters)")]:
                c.execute("ALTER TABLE letters ADD COLUMN body_en TEXT")
            for col in ("level", "level_day", "level_proposed"):      # appeal levels (1st, 2nd, ... appeal)
                if col not in [r[1] for r in c.execute("PRAGMA table_info(cases)")]:
                    c.execute(f"ALTER TABLE cases ADD COLUMN {col} INTEGER DEFAULT 0")
            if "level" not in [r[1] for r in c.execute("PRAGMA table_info(letters)")]:
                c.execute("ALTER TABLE letters ADD COLUMN level INTEGER DEFAULT 0")
            if "route" not in [r[1] for r in c.execute("PRAGMA table_info(letters)")]:      # 'delay' (service not delivered) or 'rejection' (application rejected)
                c.execute("ALTER TABLE letters ADD COLUMN route TEXT DEFAULT 'delay'")
            for col, typ in (("approved_by", "TEXT"), ("approved_day", "INTEGER")):    # who said yes to a letter, and when
                if col not in [r[1] for r in c.execute("PRAGMA table_info(letters)")]:
                    c.execute(f"ALTER TABLE letters ADD COLUMN {col} {typ}")
            c.execute("DROP TABLE IF EXISTS login_codes")
            c.execute("DELETE FROM auth_tokens WHERE expires < CAST(strftime('%s','now') AS INTEGER)")      # forget expired logins
            c.commit()
            _ready.add(str(DB_PATH))
        yield c
        c.commit()
    finally:
        c.close()


def backup(keep: int = 7) -> str | None:
    """A dated copy of the database (SQLite's online backup, safe while the app runs). One per day, newest `keep` are kept."""
    from datetime import date
    if not DB_PATH.exists():
        return None
    folder = DB_PATH.parent / "backups"
    folder.mkdir(exist_ok=True)
    dest = folder / f"pension-{date.today().isoformat()}.db"
    if not dest.exists():
        src, dst = sqlite3.connect(DB_PATH), sqlite3.connect(dest)
        try:
            src.backup(dst)
        finally:
            dst.close(); src.close()
    for old in sorted(folder.glob("pension-*.db"))[:-keep]:
        old.unlink()
    return str(dest)


def rows(c, sql, *a) -> list[dict]:
    return [dict(r) for r in c.execute(sql, a).fetchall()]


def row(c, sql, *a) -> dict | None:
    r = c.execute(sql, a).fetchone()
    return dict(r) if r else None


def insert(c, table: str, **vals) -> int:
    cols = ",".join(vals)
    return c.execute(f"INSERT INTO {table}({cols}) VALUES ({','.join('?' * len(vals))})",
                     [json.dumps(v) if isinstance(v, (dict, list)) else v for v in vals.values()]).lastrowid


def update(c, table: str, id_: int | str, **vals) -> None:
    sets = ",".join(f"{k}=?" for k in vals)
    c.execute(f"UPDATE {table} SET {sets} WHERE id=?",
              [json.dumps(v) if isinstance(v, (dict, list)) else v for v in vals.values()] + [id_])


def next_reference(c, year: int | None = None) -> str:
    """A new case ID for this app (APP-LOCAL-000123). It is the app's own number, never a Kerala Government reference: a real K-SMART
    acknowledgement exists only after the person submits on the portal, and is stored exactly as the portal gave it."""
    from . import policy
    c.execute("UPDATE ref_counter SET n = n + 1")
    n = c.execute("SELECT n FROM ref_counter").fetchone()[0]
    return f"{policy.INTERNAL_PREFIX}{n:06d}"


def erase_session(c, sid: str, keep_account: bool = False) -> None:
    """Hard-delete everything held about a session, and (unless keep_account) the login account it belongs to."""
    r = c.execute("SELECT user_id FROM sessions WHERE id=?", (sid,)).fetchone()
    uid = r[0] if r else None
    if uid is not None and not keep_account:
        for (other,) in c.execute("SELECT id FROM sessions WHERE user_id=? AND id!=?", (uid, sid)).fetchall():
            erase_session(c, other, True)
    case_ids = [r[0] for r in c.execute("SELECT id FROM cases WHERE session_id=?", (sid,))]
    for cid in case_ids:
        c.execute("DELETE FROM case_events WHERE case_id=?", (cid,))
    for t in ("letters", "reminders", "feed", "cases", "misreads", "tg_links", "tg_chats", "tg_outbox"):
        c.execute(f"DELETE FROM {t} WHERE session_id=?", (sid,))
    c.execute("DELETE FROM sessions WHERE id=?", (sid,))
    if uid is not None and not keep_account:
        c.execute("DELETE FROM auth_tokens WHERE user_id=?", (uid,))
        c.execute("DELETE FROM users WHERE id=?", (uid,))
