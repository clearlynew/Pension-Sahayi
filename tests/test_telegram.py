"""Telegram family updates (backend/telegram.py), with the Bot API faked: no test touches the network."""
import time

import pytest

from tests.test_flow import Chat, client, onboard  # noqa: F401  (also sets up the temp DB and env)

from backend import db, flow, main, telegram


@pytest.fixture
def bot(monkeypatch):
    """A fake Bot API. `bot.calls` records (method, params); `bot.updates` is what the next getUpdates returns; `bot.fail` makes sends fail."""
    class Fake:
        calls, updates, fail = [], [], False

        def __call__(self, method, **params):
            self.calls.append((method, params))
            if method == "getMe":
                return {"username": "PensionSahayiTestBot"}
            if method == "getUpdates":
                u, self.updates = self.updates, []
                return u
            if method == "sendMessage" and self.fail:
                raise RuntimeError("telegram down")
            return True

        def sent(self, chat=None):
            return [p for m, p in self.calls if m == "sendMessage" and (chat is None or p["chat_id"] == chat)]
    fake = Fake()
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:test")
    monkeypatch.setattr(telegram, "_api", fake)
    monkeypatch.setattr(telegram, "_username", None)
    return fake


def ready():
    ch = Chat()
    onboard(ch)                                          # family updates on ("അതെ")
    return ch


def msg(chat, text, kind="private"):
    return {"message": {"chat": {"id": chat, "type": kind}, "text": text}}


def link(ch, chat):
    client.headers["Authorization"] = f"Bearer {ch.token}"          # the API is called as whoever spoke last
    r = client.post("/api/telegram/link", json={"session_id": ch.sid})
    assert r.status_code == 200, r.text
    code = r.json()["url"].split("start=")[1]
    telegram.handle(msg(chat, "/start " + code), main._tg_flag)
    return r.json()


def draft(sid):
    with db.conn() as c:
        cid = db.insert(c, "cases", session_id=sid, type="complaint", status="Drafted", title_ml="പരാതി", title_en="Complaint")
        lid = db.insert(c, "letters", case_id=cid, session_id=sid, kind="initial", body="മലയാളം കത്ത്", body_en="The English meaning", status="drafted")
        S = flow.Sess(c, sid)
        flow._feed(S, "draft", "ഡ്രാഫ്റ്റ് തയ്യാറായി", "Draft ready", lid)
    return lid


def rows(table, sid):
    with db.conn() as c:
        return db.rows(c, f"SELECT * FROM {table} WHERE session_id=?", sid)


