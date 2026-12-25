"""AN-17: the difficulty choice is page-only (a method tip on Easy, a bigger Check on Hard)."""

import re

from playwright.sync_api import sync_playwright

from browser_helpers import base, open_game  # noqa: F401
from pagefiles import GAME_DIR, app_text


def test_the_choice_is_wired_on_both_pages_and_the_tips_name_no_meaning():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert 'id="difficulty-slot"' in html and "shared/difficulty.js" in html and 'id="method-tip"' in html
    tips = re.search(r"var METHOD_TIPS = \{(.*?)\};", app_text(), re.S).group(1).lower()
    for word in ("lamp", "door", "open", "shut", "water", "grain", "fire", "small", "big", "plural", "ask"):
        assert not re.search(r"\b%s\b" % word, tips), word


def test_easy_shows_a_tip_and_hard_needs_three_ticks(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.locator("#method-tip").is_hidden()
        page.evaluate("NoyvjDifficulty.set('lexis', 'easy')")
        assert page.locator("#method-tip").is_visible()
        page.evaluate("NoyvjDifficulty.set('lexis', 'hard')")
        assert page.locator("#method-tip").is_hidden()
        page.evaluate("""() => { const b = document.createElement('input'); b.type = 'checkbox'; b.checked = true; b.dataset.token = '0000';
                         document.getElementById('notebook-list').appendChild(b); document.getElementById('check-button').click(); }""")
        page.wait_for_function("document.getElementById('check-result').textContent.includes('at least 3')")
        assert not page.page_errors
        browser.close()
