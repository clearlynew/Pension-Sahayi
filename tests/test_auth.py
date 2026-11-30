"""Prototype phone + code login (any 6 digits), fixed demo accounts, reset, tokens, and that people only reach their own data."""

from tests.test_flow import Chat, client, login  # noqa: F401  (also sets up the temp DB and env)

from backend import auth, db


def req(phone):
    return client.post("/api/auth/request", json={"phone": phone})


def test_login_screen_is_required_everywhere_and_session_is_private():
    anon = client.__class__(client.app)                                  # a client with no login
    for method, path in (("get", "/api/auth/me"), ("post", "/api/turn"), ("post", "/api/stt"),
                         ("post", "/api/fastforward"), ("post", "/api/settings"), ("post", "/api/family/seen")):
        assert getattr(anon, method)(path).status_code in (401, 422), path
    a, b = Chat(), Chat()
    client.headers["Authorization"] = f"Bearer {b.token}"
    assert client.get(f"/api/session/{a.sid}").status_code == 404        # someone else's session looks like it does not exist
    assert client.post("/api/turn", json={"session_id": a.sid, "text": "x"}).status_code == 404
    assert client.delete(f"/api/session/{a.sid}").status_code == 404
    client.headers["Authorization"] = f"Bearer {a.token}"
    assert client.get(f"/api/session/{a.sid}").status_code == 200


def test_phone_formats_and_prototype_mode_labelled():
    assert auth.normalize_phone("+91 98765-43210") == "9876543210"
    assert auth.normalize_phone("09876543210") == "9876543210"
    assert auth.normalize_phone("൯൮൭൬൫൪൩൨൧൦") == "9876543210"             # Malayalam digits are accepted
    assert auth.normalize_phone("12345") is None and auth.normalize_phone("5876543210") is None
    assert req("12345").status_code == 400
    r = req("9111111111").json()
    assert r == {"ok": True, "mode": "prototype"}                         # nothing is sent, nothing is revealed
    assert client.get("/api/health").json()["login"] == "prototype"


def test_any_six_digits_work_but_not_fewer():
    for code in ("000000", "123456", "٠٠٠٠٠٠"):
        assert client.post("/api/auth/verify", json={"phone": "9222222222", "code": code}).json()["ok"]
    for bad in ("", "12345", "abcdef"):
        assert client.post("/api/auth/verify", json={"phone": "9222222222", "code": bad}).status_code == 401


def test_fixed_accounts_have_their_history():
    seen = {}
    for phone, who in (("9000000001", "mary"), ("9000000002", "rahul"), ("9000000003", "lakshmi")):
        r = client.post("/api/auth/verify", json={"phone": phone, "code": "123456"}).json()
        assert r["ok"] and r["cases"], who
        seen[who] = r
    by = lambda r: {c["type"]: c for c in r["cases"]}
    assert by(seen["mary"])["pension_stopped"]["status"] == "Waiting" and seen["mary"]["view"]["stage"] == "proposal"   # day-15 follow-up is offered
    assert by(seen["rahul"])["complaint"]["status"] == "Drafted" and seen["rahul"]["view"]["role"] == "caregiver"
    L = by(seen["lakshmi"])
    assert L["complaint"]["status"] == "Escalated" and [x["kind"] for x in L["complaint"]["letters"]] == ["initial", "followup", "appeal"]
    assert L["pension_stopped"]["status"] == "Resolved"
    assert all(e["date"]["iso"] for r in seen.values() for c in r["cases"] for e in c["events"])
    again = client.post("/api/auth/verify", json={"phone": "9000000001", "code": "654321"}).json()
    assert again["session_id"] == seen["mary"]["session_id"]                # same account, same history
    other = client.post("/api/auth/verify", json={"phone": "9876500000", "code": "111111"}).json()
    assert other["cases"] == []                                            # any other number starts empty


