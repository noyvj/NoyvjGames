"""Browser checks of the milestone 4 and 5 page: the suggestion ladder and goals in the real page, the phone layout, the opening screen, the live card note."""
import json

import pytest
from browser_helpers import READY, open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_suggestion_ladder_opens_only_on_presses_and_the_goals_and_stats_show_on_a_phone_without_sideways_scroll(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        assert page.locator("#hint-list").is_hidden() and page.inner_text("#hint-button") == "Would you like a suggestion?"
        assert page.locator("#goals .goal, #goals li, #goals details").count() >= 3
        page.keyboard.press("Alt+h")                          # the keyboard way to ask: the same single rung as the button
        page.wait_for_function("document.querySelectorAll('#hint-list .hint-item').length === 1")
        page.click("#hint-button")
        page.wait_for_function("document.querySelectorAll('#hint-list .hint-item').length === 2")
        assert page.inner_text("#stat-hints") == "2" and page.locator("#hint-use-button").is_hidden()
        page.click("#hint-button")
        page.wait_for_selector("#confirm-dialog-box button:has-text('Show it')")
        page.click("#confirm-dialog-box button:has-text('Show it')")
        page.wait_for_selector("#hint-use-button", state="visible")
        page.click("#hint-use-button")
        page.wait_for_function("document.querySelector('#stat-edits').innerText !== '0'")
        page.click("#fly-button")
        page.wait_for_function("document.querySelector('#stat-done').innerText === '1/36'", timeout=30000)
        assert "Achievement unlocked: First Flight." in page.inner_text("#toast")
        page.click("#achievements-toggle-button")
        assert page.inner_text("#achievements-count") == "2 of 14 achievements earned."
        assert page.locator("#achievements-list li.earned").count() == 2
        page.keyboard.press("Escape")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        small = page.evaluate("Array.from(document.querySelectorAll('#game button')).filter(b => b.offsetParent && (b.getBoundingClientRect().height < 40)).map(b => b.id || b.textContent.trim()).slice(0, 5)")
        assert small == [], small
        assert page.page_errors == []
        browser.close()


def test_the_opening_screen_shows_without_the_play_flag_and_the_tutorial_button_starts_the_tour(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        page.goto(base + "index.html")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("text=New Game", timeout=10000)
        page.click("text=New Game")
        page.click("text=Show me how it works")             # the opening screen offers the tutorial after New Game
        page.wait_for_selector("text=Welcome to Kestrel Desk", timeout=10000)
        browser.close()


def test_an_atlas_card_reads_its_live_note_and_dates_it_or_says_the_numbers_stand(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.route("https://en.wikipedia.org/**", lambda route: route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"},
                                                                              body=json.dumps({"extract": "The Moon is Earth's only natural satellite."})))
        page.evaluate("""() => { const h = window.pyodide.globals.get('handle');
          for (const r of [{action:'burn_add', t:42, head:0, dv:1.035, at:'time'}, {action:'fly'}]) h(JSON.stringify(r)); window.slingshotRefresh(); }""")
        page.click("#atlas-toggle-button")
        page.wait_for_selector("#atlas-cards details")
        page.click("#atlas-cards details summary")
        page.wait_for_function("document.querySelector('.card-live').textContent.indexOf('Read live on') !== -1")
        assert "Wikipedia" in page.inner_text(".card-live")
        browser.close()
