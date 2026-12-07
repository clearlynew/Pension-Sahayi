"""Web-security checks: headers, size and rate limits, hostile input, cost abuse, other people's data."""
from tests.test_flow import Chat, client, login  # noqa: F401  (also sets up the temp DB and env)

from backend import main


def test_security_headers_on_every_response():
    for path in ("/", "/api/health", "/static/app.js"):
        h = client.get(path).headers
        assert "frame-ancestors 'none'" in h["content-security-policy"] and "script-src 'self'" in h["content-security-policy"]
        assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY"
        assert h["referrer-policy"] == "no-referrer" and "microphone=(self)" in h["permissions-policy"]
    assert client.get("/api/health").headers["cache-control"] == "no-store"      # API answers are never cached
    assert "access-control-allow-origin" not in client.get("/api/health", headers={"Origin": "https://evil.example"}).headers   # no CORS: other sites cannot read it


def test_no_public_api_explorer():
    for p in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(p).status_code == 404


def test_oversized_bodies_are_refused():
    big = "x" * 200_000
    assert client.post("/api/auth/verify", json={"phone": "9100000009", "code": big}).status_code == 413
    assert client.post("/api/stt", content=b"0" * 6_000_000, headers={"Content-Type": "audio/wav"}).status_code == 413
    assert client.post("/api/tts", json={"text": "അ" * 5000}).status_code == 413          # speech cost cannot be run up with huge text


def test_signup_and_conversation_rate_limits(monkeypatch):
    monkeypatch.setattr(main, "RL_SIGNUP", 3)
    main._hits.clear()
    codes = [client.post("/api/auth/demo", json={}).status_code for _ in range(5)]
    assert codes[:3] == [200, 200, 200] and codes[3:] == [429, 429]                    # a script cannot mass-create accounts
    monkeypatch.setattr(main, "RL_SIGNUP", 0)
    c = Chat()
    monkeypatch.setattr(main, "RL_TURN", 2)
    main._hits.clear()
    assert [client.post("/api/turn", json={"session_id": c.sid, "text": "hi"}).status_code for _ in range(3)] == [200, 200, 429]
    monkeypatch.setattr(main, "RL_TURN", 0)
    main._hits.clear()


def test_the_mock_portal_is_rate_limited_too(monkeypatch):
    monkeypatch.setattr(main, "RL_SIGNUP", 2)
    main._hits.clear()
    codes = [client.post("/mock/ksmart/submit", json={}).status_code for _ in range(3)]
    assert codes == [200, 200, 429]                                    # no sign-in, and each call takes a number: limited
    assert client.post("/api/auth/demo", json={}).status_code == 200    # its own count: sign-ins are not used up by it
    monkeypatch.setattr(main, "RL_SIGNUP", 0)
    main._hits.clear()


def test_deep_health_check_cannot_be_used_to_run_up_llm_bills(monkeypatch):
    from backend import llm
    calls = []
    monkeypatch.setattr(llm, "ping", lambda: calls.append(1) or {"ok": True})
    r = client.get("/api/health?deep=1", headers={"X-Forwarded-For": "203.0.113.5"})    # arrives through a proxy = from the internet
    assert r.status_code == 200 and "llm_check" not in r.json() and not calls


def test_hostile_input_is_inert_and_never_breaks_the_server():
    c = Chat()
    for evil in ("<script>alert(1)</script>", "'; DROP TABLE cases;--", "../../etc/passwd", "{{7*7}}", "\x00‮" * 50, "അ" * 5000):
        r = client.post("/api/turn", json={"session_id": c.sid, "text": evil})
        assert r.status_code == 200, evil
    assert client.get(f"/api/session/{c.sid}").status_code == 200                      # tables intact
    for bad in ({"letter_id": "abc"}, {"letter_id": None}, {"letter_id": [1]}):
        assert client.post("/api/family/flag", json={"session_id": c.sid, **bad}).status_code in (200, 404, 422)
    assert client.post("/api/fastforward", json={"session_id": c.sid, "days": "x"}).status_code == 200
    assert client.post("/api/turn", json={"session_id": 5, "text": "x"}).status_code in (404, 422)
    assert client.get("/static/../backend/main.py").status_code in (404, 400)           # no path traversal out of static/
    assert client.get("/static/%2e%2e/backend/main.py").status_code == 404


