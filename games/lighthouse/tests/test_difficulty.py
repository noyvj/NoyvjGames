"""AN-17: the difficulty choice is page-only (a lamp suggestion on Easy, no oil estimate on Hard)."""

from playwright.sync_api import sync_playwright

from browser_helpers import base, open_game  # noqa: F401
from pagefiles import GAME_DIR


def test_the_choice_is_wired_on_both_pages():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert 'id="difficulty-slot"' in html and "shared/difficulty.js" in html and 'id="plan-tip"' in html


def test_easy_suggests_and_hard_hides_the_estimate(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function("document.getElementById('plan-estimate').textContent.length > 0")
        assert page.locator("#plan-tip").is_hidden()
        page.evaluate("NoyvjDifficulty.set('lighthouse', 'easy')")
        assert "Easy tip: dusk " in page.inner_text("#plan-tip")
        page.evaluate("NoyvjDifficulty.set('lighthouse', 'hard')")
        assert page.locator("#plan-estimate").is_hidden() and page.locator("#plan-tip").is_hidden()
        assert not page.page_errors
        browser.close()