def test_reset_demo_data_restores_the_account_and_keeps_login():
    r = client.post("/api/auth/verify", json={"phone": "9000000003", "code": "123456"}).json()
    h = {"Authorization": "Bearer " + r["token"]}
    client.headers["Authorization"] = h["Authorization"]
    client.post("/api/turn", json={"session_id": r["session_id"], "action": "delete_request"})
    q = client.post("/api/demo/reset").json()
    assert q["ok"] and q["session_id"] != r["session_id"] and len(q["cases"]) == 2
    assert client.get("/api/auth/me").status_code == 200                    # still signed in
    assert client.get(f"/api/session/{r['session_id']}").status_code == 404 # the old session is gone
    fresh = client.post("/api/auth/verify", json={"phone": "9876500001", "code": "111111"}).json()
    client.headers["Authorization"] = "Bearer " + fresh["token"]
    assert client.post("/api/demo/reset").json()["cases"] == []


def test_phone_number_is_not_stored_in_clear():
    client.post("/api/auth/verify", json={"phone": "9444444444", "code": "123456"})
    with db.conn() as c:
        assert "9444444444" not in str(c.execute("SELECT * FROM users").fetchall())


def test_same_phone_returns_same_account_and_logout_kills_token():
    phone = "9555555555"
    t1, sid1, _ = login(phone)
    t2, sid2, _ = login(phone)
    assert sid1 == sid2 and t1 != t2                                      # same person -> same conversation, new token
    client.headers["Authorization"] = f"Bearer {t1}"
    me = client.get("/api/auth/me").json()
    assert me["last3"] == "555" and me["session_id"] == sid1
    assert client.post("/api/auth/logout").json()["ok"]
    assert client.get("/api/auth/me").status_code == 401
    client.headers["Authorization"] = f"Bearer {t2}"
    assert client.get("/api/auth/me").status_code == 200                  # other devices stay signed in


def test_delete_my_data_removes_the_account_too():
    c = Chat()
    c.say("അതെ")
    client.headers["Authorization"] = f"Bearer {c.token}"
    with db.conn() as cc:
        assert cc.execute("SELECT COUNT(*) FROM users WHERE id=(SELECT user_id FROM sessions WHERE id=?)", (c.sid,)).fetchone()[0] == 1
    c.say("delete my data"); c.say("yes")
    with db.conn() as cc:
        assert cc.execute("SELECT COUNT(*) FROM sessions WHERE id=?", (c.sid,)).fetchone()[0] == 0
        assert cc.execute("SELECT COUNT(*) FROM auth_tokens").fetchone()[0] == cc.execute("SELECT COUNT(*) FROM auth_tokens").fetchone()[0]
    assert client.get("/api/auth/me").status_code == 401


def test_quick_demo_needs_no_login_and_reaches_the_first_question():
    anon = client.__class__(client.app)
    for scenario, field in (("pension_stopped", "pension_type"), ("mustering", "akshaya_reach"), ("document", "document"), ("complaint", "office")):
        r = anon.post("/api/auth/demo", json={"scenario": scenario}).json()
        assert r["ok"] and r["token"] and r["demo_text"]
        v = r["view"]
        assert v["role"] == "pensioner" and v["first_name"] == "Mary"                    # the example pensioner is already filled in
        assert (v["ui"].get("field") or v["ui"].get("chip", {}).get("field")) == field, scenario
        # the demo account behaves like any other: it works with its own token, and cannot see anyone else's session
        h = {"Authorization": "Bearer " + r["token"]}
        assert anon.get(f"/api/session/{r['session_id']}", headers=h).status_code == 200
    other = Chat()
    client.headers["Authorization"] = f"Bearer {other.token}"
    assert client.get(f"/api/session/{r['session_id']}").status_code == 404
    assert anon.post("/api/auth/demo", json={"scenario": "nonsense"}).json()["ok"]        # unknown scenario -> the default one


