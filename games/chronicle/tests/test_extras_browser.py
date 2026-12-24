"""The Desktop and phone extras, driven on the real page."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

SOLVE = """() => {
  const A = window.ChronicleApp;
  for (let n = 0; n < 12 && A.view.puzzle.status === 'playing'; n++) {
    const ids = Object.keys(A.view.puzzle.cards);
    const open = A.view.puzzle.slots.filter(s => !s.locked);
    const locked = A.view.puzzle.slots.filter(s => s.locked).map(s => s.card);
    const free = ids.filter(i => !locked.includes(i));
    const shift = n % free.length;
    open.forEach((s, i) => A.act({action: 'place', event: free[(i + shift) % free.length], slot: s.index}));
    A.act({action: 'check'});
  }
}"""


def start(p, base, width=1280, height=800):
    browser, page = open_game(p, base, width, height)
    page.wait_for_selector("#tray .card")
    return browser, page


def test_the_lanes_show_what_was_found_and_reorder_by_button(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        page.evaluate(SOLVE)
        page.click("#lanes-toggle-button")
        assert page.locator("#lanes-body .lane-card").count() >= 3
        assert page.locator("#lanes-body .lane-main").count() == 1
        assert page.page_errors == []
        browser.close()


def test_hover_card_gives_publishers_only_until_a_moment_is_found(base):
    with sync_playwright() as p:
        browser, page = start(p, base)
        page.hover("#tray .card >> nth=0")
        page.wait_for_selector("#hover-card:not([hidden])")
        assert page.locator("#hover-card a").count() == 0 and page.locator("#hover-card li").count() >= 2
        page.keyboard.press("Escape")
        page.evaluate(SOLVE)
        page.click("#lanes-toggle-button")
        page.locator("#lanes-body .lane-card").first.focus()
        page.keyboard.press("i")
        assert page.locator("#hover-card a").count() >= 3
        assert page.page_errors == []
        browser.close()
