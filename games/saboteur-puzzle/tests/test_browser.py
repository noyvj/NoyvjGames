"""The real page in a browser: play a case by keyboard and by pointer, keep the save across a reload, fit 320px and the Desktop boot."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def _overflow(page):
    return page.evaluate("document.documentElement.scrollWidth - window.innerWidth")


def test_a_case_can_be_marked_named_and_is_kept_after_a_reload(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 1100, 800)
        page.click("#intro-close")
        page.click('[data-key="s0F"]')
        assert page.get_attribute('[data-key="s0F"]', "aria-pressed") == "true"
        assert page.evaluate("document.activeElement.getAttribute('data-key')") == "s0F"      # focus survives the redraw
        page.click("#hint-button")
        assert "Nudge:" in page.inner_text("#hint-box")
        page.select_option("#name-select-0", "1")
        page.click("#name-button")
        assert page.inner_text("#name-status").startswith("Not ")
        page.select_option("#name-select-0", "0")
        page.click("#name-button")
        assert "Case closed" in page.inner_text("#result-card") and "Fenna" in page.inner_text("#result-card")
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert page.inner_text("#stat-cleared") == "1/40"
        assert page.page_errors == []
        browser.close()


def test_the_keyboard_can_play_a_whole_case(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 900, 800)
        page.focus('[data-key="c0S"]')
        page.keyboard.press("Enter")
        assert page.get_attribute('[data-key="c0S"]', "aria-pressed") == "true"
        page.keyboard.press("n")
        page.keyboard.press("F")                        # the first letter of Fenna chooses the name
        page.keyboard.press("Tab")
        page.keyboard.press("Enter")
        assert "Case closed" in page.inner_text("#result-card")
        page.keyboard.press("]")
        assert "case 2 of 8" in page.inner_text("#case-kicker").lower()
        assert page.page_errors == []
        browser.close()


def test_every_part_fits_a_320px_screen(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        assert _overflow(page) <= 0
        for case_id in ("c3n8", "c5n8"):
            page.evaluate("(id) => window.SaboteurPuzzleApp.send({action: 'case', id: id})", case_id)
            page.evaluate("document.getElementById('grid-details').open = true")
            for button in ("log", "files", "achievements", "info-page", "settings", "changelog"):
                page.click("#%s-toggle-button" % button)
                assert _overflow(page) <= 0, (case_id, button)
                page.click("#%s-toggle-button" % button)
        for _ in range(3):
            page.click("#hint-button")
        assert _overflow(page) <= 0
        assert page.page_errors == []
        browser.close()


def test_the_check_endless_and_difficulty(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 1100, 800)
        page.click('[data-key="c0S"]')
        page.click('[data-key="c1S"]')
        assert "cannot all be right" in page.inner_text("#check-line")
        assert page.locator(".flag").count() >= 1
        page.click("#settings-toggle-button")
        page.click("#check-checkbox")
        assert page.inner_text("#check-line") == ""
        page.click("#practice-button")
        assert "Endless case" in page.inner_text("#case-title")
        page.evaluate("window.NoyvjDifficulty.set('saboteur-puzzle', 'hard')")
        page.wait_for_function("window.SaboteurPuzzleApp.view.level === 'hard'")
        assert page.page_errors == []
        browser.close()


def test_the_desktop_boot_starts(base):
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.querySelector('#engine-status') && document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert page.locator("#pc-side #goals").is_visible() and page.locator("#pc-stage #case-panel").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0
        page.click('[data-key="s0T"]')
        assert page.get_attribute('[data-key="s0T"]', "aria-pressed") == "true"
        assert errors == []
        browser.close()