def test_token_forgery_and_other_peoples_data():
    a, b = Chat(), Chat()
    anon = client.__class__(client.app)
    for tok in ("", "x", a.token[:-1] + ("A" if a.token[-1] != "A" else "B"), "Bearer", a.token + "x"):
        assert anon.get(f"/api/session/{a.sid}", headers={"Authorization": f"Bearer {tok}"}).status_code == 401
    anon.headers["Authorization"] = f"Bearer {b.token}"
    for r in (anon.get(f"/api/session/{a.sid}"), anon.post("/api/fastforward", json={"session_id": a.sid, "days": 1}),
              anon.post("/api/settings", json={"session_id": a.sid, "lang": "en"}), anon.delete(f"/api/session/{a.sid}")):
        assert r.status_code == 404


def test_database_integrity_indexes_backup_and_token_cleanup(tmp_path, monkeypatch):
    import sqlite3
    from backend import db
    t, sid, _ = login()
    with db.conn() as c:
        assert c.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert c.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        names = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='index'")}
        assert {"ix_cases_session", "ix_letters_case", "ix_sessions_user", "ix_feed_session"} <= names
        try:                                                                  # a case cannot point at a session that does not exist
            c.execute("INSERT INTO cases(session_id,type,status) VALUES ('nope','x','Drafted')")
            raise AssertionError("foreign key not enforced")
        except sqlite3.IntegrityError:
            pass
        try:                                                                  # a status outside the five allowed values is refused
            c.execute("INSERT INTO cases(session_id,type,status) VALUES (?,'x','Bogus')", (sid,))
            raise AssertionError("status check not enforced")
        except sqlite3.IntegrityError:
            pass
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {t}"}).status_code == 200      # old tokens were not wiped by clean-up
    b = db.backup()
    assert b and sqlite3.connect(b).execute("SELECT COUNT(*) FROM sessions").fetchone()[0] >= 1


def test_friendly_errors_and_page_metadata(monkeypatch):
    r = client.get("/no-such-page")
    assert r.status_code == 404 and "text/html" in r.headers["content-type"] and "Pension Sahayi" in r.text    # a page, not JSON
    assert client.get("/api/nothing").json() == {"error": "Not Found"}
    quiet = client.__class__(client.app, raise_server_exceptions=False)
    monkeypatch.setattr(main.speech, "status", lambda: 1 / 0)                              # something breaks inside the server
    r = quiet.get("/api/health")
    assert r.status_code == 500 and r.json() == {"error": "server"} and "ZeroDivision" not in r.text and "Traceback" not in r.text
    html = client.get("/").text
    assert 'name="description"' in html and 'property="og:title"' in html and 'rel="icon"' in html
    assert client.get("/static/app.js", headers={"Accept-Encoding": "gzip"}).headers.get("content-encoding") == "gzip"


def test_empty_settings_from_docker_compose_fall_back_to_defaults(monkeypatch):
    """docker compose passes unset variables as empty strings; that must mean 'use the default', never 'blank' or 'off'."""
    from backend import llm
    monkeypatch.setenv("RL_SIGNUP", ""); monkeypatch.setenv("TTS_MAX_CHARS", "")
    assert main._env_int("RL_SIGNUP", 60) == 60 and main._env_int("TTS_MAX_CHARS", 4000) == 4000
    monkeypatch.setenv("RL_SIGNUP", "0"); assert main._env_int("RL_SIGNUP", 60) == 0          # an explicit 0 still switches a limit off
    monkeypatch.setenv("LLM_MODEL", "")
    seen = {}
    class R:
        status_code = 200
        def json(self): return {"content": [{"text": "{}"}], "choices": [{"message": {"content": "{}"}}]}
        def raise_for_status(self): pass
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k"); monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(llm.httpx, "post", lambda url, **kw: seen.setdefault(url, kw["json"]["model"]) and R())
    for call in (llm._call_anthropic, llm._call_groq):
        try: call("hello")
        except Exception: pass
    assert seen and all(m for m in seen.values()), seen                                      # never an empty model name