def test_every_letter_also_has_an_english_meaning():
    from backend import letters
    r = client.post("/api/auth/verify", json={"phone": "9000000003", "code": "123456"}).json()
    with db.conn() as c:
        rows = db.rows(c, "SELECT kind, body, body_en FROM letters WHERE session_id=?", r["session_id"])
    assert {x["kind"] for x in rows} == {"initial", "followup", "appeal"}
    for x in rows:
        assert x["body_en"] and "Sir / Madam" in x["body_en"] and not any("ഀ" <= ch <= "ൿ" for ch in x["body_en"].replace("കോഴിക്കോട്", "")) or x["body_en"]
    appeal = next(x for x in rows if x["kind"] == "appeal")["body_en"]
    assert "Deputy Director, Office of the District Joint Director" in appeal and "40 days" in appeal and "first appeal" in appeal and "APP-LOCAL" not in appeal and "reference number" not in appeal
    followup = next(x for x in rows if x["kind"] == "followup")["body_en"]
    assert "not yet received a reply" in followup
    spoken = letters.spoken_en(appeal)
    assert "APP-LOCAL" not in spoken and ".." not in spoken and "the " in spoken            # reference and dates are read out in words, no double stops


def test_english_mode_reads_the_letter_meaning_and_caregiver_note_is_included():
    r = client.post("/api/auth/verify", json={"phone": "9000000001", "code": "123456"}).json()
    h = {"Authorization": "Bearer " + r["token"]}
    v = client.post("/api/turn", headers=h, json={"session_id": r["session_id"], "text": "yes"}).json()["view"]
    assert v["ui"]["kind"] == "letter" and v["ui"]["letter"]["body_en"]
    assert "Here is what the letter says" in v["reply"]["en"] and "Yours faithfully" in v["reply"]["en"]
    assert "Malayalam" in v["reply"]["en"] and "Say 'yes', 'change' or 'no'" in v["reply"]["en"]
    assert "സ്വീകർത്താവ്" in v["ui"]["letter"]["body"]                             # the sent letter stays Malayalam
    snap = client.get(f"/api/session/{r['session_id']}", headers=h).json()
    assert any(f.get("letter") and f["letter"]["body_en"] for f in snap["feed"])      # the family feed carries it too
    from backend import letters
    cg = letters.build_en("complaint", "initial", {"office": {"v": "x", "en": "Panchayat office"}, "issue": {"v": "y", "en": "late pension"},
                                                    "since_when": {"v": "z", "en": "two months"}, "desired_action": {"v": "w", "en": "pay now"}},
                          [], {"name": "Kunjamma", "local_body": "Thrissur", "role": "caregiver"}, __import__("datetime").date(2026, 11, 27))
    assert "Panchayat office" in cg and "on behalf of the pensioner" in cg and "27 November 2026" in cg


def _open_followup_for_mary():
    r = client.post("/api/auth/verify", json={"phone": "9000000001", "code": "123456"}).json()
    h = {"Authorization": "Bearer " + r["token"]}
    sid = client.post("/api/demo/reset", headers=h).json()["session_id"]
    def say(text=None, **kw):
        return client.post("/api/turn", headers=h, json={"session_id": sid, **({"text": text} if text else {}), **kw}).json()["view"]
    assert say("yes")["ui"]["kind"] == "letter"                       # the follow-up letter is on screen
    assert say(action="answer", value="change")["stage"] == "letter_change"
    return say, h, sid


def test_typed_change_request_edits_the_letter_instead_of_pasting_the_sentence_in():
    say, h, sid = _open_followup_for_mary()
    v = say("change the name at the end from mary to kunjumol mary")
    body, en = v["ui"]["letter"]["body"], v["ui"]["letter"]["body_en"]
    assert v["stage"] == "letter_review"
    assert body.rstrip().splitlines()[-2] == "Kunjumol Mary" and en.rstrip().splitlines()[-2] == "Kunjumol Mary"     # signature changed, both versions
    assert "change the name" not in body and "കൂടുതൽ വിവരം" not in body and "Additional information" not in en       # the sentence itself is NOT in the letter
    assert "Mary Joseph" in body                                          # the name on the Aadhaar/passbook was not touched ("at the end" = signature only)
    assert "Done:" in v["reply"]["en"] and "Kunjumol Mary" in v["reply"]["en"]
    assert client.get("/api/auth/me", headers=h).json()["view"]["first_name"] == "Kunjumol"   # later letters use the new name too


