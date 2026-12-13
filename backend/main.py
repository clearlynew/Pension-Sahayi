"""Pension Sahayi - FastAPI app. Run:  uvicorn backend.main:app --reload"""
from __future__ import annotations

import asyncio
import os
import re
import threading
import time
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.middleware.gzip import GZipMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.staticfiles import StaticFiles

from contextlib import asynccontextmanager

from . import auth, db, flow, llm, metrics, misreads, pageread, places, seed, speech, telegram, voice

ROOT = Path(__file__).resolve().parent.parent
# The home screen's spoken welcome, said once at start-up so the first visitor hears it at once (it must match N.splash in static/app.js).
WARM_LINES = (
    ("നമസ്കാരം. ഇത് പെൻഷൻ സഹായി. പെൻഷൻ കാര്യങ്ങളിൽ ഞാൻ സഹായിക്കും. ഭാഷ മാറ്റാൻ മുകളിലെ ബട്ടണുകൾ ഉപയോഗിക്കാം. തുടങ്ങാൻ 'തുടങ്ങാം' എന്ന ബട്ടണിൽ തൊടൂ.", "ml"),
    ("Hello. This is Pension Sahayi. I help with pension matters. Use the buttons to change the language. Tap Start to begin.", "en"),
)


@asynccontextmanager
async def lifespan(_app):
    for line in voice.banner():
        print(line, flush=True)
    print("  Open      : http://localhost:8000   (the port you published, e.g. 9000 if you changed docker-compose.yml)", flush=True)
    try:
        with db.conn():
            pass                                  # create/upgrade the tables now, not on the first visitor's request
        b = db.backup()
        if b:
            print(f"  Database  : {db.DB_PATH} (daily backup kept in {Path(b).parent})", flush=True)
    except Exception as e:                        # a backup problem must never stop the app
        print(f"  Database  : backup skipped ({type(e).__name__})", flush=True)
    voice.warm(WARM_LINES)
    tasks = [asyncio.create_task(_daily_backups())]
    if telegram.enabled():
        print("  Telegram  : family updates on (long polling; run only one copy of the app with this bot token)", flush=True)
        tasks += [asyncio.create_task(_telegram_poll()), asyncio.create_task(_telegram_send())]
    yield
    for t in tasks:
        t.cancel()


BACKUP_CHECK_S = 3600       # look once an hour; db.backup() makes one copy per date and keeps the newest 7


def _tg_flag(sid: str, letter_id: int, note: str) -> bool:
    """A "Flag a mistake" from Telegram: recorded exactly like the app's Flag button, under the conversation's lock."""
    with session_lock(sid), db.conn() as c:
        L = db.row(c, "SELECT status FROM letters WHERE id=? AND session_id=?", letter_id, sid)
        if not L or L["status"] in ("sent", "cancelled", "approved"):
            return False
        S = flow.Sess(c, sid)
        flow.family_flag(S, letter_id, note, live=False)
        S.save()
        return True


async def _telegram_poll():
    """Long-poll Telegram for /start, /stop and Flag taps. Waits longer after each failure; never stops the app."""
    offset, wait, warned = 0, 5, False
    while True:
        try:
            offset = await asyncio.to_thread(telegram.poll_once, offset, _tg_flag)
            wait, warned = 5, False
        except telegram.Conflict:
            if not warned:
                print("  Telegram  : another copy of the app is using this bot token; waiting", flush=True)
                warned = True
            await asyncio.sleep(30)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"  Telegram  : poll failed ({str(e)[:100] if isinstance(e, RuntimeError) else type(e).__name__}); retrying in {wait}s", flush=True)
            await asyncio.sleep(wait)
            wait = min(wait * 2, 60)


async def _telegram_send():
    while True:
        await asyncio.sleep(2)
        try:
            await asyncio.to_thread(telegram.drain)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"  Telegram  : send failed ({type(e).__name__})", flush=True)


async def _daily_backups():
    """A backup every day the app is running, not only when it starts (the privacy notice promises daily copies kept 7 days)."""
    while True:
        await asyncio.sleep(BACKUP_CHECK_S)
        try:
            await asyncio.to_thread(db.backup)
        except Exception as e:                    # never let a backup problem stop the app; try again next hour
            print(f"  Database  : backup failed ({type(e).__name__})", flush=True)