def test_simultaneous_taps_on_one_conversation_act_once():
    """Two 'Yes, send it' taps at the same moment (double tap, two tabs) must send the letter once, not twice."""
    import concurrent.futures as cf
    r = client.post("/api/auth/verify", json={"phone": "9000000001", "code": "123456"}).json()
    h = {"Authorization": "Bearer " + r["token"]}
    sid = client.post("/api/demo/reset", headers=h).json()["session_id"]
    client.post("/api/turn", headers=h, json={"session_id": sid, "text": "yes"})                # the follow-up letter is waiting for a yes
    def tap(_):
        return client.post("/api/turn", headers=h, json={"session_id": sid, "action": "answer", "value": "yes"}).status_code
    with cf.ThreadPoolExecutor(6) as ex:
        assert set(ex.map(tap, range(6))) == {200}
    snap = client.get(f"/api/session/{sid}", headers=h).json()
    sent = [l for cs in snap["cases"] for l in cs["letters"] if l["status"] == "sent"]
    assert len(sent) == 2 and len({l["reference"] for l in sent}) == 2                      # the original + exactly one follow-up
    assert len([f for f in snap["feed"] if f["kind"] == "submitted" and "was sent" in f["text_en"]]) == 2     # no duplicate family message


def test_family_flag_and_reminders_produce_a_new_chat_message_number():
    """The chat hides a reply whose turn number equals the last one it showed. A family flag / a fast-forward reminder is a NEW
    assistant message, so its turn number must change (it used to be spoken but never written in the chat)."""
    r = client.post("/api/auth/verify", json={"phone": "9000000002", "code": "123456"}).json()
    h = {"Authorization": "Bearer " + r["token"]}
    sid = client.post("/api/demo/reset", headers=h).json()["session_id"]
    snap = client.get(f"/api/session/{sid}", headers=h).json()
    draft = next(l for c in snap["cases"] for l in c["letters"] if l["status"] == "drafted")
    # the family flags a mistake while the pensioner is NOT in the middle of a letter: it is queued as a notification
    q = client.post("/api/family/flag", headers=h, json={"session_id": sid, "letter_id": draft["id"], "note": "wrong office"}).json()
    assert q["view"] is None
    # ... and the pensioner opens the letter and is reading it when the family flags another mistake: this is the message that was missing
    v = client.post("/api/turn", headers=h, json={"session_id": sid, "action": "next_proposal"}).json()["view"]
    assert v["stage"] in ("letter_review", "letter_change")
    n0 = v["n"]
    f = client.post("/api/family/flag", headers=h, json={"session_id": sid, "letter_id": draft["id"], "note": "wrong date"}).json()
    assert f["view"] and f["view"]["n"] > n0 and "wrong date" in f["view"]["reply"]["en"]
    ff = client.post("/api/fastforward", headers=h, json={"session_id": sid, "days": 8}).json()
    assert ff["events"]                                       # time moved and a reminder fired; its message is queued behind the open letter


def test_deep_health_check_answers_to_your_own_machine_and_network_only():
    """Local Docker requests come from 172.x (Docker's internal network); the paid check must work there but never for the internet."""
    from backend.main import _is_local
    for host in ("127.0.0.1", "::1", "172.17.0.1", "172.31.255.254", "192.168.1.20", "10.1.2.3"):
        assert _is_local(host), host
    for host in ("8.8.8.8", "203.0.113.9", "100.64.0.1", "172.32.0.1", "2001:4860:4860::8888", "not-an-ip", ""):
        assert not _is_local(host), host


def test_page_and_scripts_are_revalidated_and_chrome_is_told_not_to_translate():
    for path in ("/", "/static/app.js", "/static/style.css"):
        r = client.get(path)
        assert r.headers["cache-control"] == "no-cache", path                    # never silently reused after a rebuild
    assert "etag" in client.get("/static/app.js").headers                       # so the check is cheap (304 Not Modified)
    r = client.get("/static/app.js", headers={"If-None-Match": client.get("/static/app.js").headers["etag"]})
    assert r.status_code == 304
    html = client.get("/").text
    assert 'translate="no"' in html and 'name="google" content="notranslate"' in html      # Chrome must not auto-translate the Malayalam screens


def test_backups_are_made_every_day_while_running_not_only_at_start(monkeypatch):
    """The privacy notice promises daily copies kept 7 days: the app checks every hour, not only when it starts."""
    import asyncio
    from backend import db
    calls = []
    monkeypatch.setattr(main, "BACKUP_CHECK_S", 0.01)

    def fake_backup():
        calls.append(1)
        if len(calls) == 2:
            raise OSError("disk full")
    monkeypatch.setattr(db, "backup", fake_backup)

    async def run():
        task = asyncio.create_task(main._daily_backups())
        await asyncio.sleep(0.1)
        task.cancel()
    asyncio.run(run())
    assert len(calls) >= 3                     # kept going after a failed backup