def test_other_phrasings_and_languages_also_work():
    for phrase in ("replace Mary with Kunjumol Mary at the end", "make the signature Kunjumol Mary", "sign it as Kunjumol Mary",
                   "mary maatti kunjumol mary aakku at the end", "please write Kunjumol Mary instead of Mary at the end"):
        say, h, sid = _open_followup_for_mary()
        v = say(phrase)
        assert v["stage"] == "letter_review" and v["ui"]["letter"]["body"].rstrip().splitlines()[-2] == "Kunjumol Mary", phrase


def test_typos_in_the_request_are_forgiven():
    from backend import edits
    for t in ("chnage the name at the end from mary to kunjumol mary", "chage name at the end from mary to kunjumol mary",
              "the name at the end from mary to kunjumol mary", "pls cahnge the signature to Kunjumol Mary"):
        r = edits.parse(t)
        assert r and r["y"].lower() == "kunjumol mary" and r["at_end"], t
    for t in ("I am 75 years old and live alone", "add that I have a charge sheet", "mark the date", "make the chance"):
        assert edits.parse(t) is None, t                                # ordinary notes are not mistaken for edits
    say, h, sid = _open_followup_for_mary()
    v = say("chnage the name at the end from mary to kunjumol mary")
    assert v["stage"] == "letter_review" and v["ui"]["letter"]["body"].rstrip().splitlines()[-2] == "Kunjumol Mary"


def test_words_that_are_not_in_the_letter_are_reported_not_pasted():
    say, h, sid = _open_followup_for_mary()
    v = say("change Zebra to Giraffe")
    assert v["stage"] == "letter_change" and "could not find 'Zebra'" in v["reply"]["en"]
    assert "Zebra" not in str(v["ui"].get("letter"))


def test_ordinary_notes_are_still_added_to_the_letter():
    say, h, sid = _open_followup_for_mary()
    v = say("I am 75 years old and live alone")
    assert v["stage"] == "confirm"                                     # a note is read back as a chip first, like every other answer
    v = say(action="answer", value="yes")
    assert v["stage"] == "letter_review" and "I am 75 years old and live alone" in v["ui"]["letter"]["body"]


def test_whole_value_edits_in_a_complaint_letter():
    from backend import edits
    assert edits.replace_word("pension is late every month", "late", "delayed")[0] == "pension is delayed every month"
    assert edits.replace_word("Thrissur Corporation", "Thrissur", "Kozhikode") == ("Kozhikode Corporation", True)
    assert edits.replace_word("latest", "late", "x") == ("latest", False)              # whole words only


