"""District typed in a sentence, any birth-date difference, things added to a letter, and signing in by voice."""
import re
from datetime import date
from pathlib import Path

import pytest

from backend import edits, places
from backend.mismatch import check
from tests.test_flow import Chat

STATIC = Path(__file__).resolve().parent.parent / "static"


@pytest.mark.parametrize("text,d", [
    ("ഞാൻ തിരുവനന്തപുരം ജില്ലയിലാണ് താമസിക്കുന്നത്", "Thiruvananthapuram"), ("Thrissur district", "Thrissur"), ("I live in Kollam", "Kollam"),
    ("Trivandrum district", "Thiruvananthapuram"), ("എറണാകുളത്താണ് താമസം", "Ernakulam"), ("ഞാൻ വയനാട് ജില്ലയിലാണ്", "Wayanad")])
def test_a_district_said_in_a_sentence_is_found(text, d):
    assert places.district_in(text) == d


@pytest.mark.parametrize("text", ["Kodungallur", "Thiruvananthapuram", "Kollam Corporation", "കൊല്ലം കോർപ്പറേഷൻ", "Alakode Kannur"])
def test_a_local_body_name_is_not_taken_for_a_district(text):
    assert places.district_in(text) is None


def test_typing_a_district_shows_that_districts_offices():
    c = Chat()
    c.say("അതെ"); c.say("pensioner"); c.say("അതെ"); c.say("Mary Thomas"); c.say("yes")
    assert c.view["ui"]["field"] == "local_body"
    v = c.say("ഞാൻ തിരുവനന്തപുരം ജില്ലയിലാണ് താമസിക്കുന്നത്")
    o = v["ui"]["options"]
    assert v["stage"] == "ask" and o["stage"] == "body" and o["district"] == "Thiruvananthapuram" and o["total"] > 50
    assert "Thiruvananthapuram district" in v["reply"]["en"]


def test_any_birth_date_difference_is_flagged_and_named_as_a_possible_reason():
    f = check("Mary", "Mary", date(1960, 4, 1), date(1959, 4, 1))
    assert [x.code for x in f] == ["dob"] and "may be why the pension stopped" in f[0].en
    assert check("Mary", "Mary", date(1960, 4, 1), date(1960, 4, 1)) == []
    assert check("Mary", "Mary", date(1960, 1, 1), date(1960, 7, 9), year_only=True) == []


def test_the_birth_date_reason_is_said_in_the_chat():
    c = Chat()
    from tests.test_flow import onboard
    onboard(c)
    c.say("എന്റെ പെൻഷൻ നിന്നു")
    seen = []
    for _ in range(14):
        if c.view["ui"].get("field") == "dob_aadhaar" or c.stage in ("letter_offer",):
            break
        f = c.view["ui"].get("field")
        ans = {"pension_type": "old age", "aadhaar_name": "Mary Thomas", "passbook_name": "Mary Thomas", "month_stopped": "march 2026"}.get(f, "yes")
        c.say(ans)
    assert c.view["ui"].get("field") == "dob_aadhaar"
    c.say("1 April 1960"); 
    while c.stage == "confirm":
        c.say("yes")
    c.say("1 April 1959")
    while c.stage == "confirm":
        c.say("yes")
    assert c.stage == "letter_offer" and "may be why the pension stopped" in c.view["reply"]["en"], c.view["reply"]["en"]


@pytest.mark.parametrize("text,en", [
    ("ജനനത്തീയതിയുടെ വ്യത്യാസവും പ്രശ്നം ആവത്തില്ലേ", "birth date"), ("also mention the birth date difference", "birth date"),
    ("tell them it is urgent", "urgently"), ("I need the medicine, I am ill", "medicines"), ("this is my only income", "only income"),
    ("please reply in writing", "written reply")])
