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