app = FastAPI(title="Pension Sahayi", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)   # no public API explorer

# ---- hardening: request size, per-visitor rate limits, browser security headers ----
# Limits are per visitor address. Set TRUST_PROXY=1 only when running behind a proxy/CDN you control (then X-Forwarded-For is used).
# A value of 0 turns that limit off. Defaults are generous for a human, tight for a script.
def _env_int(name: str, default: int) -> int:
    """An unset, empty or non-numeric value means the default; an explicit 0 switches the limit off."""
    try:
        return int((os.environ.get(name) or "").strip())
    except ValueError:
        return default


RL_SIGNUP = _env_int("RL_SIGNUP", 60)                        # sign-ins / quick demos per 10 minutes
RL_TURN = _env_int("RL_TURN", 240)                           # conversation / speech calls per minute
TTS_MAX_CHARS = _env_int("TTS_MAX_CHARS", 4000)
MAX_BODY = 100_000                                           # JSON bodies; audio uploads are allowed 5 MB
_hits: dict[str, list[float]] = {}

CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
       "font-src 'self'; img-src 'self' data:; media-src 'self' data: blob:; "
       "connect-src 'self' wss://platform-api.wisprflow.ai; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
HEADERS = {"Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
           "Referrer-Policy": "no-referrer", "Permissions-Policy": "microphone=(self), camera=(), geolocation=()",
           "Cross-Origin-Opener-Policy": "same-origin"}


def _visitor(request: Request) -> str:
    if os.environ.get("TRUST_PROXY") == "1":
        fwd = request.headers.get("x-forwarded-for", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else "?"


def _too_many(key: str, limit: int, window: float) -> bool:
    if not limit:
        return False
    now = time.time()
    hits = [t for t in _hits.get(key, []) if now - t < window]
    over = len(hits) >= limit
    if not over:
        hits.append(now)
    _hits[key] = hits
    if len(_hits) > 20000:
        _hits.clear()
    return over


app.add_middleware(GZipMiddleware, minimum_size=1000)         # smaller downloads (the app script and the speech clips)

_PAGE = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{t}</title>"
         "<body style='font:20px system-ui;max-width:30rem;margin:15vh auto;padding:0 1rem;text-align:center'>"
         "<h1>{t}</h1><p>{m}</p><p><a href='/'>പെൻഷൻ സഹായി · Pension Sahayi</a></p>")


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api/") or request.url.path.startswith("/mock/"):
        return JSONResponse({"error": exc.detail if isinstance(exc.detail, str) else "error"}, status_code=exc.status_code)
    return HTMLResponse(_PAGE.format(t="404", m="ഈ പേജ് കണ്ടില്ല. · This page was not found."), status_code=exc.status_code)


@app.exception_handler(Exception)
async def server_error(request: Request, exc: Exception):
    """Anything unexpected: log the detail for the developer, tell the visitor only that something went wrong."""
    import logging
    logging.getLogger("pension_sahayi").error("unhandled %s on %s %s", type(exc).__name__, request.method, request.url.path)
    return JSONResponse({"error": "server"}, status_code=500)


@app.middleware("http")
async def guard(request: Request, call_next):
    path = request.url.path
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        cl = request.headers.get("content-length", "")
        if cl.isdigit() and int(cl) > (5_000_000 if path == "/api/stt" else MAX_BODY):
            return JSONResponse({"error": "too_large"}, status_code=413)
        who = _visitor(request)
        if path in ("/api/auth/demo", "/api/auth/verify", "/api/auth/request", "/api/telegram/link") and _too_many("s:" + who, RL_SIGNUP, 600):
            return JSONResponse({"error": "slow_down"}, status_code=429)
        if path in ("/api/turn", "/api/stt", "/api/fastforward", "/api/demo/reset", "/api/page/explain", "/api/page/fill") and _too_many("t:" + who, RL_TURN, 60):
            return JSONResponse({"error": "slow_down"}, status_code=429)
        if path == "/mock/ksmart/submit" and _too_many("k:" + who, RL_SIGNUP, 600):    # no sign-in needed and each call writes a number
            return JSONResponse({"error": "slow_down"}, status_code=429)
    elif path == "/api/places" and _too_many("p:" + _visitor(request), RL_TURN * 5 if RL_TURN else 0, 60):
        return JSONResponse({"error": "slow_down"}, status_code=429)
    resp = await call_next(request)
    for k, v in HEADERS.items():
        resp.headers.setdefault(k, v)
    if path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    elif path == "/" or path.startswith("/static/"):
        # Revalidate every time (a cheap "has it changed?" check). Without this, Chrome may keep running an OLD app.js against a NEW page
        # after a rebuild, because it guesses how long a file stays fresh when none is given.
        resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.middleware("http")          # added last, so it runs outermost: it also times the requests the guard turns away (413, 429)