def test_off_without_a_token(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    ch = ready()
    assert ch.snap["telegram"] == {"on": False, "linked": 0}
    assert client.post("/api/telegram/link", json={"session_id": ch.sid}).status_code == 404


def test_link_gives_a_one_time_code_as_qr_and_link(bot):
    ch = ready()
    r = client.post("/api/telegram/link", json={"session_id": ch.sid}).json()
    assert r["url"].startswith("https://t.me/PensionSahayiTestBot?start=") and r["minutes"] == 15
    assert len(r["qr"]) >= 21 and all(len(row) == len(r["qr"]) and set(row) <= {"0", "1"} for row in r["qr"])
    assert len(rows("tg_links", ch.sid)) == 1


def test_start_links_once_and_an_old_code_is_refused(bot):
    ch = ready()
    r = client.post("/api/telegram/link", json={"session_id": ch.sid}).json()
    code = r["url"].split("start=")[1]
    telegram.handle(msg(7, "/start " + code), main._tg_flag)
    assert [x["chat_id"] for x in rows("tg_chats", ch.sid)] == [7] and rows("tg_links", ch.sid) == []
    assert client.post("/api/telegram/status", json={"session_id": ch.sid}).json()["linked"] == 1
    telegram.drain()
    assert "Linked" in bot.sent(7)[-1]["text"]                    # the welcome, which says the family can flag but never approve
    telegram.handle(msg(8, "/start " + code), main._tg_flag)       # the same code again: refused
    assert "expired or was already used" in bot.sent(8)[-1]["text"] and len(rows("tg_chats", ch.sid)) == 1
    r2 = client.post("/api/telegram/link", json={"session_id": ch.sid}).json()
    with db.conn() as c:
        c.execute("UPDATE tg_links SET expires=?", (time.time() - 1,))
    telegram.handle(msg(9, "/start " + r2["url"].split("start=")[1]), main._tg_flag)   # an expired code: refused
    assert "expired" in bot.sent(9)[-1]["text"] and len(rows("tg_chats", ch.sid)) == 1


def family_off(sid):
    with db.conn() as c:
        S = flow.Sess(c, sid)
        S.ctx["profile"]["family_ok"] = {"v": "no", "ml": "വേണ്ട", "en": "No"}
        S.save()


def test_turning_family_updates_off_unlinks_and_refuses_new_codes(bot):
    ch = ready()
    link(ch, 7)
    family_off(ch.sid)
    assert rows("tg_chats", ch.sid) == []
    telegram.drain()
    assert "stopped from the app" in bot.sent(7)[-1]["text"]
    assert client.post("/api/telegram/link", json={"session_id": ch.sid}).status_code == 409


def test_a_draft_reaches_the_linked_chat_with_the_letter_and_a_flag_button(bot):
    ch = ready()
    link(ch, 7)
    telegram.drain()
    lid = draft(ch.sid)
    assert telegram.drain() == 1
    m = bot.sent(7)[-1]
    assert "Draft ready" in m["text"] and "ഡ്രാഫ്റ്റ് തയ്യാറായി" in m["text"]
    assert "മലയാളം കത്ത്" in m["text"] and "The English meaning" in m["text"] and "Only the pensioner can approve" in m["text"]
    assert m["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"f:{lid}"
    assert rows("tg_outbox", ch.sid) == []


def test_nothing_is_queued_for_a_conversation_nobody_linked(bot):
    ch = ready()
    draft(ch.sid)
    assert rows("tg_outbox", ch.sid) == [] and telegram.drain() == 0


def test_flag_from_telegram_marks_the_letter_but_never_changes_the_open_screen(bot):
    ch = ready()
    link(ch, 7)
    lid = draft(ch.sid)
    stage = ch.stage
    telegram.handle({"callback_query": {"id": "q1", "data": f"f:{lid}", "message": {"chat": {"id": 7}}}}, main._tg_flag)
    telegram.drain()
    assert "What should be changed" in bot.sent(7)[-1]["text"]
    telegram.handle(msg(7, "the office name is wrong"), main._tg_flag)
    with db.conn() as c:
        L = db.row(c, "SELECT status, flag_note FROM letters WHERE id=?", lid)
        assert L["status"] == "changes_requested" and L["flag_note"] == "the office name is wrong"
        assert flow.Sess(c, ch.sid).ctx["stage"] == stage           # waits as news for the pensioner; the screen is not taken over
    assert any(f["kind"] == "flag" for f in rows("feed", ch.sid))
    telegram.drain()
    assert "Flagged" in bot.sent(7)[-1]["text"]


def test_skip_flags_without_a_note_and_a_sent_letter_cannot_be_flagged(bot):
    ch = ready()
    link(ch, 7)
    lid = draft(ch.sid)
    telegram.handle({"callback_query": {"id": "q", "data": f"f:{lid}", "message": {"chat": {"id": 7}}}}, main._tg_flag)
    telegram.handle(msg(7, "/skip"), main._tg_flag)
    with db.conn() as c:
        assert db.row(c, "SELECT status FROM letters WHERE id=?", lid)["status"] == "changes_requested"
        db.update(c, "letters", lid, status="sent")
    telegram.handle({"callback_query": {"id": "q", "data": f"f:{lid}", "message": {"chat": {"id": 7}}}}, main._tg_flag)
    telegram.handle(msg(7, "another note"), main._tg_flag)
    telegram.drain()
    assert "can no longer be changed" in bot.sent(7)[-1]["text"]


def test_someone_else_cannot_flag_a_letter_of_a_conversation_they_are_not_linked_to(bot):
    a, b = ready(), ready()
    link(a, 7)
    lid = draft(b.sid)
    telegram.handle({"callback_query": {"id": "q", "data": f"f:{lid}", "message": {"chat": {"id": 7}}}}, main._tg_flag)
    with db.conn() as c:
        assert db.row(c, "SELECT pending_letter FROM tg_chats WHERE chat_id=7")["pending_letter"] is None


def test_stop_in_telegram_and_stop_in_the_app(bot):
    ch = ready()
    link(ch, 7)
    telegram.handle(msg(7, "/stop"), main._tg_flag)
    assert rows("tg_chats", ch.sid) == [] and "Stopped" in bot.sent(7)[-1]["text"]
    link(ch, 8)
    r = client.post("/api/telegram/unlink", json={"session_id": ch.sid}).json()
    assert r["telegram"]["linked"] == 0
    telegram.drain()
    assert "stopped from the app" in bot.sent(8)[-1]["text"]


def test_delete_my_data_erases_everything_telegram(bot):
    ch = ready()
    link(ch, 7)
    draft(ch.sid)
    client.post("/api/telegram/link", json={"session_id": ch.sid})
    with db.conn() as c:
        db.erase_session(c, ch.sid)
    assert rows("tg_chats", ch.sid) == rows("tg_links", ch.sid) == rows("tg_outbox", ch.sid) == []


def test_a_failing_send_is_retried_then_dropped(bot):
    ch = ready()
    link(ch, 7)
    bot.fail = True
    for i in range(telegram.MAX_TRIES):
        assert telegram.drain() == 0
    assert rows("tg_outbox", ch.sid) == []                          # the welcome was given up after MAX_TRIES


def test_polling_moves_on_past_every_update_and_ignores_groups(bot):
    ch = ready()
    r = client.post("/api/telegram/link", json={"session_id": ch.sid}).json()
    code = r["url"].split("start=")[1]
    bot.updates = [{"update_id": 5, "message": {"weird": True}},
                   {"update_id": 6, **msg(-100, "/start " + code, kind="group")},
                   {"update_id": 7, "edited_message": {}}]
    assert telegram.poll_once(0, main._tg_flag) == 8
    assert rows("tg_chats", ch.sid) == []                           # a group cannot use the code; it still works for a person
    telegram.handle(msg(7, "/start " + code), main._tg_flag)
    assert len(rows("tg_chats", ch.sid)) == 1


def test_bot_api_errors(monkeypatch):
    class R:
        def __init__(self, code, body):
            self.status_code, self._b = code, body

        def json(self):
            return self._b
    monkeypatch.setattr(telegram.httpx, "post", lambda *a, **k: R(409, {}))
    with pytest.raises(telegram.Conflict):
        telegram._api("getUpdates")
    monkeypatch.setattr(telegram.httpx, "post", lambda *a, **k: R(400, {"ok": False, "description": "chat not found"}))
    with pytest.raises(RuntimeError, match="chat not found"):
        telegram._api("sendMessage", chat_id=1, text="x")
