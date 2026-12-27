"""QA-2: the Desktop save-file window copes with a damaged store: entries without a saved game show as empty and can be reused."""
import pytest

from browser_helpers import READY

sync_api = pytest.importorskip("playwright.sync_api")


def test_damaged_entries_show_as_empty_and_can_be_saved_over(base):
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        context.add_init_script("localStorage.setItem('te-save-files', JSON.stringify({1: 5, 2: {state: 7}, 3: null}))")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.evaluate("document.getElementById('te-save-files-button').click()")
        files = page.locator("#te-files")
        assert files.locator(".te-file-text", has_text="Empty").count() == 6
        assert "undefined" not in files.inner_text()
        files.locator("button", has_text="Save here").first.click()
        assert files.locator("button", has_text="Load").count() == 1
        assert errors == []
        browser.close()
