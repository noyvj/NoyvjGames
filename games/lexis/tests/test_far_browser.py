"""Planets 4 and 5 played through the real page: tabs, scenes, notebook, transmit and contact."""

import json

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def reach_planet_four(page):
    """Meet the first three planets' requests through the page's own send(), then return to planet 1."""
    page.evaluate("""() => { const A = window.LexisApp;
      const say = (planet, request) => { A.currentPlanet = planet; A.send(Object.assign({ action: 'speak' }, request)); };
      say('pulse', { marks: '100110101111' });
      say('pulse', { marks: '100001011111' });
      say('compound', { glyph: 'ku' });
      say('compound', { glyph: 'tu' });
      say('bridge', { message: 'tu p 0101' });
      say('bridge', { message: 'tu q' }); }""")


def close_panels(page):
    page.evaluate("() => ['crew-log-panel', 'report-panel'].forEach(id => { document.getElementById(id).hidden = true; })")


def click_signs(page, holder, codes, order):
    for code in codes:
        page.click("%s button >> nth=%d" % (holder, order.index(code)))


def play(page):
    assert page.is_hidden("#tab-tally") and page.is_hidden("#tab-turning")
    reach_planet_four(page)
    close_panels(page)
    page.click("#tab-tally")
    assert page.is_visible("#planet-tally") and page.is_hidden("#planet-bridge")
    for _ in range(6):
        page.click("#t-next-scene-button")
    assert page.locator("#t-scene-list li").count() == 6
    assert page.locator("#t-notebook-list input[type=text]").count() == 5
    page.locator("#t-notebook-list input[type=text]").first.fill("one")
    page.locator("#t-notebook-list input[type=text]").first.press("Tab")
    page.locator("#t-notebook-list input[type=checkbox]").first.check()
    page.click("#t-check-button")
    page.wait_for_function("document.querySelector('#t-check-result').textContent.startsWith('1 of the 1')")
    click_signs(page, "#t-sign-buttons", "ec", "dabec")
    page.click("#t-send-button")
    assert "23 tiles" in page.text_content("#t-reaction")
    assert page.locator("#t-wall .tile.lit").count() == 23
    assert "Contact made" in page.text_content("#goal-line")

    close_panels(page)
    page.click("#tab-turning")
    for _ in range(6):
        page.click("#u-next-scene-button")
    assert page.locator("#u-scene-list li").count() == 6
    assert page.locator("#u-notebook-list input[type=text]").count() == 6
    for sign, number in (("sv", "aa"), ("vv", "ad")):
        click_signs(page, "#u-shape-buttons", sign, "rsv")
        click_signs(page, "#u-sign-buttons", number, "dabec")
        page.click("#u-send-button")
    assert "12 grain" in page.text_content("#u-store-text") and "7 fire" in page.text_content("#u-store-text")
    assert "no further planets" in page.text_content("#goal-line")
    assert "5 of 5" in page.text_content("#contact-line")
    assert page.page_errors == []


@pytest.mark.parametrize("width,height", [(1280, 800), (320, 700)])
def test_the_farther_worlds_play_through_the_page(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        try:
            page.keyboard.press("Escape")               # a first visit may open the tutorial
            page.evaluate("() => document.querySelectorAll('.tutorial-overlay, .tutorial-box').forEach(n => n.remove())")
            play(page)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        finally:
            browser.close()
