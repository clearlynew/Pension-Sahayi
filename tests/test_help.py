"""Help mode: the phrases the app answers itself (static/help.json), the Help button and sheet, the "Need help?" nudge and Talk to someone.

The phrases are matched in the browser (static/app.js). These tests run the same patterns with Python's re after the same normalising,
so each phrase is checked to mean one thing only, and none of the ways people describe a pension problem or answer a question is caught by them."""
import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path

os.environ.setdefault("PS_DB", os.path.join(tempfile.mkdtemp(), "help.db"))

from fastapi.testclient import TestClient  # noqa: E402

from backend import main  # noqa: E402
from tests import holdout_corpus as H  # noqa: E402
from tests import phrasing_corpus as C  # noqa: E402

STATIC = Path(__file__).resolve().parent.parent / "static"
HELP = json.loads((STATIC / "help.json").read_text(encoding="utf8"))
HTML = (STATIC / "index.html").read_text(encoding="utf8")
JS = (STATIC / "app.js").read_text(encoding="utf8")
def ml_fold(s: str) -> str:              # the same as mlFold() in static/app.js: ZWJ/ZWNJ out, long u / i signs as short
    return s.replace("\u200c", "").replace("\u200d", "").replace("\u0d42", "\u0d41").replace("\u0d40", "\u0d3f")


INTENTS = [(i["id"], [re.compile("^(?:" + ml_fold(unicodedata.normalize("NFC", p)) + ")$") for p in i["patterns"]]) for i in HELP["intents"]]


def norm(text: str) -> str:            # the same steps as helpNorm() in static/app.js
    s = ml_fold(unicodedata.normalize("NFC", text)).lower().replace("’", "'").replace("'", "")
    s = re.sub(r"[.,!?;:\"।()\-]+", " ", s)
    s = re.sub(r" +", " ", s.replace("\t", " ").replace("\n", " ")).strip()
    s = re.sub(r"^(please|pls) ", "", s)
    s = re.sub(r" (please|pls)$", "", s)
    return s


def matches(text: str) -> list[str]:
    n = norm(text)
    return [iid for iid, pats in INTENTS if any(p.match(n) for p in pats)]


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(k)
            yield from _strings(v)
    elif isinstance(obj, (list, tuple, set)):
        for v in obj:
            yield from _strings(v)


def _corpus():
    for mod in (C, H):
        for name in dir(mod):
            if name.isupper():
                yield from (s for s in _strings(getattr(mod, name)) if "{" not in s)


def test_every_example_means_its_own_intent_and_nothing_else():
    for intent in HELP["intents"]:
        for ex in intent["examples"]:
            assert matches(ex) == [intent["id"]], (ex, matches(ex))


def test_short_or_long_vowel_signs_and_a_full_stop_still_match():
    for said in ("അക്ഷരം വലുതാക്കു.", "അക്ഷരം വലുതാക്കൂ", "അക്ഷരം വലുതാക്കു"):
        assert [i for i, rs in INTENTS if any(r.match(norm(said)) for r in rs)] == ["bigger"], said


def test_the_patterns_avoid_what_javascript_and_python_read_differently():
    for intent in HELP["intents"]:
        assert intent["ml"] and intent["en"] and len(intent["say"]) == 2
        for p in intent["patterns"]:
            assert "\\b" not in p and "\\s" not in p and "(?<" not in p and "^" not in p and "$" not in p, p


def test_no_way_of_describing_a_problem_or_answering_a_question_is_caught_as_help():
    caught = [(s, matches(s)) for s in _corpus() if matches(s)]
    assert not caught, caught[:10]


def test_a_long_sentence_that_contains_a_help_phrase_still_goes_to_the_server():
    for s in ("my pension stopped, can I talk to someone at the office", "the letter says help me, please change it",
              "എന്റെ പെൻഷൻ നിന്നു, സഹായം വേണം", "repeat the name Mary in the letter"):
        assert matches(s) == [], s


def test_the_app_checks_help_phrases_before_sending_text_to_the_server():
    assert 'fetch("/static/help.json")' in JS and "function helpIntent(" in JS and "function helpNorm(" in JS
    i = JS.index("async function turn(")
    assert "helpIntent(payload.text)" in JS[i:i + 400]                   # first thing a typed or spoken sentence meets


def test_the_header_has_a_help_button_and_the_language_button_moves_into_display_on_small_phones():
    h = HTML[HTML.index('<header class="top">'):HTML.index("</header>")]
    assert 'id="helpBtn"' in h and h.index('id="helpBtn"') < h.index('id="profileBtn"')
    menu = HTML[HTML.index('id="displayMenu"'):HTML.index("<main>")]
    assert "dm-lang" in menu and "js-lang" in menu
    css = (STATIC / "style.css").read_text(encoding="utf8")
    assert "@media (max-width:400px){.t-lang{display:none}.dm-lang{display:flex}" in css


def test_help_and_talk_to_someone_sheets_exist():
    for idv in ("helpSheet", "helpActions", "helpSay", "personSheet", "personBody"):
        assert f'id="{idv}"' in HTML, idv
    assert "1076" in JS and "akshaya.kerala.gov.in" in JS and "navigator.clipboard" in JS
    assert "Kerala Chief Minister's grievance helpline" in JS and 'href: CMO_URL' in JS and "https://cmo.kerala.gov.in/" in JS


def test_the_akshaya_button_searches_the_map_for_the_persons_district():
    # The portal's /centers list did not load from India (9 Dec 2026), so the button is a Maps search for the person's district.
    assert "/centers" not in JS
    assert '"https://www.google.com/maps/search/?api=1&query=" +' in JS
    assert 'encodeURIComponent(view?.district?.en ? `Akshaya centre ${view.district.en} Kerala` : "Akshaya centre near me")' in JS
    assert 'href: akshayaMap()' in JS and 'href: AKSHAYA_URL' in JS and '"https://akshaya.kerala.gov.in/"' in JS


def test_the_view_carries_the_failed_answer_count_and_the_local_body():
    c = TestClient(main.app)
    r = c.post("/api/auth/demo", json={"who": "mary"}).json()
    v = r["view"]
    assert v["fails"] == 0 and v["local_body"] and v["local_body"]["en"]
    assert v["district"] == {"en": "Thrissur", "ml": "തൃശ്ശൂർ", "n": 8}          # Mary lives in Kodungallur
    r2 = c.post("/api/turn", json={"session_id": r["session_id"], "action": "no_speech", "reason": "empty"}, headers={"Authorization": "Bearer " + r["token"]}).json()
    assert r2["view"]["fails"] >= 1
    assert "lastFails" in JS and "needHelp" in JS


def test_the_header_voice_settings_mic_never_talks_to_the_conversation():
    js = (Path(__file__).resolve().parent.parent / "static" / "app.js").read_text(encoding="utf8")
    html = (Path(__file__).resolve().parent.parent / "static" / "index.html").read_text(encoding="utf8")
    assert 'id="setVoiceBtn"' in html and 'id="setVoice"' in html
    body = js[js.index("function svIntent("):js.index("/* ------------------------------------------------------------ home-screen app")]
    assert "turn(" not in body and "api(" not in body                     # settings only: nothing reaches the chat or the server
    assert "if (svMode) return svHeard(text);" in js
