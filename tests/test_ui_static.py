"""Static checks on the front end: the label table must have no duplicate keys (a later one silently replaces an earlier one) and every
data-i label used in the HTML must exist in both languages."""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


def _labels():
    src = (STATIC / "app.js").read_text(encoding="utf8")
    block = src[src.index("const I = {"):src.index("const N = {")]
    return block, re.findall(r'(?:^|[\s,{])([a-z_0-9]+):\s*\[', block)


def test_no_duplicate_label_keys():
    _, keys = _labels()
    assert len(keys) > 50
    assert sorted({k for k in keys if keys.count(k) > 1}) == []


def test_every_label_used_in_the_page_exists():
    _, keys = _labels()
    used = set(re.findall(r'data-i="([a-z_0-9]+)"', (STATIC / "index.html").read_text(encoding="utf8")))
    assert used - set(keys) == set()


def test_no_browser_dialogs_and_the_signin_screen_has_a_back_button():
    js = (STATIC / "app.js").read_text(encoding="utf8")
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    assert not re.search(r"(?<![\w.$])(confirm|prompt|alert)\(", code), "use the in-page ask() pop-up, not the browser's dialogs"
    html = (STATIC / "index.html").read_text(encoding="utf8")
    assert 'id="loginBack"' in html and 'id="dialog"' in html
    assert 'autocomplete="off"' in html and "tel-national" not in html and "one-time-code" not in html      # no browser autofill of the last person's number


def test_account_and_demo_tools_live_in_settings_not_in_the_cases_tab():
    html = (STATIC / "index.html").read_text(encoding="utf8")
    cases = html[html.index('id="tab-cases"'):html.index('id="tab-family"')]
    settings = html[html.index('id="settings"'):html.index('id="login"')]
    for ident in ("logoutBtn", "deleteBtn", "resetBtn", "simDate", 'name="mode"'):
        assert ident in settings and ident not in cases, ident


def _ids_in_html():
    html = (STATIC / "index.html").read_text(encoding="utf8")
    return set(re.findall(r'\bid="([^"]+)"', html)), html


def test_every_element_the_script_reaches_for_exists_in_the_page():
    """A renamed or removed element would leave its button dead without any error showing: every fixed #id and .js- hook used by app.js must be in the page."""
    ids, html = _ids_in_html()
    js = (STATIC / "app.js").read_text(encoding="utf8")
    code = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    wanted = set(re.findall(r'\$\("#([A-Za-z][\w-]*)"', code)) | set(re.findall(r'getElementById\("([^"]+)"\)', code))
    dynamic = {"printArea"}                                   # created by the script when it prints
    assert wanted - ids - dynamic == set(), "app.js uses ids the page does not have"
    hooks = set(re.findall(r'["\'`]\.(js-[\w-]+)', code))
    assert hooks and all(f'{h}' in html for h in hooks), "a .js- hook has no element"


def test_each_tab_has_its_button_and_its_screen():
    _, html = _ids_in_html()
    for name in ("talk", "cases", "family"):
        assert f'data-tab="{name}"' in html and f'id="tab-{name}"' in html


def test_fonts_are_served_from_the_app_and_allowed_by_the_security_policy():
    css = (STATIC / "style.css").read_text(encoding="utf8")
    html = (STATIC / "index.html").read_text(encoding="utf8")
    assert "fonts.googleapis" not in html and "fonts.gstatic" not in html, "no call to Google Fonts"
    for f in re.findall(r'url\("/static/fonts/([^"]+)"\)', css):
        assert (STATIC / "fonts" / f).stat().st_size > 5000, f
    main = (STATIC.parent / "backend" / "main.py").read_text(encoding="utf8")
    assert "font-src 'self'" in main


def test_sheets_close_with_a_cross_that_stays_at_the_top():
    html = (STATIC / "index.html").read_text(encoding="utf8")
    css = (STATIC / "style.css").read_text(encoding="utf8")
    js = (STATIC / "app.js").read_text(encoding="utf8")
    for ident in ("settingsClose", "demoClose"):
        assert re.search(rf'<button id="{ident}" class="x-btn"', html), ident
    assert ".sheet-bar{position:sticky;top:0" in css
    assert 'e.target === $("#settings")' in js and 'e.target === $("#demoSheet")' in js       # a tap outside the card closes it


def test_the_chatbot_reads_the_options_and_letters_can_be_viewed_again():
    js = (STATIC / "app.js").read_text(encoding="utf8")
    html = (STATIC / "index.html").read_text(encoding="utf8")
    assert "function optionsSpoken" in js and "withOptions(spoken(v.reply), v)" in js        # choices are spoken after the question
    assert 'id="letterSheet"' in html and 'id="allLetters"' in html and "function openLetterSheet" in js
    assert 'class="set demo" open' in html                                                    # demo tools are visible, not hidden behind a closed fold


def test_a_demo_login_does_not_outlive_the_visit_and_the_account_is_shown():
    js = (STATIC / "app.js").read_text(encoding="utf8")
    html = (STATIC / "index.html").read_text(encoding="utf8")
    assert 'if (account === "demo" && !visit.get("demo"))' in js and 'visit.set("demo", "1")' in js
    assert 'id="acctChip"' in html and "Example · Mary" in js


def test_a_moved_demo_clock_is_shown_on_every_screen_with_a_way_back():
    html = (STATIC / "index.html").read_text(encoding="utf8")
    js = (STATIC / "app.js").read_text(encoding="utf8")
    assert 'id="clockBar"' in html and 'id="clockReset"' in html and "Demo clock is" in js


def test_a_phone_number_is_spelled_out_in_english_so_every_voice_can_read_it():
    js = (STATIC / "app.js").read_text(encoding="utf8")
    assert "const digitsEN = (d) => [...d].map(x => DIG_EN[+x] ?? x).join" in js


def test_the_family_tab_hides_the_simulated_chat_when_family_updates_are_off():
    html = (STATIC / "index.html").read_text(encoding="utf8")
    css = (STATIC / "style.css").read_text(encoding="utf8")
    js = (STATIC / "app.js").read_text(encoding="utf8")
    assert 'id="famOff"' in html and 'id="famOn"' in html
    assert "#tab-family.fam-is-off .phone" in css and 'classList.toggle("fam-is-off", off)' in js
    assert '{ action: "enable_family" }' in js and "familyOff" in js


def test_small_phone_header_rules_and_big_radio_buttons_exist():
    css = (STATIC / "style.css").read_text(encoding="utf8")
    assert "@media (max-width:380px)" in css and "@media (max-width:340px)" in css and ".top-r2" not in css      # one header row now
    assert ".modes input{width:32px;height:32px" in css


def test_the_concept_filing_screen_is_demo_only_labelled_on_every_step_and_never_sends_anything():
    js = (STATIC / "app.js").read_text(encoding="utf8")
    fn = js[js.index("function openConcept("):js.index("function closeConcept(")]
    assert "!demoMode()) return" in fn                                            # unreachable outside the demo
    assert "demoMode() ? el(\"button\", { class: \"btn cp-open\"" in js           # and its button only shows in the demo
    assert fn.count("body.replaceChildren(banner") == 3                         # the "concept, not a real system" banner on all three steps
    for call in ("fetch(", "turn(", "api(", "store.set(", "navigator.sendBeacon"):  # nothing leaves the page or is kept
        assert call not in fn, call
    blk, _ = _labels()
    assert "not a real government system" in blk and "Concept reference, not a real government number" in blk
    assert 'id="conceptSheet"' in (STATIC / "index.html").read_text(encoding="utf8")