async def timing(request: Request, call_next):
    t0 = time.perf_counter()
    resp = await call_next(request)
    metrics.record(request.url.path, resp.status_code, (time.perf_counter() - t0) * 1000)
    return resp


@app.get("/api/metrics")
def metrics_json():
    """Totals only (no personal data): request counts and times, which path understood each sentence, what is stored."""
    with db.conn() as c:
        return metrics.snapshot(c)


@app.get("/metrics")
def metrics_page():
    with db.conn() as c:
        return HTMLResponse(metrics.page(metrics.snapshot(c)))


def _int(v, default: int) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _user(c, request: Request) -> dict:
    u = auth.current_user(c, request.headers.get("authorization"))
    if not u:
        raise HTTPException(401, "login required")
    return u


_slocks: dict[str, threading.Lock] = {}
_slocks_guard = threading.Lock()


def session_lock(sid) -> threading.Lock:
    """One lock per conversation. Requests that change a conversation take it, so two taps at once (a double tap, two open tabs) run
    one after the other and the second sees the result of the first, instead of both acting on stale state. Other people's
    conversations are never blocked (this is NOT a database-wide lock, so a slow language-model call holds up only its own session)."""
    with _slocks_guard:
        if len(_slocks) > 5000:
            for k in [k for k, v in _slocks.items() if not v.locked()]:
                del _slocks[k]
        return _slocks.setdefault(str(sid), threading.Lock())


def _S(c, sid, request: Request):
    """The session, but only for the logged-in person who owns it (others get 404, so ids reveal nothing)."""
    u = _user(c, request)
    row = db.row(c, "SELECT user_id FROM sessions WHERE id=?", sid)
    if not row or row["user_id"] != u["id"]:
        raise HTTPException(404, "unknown session")
    return flow.Sess(c, sid)


def _latest_session(c, user_id: int) -> str:
    row = db.row(c, "SELECT id FROM sessions WHERE user_id=? ORDER BY created DESC LIMIT 1", user_id)
    if row:
        return row["id"]
    u = db.row(c, "SELECT seed FROM users WHERE id=?", user_id)
    return seed.build_session(c, user_id, u["seed"]) if u and u["seed"] else flow.new_session(c, user_id)


_LOCAL_NETS = [__import__("ipaddress").ip_network(n) for n in ("127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")]


def _is_local(host: str) -> bool:
    """This machine or your own private network (what a request from your own browser looks like, including through Docker's internal
    network, which uses 172.x). A request that came through a proxy or CDN also carries X-Forwarded-For and is refused separately."""
    import ipaddress
    if host == "testclient":
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(ip in n for n in _LOCAL_NETS)


@app.get("/api/health")
def health(request: Request, deep: bool = False):
    """deep=1 also makes one real call to the LLM so a wrong model ID or missing access shows up here.
    It costs money per call, so it only answers from the same machine (or when HEALTH_DEEP=1 is set deliberately)."""
    from . import llm
    local = _is_local(request.client.host if request.client else "")
    allow = deep and (local or os.environ.get("HEALTH_DEEP") == "1") and not request.headers.get("x-forwarded-for")
    return {"ok": True, **speech.status(), **({"llm_check": llm.ping()} if allow else {})}


@app.post("/api/auth/request")
def auth_request(request: Request, body: dict = Body(...)):
    phone = auth.normalize_phone(str(body.get("phone", "")))
    if not phone:
        return JSONResponse({"ok": False, "error": "phone"}, status_code=400)
    with db.conn() as c:
        r = auth.request_code(c, phone, request.headers.get("origin"))
    return JSONResponse(r, status_code=200 if r["ok"] else 429 if r["error"] in ("wait", "limit") else 502)