def test_common_additions_are_worded_properly_in_both_languages(text, en):
    n = edits.add_topics(text)
    assert n and en in n["en"] and re.search(r"[ഀ-ൿ]", n["ml"]) and text not in n["en"]


def test_an_unknown_addition_is_left_alone():
    assert edits.add_topics("my neighbour will bring me") is None


def test_the_sign_in_screen_can_be_spoken():
    js = (STATIC / "app.js").read_text(encoding="utf8")
    html = (STATIC / "index.html").read_text(encoding="utf8")
    assert 'id="loginMic"' in html and 'id="loginHeard"' in html and "function spokenDigits" in js and "function loginHeard" in js
    assert 'login: loginOpen()' in js and 'step === "confirm"' in js
    main = (STATIC.parent / "backend" / "main.py").read_text(encoding="utf8")
    assert 'query_params.get("login") == "1"' in main


def test_anonymous_speech_to_text_is_only_for_the_sign_in_screen(monkeypatch):
    from backend import speech
    from tests.test_flow import client
    monkeypatch.setattr(speech, "stt", lambda wav, mode=None, lang="ml": "ഒന്ന് രണ്ട്")
    saved = client.headers.pop("Authorization", None)
    try:
        assert client.post("/api/stt", content=b"RIFF" + b"\0" * 2000, headers={"content-type": "audio/wav"}).status_code == 401
        r = client.post("/api/stt?login=1", content=b"RIFF" + b"\0" * 2000, headers={"content-type": "audio/wav"})
        assert r.status_code == 200 and r.json()["text"] == "ഒന്ന് രണ്ട്"
        assert client.post("/api/stt?login=1", content=b"RIFF" + b"\0" * 800_000, headers={"content-type": "audio/wav"}).status_code == 400
    finally:
        if saved:
            client.headers["Authorization"] = saved


def _model(monkeypatch, answer):
    from backend import llm
    seen = []
    monkeypatch.setitem(llm.PROVIDERS, "groq", lambda text, system=None, boost=1: (seen.append((text, system)), answer)[1])
    monkeypatch.setenv("GROQ_API_KEY", "k"); monkeypatch.delenv("LLM_PROVIDER", raising=False)
    return seen


def test_with_a_model_a_request_to_add_something_is_worded_in_both_languages_and_put_in_the_letter(monkeypatch):
    from tests.test_options import finish_complaint
    from tests.test_flow import onboard
    seen = _model(monkeypatch, '{"op": "add", "ml": "ജനനത്തീയതിയിലെ വ്യത്യാസവും കാരണമാകാം; ദയവായി പരിശോധിക്കണം.", '
                               '"en": "The difference in the birth date may also be a reason; please check it."}')
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("change")
    c.say("birth date difference could also be the problem right?")
    assert c.stage == "letter_review"
    body = c.view["ui"]["letter"]["body"]
    assert "ജനനത്തീയതിയിലെ വ്യത്യാസവും" in body and "birth date may also be a reason" in c.view["ui"]["letter"].get("body_en", "")
    assert "could also be the problem right" not in body                # the person's own words are not pasted in
    assert any("LETTER DETAILS" in t for t, _ in seen)


def test_the_models_reading_of_a_replacement_is_used_and_unusable_answers_are_ignored(monkeypatch):
    from backend import llm
    _model(monkeypatch, '{"op": "replace", "x": "Mary", "y": "Mary Joseph", "at_end": true}')
    assert llm.letter_request("make it my whole name", {"name": "Mary"}) == {"op": "replace", "x": "Mary", "y": "Mary Joseph", "at_end": True, "loose": True}
    _model(monkeypatch, '{"op": "add", "ml": "only english", "en": "only english"}')
    assert llm.letter_request("add something", {}) == {"op": "add", "ml": None, "en": "only english"}      # a weak Malayalam line is dropped, not trusted
    _model(monkeypatch, '{"op": "none"}')
    assert llm.letter_request("it is fine", {}) is None


