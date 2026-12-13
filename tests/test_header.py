"""The top bars: one speaker icon (sound on/off), an "Aa" Display menu for text size, theme and motion, and Listen next to what it reads."""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf8")
JS = (STATIC / "app.js").read_text(encoding="utf8")
SPEAKER = '<path d="M4 9v6h4l5 4V5L8 9z"/>'


def _header():
    return HTML[HTML.index('<header class="top">'):HTML.index("</header>")]


def _home_bar():
    return HTML[HTML.index('<div class="home-bar">'):HTML.index('<div class="home-body">')]


def test_each_top_bar_has_exactly_one_speaker_and_it_is_the_sound_switch():
    for bar in (_header(), _home_bar()):
        assert bar.count("js-voice") == 1
        assert SPEAKER not in bar                    # the sound switch draws its icon in JS; no second speaker-shaped button
        assert "listen" not in bar.lower()


def test_the_talk_header_is_one_row_with_language_sound_display_and_settings():
    h = _header()
    assert "top-r2" not in h
    order = [h.index(k) for k in ("t-title", "js-lang", "js-voice", "js-display", 'id="profileBtn"')]
    assert order == sorted(order)
    assert "js-size" not in h and "js-theme" not in h and "js-motion" not in h


def test_the_aa_menu_is_text_size_only_and_light_dark_and_motion_live_in_settings():
    m = HTML[HTML.index('id="displayMenu"'):]
    m = m[:m.index("</div>\n</div>") + 12]
    for k in ("js-size-down", "js-size-up"):
        assert HTML.count(k) == 1 and k in m
    assert "js-theme" not in HTML and "js-motion" not in HTML and "data-theme-choice" not in m
    s = HTML[HTML.index('id="settings"'):]
    assert 'data-theme-choice="dark"' in s and 'id="motionBtn"' in s
    assert HTML.count("js-display") == 2 and "function closeDisplay" in JS


def test_listen_buttons_use_a_play_icon_not_the_speaker():
    for idv in ("casesListen", "familyListen", "loginListen"):
        i = HTML.index(f'id="{idv}"')
        assert SPEAKER not in HTML[i:HTML.index("</button>", i)]
    assert 'class="say-chip js-listen-splash"' in HTML
    assert 'ic("play", 18)' in JS and "replayLatest()" in JS        # each reply in the chat has its own Listen chip


def test_the_home_screen_is_short():
    assert 'id="splashNote"' not in HTML and "splash_note" not in JS
    assert re.search(r'splash: \["[^"]+", "I help with pension problems\.', JS)
    assert 'data-i="not_connected"' in HTML                         # the one small disclaimer stays


def test_narrow_screens_do_not_squeeze_the_demo_bar_the_title_or_the_centre_column():
    css = (STATIC / "style.css").read_text(encoding="utf8")
    assert "#clockText{flex:1 1 11rem;min-width:0}" in css and ".clock-bar{flex-wrap:wrap" in css      # the button goes under the text, never over it
    assert "text-overflow:clip" in css and "@media (max-width:340px){.t-title{font-size:clamp(12px,4.1vw,15px)}" in css
    assert "@media (min-width:900px) and (max-width:1199px){" in css and ":root{--nav-w:224px;--side-w:280px}" in css