@app.post("/api/auth/verify")
def auth_verify(body: dict = Body(...)):
    phone = auth.normalize_phone(str(body.get("phone", "")))
    if not phone:
        return JSONResponse({"ok": False, "error": "phone"}, status_code=400)
    with db.conn() as c:
        r = auth.verify_code(c, phone, str(body.get("code", "")))
        if not r["ok"]:
            return JSONResponse(r, status_code=401)
        sid = _latest_session(c, r["user_id"])
        return {"ok": True, "token": r["token"], "last3": r["last3"], "session_id": sid,
                "view": flow.resume(c, sid), **flow.snapshot(c, sid)}


@app.post("/api/auth/demo")
def auth_demo(body: dict = Body(default={})):
    """One-tap demo, no phone number or code. who = "fresh" (an example pensioner, Mary, already filled in, with no history) or "mary" / "rahul" / "lakshmi"
    (that person's ready-made history). Each tap makes a PRIVATE copy, so visitors never share or disturb each other's demo.
    (An older form, {"scenario": ...}, starts a fresh pensioner who has already said that situation.)"""
    who = str(body.get("who", "")).lower()
    with db.conn() as c:
        if who in seed.ACCOUNTS:
            u = auth.create_demo_user(c, seed=who)
            sid = seed.build_session(c, u["user_id"], who)
            return {"ok": True, "token": u["token"], "session_id": sid, "demo_text": None, "view": flow.resume(c, sid), **flow.snapshot(c, sid)}
        u = auth.create_demo_user(c)
        if who == "fresh":
            sid, view = flow.new_fresh_demo_session(c, u["user_id"])
            return {"ok": True, "token": u["token"], "session_id": sid, "demo_text": None, "view": view, **flow.snapshot(c, sid)}
        sid, view, text = flow.new_demo_session(c, u["user_id"], str(body.get("scenario", "pension_stopped")))
        return {"ok": True, "token": u["token"], "session_id": sid, "demo_text": text, "view": view, **flow.snapshot(c, sid)}


@app.get("/api/auth/me")
def auth_me(request: Request):
    with db.conn() as c:
        u = _user(c, request)
        sid = _latest_session(c, u["id"])
        return {"ok": True, "last3": u["last3"], "session_id": sid, "view": flow.resume(c, sid), **flow.snapshot(c, sid)}


@app.post("/api/auth/logout")
def auth_logout(request: Request):
    with db.conn() as c:
        auth.logout(c, request.headers.get("authorization"))
    return {"ok": True}


@app.get("/api/places")
def places_search(q: str = "", limit: int = 8):
    """Autocomplete for the local-body question: Kerala's grama panchayats, municipalities and corporations (public data)."""
    found = [r for r in places.search(q[:60], max(1, min(limit, 12))) if r["score"] >= 72]
    return {"results": [{"en": places.label(r["body"], "en"), "ml": places.label(r["body"], "ml"), "type": r["body"]["type"],
                         "district": r["body"].get("district", "")} for r in found]}


@app.post("/api/demo/reset")
def demo_reset(request: Request):
    """Put this account back to how it started (its ready-made history, or empty for a new number). Stays signed in."""
    with db.conn() as c:
        u = _user(c, request)
        for r in db.rows(c, "SELECT id FROM sessions WHERE user_id=?", u["id"]):
            db.erase_session(c, r["id"], keep_account=True)
        sid = _latest_session(c, u["id"])
        return {"ok": True, "session_id": sid, "view": flow.resume(c, sid), **flow.snapshot(c, sid)}


@app.get("/api/session/{sid}")
def get_session(sid: str, request: Request):
    with db.conn() as c:
        _S(c, sid, request)
        return {"view": flow.resume(c, sid), **flow.snapshot(c, sid)}


