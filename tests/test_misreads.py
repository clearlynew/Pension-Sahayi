"""Opt-in "help improve the app" (backend/misreads.py): misread sentences kept, scrubbed, only when the person turned it on."""
import runpy
from pathlib import Path

from tests.test_flow import Chat, client, onboard  # noqa: F401  (also sets up the temp DB and env)

from backend import db, flow, misreads

KINDS = {k: f.kind for k, f in flow.FIELDS.items()}
PROFILE = {"name": {"v": "Mary Thomas", "ml": "മേരി തോമസ്", "en": "Mary Thomas"},
           "local_body": {"v": "Kodungallur Municipality", "ml": "കൊടുങ്ങല്ലൂർ നഗരസഭ", "en": "Kodungallur Municipality"},
           "family_ok": {"v": "yes", "ml": "അതെ", "en": "Yes"}}


def kept(sid):
    with db.conn() as c:
        return [r[0] for r in c.execute("SELECT text FROM misreads WHERE session_id=?", (sid,))]


def ready():
    ch = Chat()
    onboard(ch)
    return ch


def test_scrub_takes_out_numbers_names_places_and_addresses():
    s = misreads.scrub("Mary Thomas from Kodungallur said 9876543210 and ൧൨ to Joseph, see www.x.in", PROFILE, KINDS)
    assert "Mary" not in s and "Thomas" not in s and "Kodungallur" not in s and "Joseph" not in s and "www" not in s
    assert "9876" not in s and "൧" not in s and "#" in s
    assert misreads.scrub("മേരി തോമസ് പെൻഷൻ", PROFILE, KINDS) == "[…] […] പെൻഷൻ"        # saved Malayalam name too
    assert misreads.scrub("yes I said pension", PROFILE, KINDS) == "yes I said pension"     # a choice value like "yes" is not a name


def test_off_by_default_nothing_kept():
    ch = ready()
    assert ch.snap["improve"] is False
    ch.say("blorp wibble frumious")
    assert kept(ch.sid) == []


def test_opted_in_keeps_the_misread_sentence_scrubbed():
    ch = ready()
    r = client.post("/api/settings", json={"session_id": ch.sid, "improve": True}).json()
    assert r["improve"] is True
    ch.say("blorp wibble Mary 42")
    assert kept(ch.sid) == ["blorp wibble […] #"]
    assert ch.snap["improve"] is True
    assert client.get("/api/metrics").json()["stored"]["misread_sentences_kept"] >= 1


def test_answers_to_personal_questions_are_never_kept():
    with db.conn() as c:
        for kind in ("name", "phone", "dob", "ref", "text"):
            assert misreads.record(c, "s", "anything at all", "ask", "x", kind, "en", {}, KINDS) is False
        assert misreads.record(c, "s", "##", "idle", None, None, "en", {}, KINDS) is False          # nothing left after scrubbing
        c.execute("DELETE FROM misreads WHERE session_id='s'")


def test_turning_it_off_and_delete_my_data_erase_them():
    ch = ready()
    client.post("/api/settings", json={"session_id": ch.sid, "improve": True})
    ch.say("blorp wibble")
    assert kept(ch.sid)
    client.post("/api/settings", json={"session_id": ch.sid, "improve": False})
    assert kept(ch.sid) == []
    client.post("/api/settings", json={"session_id": ch.sid, "improve": True})
    ch.say("blorp wibble")
    with db.conn() as c:
        db.erase_session(c, ch.sid)
    assert kept(ch.sid) == []


def test_old_entries_expire_and_the_review_list_hides_who():
    with db.conn() as c:
        c.execute("INSERT INTO misreads(session_id, created, stage, text) VALUES ('old', datetime('now', '-91 days'), 'idle', 'old one')")
        c.execute("INSERT INTO misreads(session_id, stage, text) VALUES ('new', 'idle', 'new one')")
        rows = misreads.review(c)
        texts = [r["text"] for r in rows]
        assert "old one" not in texts and "new one" in texts
        assert all("session_id" not in r for r in rows)
        c.execute("DELETE FROM misreads WHERE session_id='new'")


def test_review_script(capsys):
    main = runpy.run_path(str(Path(__file__).resolve().parent.parent / "scripts" / "misreads.py"))["main"]
    assert main([]) == 0 and "misread sentence(s) kept" in capsys.readouterr().out
    assert main(["--csv"]) == 0 and capsys.readouterr().out.startswith("created,stage,field,lang,text")
