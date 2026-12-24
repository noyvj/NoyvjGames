"""FY-22: plain words under the technical readouts, with the science in a tooltip (ui.js; no Pyodide needed)."""
from .browser_support import chromium, tide_page  # noqa: F401 - fixtures

TIP = "#term-acidity-tip"


def open_page(t):
    page = t.open()
    page.wait_for_selector("#term-acidity")
    # the opening screen (and any tutorial card) sits over the page; they are not what is under test
    page.evaluate("document.querySelectorAll('#opening-screen, #tutorial-card').forEach(e => e.remove())")
    return page


def test_the_plain_words_sit_under_their_readouts(tide_page):
    t = tide_page(size=(320, 640))
    page = open_page(t)
    for term, readout, words in (("acidity", "acidity-display", "how sour the sea is"),
                                 ("lag", "fish-yield-display", "arrives late"),
                                 ("dampening", "adaptation-tier-display", "defences stop")):
        assert words in page.inner_text(f"#term-{term} button")
        assert page.evaluate(f"document.getElementById('{readout}').nextElementSibling.id") == f"term-{term}"
        assert page.get_attribute(f"#term-{term} button", "aria-describedby") == f"term-{term}-tip"
    assert "not pH" in page.text_content(TIP)
    assert page.evaluate("document.documentElement.scrollWidth") <= 320
    assert [e for e in t.errors if "loadPyodide" not in e] == []  # the CDN is refused on purpose


def test_tap_opens_and_closes_and_keyboard_focus_and_escape_work(tide_page):
    t = tide_page()
    page = open_page(t)
    button = page.locator("#term-acidity button")
    assert not page.is_visible(TIP)
    button.tap()
    assert page.is_visible(TIP) and button.get_attribute("aria-expanded") == "true"
    button.tap()
    assert not page.is_visible(TIP)
    page.evaluate("document.activeElement.blur()")
    button.press("Enter")
    assert page.is_visible(TIP)
    page.keyboard.press("Escape")
    assert not page.is_visible(TIP) and button.get_attribute("aria-expanded") == "false"
    assert [e for e in t.errors if "loadPyodide" not in e] == []  # the CDN is refused on purpose


def test_a_mouse_can_move_onto_the_tooltip_and_leaving_closes_it(tide_page):
    t = tide_page(size=(1280, 800), touch=False)
    page = open_page(t)
    page.hover("#term-lag button")
    assert page.is_visible("#term-lag-tip")
    page.hover("#term-lag-tip")
    assert page.is_visible("#term-lag-tip")
    page.mouse.move(2, 2)
    assert not page.is_visible("#term-lag-tip")