@app.post("/api/turn")
def turn(request: Request, body: dict = Body(...)):
    with session_lock(body.get("session_id", "")), db.conn() as c:
        sid = str(body.get("session_id", ""))
        S = _S(c, sid, request)
        if isinstance(body.get("text"), str):
            body["text"] = body["text"][:1000]
        off = llm.off_for_this_request.set(bool(S.ctx.get("ai_off")))      # the demo switch: word rules only, for this person
        try:
            v = flow.turn(c, sid, body)
        finally:
            llm.off_for_this_request.reset(off)
        snap = None if v.get("deleted") else flow.snapshot(c, sid)
        return {"view": v, **(snap or {})}


@app.post("/api/settings")
def settings(request: Request, body: dict = Body(...)):
    with session_lock(body.get("session_id", "")), db.conn() as c:
        S = _S(c, body.get("session_id", ""), request)
        if body.get("submit_mode") in ("direct", "guided"):
            S.mode = body["submit_mode"]
        if body.get("lang") in ("ml", "en"):
            S.lang = body["lang"]
        if isinstance(body.get("ai_off"), bool):           # demo switch: answer this person with the word rules only
            S.ctx["ai_off"] = body["ai_off"]
        if isinstance(body.get("improve"), bool):          # opt-in "help improve the app"; turning it off erases what it kept
            S.ctx["improve"] = body["improve"]
            if not body["improve"]:
                misreads.forget(c, S.id)
        S.save()
        return {"ok": True, "mode": S.mode, "lang": S.lang, "improve": bool(S.ctx.get("improve")), "ai_off": bool(S.ctx.get("ai_off"))}


@app.post("/api/fastforward")
def fastforward(request: Request, body: dict = Body(...)):
    days = max(0, min(_int(body.get("days", 1), 1), 120))
    with session_lock(body.get("session_id", "")), db.conn() as c:
        S = _S(c, body.get("session_id", ""), request)
        S.off += days
        events = flow.process_time(S)
        summary = flow.time_summary(S, days, events)
        v = flow.deliver_proposal(S)
        if v:
            S.ctx["turns"] += 1          # same reason as in family_flag
            v["reply"] = {"ml": summary["ml"] + " " + v["reply"]["ml"], "en": summary["en"] + " " + v["reply"]["en"]}     # say what changed, then the first thing due
        S.save()
        return {"events": events, "summary": summary, "view": flow.decorate(S, v) if v else None, **flow.snapshot(c, S.id)}


@app.post("/api/family/flag")
def family_flag(request: Request, body: dict = Body(...)):
    with session_lock(body.get("session_id", "")), db.conn() as c:
        S = _S(c, body.get("session_id", ""), request)
        v = flow.family_flag(S, _int(body.get("letter_id"), -1), str(body.get("note", ""))[:300])
        if v:
            S.ctx["turns"] += 1          # a new assistant message: the chat must show it (it hides repeats of the same turn number)
        S.save()
        return {"view": flow.decorate(S, v) if v else None, **flow.snapshot(c, S.id)}


@app.post("/api/telegram/link")
def telegram_link(request: Request, body: dict = Body(...)):
    """A one-time code (QR and t.me link) that links one family member's Telegram to this conversation."""
    if not telegram.enabled():
        raise HTTPException(404, "telegram is not set up")
    with db.conn() as c:
        S = _S(c, body.get("session_id", ""), request)
        if not S.family:
            raise HTTPException(409, "family updates are off")
        try:
            return telegram.new_link(c, S.id)
        except Exception as e:
            raise HTTPException(503, f"telegram unavailable ({type(e).__name__})") from None


@app.post("/api/telegram/status")
def telegram_status(request: Request, body: dict = Body(...)):
    with db.conn() as c:
        S = _S(c, body.get("session_id", ""), request)
        return {"on": telegram.enabled(), "linked": telegram.linked(c, S.id)}


@app.post("/api/telegram/unlink")
def telegram_unlink(request: Request, body: dict = Body(...)):
    with session_lock(body.get("session_id", "")), db.conn() as c:
        S = _S(c, body.get("session_id", ""), request)
        telegram.unlink(c, S.id)
        return flow.snapshot(c, S.id)


