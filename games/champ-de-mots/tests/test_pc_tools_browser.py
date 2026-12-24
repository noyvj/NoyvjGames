"""The Desktop study tools (pc-*.js on pc.html), in a real browser: one Pyodide boot shared by the whole file."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY, open_game  # noqa: E402


@pytest.fixture(scope="module")
def desk(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        page.goto(base + "pc.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("#farm .plot")
        page.wait_for_function("() => !!window.ChampPC && !!document.querySelector('#pc-side')")
        yield page
        browser.close()


@pytest.fixture
def page(desk):
    """The shared page with every window closed and nothing focused."""
    for _ in range(3):
        desk.evaluate("() => { document.querySelectorAll('.pc-window-frame:not([hidden]) .pc-window-close').forEach(b => b.click()); }")
    desk.evaluate("() => document.activeElement && document.activeElement.blur()")
    yield desk
    assert desk.errors == []


def focused(page):
    return page.evaluate("() => document.activeElement && document.activeElement.id")


def test_the_farm_is_walked_and_watered_from_the_keyboard(page):
    page.keyboard.press("ArrowRight")
    first = focused(page)
    assert first.startswith("plot-")
    page.keyboard.press("ArrowRight")
    second = focused(page)
    assert second.startswith("plot-") and second != first
    page.keyboard.press("ArrowDown")
    assert focused(page) not in (first, second)
    page.keyboard.press("ArrowUp")
    page.keyboard.press("Tab")
    assert focused(page).startswith("plot-")
    page.keyboard.press("Enter")
    page.wait_for_selector("#practice-panel", state="visible")
    page.wait_for_timeout(100)
    before = page.inner_text("#practice-context") + page.inner_text("#practice-prompt")
    if page.is_visible("#practice-answer-input"):
        page.keyboard.type("x")
        page.keyboard.press("Enter")
    else:
        page.keyboard.press("1")
    page.wait_for_selector("#practice-next-button", state="visible")
    page.wait_for_timeout(100)
    page.keyboard.press("Enter")
    page.wait_for_function("(b) => document.querySelector('#practice-context').innerText + document.querySelector('#practice-prompt').innerText !== b", arg=before)
    page.keyboard.press("Escape")
    page.wait_for_selector("#practice-panel", state="hidden")
