"""The metrics page (/metrics) and its JSON (/api/metrics): request counts and times, which path answered, what is stored."""
from tests.test_flow import Chat, client  # noqa: F401  (also sets up the temp DB and env)

from backend import llm, metrics


def test_percentiles():
    assert metrics._pct([], 95) is None
    xs = list(range(1, 101))
    assert metrics._pct(xs, 50) == 50 and metrics._pct(xs, 95) == 95 and metrics._pct(xs, 99) == 99


def test_requests_are_timed_and_counted_by_route():
    before = client.get("/api/metrics").json()
    client.get("/api/health")
    client.get("/static/app.js")                              # not an API call: not counted
    m = client.get("/api/metrics").json()
    assert m["routes"]["/api/health"]["requests"] == before["routes"].get("/api/health", {}).get("requests", 0) + 1
    assert m["routes"]["/api/health"]["p95_ms"] is not None
    assert m["requests"] >= before["requests"] + 1 and 0 <= m["error_rate"] <= 1
    assert "/static/app.js" not in m["routes"]


def test_status_classes():
    metrics.record("/api/turn", 429, 1.0)
    metrics.record("/api/turn", 500, 1.0)
    m = metrics.snapshot()
    assert m["status"]["429"] >= 1 and m["status"]["5xx"] >= 1 and m["error_rate"] > 0
    metrics.record("/api/session/abc", 200, 1.0)
    assert "/api/session" in metrics.snapshot()["routes"]  # one row for every session id, never the id itself


def test_understanding_and_voice_are_counted():
    llm.classify("pension kittunnilla")
    ev = client.get("/api/metrics").json()["events"]
    assert ev.get("understood: keyword rules", 0) >= 1            # the tests run with no model keys
    client.post("/api/tts", json={"text": "നമസ്കാരം"})
    assert any(k.startswith("voice: ") for k in client.get("/api/metrics").json()["events"])


def test_stored_counts_and_no_personal_data():
    ch = Chat()
    ch.say(text="pension kittunnilla")
    m = client.get("/api/metrics").json()
    assert m["stored"]["sessions"] >= 1 and m["stored"]["accounts"] >= 1
    page = client.get("/metrics")
    assert page.status_code == 200 and "Pension Sahayi · metrics" in page.text and "Totals only" in page.text
    for private in ("kittunnilla", "91000", ch.sid, ch.token):     # no sentences, phone numbers, ids or tokens
        assert private not in page.text and private not in str(m)