@app.post("/api/family/seen")
def family_seen(request: Request, body: dict = Body(...)):
    """A thumbs-up from the family. It is only a note in the feed - never an approval."""
    with session_lock(body.get("session_id", "")), db.conn() as c:
        S = _S(c, body.get("session_id", ""), request)
        db.insert(c, "feed", session_id=S.id, day=S.off, kind="family_ack",
                  text_ml="കുടുംബം കണ്ടു (ഇത് അനുമതിയല്ല; പെൻഷൻകാരന്റെ 'ശരി' വേണം).",
                  text_en="Family saw this (not an approval - the pensioner's own yes is still needed).",
                  letter_id=_int(body.get("letter_id"), 0) or None)
        return flow.snapshot(c, S.id)


@app.post("/api/wispr/token")
def wispr_token(request: Request, body: dict = Body(default={})):
    with db.conn() as c:
        _user(c, request)
    try:
        return speech.wispr_token(body.get("session_id", "anon"))
    except Exception as e:  # network / auth failure -> client falls back to text
        return JSONResponse({"configured": False, "error": type(e).__name__}, status_code=200)


@app.post("/api/stt")
async def stt(request: Request):
    lang = "en" if request.query_params.get("lang") == "en" else "ml"
    if request.query_params.get("login") == "1":            # the sign-in screen: a spoken phone number or code, before there is a login
        with db.conn() as c:
            if auth.current_user(c, request.headers.get("authorization")) is None:
                wav = await request.body()
                if not wav or len(wav) > 700_000:                 # about twenty seconds of speech: enough for a number, not for anything else
                    return JSONResponse({"error": "bad_audio"}, status_code=400)
                partial = request.query_params.get("partial") == "1"       # the number boxes filling while the person talks
                if (_too_many("pp:" + _visitor(request), 150, 600) if partial else _anon_allowed(request, 0)):
                    return JSONResponse({"error": "slow_down"}, status_code=429)
                try:
                    return {"text": speech.stt(wav, "codemix", lang)}
                except Exception as e:
                    return JSONResponse({"error": type(e).__name__}, status_code=503)
    with db.conn() as c:
        _user(c, request)                                   # login first, before looking at what was sent
    wav = await request.body()
    if not wav or len(wav) > 4_000_000:
        return JSONResponse({"error": "bad_audio"}, status_code=400)
    with db.conn() as c:
        u = _user(c, request)
        sid = request.query_params.get("sid", "")
        own = db.row(c, "SELECT user_id FROM sessions WHERE id=?", sid)
        mode = flow.stt_mode(c, sid) if own and own["user_id"] == u["id"] else "codemix"
    try:
        return {"text": speech.stt(wav, mode, "en" if request.query_params.get("lang") == "en" else "ml")}
    except Exception as e:
        return JSONResponse({"error": type(e).__name__}, status_code=503)


_anon_hits: dict[str, list[float]] = {}
# The home and sign-in screens are spoken before anyone logs in, so voice requests work without a login. There is NO limit by
# default. To protect a long-running public link, set ANON_TTS_LIMIT (requests per visitor per 5 minutes) and ANON_TTS_CHARS
# (longest text for a signed-out visitor); 0 means unlimited.
ANON_TTS_CHARS = _env_int("ANON_TTS_CHARS", 0)
ANON_TTS_LIMIT = _env_int("ANON_TTS_LIMIT", 0)
ANON_TTS_WINDOW = 300


def _anon_allowed(request: Request, n_chars: int) -> int:
    """0 = allowed, else the HTTP status."""
    if ANON_TTS_CHARS and n_chars > ANON_TTS_CHARS:
        return 401
    if not ANON_TTS_LIMIT:
        return 0
    ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0].strip()
    now = time.time()
    hits = [t for t in _anon_hits.get(ip, []) if now - t < ANON_TTS_WINDOW]
    if len(hits) >= ANON_TTS_LIMIT:
        _anon_hits[ip] = hits
        return 429
    hits.append(now)
    _anon_hits[ip] = hits
    if len(_anon_hits) > 5000:
        _anon_hits.clear()
    return 0