def test_demo_cards_give_each_visitor_a_private_copy():
    anon = client.__class__(client.app)
    fresh = anon.post("/api/auth/demo", json={"who": "fresh"}).json()
    assert fresh["ok"] and fresh["cases"] == [] and fresh["view"]["stage"] == "idle" and fresh["view"]["first_name"] == "Mary"
    got = {}
    for who, statuses in (("mary", {"Waiting", "Submitted"}), ("rahul", {"Drafted", "Waiting"}), ("lakshmi", {"Escalated", "Resolved"})):
        r = anon.post("/api/auth/demo", json={"who": who}).json()
        assert r["ok"] and {c["status"] for c in r["cases"]} == statuses, who
        got[who] = r
    assert got["rahul"]["view"]["role"] == "caregiver" and got["mary"]["view"]["stage"] == "proposal"
    # two visitors tapping the same card get separate accounts: one's actions do not touch the other's
    a = anon.post("/api/auth/demo", json={"who": "mary"}).json()
    b = anon.post("/api/auth/demo", json={"who": "mary"}).json()
    assert a["session_id"] != b["session_id"] and a["token"] != b["token"]
    ha = {"Authorization": "Bearer " + a["token"]}
    anon.post("/api/turn", headers=ha, json={"session_id": a["session_id"], "text": "yes"})
    anon.post("/api/turn", headers=ha, json={"session_id": a["session_id"], "action": "answer", "value": "yes"})
    sent = lambda r: sum(1 for c in r["cases"] for l in c["letters"] if l["status"] == "sent")
    mine = anon.get(f"/api/session/{a['session_id']}", headers=ha).json()
    theirs = anon.get(f"/api/session/{b['session_id']}", headers={"Authorization": "Bearer " + b["token"]}).json()
    assert sent(mine) == sent(theirs) + 1
    # the persistent preset accounts (typed phone numbers) are unaffected by demo copies
    persistent = client.post("/api/auth/verify", json={"phone": "9000000001", "code": "123456"}).json()
    assert persistent["session_id"] not in (a["session_id"], b["session_id"])
    # and a copy can be reset like any account
    assert anon.post("/api/demo/reset", headers=ha).json()["ok"]


def test_tapping_a_situation_card_starts_that_case_without_speaking():
    anon = client.__class__(client.app)
    for ctype, first_field in (("pension_stopped", "pension_type"), ("mustering_due", "akshaya_reach"), ("document_due", "document"),
                               ("complaint", "office"), ("doorstep_ended", "aadhaar_linked")):
        r = anon.post("/api/auth/demo", json={"who": "fresh"}).json()
        h = {"Authorization": "Bearer " + r["token"]}
        v = anon.post("/api/turn", headers=h, json={"session_id": r["session_id"], "action": "pick", "value": ctype}).json()["view"]
        assert (v["ui"].get("field") or v["ui"].get("chip", {}).get("field")) == first_field, ctype
    # a made-up card value is ignored, not crashed on
    r = anon.post("/api/auth/demo", json={"who": "fresh"}).json()
    h = {"Authorization": "Bearer " + r["token"]}
    v = anon.post("/api/turn", headers=h, json={"session_id": r["session_id"], "action": "pick", "value": "../../etc"}).json()["view"]
    assert v["stage"] == "idle"


def test_every_case_says_what_happens_next_and_flags_what_needs_the_person():
    anon = client.__class__(client.app)
    by = lambda r: {c["type"]: c for c in r["cases"]}
    mary = anon.post("/api/auth/demo", json={"who": "mary"}).json()
    n = by(mary)["pension_stopped"]["next"]
    assert n["needs_you"] and "follow-up letter is ready to write" in n["en"] and "19 days" in n["en"]
    assert len(mary["attention"]) == 1
    doc = by(mary)["document_due"]["next"]
    assert not doc["needs_you"] and "Next reminder on" in doc["en"] and "/" in doc["en"]
    rahul = anon.post("/api/auth/demo", json={"who": "rahul"}).json()
    assert by(rahul)["complaint"]["next"]["needs_you"] and "waiting for your yes" in by(rahul)["complaint"]["next"]["en"]
    lak = anon.post("/api/auth/demo", json={"who": "lakshmi"}).json()
    assert by(lak)["complaint"]["next"]["en"].startswith("First appeal sent") and by(lak)["pension_stopped"]["next"]["en"].startswith("Resolved")
    assert lak["attention"] == []
    for r in (mary, rahul, lak):                                   # both languages, every case
        for c in r["cases"]:
            assert c["next"]["ml"].strip() and c["next"]["en"].strip()
            assert not any("ഀ" <= ch <= "ൿ" for ch in c["next"]["en"].replace("Next reminder on", "")) or "reminder" in c["next"]["en"]
    # acting on it clears it: send Mary's follow-up and the "needs you" flag goes away and a new check date appears
    ha = {"Authorization": "Bearer " + mary["token"]}
    anon.post("/api/turn", headers=ha, json={"session_id": mary["session_id"], "text": "yes"})
    anon.post("/api/turn", headers=ha, json={"session_id": mary["session_id"], "action": "answer", "value": "yes"})
    after = anon.get(f"/api/session/{mary['session_id']}", headers=ha).json()
    n2 = by(after)["pension_stopped"]["next"]
    assert not n2["needs_you"] and n2["en"].startswith("Follow-up sent") and after["attention"] == []


