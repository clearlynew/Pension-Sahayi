"""A small metrics page (/metrics, and /api/metrics as JSON): how the running server is doing, in numbers anyone can check.

Kept in memory since the server started (a restart clears it) plus counts from the database. Only totals: no names, numbers, phone
numbers or sentences, so the page is safe to show on a projector. Each request's time is measured in the middleware in main.py."""
from __future__ import annotations

import math
import threading
import time
from collections import Counter, deque

STARTED = time.time()
_LOCK = threading.Lock()
_ROUTES = ("/api/turn", "/api/tts", "/api/stt", "/api/auth/demo", "/api/auth/verify", "/api/auth/me", "/api/health", "/api/places")
_SAMPLES: dict[str, deque] = {r: deque(maxlen=2000) for r in _ROUTES}   # the last 2000 request times (ms) per route
_COUNT: Counter = Counter()        # requests per route
_STATUS: Counter = Counter()       # "2xx", "4xx", "429", "5xx"
_EVENTS: Counter = Counter()       # understanding and voice: which path answered


def _route(path: str) -> str | None:
    if path.startswith("/api/session/"):
        return "/api/session"
    return path if path in _ROUTES else ("/api/other" if path.startswith("/api/") else None)


def record(path: str, status: int, ms: float) -> None:
    r = _route(path)
    if not r:
        return
    with _LOCK:
        _COUNT[r] += 1
        _STATUS["429" if status == 429 else f"{status // 100}xx"] += 1
        if r in _SAMPLES:
            _SAMPLES[r].append(ms)


def event(name: str) -> None:
    """Count one thing that happened: 'understood:keywords', 'understood:bedrock', 'model_failed', 'voice:piper' ..."""
    with _LOCK:
        _EVENTS[name] += 1


def _pct(xs: list[float], p: float) -> float | None:
    if not xs:
        return None
    xs = sorted(xs)
    return round(xs[max(0, math.ceil(p / 100 * len(xs)) - 1)], 1)      # nearest rank


def snapshot(c=None) -> dict:
    with _LOCK:
        routes = {r: {"requests": _COUNT[r], "p50_ms": _pct(list(_SAMPLES[r]), 50), "p95_ms": _pct(list(_SAMPLES[r]), 95),
                      "p99_ms": _pct(list(_SAMPLES[r]), 99)} for r in _ROUTES if _COUNT[r]}
        for extra in ("/api/session", "/api/other"):
            if _COUNT[extra]:
                routes[extra] = {"requests": _COUNT[extra]}
        total = sum(_COUNT.values())
        out = {"uptime_s": int(time.time() - STARTED), "requests": total, "status": dict(_STATUS),
               "error_rate": round(_STATUS["5xx"] / total, 4) if total else 0.0, "routes": routes, "events": dict(_EVENTS)}
    if c is not None:
        q = lambda sql: c.execute(sql).fetchall()
        out["stored"] = {"sessions": q("SELECT COUNT(*) FROM sessions")[0][0],
                         "accounts": q("SELECT COUNT(*) FROM users")[0][0],
                         "cases_by_status": {s: n for s, n in q("SELECT status, COUNT(*) FROM cases GROUP BY status")},
                         "letters_by_status": {s: n for s, n in q("SELECT status, COUNT(*) FROM letters GROUP BY status")},
                         "reminders_waiting": q("SELECT COUNT(*) FROM reminders WHERE fired=0")[0][0],
                         "misread_sentences_kept": q("SELECT COUNT(*) FROM misreads")[0][0]}
    return out


def page(m: dict) -> str:
    """The same numbers as a plain page that refreshes itself every 10 seconds."""
    from html import escape

    def rows(d: dict) -> str:
        return "".join(f"<tr><th>{escape(str(k))}</th><td>{escape(str(v))}</td></tr>" for k, v in d.items()) or "<tr><td>none yet</td></tr>"
    up = m["uptime_s"]
    routes = "".join(f"<tr><th>{escape(r)}</th><td>{v['requests']}</td><td>{v.get('p50_ms') or ''}</td><td>{v.get('p95_ms') or ''}</td><td>{v.get('p99_ms') or ''}</td></tr>"
                     for r, v in m["routes"].items()) or "<tr><td colspan=5>no requests yet</td></tr>"
    st = m.get("stored", {})
    req = {"total": m["requests"], "server errors (5xx)": m["status"].get("5xx", 0), "error rate": f"{100 * m['error_rate']:.2f}%",
           "slowed down (429)": m["status"].get("429", 0)}
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><meta http-equiv=refresh content=10>"
            "<title>Pension Sahayi · metrics</title><style>body{font:16px system-ui;max-width:46rem;margin:2rem auto;padding:0 1rem;color:#3A1A10;background:#FBF3EA}"
            "table{border-collapse:collapse;width:100%;margin:.4rem 0 1.4rem}th,td{text-align:left;padding:.35rem .5rem;border-bottom:1px solid #EAD3C2}"
            "td{font-variant-numeric:tabular-nums}h1{font-size:1.5rem}h2{font-size:1.1rem;margin-top:1.6rem}p{color:#7A5A4D}"
            ".scroll{overflow-x:auto}@media(max-width:420px){body{font-size:14px}th,td{padding:.3rem .25rem}}</style>"
            "<h1>Pension Sahayi · metrics</h1>"
            f"<p>Since the server started {up // 3600} h {up % 3600 // 60} min ago. Totals only: no names, numbers or sentences. Refreshes every 10 seconds. "
            "<a href='/api/metrics'>JSON</a></p>"
            f"<h2>Requests</h2><table>{rows(req)}</table>"
            f"<h2>Time per request (ms)</h2><div class=scroll><table><tr><th>route</th><th>requests</th><th>p50</th><th>p95</th><th>p99</th></tr>{routes}</table></div>"
            f"<h2>Understanding and voice</h2><table>{rows(m['events'])}</table>"
            f"<h2>Stored</h2><table>{rows({'sessions': st.get('sessions', 0), 'accounts': st.get('accounts', 0), 'reminders waiting': st.get('reminders_waiting', 0), 'misread sentences kept (opt-in)': st.get('misread_sentences_kept', 0)})}"
            f"{rows({'cases: ' + k: v for k, v in st.get('cases_by_status', {}).items()})}{rows({'letters: ' + k: v for k, v in st.get('letters_by_status', {}).items()})}</table>")