@app.post("/api/tts")
def tts(request: Request, body: dict = Body(...)):
    with db.conn() as c:
        signed_in = auth.current_user(c, request.headers.get("authorization")) is not None
    if TTS_MAX_CHARS and len(str(body.get("text", ""))) > TTS_MAX_CHARS:
        return JSONResponse({"error": "too_long"}, status_code=413)
    if not signed_in:
        denied = _anon_allowed(request, len(str(body.get("text", ""))))
        if denied:
            return JSONResponse({"error": "login_required" if denied == 401 else "slow_down"}, status_code=denied)
    r = voice.synthesize(str(body.get("text", "")), str(body.get("voice", "female")), "en" if body.get("lang") == "en" else "ml", bool(body.get("slow")))
    if r["engine"]:
        return {"clips": r["clips"], "engine": r["engine"]}
    return JSONResponse({"error": "no_voice", "speakable": r.get("speakable", "")}, status_code=503)


@app.delete("/api/session/{sid}")
def delete_data(sid: str, request: Request):
    """Hard erase, including the login account (also reachable by voice: 'delete my data')."""
    with session_lock(sid), db.conn() as c:
        _S(c, sid, request)
        db.erase_session(c, sid)
    return {"deleted": True}


# ---- the browser helper (extension/): explain the page the person has open, and offer their saved details for its form
@app.post("/api/page/explain")
def page_explain(request: Request, body: dict = Body(...)):
    with db.conn() as c:
        S = _S(c, str(body.get("session_id", "")), request)
        off = llm.off_for_this_request.set(bool(S.ctx.get("ai_off")))
        try:
            return pageread.explain(S, body.get("page") or {})
        finally:
            llm.off_for_this_request.reset(off)


@app.post("/api/page/fill")
def page_fill(request: Request, body: dict = Body(...)):
    with db.conn() as c:
        S = _S(c, str(body.get("session_id", "")), request)
        return {"fields": pageread.fill(S, body.get("fields") or [])}


@app.post("/api/page/guide")
def page_guide(request: Request, body: dict = Body(...)):
    with db.conn() as c:
        S = _S(c, str(body.get("session_id", "")), request)
        return pageread.guide(S, body.get("page") or {})


@app.post("/api/page/heard")
def page_heard(request: Request, body: dict = Body(...)):
    with db.conn() as c:
        _S(c, str(body.get("session_id", "")), request)
    return pageread.heard(body.get("task") or {}, str(body.get("text") or ""))


# ---- a made-up pension portal for practising: opened inside the app (Portal tab) and by the browser helper (extension/). Every page says
# it is simulated; the records are invented and it is not a copy of any government site. MOCK_PORTAL=0 turns it off, MOCK_PORTAL=local
# serves it only when the app is opened as localhost. It may be shown in a frame by this site only.
MOCK_PORTAL = ROOT / "mockportal"
PORTAL_HEADERS = {"X-Frame-Options": "SAMEORIGIN", "Content-Security-Policy": CSP.replace("frame-ancestors 'none'", "frame-ancestors 'self'")}


def _portal_open(request: Request) -> bool:
    mode = os.environ.get("MOCK_PORTAL", "1").lower()
    if mode == "local":
        return (request.url.hostname or "").lower() in ("127.0.0.1", "localhost", "::1") and not request.headers.get("x-forwarded-for")
    return mode != "0"


@app.get("/mock/portal/")
@app.get("/mock/portal/{name}")
def mock_portal(request: Request, name: str = "index.html"):
    if not _portal_open(request) or not re.fullmatch(r"[a-z]+\.(html|css|js)", name) or not (MOCK_PORTAL / name).is_file():
        raise HTTPException(404, "not found")
    return FileResponse(MOCK_PORTAL / name, headers=PORTAL_HEADERS)


# ---- mock K-SMART endpoint (the "Direct" submission target). Simulated. ----
@app.post("/mock/ksmart/submit")
def mock_ksmart_submit(body: dict = Body(default={})):
    with db.conn() as c:
        return {"simulated": True, "case_id": db.next_reference(c), "official_reference": None}


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/privacy")
def privacy():
    return FileResponse(ROOT / "static" / "privacy.html")


@app.get("/manifest.webmanifest")
def manifest():                                       # the home-screen app (name, icons, colours)
    return FileResponse(ROOT / "static" / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker():                                 # served from the root so it covers the whole app; see static/sw.js
    return FileResponse(ROOT / "static" / "sw.js", media_type="text/javascript", headers={"Cache-Control": "no-cache"})


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")
