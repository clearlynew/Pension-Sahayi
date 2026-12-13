"""Sign-in codes by SMS (Twilio): the code is random, kept only as a keyed hash, expires, has a try limit and a resend wait; the demo
numbers never get an SMS; a trial account's refusal is reported as such; without the Twilio keys the app stays in prototype mode."""
import re

import pytest

from tests.test_flow import client  # noqa: F401  (also sets up the temp DB and env)

from backend import auth, db

KEYS = {"TWILIO_ACCOUNT_SID": "ACtest", "TWILIO_AUTH_TOKEN": "tok", "TWILIO_FROM_NUMBER": "+15550000000"}


@pytest.fixture
def sms(monkeypatch):
    for k, v in KEYS.items():
        monkeypatch.setenv(k, v)
    sent = []

    def fake(to, body):
        sent.append((to, body))
        return None
    monkeypatch.setattr(auth, "_send_sms", fake)
    with db.conn() as c:
        c.execute("DELETE FROM auth_codes")
    return sent


def code_of(sent):
    return re.search(r"code: (\d{6})", sent[-1][1])[1]


def test_without_the_twilio_keys_or_with_otp_mode_prototype_nothing_is_sent(monkeypatch):
    for k in KEYS:
        monkeypatch.delenv(k, raising=False)
    assert auth.verify_mode() == "prototype"
    for k, v in KEYS.items():
        monkeypatch.setenv(k, v)
    assert auth.verify_mode() == "sms"
    monkeypatch.setenv("OTP_MODE", "prototype")
    assert auth.verify_mode() == "prototype"


def test_a_real_code_is_sent_kept_only_hashed_and_works_once(sms, monkeypatch):
    with db.conn() as c:
        r = auth.request_code(c, "9876512345", "https://example.org")
        assert r == {"ok": True, "mode": "sms", "last3": "345"} and sms[-1][0] == "9876512345"
        code = code_of(sms)
        assert sms[-1][1].endswith(f"@example.org #{code}")                  # the WebOTP line, so Android can offer to fill it in
        row = db.row(c, "SELECT * FROM auth_codes")
        assert code not in str(dict(row)) and "9876512345" not in str(dict(row))
        assert auth.verify_code(c, "9876512345", "000000" if code != "000000" else "111111")["error"] == "wrong"
        assert auth.verify_code(c, "9876512345", code)["ok"]
        assert auth.verify_code(c, "9876512345", code)["error"] == "expired"  # used up


def test_wrong_tries_expiry_resend_wait_and_hourly_cap(sms, monkeypatch):
    now = [1_000_000.0]
    monkeypatch.setattr(auth.time, "time", lambda: now[0])
    with db.conn() as c:
        auth.request_code(c, "9876512346")
        code = code_of(sms)
        bad = "000000" if code != "000000" else "111111"
        errs = [auth.verify_code(c, "9876512346", bad)["error"] for _ in range(5)]
        assert errs == ["wrong"] * 4 + ["tries"] and auth.verify_code(c, "9876512346", code)["error"] == "tries"
        r = auth.request_code(c, "9876512346")
        assert r["error"] == "wait" and 1 <= r["wait"] <= 30
        now[0] += 31
        auth.request_code(c, "9876512346")
        now[0] += auth.CODE_TTL + 1
        assert auth.verify_code(c, "9876512346", code_of(sms))["error"] == "expired"
        for _ in range(3):
            now[0] += 31
            assert auth.request_code(c, "9876512346")["ok"]
        now[0] += 31
        assert auth.request_code(c, "9876512346")["error"] == "limit"         # 5 an hour
        now[0] += 3600
        assert auth.request_code(c, "9876512346")["ok"]


def test_demo_numbers_never_get_an_sms_and_take_any_six_digits(sms):
    with db.conn() as c:
        assert auth.request_code(c, "9000000001") == {"ok": True, "mode": "prototype"} and not sms
        assert auth.verify_code(c, "9000000001", "123456")["ok"]


def test_send_failures_are_reported_and_the_api_says_which(sms, monkeypatch):
    monkeypatch.setattr(auth, "_send_sms", lambda to, body: "trial")
    r = client.post("/api/auth/request", json={"phone": "9876512399"})
    assert r.status_code == 502 and r.json() == {"ok": False, "error": "trial"}
    with db.conn() as c:
        assert auth.verify_code(c, "9876512399", "123456")["error"] == "expired"      # no code was made, so nothing can sign in


def test_twilio_error_codes_map_to_trial_or_send(monkeypatch):
    for k, v in KEYS.items():
        monkeypatch.setenv(k, v)

    class R:
        def __init__(self, status, body): self.status_code, self._b = status, body
        def json(self): return self._b
    calls = []
    monkeypatch.setattr(auth.httpx, "post", lambda url, **kw: (calls.append((url, kw)), R(400, {"code": 21608}))[1])
    assert auth._send_sms("9876512345", "hi") == "trial"
    assert calls[0][1]["data"]["To"] == "+919876512345" and calls[0][1]["auth"] == ("ACtest", "tok")
    monkeypatch.setattr(auth.httpx, "post", lambda url, **kw: R(500, {}))
    assert auth._send_sms("9876512345", "hi") == "send"
    monkeypatch.setattr(auth.httpx, "post", lambda url, **kw: R(201, {}))
    assert auth._send_sms("9876512345", "hi") is None


def test_twilio_verify_sends_and_checks_the_code_and_we_never_see_it(monkeypatch):
    for k, v in {**KEYS, "TWILIO_VERIFY_SID": "VAtest"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("TWILIO_FROM_NUMBER")
    assert auth.verify_mode() == "sms"                                     # Verify alone is enough (a trial account's only way)

    class R:
        def __init__(self, status, body): self.status_code, self._b = status, body
        def json(self): return self._b
    calls = []

    def fake(url, **kw):
        calls.append((url.rsplit("/", 1)[-1], kw["data"]))
        if url.endswith("/Verifications"):
            return R(201, {"status": "pending"})
        return R(200, {"status": "approved" if kw["data"]["Code"] == "424242" else "pending"})
    monkeypatch.setattr(auth.httpx, "post", fake)
    with db.conn() as c:
        c.execute("DELETE FROM auth_codes")
        assert auth.request_code(c, "9876512377")["mode"] == "sms"
        assert calls[-1] == ("Verifications", {"To": "+919876512377", "Channel": "sms"})
        assert auth.verify_code(c, "9876512377", "111111")["error"] == "wrong"
        assert auth.verify_code(c, "9876512377", "424242")["ok"]
        assert calls[-1] == ("VerificationCheck", {"To": "+919876512377", "Code": "424242"})
        assert auth.verify_code(c, "9876512377", "424242")["error"] == "expired"        # used once
        monkeypatch.setattr(auth.httpx, "post", lambda url, **kw: R(400, {"code": 60203, "message": "Max send attempts reached"}))
        monkeypatch.setattr(auth.time, "time", lambda: 9e9)
        assert auth.request_code(c, "9876512377")["error"] == "limit"
        monkeypatch.setattr(auth.httpx, "post", lambda url, **kw: R(400, {"code": 21608, "message": "unverified number on a trial account"}))
        assert auth.request_code(c, "9876512378")["error"] == "trial"
