"""FY-D8 through the real page: the stray messages turn up, a wrong name costs nothing, the right one is kept."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def reach_planet_three(page):
    """Meet the first two planets' requests and receive planets 2 and 3 through the page's own send()."""
    page.evaluate("""() => { const A = window.LexisApp;
      const send = (planet, request) => { A.currentPlanet = planet; A.send(request); };
      send('pulse', { action: 'speak', marks: '100110101111' });
      send('pulse', { action: 'speak', marks: '100001011111' });
      send('compound', { action: 'speak', glyph: 'ku' });
      send('compound', { action: 'speak', glyph: 'tu' });
      for (let i = 0; i < 4; i++) send('compound', { action: 'next_scene' });
      for (let i = 0; i < 5; i++) send('bridge', { action: 'next_scene' });
      send('pulse', { action: 'open' });
      ['crew-log-panel', 'report-panel'].forEach(id => { document.getElementById(id).hidden = true; }); }""")


def name(page, case, sender):
    box = '.sender-case[data-case="%s"]' % case
    page.check('%s input[value="%s"]' % (box, sender))
    page.click("%s button" % box)


@pytest.mark.parametrize("width,height", [(1280, 800), (320, 700)])
def test_the_stray_messages_can_be_read_and_named(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        try:
            page.keyboard.press("Escape")               # a first visit may open the tutorial
            page.evaluate("() => document.querySelectorAll('.tutorial-overlay, .tutorial-box').forEach(n => n.remove())")
            reach_planet_three(page)
            page.click("#evidence-toggle-button")
            assert page.locator(".sender-case").count() == 2
            assert page.locator(".sender-fragments li").count() == 6
            assert page.locator(".sender-fragments svg path[d='']").count() == 0
            assert page.text_content("#senders-count") == "Senders named: 0 of 2."
            page.click('.sender-case[data-case="compound"] button')
            assert "Choose a sender" in page.text_content('.sender-case[data-case="compound"] .sender-result')
            name(page, "compound", "greedy")
            assert "does not fit" in page.text_content('.sender-case[data-case="compound"] .sender-result')
            assert page.is_checked('.sender-case[data-case="compound"] input[value="greedy"]')
            name(page, "compound", "hungry")
            assert "Named: The hungry one." in page.text_content('.sender-case[data-case="compound"]')
            name(page, "bridge", "caretaker")
            assert page.text_content("#senders-count") == "Senders named: 2 of 2."
            assert page.locator(".sender-case input").count() == 0
            assert page.evaluate("document.activeElement.closest('.sender-case').dataset.case") == "bridge"
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert page.page_errors == []
        finally:
            browser.close()
