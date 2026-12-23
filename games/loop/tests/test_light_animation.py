"""H-29: performance auto-mode. The page samples frame times once and OFFERS light animation; it never switches itself."""
import re

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

from .pagefiles import GAME_DIR, game_css

JS = (GAME_DIR / "settings.js").read_text(encoding="utf-8")


def test_settings_has_a_light_animation_switch_that_resets_with_the_rest():
    html = (GAME_DIR / "index.html").read_text(encoding="utf-8")
    assert 'id="light-animation-checkbox"' in html and 'id="light-animation-checkbox"' in (GAME_DIR / "pc.html").read_text(encoding="utf-8")
    assert '"loop-light-animation"' in JS and "data-light-animation" in JS
    reset = JS[JS.index('settingsResetButton.addEventListener'):]
    assert "applyLightAnimation(false)" in reset and "LIGHT_ASKED_KEY" in reset


def test_the_sampler_waits_for_the_engine_the_tab_and_the_motion_settings():
    assert "startFrameSampling" in JS and "requestAnimationFrame" in JS
    sampler = JS[JS.index("function startFrameSampling"):JS.index("function readConfirmThreshold")]
    assert "pyodide" in sampler and "visibilityState" in sampler and "visibilitychange" in sampler
    for guard in ("data-reduced-motion", "data-flow-speed", "data-lite", "prefers-reduced-motion"):
        assert guard in sampler
    assert "LIGHT_ASKED_KEY" in sampler  # asked once, then left alone


def test_accepting_is_one_click_and_declining_is_remembered():
    offer = JS[JS.index("function showLightOffer"):JS.index("function startFrameSampling")]
    assert 'yes.addEventListener("click"' in offer and "applyLightAnimation(true)" in offer
    assert 'no.addEventListener("click"' in offer and offer.count("writeStored(LIGHT_ASKED_KEY, true)") == 2
    assert 'role", "status"' in offer and 'type = "button"' in offer


def test_the_css_stills_the_loops_and_lists_only_valid_selectors():
    css = game_css()
    block = css[css.index("/* H-29"):]
    assert "loop-ring-track" in block and "loop-ring-core" in block and "backdrop-filter: none" in block
    assert ".meter-fill::after" in block and ":is(.loop-ring-track" in block
    assert "::after" not in block[block.index(":is("):block.index("{", block.index(":is("))]  # a pseudo-element inside :is() would drop the rule
    assert ".perf-offer button { min-height: 44px; }" in block
    assert re.search(r'html\[data-theme="light"\] \.perf-offer', block)


@pytest.fixture
def page(base):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        yield page
        browser.close()


def test_the_verdict_is_slow_only_for_slow_frames(page):
    verdict = "(gaps) => LoopSettings.frameVerdict(gaps)"
    assert page.evaluate(verdict, [16.7] * 90) is False
    assert page.evaluate(verdict, [33] * 90) is False  # 30 frames a second is fine
    assert page.evaluate(verdict, [55] * 90) is True
    assert page.evaluate(verdict, ([16] * 50) + ([120] * 40)) is True  # a long stall in 40% of the frames
    assert page.evaluate(verdict, [200] * 10) is False  # too few samples to say
    assert page.evaluate(verdict, None) is False


def test_the_offer_appears_and_one_click_saves_light_animation(page):
    assert page.evaluate("LoopSettings.lightAnimation()") is False
    page.evaluate("LoopSettings.showLightOffer()")
    assert page.is_visible("#perf-offer")
    assert "Switch to light animation?" in page.inner_text("#perf-offer-text")
    for selector in ("#perf-offer-yes", "#perf-offer-no"):
        assert page.locator(selector).bounding_box()["height"] >= 44
    page.click("#perf-offer-yes")
    assert page.evaluate("document.documentElement.getAttribute('data-light-animation')") == "on"
    assert page.evaluate("localStorage.getItem('loop-light-animation')") == "true"
    assert not page.is_visible("#perf-offer")
    assert page.evaluate("getComputedStyle(document.querySelector('.loop-ring-track')).animationName") == "none"
    page.reload()
    page.wait_for_function("!!(window.pyodide && window.pyodide.globals.get('get_state'))", timeout=90000)
    assert page.evaluate("LoopSettings.lightAnimation()") is True
    assert page.evaluate("document.getElementById('light-animation-checkbox').checked") is True
    assert page.page_errors == []


def test_no_thanks_hides_it_and_changes_nothing(page):
    page.evaluate("LoopSettings.showLightOffer()")
    page.click("#perf-offer-no")
    assert not page.is_visible("#perf-offer")
    assert page.evaluate("LoopSettings.lightAnimation()") is False
    assert page.evaluate("localStorage.getItem('loop-light-animation-asked')") == "true"


def test_the_switch_in_settings_turns_it_on_and_off(page):
    page.click("#settings-toggle-button")
    page.check("#light-animation-checkbox")
    assert page.evaluate("document.documentElement.getAttribute('data-light-animation')") == "on"
    page.uncheck("#light-animation-checkbox")
    assert page.evaluate("document.documentElement.getAttribute('data-light-animation')") == "off"
    assert page.page_errors == []


SLOW_FRAMES = """
(() => {
  let t = 0;
  window.requestAnimationFrame = (cb) => setTimeout(() => { t += 80; cb(t); }, 80);
})();
"""


def _open_with_frames(p, base, script):
    from browser_helpers import READY
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.add_init_script(script)
    page.goto(base + "index.html#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def test_slow_frames_after_loading_bring_up_the_offer_and_fast_ones_do_not(base):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = _open_with_frames(p, base, SLOW_FRAMES)
        page.wait_for_selector("#perf-offer", state="visible", timeout=40000)
        assert page.evaluate("LoopSettings.lightAnimation()") is False  # it only offers
        browser.close()
        browser, page = _open_with_frames(p, base, "window.__quiet = true;")
        page.wait_for_timeout(7000)
        assert page.locator("#perf-offer").count() == 0
        assert page.page_errors == []
        browser.close()