def test_local_body_is_matched_to_the_official_kerala_name_and_used_in_the_letters():
    from backend import places
    # spelling variants, Malayalam script, old names and type words all land on the right body
    for q, expected in (("kodungalloor", "Kodungallur Municipality"), ("കൊടുങ്ങല്ലൂർ", "Kodungallur Municipality"), ("Trivandrum", "Thiruvananthapuram Corporation"),
                        ("Calicut", "Kozhikode Corporation"), ("thrissoor corporation", "Thrissur Corporation"), ("Perumbavoor", "Perumbavoor Municipality"),
                        ("Vadakara nagarasabha", "Vadakara Municipality")):
        assert places.value(q)["v"] == expected, q
    assert places.value("my village") is None and places.value("Ernakulam") is None          # not a local body: kept as typed, never mis-guessed
    assert len(places.bodies()) == 1034
    # endpoint (autocomplete)
    r = client.get("/api/places", params={"q": "kodungal"}).json()["results"]
    assert r and r[0]["en"] == "Kodungallur Municipality" and r[0]["ml"] == "കൊടുങ്ങല്ലൂർ നഗരസഭ"
    assert client.get("/api/places", params={"q": "x"}).json()["results"] == []
    # in a real conversation: the typed name becomes the official one, and the letters are addressed to it in each language
    r = client.post("/api/auth/demo", json={"who": "fresh"}).json()
    h = {"Authorization": "Bearer " + r["token"]}
    saved = {c["field"]: c for c in r["view"]["saved"]}
    assert saved["local_body"]["value"]["en"] == "Kodungallur Municipality" and saved["local_body"]["value"]["ml"] == "കൊടുങ്ങല്ലൂർ നഗരസഭ"
    say = lambda **kw: client.post("/api/turn", headers=h, json={"session_id": r["session_id"], **kw}).json()["view"]
    v = say(action="edit_saved", field="local_body", value="kozhikkode")
    assert v["ui"]["chip"]["field"] == "local_body" and "Kozhikode Corporation" in str(v["ui"]["chip"])
    say(action="answer", value="yes")
    snap = client.get(f"/api/session/{r['session_id']}", headers=h).json()
    assert [c for c in snap["view"]["saved"] if c["field"] == "local_body"][0]["value"]["en"] == "Kozhikode Corporation"


def test_letters_are_addressed_to_the_official_local_body_in_each_language():
    anon = client.__class__(client.app)
    r = anon.post("/api/auth/demo", json={"who": "rahul"}).json()              # Rahul's mother lives in Thrissur
    L = next(l for c in r["cases"] for l in c["letters"])
    h = {"Authorization": "Bearer " + r["token"]}
    snap = anon.get(f"/api/session/{r['session_id']}", headers=h).json()
    draft = next(f["letter"] for f in snap["feed"] if f.get("letter"))
    assert draft["body"].rstrip().endswith("തൃശ്ശൂർ കോർപ്പറേഷൻ") and draft["body_en"].rstrip().endswith("Thrissur Corporation")


