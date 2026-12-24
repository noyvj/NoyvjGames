"""The phone layout tools (mo-*.js on index.html at a phone size), in a real browser: one boot for the whole file."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY  # noqa: E402


@pytest.fixture(scope="module")
def phone(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 320, "height": 640}, has_touch=True, is_mobile=True,
                                      service_workers="block")
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        context.add_init_script("try { localStorage.setItem('champ-de-mots-visual-style', 'highdef'); } catch (e) {}")
        page = context.new_page()
        page.errors = []
        page.on("pageerror", lambda error: page.errors.append(str(error)))
        page.goto(base + "index.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function("() => !!window.ChampUI && !!document.querySelector('#farm .plot')")
        page.wait_for_timeout(500)
        yield page
        browser.close()


@pytest.fixture
def page(phone):
    phone.evaluate("() => { ['practice-close-button', 'review-close-button'].forEach(id => { const b = document.getElementById(id); if (b.offsetParent) b.click(); }); }")
    yield phone
    assert phone.errors == []
    assert phone.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth")


def box(page, selector):
    return page.locator(selector).bounding_box()


def test_watering_is_a_full_screen_card_with_the_answers_at_the_bottom(page):
    assert page.evaluate("() => document.documentElement.classList.contains('champ-phone')")
    page.evaluate("() => document.getElementById('water-next-button').click()")
    page.wait_for_selector("#practice-panel", state="visible")
    card = box(page, "#practice-panel")
    assert card["x"] == 0 and card["y"] == 0 and card["width"] == 320 and card["height"] == 640
    if page.is_visible("#practice-answer-input"):
        assert box(page, "#accent-bar-practice")["y"] > 300
        assert box(page, "#accent-bar-practice .accent-key >> nth=0")["height"] >= 44
    else:
        last = box(page, "#practice-choices button >> nth=-1")
        assert last["y"] + last["height"] > 420 and last["height"] >= 48
    page.click("#practice-close-button")
    page.wait_for_selector("#practice-panel", state="hidden")


def swipe(page, selector, dx):
    page.locator(selector).scroll_into_view_if_needed()
    at = box(page, selector)
    x, y = at["x"] + at["width"] / 2, at["y"] + at["height"] / 2
    session = page.context.new_cdp_session(page)
    session.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for step in range(1, 7):
        session.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx * step / 6, "y": y}]})
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    session.detach()


def test_a_swipe_to_the_right_on_a_plot_waters_it(page):
    swipe(page, "#farm .plot >> nth=3", 90)
    page.wait_for_selector("#practice-panel", state="visible")
    assert "ALPHABET" in page.inner_text("#practice-context").upper()
    page.click("#practice-close-button")
    swipe(page, "#farm .plot >> nth=3", -90)
    page.wait_for_timeout(300)
    assert page.is_hidden("#practice-panel")
