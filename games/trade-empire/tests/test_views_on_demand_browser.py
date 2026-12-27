"""LZ-4: each layout fetches only its own tools. pc-tools.js and pc-files.js belong to the Desktop page, phone-tools.js to a
narrow Classic page; a window narrowed later fetches the phone tools once, and a missing tools file leaves the game playable."""
import pytest

from browser_helpers import READY

sync_api = pytest.importorskip("playwright.sync_api")

PC_TOOLS = {"pc-tools.js", "pc-files.js"}
PHONE_TOOLS = {"phone-tools.js"}


def _open(p, base, page_name, width, block=None):
    browser = p.chromium.launch()
    context = browser.new_context(viewport={"width": width, "height": 800}, service_workers="block")
    context.route("**/*fastapicloud*/**", lambda route: route.abort())
    if block:
        context.route("**/games/trade-empire/" + block, lambda route: route.fulfill(status=404, body="gone"))
    page = context.new_page()
    page.errors, page.asked = [], []
    page.on("pageerror", lambda error: page.errors.append(str(error)))
    page.on("request", lambda request: page.asked.append(request.url.rsplit("/", 1)[-1]))
    page.goto(base + page_name + "#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def _tools(page):
    return [name for name in page.asked if name in PC_TOOLS | PHONE_TOOLS]


@pytest.mark.parametrize("page_name,width,expected", [
    ("index.html", 1440, []),
    ("index.html", 360, ["phone-tools.js"]),
    ("pc.html", 1440, ["pc-tools.js", "pc-files.js"]),
])
def test_each_layout_fetches_only_its_own_tools(base, page_name, width, expected):
    with sync_api.sync_playwright() as p:
        browser, page = _open(p, base, page_name, width)
        assert _tools(page) == expected
        assert page.errors == []
        browser.close()


def test_narrowing_a_wide_window_fetches_the_phone_tools_once(base):
    with sync_api.sync_playwright() as p:
        browser, page = _open(p, base, "index.html", 1440)
        assert page.locator("#te-empire-card").count() == 0
        page.set_viewport_size({"width": 360, "height": 740})
        page.wait_for_selector("#te-empire-card", timeout=30000)
        page.set_viewport_size({"width": 1440, "height": 900})
        page.set_viewport_size({"width": 360, "height": 740})
        page.wait_for_timeout(500)
        assert _tools(page) == ["phone-tools.js"]
        assert page.locator("#te-empire-card").count() == 1
        page.wait_for_function("!document.querySelector('#te-card-need').textContent.startsWith('\u2026')", timeout=30000)
        assert page.errors == []
        browser.close()


@pytest.mark.parametrize("page_name,width,missing", [("index.html", 360, "phone-tools.js"), ("pc.html", 1440, "pc-tools.js")])
def test_a_missing_tools_file_leaves_the_game_playable(base, page_name, width, missing):
    with sync_api.sync_playwright() as p:
        browser, page = _open(p, base, page_name, width, block=missing)
        page.locator("#ship-1-load-button").click()
        assert "loaded with" in page.locator("#ship-1-status").inner_text()
        assert page.errors == []
        browser.close()
