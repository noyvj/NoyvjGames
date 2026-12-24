"""Example browser test: copy this file for a new browser test of AI Mistakes' page.

It opens the real page (the shared helper starts a server and waits for the Python engine), checks the first case the way a player would
(Mistake, then the kind), saves, reloads and checks that the progress is still there, with no script errors."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_checking_a_case_counts_and_survives_a_reload(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_selector("#mistake-button:not([disabled])")
        assert page.inner_text("#stat-checked") == "0/36" or page.inner_text("#stat-checked").startswith("0/")
        page.click("[data-testid='aim-remove-e3']")
        page.wait_for_selector("#after-box", state="visible")
        page.click("#mistake-button")
        page.click("[data-testid='aim-kind-few']")
        page.wait_for_selector("#result-card", state="visible")
        assert page.inner_text("[data-testid='aim-result-title']").startswith("Clean")
        assert page.inner_text("#stat-checked").startswith("1/")
        page.reload()
        page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.wait_for_function("document.querySelector('#stat-checked').textContent.startsWith('1/')")
        assert page.page_errors == []
        browser.close()
