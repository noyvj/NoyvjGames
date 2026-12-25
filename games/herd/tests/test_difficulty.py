"""AN-17: the start-of-game difficulty choice is the Settings play style under its Easy / Normal / Hard names."""
from .pagefiles import page_text
from .browser_helpers import base, open_game  # noqa: F401


def test_wired_on_both_pages():
    for page in ("index.html", "pc.html"):
        html = page_text(page)
        assert 'id="difficulty-slot"' in html and "shared/difficulty.js" in html


def test_the_choice_and_the_play_style_stay_in_step(base):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.evaluate("NoyvjDifficulty.has('herd')") is False
        page.evaluate("NoyvjDifficulty.set('herd', 'easy')")
        assert page.evaluate("document.getElementById('profile-select').value") == "beginner"
        assert page.evaluate("document.getElementById('next-lever-hint').hidden") is False
        page.evaluate("""() => { const s = document.getElementById('profile-select'); s.value = 'expert';
                         s.dispatchEvent(new Event('change')); }""")
        page.wait_for_function("NoyvjDifficulty.get('herd') === 'hard'")
        assert page.evaluate("document.getElementById('next-lever-hint').hidden") is True
        assert page.errors == []
        browser.close()
