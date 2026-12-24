"""The real page in headless Chromium (skipped when Pyodide's CDN is unreachable): build, send waves, reload, play the campaign, a phone width
and the Desktop boot."""

import json
from pathlib import Path

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")

PLANS = json.loads((Path(__file__).parent / "plans.json").read_text(encoding="utf-8"))
STATS = ("wave", "gold", "lives", "best")


def stats(page):
    return [page.inner_text("#stat-" + key) for key in STATS]


def send_and_skip(page):
    page.click('[data-testid="last-line-send"]')
    page.wait_for_selector("#replay-bar:not([hidden])")
    page.click('[data-testid="last-line-skip"]')


def test_build_send_waves_and_carry_on_after_a_reload(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click('[data-testid="last-line-chip-D"]')
        page.click('[data-testid="last-line-build-thorn"]')
        page.click('#board [data-testid="last-line-pad-H"]')
        page.keyboard.press("1")
        assert page.inner_text("#stat-gold") == "50" and page.locator(".cell.built").count() == 2
        page.click('[data-testid="last-line-send"]')
        page.wait_for_selector(".enemy")
        page.click('[data-testid="last-line-pause"]')
        frozen = page.locator(".enemy").first.get_attribute("style")
        page.wait_for_timeout(400)
        assert page.locator(".enemy").first.get_attribute("style") == frozen
        page.click('[data-testid="last-line-speed-4"]')
        page.click('[data-testid="last-line-pause"]')
        page.wait_for_selector("#replay-bar", state="hidden", timeout=30000)
        assert "Wave 1:" in page.inner_text("#board-message")
        send_and_skip(page)
        send_and_skip(page)
        before = stats(page)
        assert before[0] == "4"
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        assert stats(page) == before and page.locator(".cell.built").count() == 2
        state = page.evaluate("JSON.parse(localStorage.getItem('last-line:state'))")
        assert state["run"]["wave"] == 4 and state["achievements_earned"]
        assert page.page_errors == []
        browser.close()


def test_a_campaign_garden_to_three_stars_through_the_page(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#campaign-button")
        page.keyboard.press("Enter")
        assert "First Bed" in page.inner_text("#board-sub")
        for actions in PLANS["first-bed"]:
            for action, pad, kind in actions:
                page.click('#pad-chips [data-cell="%d"]' % pad)
                page.click('[data-testid="last-line-build-%s"]' % kind if action == "build" else '[data-testid="last-line-upgrade"]')
            send_and_skip(page)
        assert "3 of 3 stars" in page.inner_text("#result-title")
        page.click('[data-testid="last-line-next-level"]')
        assert "Hares" in page.inner_text("#board-sub")
        assert page.page_errors == []
        browser.close()


def test_a_320_pixel_phone_has_no_sideways_scroll_and_can_play(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        page.click('[data-testid="last-line-chip-D"]')
        page.click('[data-testid="last-line-build-thorn"]')
        send_and_skip(page)
        assert page.inner_text("#stat-wave") == "2" and page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


def test_the_desktop_boot_plays(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.goto(base + "pc.html#play")
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.click('#pad-chips [data-testid="last-line-chip-D"]')
        page.click('[data-testid="last-line-build-thorn"]')
        send_and_skip(page)
        assert page.inner_text("#stat-wave") == "2"
        assert page.page_errors == []
        browser.close()
