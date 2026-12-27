"""R4-XG-17: Settings, Help and Tools sit at the start of the toolbar in every game; the Tools button opens one dialog
with everything optional, and the order can be switched off."""

import pytest

from extras_support import open_demo, open_tools

ORDER = "() => Array.from(document.querySelector('.game-toolbar').children).map((n) => n.id)"


@pytest.mark.parametrize("size", [(360, 740), (1280, 800)])
def test_settings_help_and_tools_come_first(chromium, size):
    harness = open_demo(chromium, size=size)
    assert harness.page.evaluate(ORDER)[:3] == ["settings-toggle-button", "howto-toggle-button", "noyvj-tools-button"]
    assert harness.page.evaluate("document.documentElement.scrollWidth") <= size[0]
    harness.page.click("#settings-toggle-button")
    assert harness.page.is_visible("#settings-panel")
    assert not harness.errors
    harness.close()


def test_tools_dialog_opens_closes_and_returns_focus(chromium):
    harness = open_demo(chromium)
    harness.page.focus("#noyvj-tools-button")
    harness.page.keyboard.press("Enter")
    harness.page.wait_for_selector("dialog.noyvj-dialog[open]")
    harness.page.keyboard.press("Escape")
    harness.page.wait_for_selector("dialog.noyvj-dialog", state="detached")
    assert harness.page.evaluate("document.activeElement.id") == "noyvj-tools-button"
    open_tools(harness)
    harness.page.click("dialog .noyvj-close")
    assert harness.page.query_selector("dialog.noyvj-dialog") is None
    harness.close()


def test_the_order_can_be_switched_off(chromium):
    harness = open_demo(chromium, init_scripts=["localStorage.setItem('noyvj-extras:corner', 'false')"])
    assert harness.page.evaluate(ORDER)[0] == "tutorial-restart-button"
    harness.close()
