"""Milestone 4 on the real page: the suggestion ladder opens one rung per press, the three-goals strip is on screen, a Fair Treatment lesson shows
who is in the training table and how each group did, a log with wrong answers lets the player set an example aside, and the shelf setting hides
Fair Treatment. Each test opens the page with a save already in local storage, so no lesson has to be played through first."""
import json

import pytest
from browser_helpers import READY  # the `base` fixture comes from conftest.py

import lessons

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

OPEN = {les["id"]: les["best"] for s in range(4) for les in lessons.SHELVES[s]["lessons"][:5]}


def boot(p, base, lid, width=1280, height=800):
    """Open the page with every shelf up to Fair Treatment open and `lid` as the current lesson."""
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    ctx.add_init_script("localStorage.setItem('teach-the-machine:state', %s);" % json.dumps(json.dumps({"schema": 1, "cleared": OPEN, "cur": lid})))
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def test_the_suggestion_ladder_opens_one_rung_per_press_and_the_answer_asks_first(base):
    with sync_playwright() as p:
        browser, page = boot(p, base, "friendly-signals")
        assert page.inner_text("#hint-button") == "Would you like a suggestion?" and page.is_hidden("#hint-list")
        page.click("#hint-button")
        page.wait_for_selector(".hint-rung-1")
        assert page.locator(".hint-item").count() == 1 and page.inner_text("#stat-hints") == "1"
        page.click("#hint-button")
        page.wait_for_selector(".hint-rung-2")
        assert "Hint: switch on" in page.inner_text("[data-testid=ttm-switch-pulses]")
        page.click("#hint-button")
        page.wait_for_selector("#confirm-dialog-overlay, .confirm-dialog", state="visible")
        assert page.locator(".hint-item").count() == 2                       # nothing shown until the question is answered
        page.keyboard.press("Escape")
        assert page.page_errors == []
        browser.close()


def test_the_three_goals_strip_and_the_hints_stat_are_on_screen(base):
    with sync_playwright() as p:
        browser, page = boot(p, base, "ripe-crates")
        page.wait_for_selector("#goals .noyvj-goals-item, #goals li", state="visible")
        assert page.locator("#goals li").count() == 3
        assert page.is_visible("#stat-hints") and page.inner_text("#stat-hints") == "0"
        browser.close()


def test_a_fair_treatment_lesson_shows_the_groups_and_a_log_lets_you_set_an_example_aside(base):
    with sync_playwright() as p:
        browser, page = boot(p, base, "sample-log")
        page.click("#train-details summary")
        assert "Deep deck" in page.inner_text("#train-groups")
        assert page.locator("#train-list .aside-btn").count() == len(lessons.BY_ID["sample-log"]["train"])
        page.click("[data-testid=ttm-aside-T1]")
        page.wait_for_selector("#train-list .case.aside")
        assert page.inner_text("[data-testid=ttm-aside-T1]") == "Put back" and "Set aside" in page.inner_text("#train-list .case.aside")
        page.click("#train-button")
        page.click("#test-button")
        page.wait_for_selector("#result-groups li", state="visible")
        assert "Ridge deck" in page.inner_text("#result-groups")
        assert page.page_errors == []
        browser.close()


def test_the_fair_treatment_shelf_can_be_switched_off_in_settings(base):
    with sync_playwright() as p:
        browser, page = boot(p, base, "airlock-passes")
        page.click("#settings-toggle-button")
        page.uncheck("#fair-checkbox")
        page.click("#lessons-toggle-button")
        page.wait_for_selector(".shelf-block.off")
        assert "Switched off in Settings" in page.inner_text(".shelf-block.off")
        assert page.inner_text("#lesson-heading") != "Airlock Passes"
        page.check("#fair-checkbox")
        page.wait_for_function("!document.querySelector('.shelf-block.off')")
        assert page.page_errors == []
        browser.close()


def test_no_horizontal_scroll_on_a_phone(base):
    with sync_playwright() as p:
        browser, page = boot(p, base, "sample-log", 360, 740)
        page.click("#hint-button")
        page.click("#train-details summary")
        width = page.evaluate("document.documentElement.scrollWidth")
        assert width <= 360, width
        browser.close()
