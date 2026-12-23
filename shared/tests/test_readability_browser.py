"""D-16 (planning/TODO.md): the high-contrast and easy-read switches in shared/site-settings.js. Off by default and then
nothing is loaded; on, they mark <html>, load shared/readability.css, work signed out, send nothing to the backend, and
give Tide's coastline tiles and meter bars their own stronger palette."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from conftest import page_html  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HEAD = ('<style>body{margin:0;background:#12162a;color:#99a}p{opacity:.5;font-family:serif}.coastline-tile{width:30px;height:20px}'
        '.coastline-land{background:#4c7c3a}.meter-fill--fish{background:#3a7d54;width:50px;height:8px}</style>'
        '<script src="/shared/site-settings.js"></script>')
BODY = ('<p id="p">Some words to read.</p><pre id="pre">code</pre><button id="b">Go</button>'
        '<div class="coastline-grid"><div class="coastline-tile coastline-land" id="land"></div>'
        '<div class="coastline-tile coastline-flooded" id="wet"></div></div>'
        '<div class="meter"><div class="meter-fill meter-fill--fish" id="fish"></div></div>'
        '<label><input type="checkbox" data-contrast-toggle id="c">Contrast</label>'
        '<label><input type="checkbox" data-easyread-toggle id="e">Easy</label>')


def open_page(harness, init=(), size=(1440, 900)):
    h = harness(size=size, init_scripts=init)
    h.pages["/t.html"] = page_html(HEAD, BODY)
    h.goto()
    return h


def style(h, selector, prop):
    return h.page.evaluate("([s, p]) => getComputedStyle(document.querySelector(s))[p]", [selector, prop])


def test_off_by_default_and_nothing_is_loaded(harness):
    h = open_page(harness)
    assert h.page.evaluate("document.documentElement.hasAttribute('data-contrast')") is False
    assert h.page.evaluate("document.documentElement.hasAttribute('data-easy-read')") is False
    assert h.page.evaluate("document.querySelectorAll('link[data-noyvj-readability]').length") == 0
    assert h.page.is_checked("#c") is False and h.page.is_checked("#e") is False
    assert h.errors == [] and h.api_calls == []


def test_the_switches_apply_stay_and_turn_off_again(harness):
    h = open_page(harness)
    h.page.click("#c")
    h.page.wait_for_function("getComputedStyle(document.querySelector('#land')).backgroundColor === 'rgb(63, 191, 63)'")
    assert style(h, "body", "color") == "rgb(255, 255, 255)" and style(h, "#p", "opacity") == "1"
    assert style(h, "#fish", "backgroundColor") == "rgb(53, 224, 122)"
    assert "repeating-linear-gradient" in style(h, "#wet", "backgroundImage")
    assert style(h, "#b", "borderTopWidth") == "2px"
    h.page.click("#e")
    assert "Verdana" in style(h, "#p", "fontFamily") and "Verdana" not in style(h, "#pre", "fontFamily")
    assert style(h, "#p", "letterSpacing") != "normal"
    h.page.reload()
    h.page.wait_for_function("document.documentElement.getAttribute('data-contrast') === 'high'")
    assert h.page.is_checked("#c") and h.page.is_checked("#e")
    h.page.click("#c")
    h.page.click("#e")
    assert h.page.evaluate("[localStorage.getItem('high-contrast'), localStorage.getItem('easy-read')]") == [None, None]
    assert style(h, "#land", "backgroundColor") == "rgb(76, 124, 58)"
    assert h.api_calls == []


def test_light_theme_is_black_on_white(harness):
    h = open_page(harness, init=("localStorage.setItem('high-contrast', 'true')",))
    h.page.evaluate("document.documentElement.setAttribute('data-theme', 'light')")
    h.page.wait_for_function("getComputedStyle(document.body).color === 'rgb(0, 0, 0)'")
    assert style(h, "body", "backgroundColor") == "rgb(255, 255, 255)"
    assert style(h, "#fish", "backgroundColor") == "rgb(0, 97, 42)"


def test_the_settings_page_has_both_switches_and_fits_360px(harness):
    h = harness(size=(360, 740), init_scripts=())
    h.pages["/settings.html"] = (ROOT / "settings.html").read_text(encoding="utf-8")
    h.goto("/settings.html")
    h.page.click("#settings-contrast")
    h.page.click("#settings-easyread")
    h.page.wait_for_function("getComputedStyle(document.body).color !== '' && "
                             "document.querySelector('link[data-noyvj-readability]').sheet !== null")
    assert h.page.evaluate("document.documentElement.getAttribute('data-easy-read')") == "true"
    assert h.page.evaluate("document.documentElement.scrollWidth") <= 360
    assert h.errors == []
