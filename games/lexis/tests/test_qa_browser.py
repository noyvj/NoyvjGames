"""QA-2: page bugs found by playing Lexis in a browser."""

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_number_bench_says_correct_and_keeps_focus(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#bench-new-button")
        assert page.locator("#bench-result").inner_text() == ""          # nothing has been tried yet
        page.click("#bench-check-button")
        assert page.locator("#bench-result").inner_text().startswith("Not quite")
        target = page.evaluate("parseInt(window.LexisApp.benchTarget.slice(1), 2)")
        assert target > 0
        for bit in (4, 2, 1):
            if target & bit:
                page.focus("#bench-a button[aria-label='Bit %d for first number']" % {4: 3, 2: 2, 1: 1}[bit])
                page.keyboard.press("Enter")
                if page.locator("#bench-result").inner_text().startswith("Correct"):
                    break
                assert page.evaluate("document.activeElement.getAttribute('aria-label')").startswith("Bit ")
        assert page.locator("#bench-result").inner_text() == "Correct! Here is the next one."
        assert page.page_errors == []
        browser.close()


def test_stars_tune_from_the_keyboard_and_the_museum_shows_no_code_letters(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#star-map-toggle-button")
        page.focus("#star-map-container button >> nth=1")
        page.keyboard.press("Enter")
        assert page.locator("#star-map-info").inner_text().startswith("Tuned: Strong carrier")
        assert page.evaluate("document.activeElement.getAttribute('aria-label')") == "Strong carrier, tuned"
        page.click("#museum-toggle-button")
        forms = page.locator("#museum-wall .museum-form").all_inner_texts()
        assert len(forms) == 13 and all(not text.strip() for text in forms)     # drawn, never lettered
        assert page.page_errors == []
        browser.close()


def test_resume_last_visit_brings_back_what_was_half_built(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert not page.locator("#resume-btn").is_visible()              # a first visit has nothing to resume
        page.evaluate("window.LexisApp.addMarks('0110')")
        page.reload()
        page.wait_for_function("window.LexisApp.view !== null", timeout=90000)
        assert page.evaluate("window.LexisApp.outgoing") == ""
        page.click("#resume-btn")
        assert page.evaluate("window.LexisApp.outgoing") == "0110"
        assert not page.locator("#resume-btn").is_visible()
        assert page.page_errors == []
        browser.close()


def test_the_desktop_page_keeps_its_panels_clear_of_the_hints_and_stacks_when_narrow(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.goto(base + "pc.html#play")
        page.wait_for_function("window.LexisApp && window.LexisApp.view", timeout=90000)
        page.wait_for_selector("#pc-hintbar", state="attached")
        assert page.locator("#pc-stage #hint-slot").count() == 1            # not left below the frame
        assert page.locator("#planet-pulse").bounding_box()["height"] >= 500
        hints = page.locator("#pc-hintbar").bounding_box()
        assert hints["y"] + hints["height"] <= 900
        assert not page.locator(".pad-btn.tick").is_visible()
        page.set_viewport_size({"width": 360, "height": 740})
        page.wait_for_timeout(300)
        assert page.evaluate("document.documentElement.scrollWidth <= 360")
        assert page.locator("#planet-pulse").bounding_box()["width"] > 300
        assert page.page_errors == []
        browser.close()


def test_desktop_search_scene_jump_and_printed_glossary_read_the_notebook(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.goto(base + "pc.html#play")
        page.wait_for_function("window.LexisApp && window.LexisApp.view", timeout=90000)
        page.wait_for_selector("#pc-hintbar", state="attached")
        if page.locator("#crew-log-panel").is_visible():
            page.keyboard.press("Escape")
        page.click("#next-scene-button")
        rows = page.locator("#notebook-list li")
        assert rows.count() >= 2
        rows.nth(1).locator("input[type=text]").fill("open the door")
        rows.nth(1).locator("input[type=text]").dispatch_event("change")
        page.fill("#pc-notebook-search", "open the")
        assert rows.nth(1).is_visible() and not rows.nth(0).is_visible()
        page.press("#pc-notebook-search", "Escape")
        page.locator("#scene-list li").first.dblclick()
        assert page.evaluate("document.activeElement.closest('#notebook-list li') !== null")
        text = page.evaluate("(() => { window.dispatchEvent(new Event('beforeprint'));"
                             " return document.getElementById('print-glossary').textContent; })()")
        assert "Planet 1: Pulse" in text and ": open the door" in text
        assert page.page_errors == []
        browser.close()