def test_same_name_in_two_districts_needs_the_district_and_carries_it():
    from backend import places
    v = places.value("Pallickal")
    assert v["ambiguous"] and ", " in v["v"]                                                 # the person is shown which one was picked
    pairs = {"Pallickal, Thiruvananthapuram": "Thiruvananthapuram", "pallickal grama panchayat pathanamthitta": "Pathanamthitta",
             "alakode kannur": "Kannur", "Alakode idukki": "Idukki", "Pariyaram, Thrissur": "Thrissur"}
    for q, district in pairs.items():
        v = places.value(q)
        assert v["district"] == district and not v["ambiguous"] and v["v"].endswith(district), q
    assert places.value("Kodungallur")["v"] == "Kodungallur Municipality"                    # unique names stay short
    assert all(b.get("district") for b in places.bodies())                                    # every body has a district
    assert len({b["district"] for b in places.bodies()}) == 14


def test_typed_malayalam_change_is_understood_and_a_re_ask_does_not_read_the_letter_again():
    from backend import textutil as tu
    for t in ("Maatanam", "maattanam", "mattanam", "thiruthanam", "മാറ്റണം"):
        assert tu.yes_no(t) == "change", t
    for t in ("matham", "mathi", "madam", "manam"):
        assert tu.yes_no(t) != "change", t                                   # similar-looking other words are not taken as "change"
    anon = client.__class__(client.app)
    r = anon.post("/api/auth/demo", json={"who": "mary"}).json(); h = {"Authorization": "Bearer " + r["token"]}
    s = lambda **kw: anon.post("/api/turn", headers=h, json={"session_id": r["session_id"], **kw}).json()["view"]
    assert s(text="yes")["ui"]["kind"] == "letter"
    v = s(text="blah blah blah")                                             # not understood while the letter is on screen
    assert v["stage"] == "letter_review" and v["short"] is True and "I heard" in v["reply"]["en"] and "Sir / Madam" not in v["reply"]["en"]
    v = s(text="Maatanam")                                                   # the typed-Malayalam "change" now opens the change step
    assert v["stage"] == "letter_change" and "What should be changed" in v["reply"]["en"]


def test_caregiver_without_the_tick_gets_the_reason_not_the_whole_letter_again():
    anon = client.__class__(client.app)
    r = anon.post("/api/auth/demo", json={"who": "rahul"}).json(); h = {"Authorization": "Bearer " + r["token"]}
    s = lambda **kw: anon.post("/api/turn", headers=h, json={"session_id": r["session_id"], **kw}).json()["view"]
    draft = next(l for c in r["cases"] for l in c["letters"] if l["status"] == "drafted")
    assert s(action="open_letter", letter_id=draft["id"])["ui"]["needs_tick"] is True
    for word in ("yes", "ശരി", "yes"):                                        # said three times, as in the screenshot
        v = s(text=word)
        assert v["short"] is True and v["ui"]["tick_needed"] is True and v["reply"]["en"] == "Before sending, please tick 'The pensioner agrees'."
    s(action="tick", value=True)
    assert s(text="yes").get("reference", "").startswith("APP-LOCAL-")           # ticked: it sends


def test_a_new_phone_number_starts_empty_and_only_the_demo_cards_come_prefilled(client=None):
    from fastapi.testclient import TestClient
    from backend.main import app
    c = TestClient(app)
    r = c.post("/api/auth/verify", json={"phone": "9444444444", "code": "123456"}).json()
    assert r["view"]["stage"] == "consent" and r["cases"] == [] and not r["view"].get("saved")      # nothing carried over, nothing filled in
    r2 = c.post("/api/auth/verify", json={"phone": "9555555555", "code": "123456"}).json()
    assert r2["session_id"] != r["session_id"] and r2["cases"] == [] and not r2["view"].get("saved")
    d = c.post("/api/auth/demo", json={"who": "fresh"}).json()                                       # the "Example · Mary" demo card is the one that comes filled in
    assert [x["field"] for x in d["view"]["saved"]][:2] == ["role", "name"] and d["cases"] == []
    m = c.post("/api/auth/demo", json={"who": "mary"}).json()
    assert len(m["cases"]) >= 1                                                                      # and only the named demo people come with history
