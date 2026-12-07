#!/usr/bin/env python3
"""Load test: many people talking to Pension Sahayi at once, with real numbers (p50 / p95 / p99 time and error rate per endpoint).

Each simulated person taps the one-tap demo, says a pension problem, then answers whatever is on the screen (the first option, yes, approve
the letter) until the letter is approved, pausing between turns like a person reading the answer. With --voice, each answer is also spoken (/api/tts), the heaviest call.

    python scripts/loadtest.py --url http://localhost:8000 --users 20 --duration 60 [--voice] [--think 2]

Point it only at a server you run yourself. The server's rate limits (RL_TURN, RL_SIGNUP) count per visitor, and every simulated person
comes from this machine, so start the server with RL_TURN=0 RL_SIGNUP=0 for the test. Results are written to docs/LOADTEST.md by hand."""
from __future__ import annotations

import argparse
import asyncio
import random
import statistics
import time
from collections import defaultdict

import httpx

PROBLEMS = ["pension kittunnilla", "എന്റെ പെൻഷൻ നിന്നു", "mastaring cheyyanam", "പെൻഷൻ വീട്ടിൽ എത്തിക്കുന്നില്ല", "വരുമാന സർട്ടിഫിക്കറ്റ് കൊടുക്കണം"]
TEXT = {"date": "2026-09-01", "month": "September 2026", "number": "3", "phone": "9876543210"}


def answer(view: dict, said_problem: bool) -> dict | None:
    """What a person would do next, given what is on the screen: pick the first option, say yes, approve the letter. None = done."""
    u, st = view.get("ui") or {}, view.get("stage")
    k = u.get("kind")
    if st == "idle" or k == "idle":
        return None if said_problem else {"text": random.choice(PROBLEMS)}
    if k == "letter":
        return {"action": "tick", "value": True} if u.get("needs_tick") and not u.get("ticked") else {"action": "answer", "value": "yes"}
    if k in ("yesno", "confirm"):
        return {"action": "answer", "value": "yes"}
    for key in ("choices", "cards", "buttons"):
        if u.get(key):
            return {"action": "pick", "value": u[key][0]["value"]}
    if (u.get("options") or {}).get("items"):
        return {"action": "pick", "value": u["options"]["items"][0]["value"]}
    if k == "ask":
        if u.get("optional") or u.get("dontknow"):
            return {"text": "അറിയില്ല"}
        f = u.get("field") or ""
        if "deadline" in f or "due" in f:
            return {"text": "2027-03-01"}                       # a date still to come
        if "month" in f:
            return {"text": TEXT["month"]}
        return {"text": TEXT.get(u.get("input"), "9876543210" if "phone" in f else "Mary Joseph" if "name" in f else "Thrissur")}
    return None

class Stats:
    def __init__(self):
        self.ms: dict[str, list[float]] = defaultdict(list)
        self.errors: dict[str, int] = defaultdict(int)
        self.limited: dict[str, int] = defaultdict(int)
        self.conversations: list[list] = []                  # the stages each conversation went through

    def add(self, name: str, ms: float, status: int | None):
        self.ms[name].append(ms)
        if status is None or status >= 500:
            self.errors[name] += 1
        elif status == 429:
            self.limited[name] += 1


def pct(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    return xs[max(0, -(-len(xs) * p // 100) - 1)] if xs else float("nan")


async def call(cl: httpx.AsyncClient, st: Stats, name: str, method: str, url: str, **kw) -> httpx.Response | None:
    t0 = time.perf_counter()
    try:
        r = await cl.request(method, url, **kw)
        st.add(name, (time.perf_counter() - t0) * 1000, r.status_code)
        return r
    except httpx.HTTPError:
        st.add(name, (time.perf_counter() - t0) * 1000, None)
        return None


async def person(base: str, st: Stats, until: float, voice: bool, think: float):
    async with httpx.AsyncClient(base_url=base, timeout=30) as cl:
        while time.time() < until:
            r = await call(cl, st, "demo sign-in", "POST", "/api/auth/demo", json={"who": "fresh"})
            if not r or r.status_code != 200:
                await asyncio.sleep(1)
                continue
            d = r.json()
            h = {"Authorization": f"Bearer {d['token']}"}
            view, said, steps = d["view"], False, []
            for _ in range(30):                                 # one problem, from saying it to the letter being approved
                if time.time() >= until:
                    return
                body = answer(view, said)
                if body is None:
                    break
                said = said or "text" in body and view.get("stage") == "idle"
                r = await call(cl, st, "turn", "POST", "/api/turn", headers=h, json={"session_id": d["session_id"], **body})
                if r is None or r.status_code != 200:
                    break
                view = r.json().get("view") or {}
                steps.append(view.get("stage"))
                if voice:
                    reply = (view.get("reply") or {}).get("ml", "")[:400]
                    if reply:
                        await call(cl, st, "voice (tts)", "POST", "/api/tts", headers=h, json={"text": reply})
                await asyncio.sleep(random.uniform(0.5, 1.5) * think)
            st.conversations.append(steps)

async def run(base: str, users: int, duration: float, voice: bool, think: float) -> Stats:
    st = Stats()
    until = time.time() + duration
    async with httpx.AsyncClient(base_url=base, timeout=10) as cl:
        (await cl.get("/api/health")).raise_for_status()
    await asyncio.gather(*(person(base, st, until, voice, think) for _ in range(users)))
    return st


def report(st: Stats, users: int, duration: float, voice: bool, think: float) -> str:
    total = sum(len(v) for v in st.ms.values())
    errs = sum(st.errors.values())
    lines = [f"{users} people, {duration:.0f} s, think time ~{think:g} s, voice {'on' if voice else 'off'}: "
             f"{total} requests ({total / duration:.1f}/s), errors {errs} ({100 * errs / max(total, 1):.2f}%), slowed (429) {sum(st.limited.values())}",
             "| endpoint | requests | p50 ms | p95 ms | p99 ms | max ms | errors |", "|---|---|---|---|---|---|---|"]
    for name, xs in st.ms.items():
        lines.append(f"| {name} | {len(xs)} | {statistics.median(xs):.0f} | {pct(xs, 95):.0f} | {pct(xs, 99):.0f} | {max(xs):.0f} | {st.errors[name]} |")
    convs = st.conversations or [[]]
    finished = sum(1 for c in convs if c and c[-1] == "idle")
    letters = sum(1 for c in convs if "letter_review" in c)
    lines.append(f"\n{len(st.conversations)} conversations: {finished} finished, {letters} with a letter approved; "
                 f"average {statistics.mean(len(c) for c in convs):.1f} turns each")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--users", type=int, default=20)
    ap.add_argument("--duration", type=float, default=60)
    ap.add_argument("--think", type=float, default=2.0, help="average seconds a person pauses between turns")
    ap.add_argument("--voice", action="store_true", help="also speak every answer (/api/tts)")
    a = ap.parse_args()
    st = asyncio.run(run(a.url.rstrip("/"), a.users, a.duration, a.voice, a.think))
    print(report(st, a.users, a.duration, a.voice, a.think))


if __name__ == "__main__":
    main()
