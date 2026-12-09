#!/usr/bin/env python3
"""Browser smoke test: open the real app in a headless Chromium and walk the main path a person takes. Runs in CI against the built image.

    pip install playwright && playwright install --with-deps chromium
    python scripts/smoke.py --url http://localhost:8000

Checks, at a phone width (310 px, the smallest supported) and at a laptop width (1280 px):
  the home screen loads; the demo opens; a typed sentence gets an answer; Help opens; the Cases tab shows cases and opens a filing pack;
  nothing is wider than the screen; and the browser console shows no errors. Prints one line per check; exits 1 if any fails."""
from __future__ import annotations

import argparse
import sys

from playwright.sync_api import Page, sync_playwright

OVERFLOW_JS = """() => [...document.querySelectorAll('body *')].filter(e => {
  const r = e.getBoundingClientRect(), s = getComputedStyle(e);
  return r.width && s.visibility !== 'hidden' && !e.closest('[hidden]') && r.right > innerWidth + 1 && s.position !== 'fixed';
}).slice(0, 5).map(e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + '.' + [...e.classList].join('.'))"""


def walk(page: Page, base: str, width: int) -> list[str]:
    fails: list[str] = []
    errors: list[str] = []
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.on("pageerror", lambda e: errors.append(str(e)))

    def check(name: str, ok: bool, detail: str = ""):
        print(f"  {'ok  ' if ok else 'FAIL'} {width}px  {name}{('  ' + detail) if detail and not ok else ''}")
        if not ok:
            fails.append(f"{width}px {name} {detail}")

    page.set_viewport_size({"width": width, "height": 800 if width < 700 else 720})
    page.goto(base + "/")
    page.wait_for_selector("#startBtn", state="visible")
    check("home screen loads", page.is_visible("#demoBtn"))

    page.click("#demoBtn")
    page.click("[data-who=mary]")
    page.wait_for_selector("#ui", state="visible", timeout=15000)
    for _ in range(16):                                    # the first-run tour can appear a moment after the demo opens: wait for it, skip it
        if page.is_visible("#tourSkip"):
            page.click("#tourSkip")
            page.wait_for_selector("#tour", state="hidden", timeout=5000)
            break
        page.wait_for_timeout(250)
    check("demo opens", page.is_visible("#micBtn") and page.is_visible("#typeInput"))

    before = page.locator("#chat .bubble.app").count()
    page.fill("#typeInput", "pension kittunnilla")
    page.press("#typeInput", "Enter")
    for _ in range(60):                                    # polled from here: the app's CSP forbids the page-side eval wait_for_function uses
        if page.locator("#chat .bubble.app").count() > before:
            break
        page.wait_for_timeout(250)
    check("a typed sentence gets an answer", page.locator("#chat .bubble.app").count() > before)

    page.click("#helpBtn")
    check("Help opens", page.is_visible("#helpSheet"))
    page.click("#helpClose")

    page.click(".tabs [data-tab=cases]")
    page.wait_for_selector("#caseList > *", timeout=10000)
    check("Cases tab lists cases", page.locator("#caseList > *").count() > 0)
    btn = page.locator(".case-acts button.btn").last
    if btn.count():
        btn.click()
        check("filing pack opens", page.is_visible("#filingSheet") and page.inner_text("#filingBody").strip() != "")
        page.click("#filingClose")
    else:
        check("filing pack opens", False, "no filing button on any case")

    over = page.evaluate(OVERFLOW_JS)
    check("nothing wider than the screen", not over, ", ".join(over))
    check("no console errors", not errors, " | ".join(errors[:3]))
    return fails


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default="http://localhost:8000")
    a = ap.parse_args()
    fails: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width in (310, 1280):
            ctx = browser.new_context(locale="en-IN")        # a fresh browser each time: no saved sign-in, the tour shows
            fails += walk(ctx.new_page(), a.url.rstrip("/"), width)
            ctx.close()
        browser.close()
    print(f"{'PASSED' if not fails else 'FAILED'}: {len(fails)} failing check(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
