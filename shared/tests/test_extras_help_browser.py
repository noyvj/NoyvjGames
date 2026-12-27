"""R4-XG-16: the help key opens a search box over every help panel of the game."""

import pytest

from extras_support import open_demo, open_tools

SCRIPT = "window.KeyboardShortcuts.init({panels: [{toggle: 'howto-toggle-button', panel: 'howto-panel'}]});"
BODY = '<script src="/shared/keyboard-shortcuts.js"></script>'


def test_the_help_key_searches_every_panel_and_shows_the_line(chromium):
    harness = open_demo(chromium, body=BODY, script=SCRIPT)
    page = harness.page
    page.keyboard.press("?")
    page.wait_for_selector("#kb-shortcuts-panel .noyvj-help-search input")
    assert page.evaluate("document.activeElement.type") == "search"
    page.keyboard.type("seedlings")                  # the How to Play panel is written only when first opened
    assert "Water the seedlings" in page.text_content("#kb-shortcuts-panel .noyvj-help-search")
    assert not page.is_visible("#howto-panel")
    page.click("#kb-shortcuts-panel .noyvj-help-search li button")
    assert page.is_visible("#howto-panel") and not page.is_visible("#kb-shortcuts-panel")
    assert page.evaluate("document.activeElement.textContent").startswith("Water")
    page.keyboard.press("?")
    page.keyboard.press("Escape")
    assert not page.is_visible("#kb-shortcuts-panel")
    assert not harness.errors
    harness.close()


@pytest.mark.parametrize("size", [(360, 740), (1280, 800)])
def test_the_same_search_is_under_tools(chromium, size):
    harness = open_demo(chromium, size=size)
    page = harness.page
    open_tools(harness)
    page.click("#noyvj-tool-help")
    page.fill("dialog input[type=search]", "zzzz")
    assert "Nothing found." in page.text_content("dialog")
    page.fill("dialog input[type=search]", "biodiversity")
    assert page.eval_on_selector_all("dialog li", "n => n.length") == 1
    assert page.evaluate("document.documentElement.scrollWidth") <= size[0]
    harness.close()