def test_a_model_that_cannot_write_malayalam_still_gets_a_known_topic_worded_properly(monkeypatch):
    from tests.test_options import finish_complaint
    from tests.test_flow import onboard
    _model(monkeypatch, '{"op": "add", "en": "The birth date difference may also be the reason; please check it.", "ml": "birth date maybe"}')
    c = Chat(); onboard(c)
    finish_complaint(c)
    c.say("change")
    c.say("birth date difference could also be the problem right?")
    assert c.stage == "letter_review" and "ജനനത്തീയതിയിലെ വ്യത്യാസവും" in c.view["ui"]["letter"]["body"]


def test_the_model_wait_and_reply_room_are_settings(monkeypatch):
    from backend import llm
    monkeypatch.delenv("LLM_TIMEOUT", raising=False); monkeypatch.delenv("LLM_MAX_TOKENS", raising=False); monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    assert llm._timeout() == 12 and llm._max_tokens() == 800
    monkeypatch.setenv("LLM_TIMEOUT", "30"); assert llm._timeout() == 30
    monkeypatch.setenv("LLM_TIMEOUT", "999"); assert llm._timeout() == 60


def test_the_speaker_button_repeats_the_screen_not_the_last_small_confirmation():
    js = (STATIC / "app.js").read_text(encoding="utf8")
    assert 'const n = !$("#splash").hidden ? N.splash()' in js and "(!$(\"#login\").hidden && curNarr) ? curNarr : lastNarr" in js


def test_the_home_art_has_a_sky_that_fills_the_arch_and_a_breathing_sun_and_stops_for_reduced_motion():
    css = (STATIC / "style.css").read_text(encoding="utf8")
    html = (STATIC / "index.html").read_text(encoding="utf8")
    assert html.count('--g:0') >= 10 and html.count('--g:1') >= 10 and html.count('--g:2') >= 10      # three groups that take turns
    assert 'class="sky"' in html and 'id="sunglow"' in html
    assert "@keyframes starfade" in css and "@keyframes sunbreathe" in css
    assert '@media (prefers-reduced-motion: reduce){:root:not([data-motion="on"]) .hero-art .halo' in css and ':root[data-motion="off"] *' in css


def test_a_motion_button_in_the_top_bar_stops_the_moving_pictures_and_the_sun_glow_has_no_hard_edge():
    html = (STATIC / "index.html").read_text(encoding="utf8")
    css = (STATIC / "style.css").read_text(encoding="utf8")
    js = (STATIC / "app.js").read_text(encoding="utf8")
    assert html.count("js-motion") == 1                                  # only on the front page's bar
    assert "function applyMotion" in js and 'store.set("motion", motionChoice)' in js and 'matchMedia("(prefers-reduced-motion: reduce)")' in js
    assert ".hero-art{position:relative;z-index:1;overflow:visible}" in css


def test_the_motion_code_sits_at_the_top_level_of_the_script_not_inside_another_handler():
    js = (STATIC / "app.js").read_text(encoding="utf8")
    assert "applyTheme();\n});\napplyTheme();\n/* the motion button" in js        # a slip once put it inside the theme button's handler and broke start-up


def test_the_front_page_bar_still_fits_small_phones_with_the_motion_button():
    css = (STATIC / "style.css").read_text(encoding="utf8")
    assert ".home .hb{width:44px;height:44px}" in css and ".t-motion" not in css


def test_a_voice_off_button_sits_in_both_top_bars_and_stops_the_voice_at_once():
    html = (STATIC / "index.html").read_text(encoding="utf8")
    js = (STATIC / "app.js").read_text(encoding="utf8")
    assert html.count("js-voice") == 2                                    # the front page's bar and the app's top bar
    assert "function toggleVoice" in js and 'else { stopPlayback(); toast(t("voice_off")); }' in js
    assert 'forEach(b => b.onclick = toggleVoice)' in js and "voice_mute" in js and "voice_unmute" in js
