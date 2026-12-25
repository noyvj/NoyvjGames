"""LZ-4: the Desktop and phone layouts, Watch mode and "More to do" are lazy packs (modules.json, shared/lazy-packs.js).

The first tests need no browser. The rest open the real page: which pack is fetched where, a missing pack fails
politely and can be retried, loading twice is harmless and a save loads unchanged without its packs.
"""
import json
import re
from pathlib import Path

import pytest

GAME_DIR = Path(__file__).resolve().parent.parent
PACKS = {p["id"]: p for p in json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))["packs"]}


def test_every_pack_names_a_real_file_of_about_the_listed_size():
    for pack in PACKS.values():
        size = (GAME_DIR / pack["url"]).stat().st_size
        # The loader refuses a file over three times its listed size; the card shows the figure to the player.
        assert pack["bytes"] / 2 <= size <= pack["bytes"] * 2, f"update modules.json: {pack['url']} is {size} bytes"


def test_no_pack_file_is_loaded_eagerly_by_a_page():
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        eager = re.findall(r'<(?:script|link)\b[^>]*?\b(?:src|href)="([^"]+)"', html)
        assert not {p["url"] for p in PACKS.values()} & set(eager), page
        assert "shared/lazy-packs.js" in html and 'data-manifest="modules.json"' in html, page


def test_adopting_a_part_twice_is_harmless_and_other_names_are_refused(game_env):
    game = game_env.module
    before = len(game._PARTS)
    assert game.adopt_part("aftermath_watch") is True and game.adopt_part("aftermath_watch") is True
    assert len(game._PARTS) == before
    assert game.adopt_part("aftermath_rules") is False and game.adopt_part("os") is False


# ---- in a browser ----------------------------------------------------------------------------------------

playwright_api = pytest.importorskip("playwright.sync_api")

QUIET = """localStorage.setItem('tutorial-seen:aftermath', '1');
localStorage.setItem('hub-onboarding-seen', '1');"""


@pytest.fixture(scope="module")
def chromium():
    with playwright_api.sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


def _open(chromium, base, page_name="index.html", width=1280, height=800, block=()):
    ctx = chromium.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route(re.compile(r"^https?://(?!localhost|cdn\.jsdelivr\.net).*"), lambda route: route.abort())
    for name in block:
        ctx.route("**/games/aftermath/" + name, lambda route: route.abort())
    ctx.add_init_script(QUIET)
    page = ctx.new_page()
    page.errors, page.asked = [], []
    page.on("pageerror", lambda error: page.errors.append(str(error)))
    page.on("request", lambda request: page.asked.append(request.url.rsplit("/", 1)[-1].split("?")[0]))
    page.goto(base + page_name + "#play", wait_until="domcontentloaded", timeout=180000)
    page.wait_for_function("!!(window.pyodide && window.pyodide.globals.get('get_state'))", timeout=240000)
    return page


def _state(page):
    return page.evaluate("window.pyodide.runPython('import json; json.dumps(get_state())')")


def _invest(page):
    page.click("#resilience-invest-button")
    page.wait_for_function("document.getElementById('resilience-display').textContent === 'Resilience: 1'")


def test_a_wide_classic_screen_fetches_no_layout_or_watch_pack(chromium, base):
    page = _open(chromium, base)
    page.wait_for_selector("#af-goals button")  # More to do arrives after the game
    page.wait_for_function("/What's New \\(\\d+\\)/.test(document.getElementById('changelog-toggle-button').textContent)")
    _invest(page)
    for name in ("view-desktop.js", "view-desktop.css", "view-phone.js", "view-phone.css",
                 "aftermath_views.py", "aftermath_watch.py"):
        assert name not in page.asked, name
    assert page.errors == []
    page.context.close()


def test_the_phone_layout_loads_on_a_phone_and_when_a_wide_window_narrows(chromium, base):
    page = _open(chromium, base, width=360, height=740)
    page.wait_for_selector("#view-strip", timeout=60000)
    assert "view-desktop.js" not in page.asked
    page.context.close()

    page = _open(chromium, base)
    page.set_viewport_size({"width": 360, "height": 740})
    page.wait_for_selector("#view-strip", timeout=60000)
    assert page.asked.count("view-phone.js") == 1 and page.asked.count("aftermath_views.py") == 1
    page.set_viewport_size({"width": 1280, "height": 800})
    page.set_viewport_size({"width": 360, "height": 740})
    _invest(page)
    assert page.asked.count("view-phone.js") == 1 and page.errors == []
    page.context.close()


def test_the_desktop_page_loads_the_desktop_pack_and_keeps_its_styles_before_the_site_ones(chromium, base):
    page = _open(chromium, base, "pc.html", 1440, 900)
    page.wait_for_selector("#view-hotbar", timeout=60000)
    page.wait_for_function("document.querySelector('style[data-noyvj-pack=\"desktop-css\"]') !== null")
    assert page.evaluate("""(() => {
        const style = document.querySelector('style[data-noyvj-pack="desktop-css"]');
        const theme = document.querySelector('link[href$="theme-light-games.css"]');
        return Boolean(style.compareDocumentPosition(theme) & Node.DOCUMENT_POSITION_FOLLOWING);
    })()""")
    assert "view-phone.js" not in page.asked and page.errors == []
    page.context.close()


def test_watch_mode_loads_on_the_button_and_loading_twice_fetches_once(chromium, base):
    page = _open(chromium, base)
    page.click("#watch-toggle-button")
    page.wait_for_selector("#noyvj-watch-bar", state="visible", timeout=60000)
    page.click("#noyvj-watch-bar .nw-stop")
    page.evaluate("Promise.all([window.aftermathPacks.part('watch'), window.aftermathPacks.part('watch')])")
    page.click("#watch-toggle-button")
    page.wait_for_selector("#noyvj-watch-bar", state="visible")
    assert page.asked.count("aftermath_watch.py") == 1 and page.errors == []
    page.context.close()


def test_a_missing_pack_says_so_leaves_the_game_playing_and_can_be_retried(chromium, base):
    page = _open(chromium, base, block=("aftermath_watch.py",))
    before = _state(page)
    page.click("#watch-toggle-button")
    card = page.locator("#noyvj-pack-card")
    card.wait_for(state="visible", timeout=60000)
    assert "Watch mode" in card.inner_text()
    assert page.locator("#noyvj-watch-bar").count() == 0 or page.locator("#noyvj-watch-bar").is_hidden()
    page.context.unroute("**/games/aftermath/aftermath_watch.py")
    page.click("#noyvj-pack-card .noyvj-pack-retry")
    page.wait_for_selector("#noyvj-watch-bar", state="visible", timeout=60000)
    page.click("#noyvj-watch-bar .nw-stop")
    assert _state(page) == before
    _invest(page)
    assert page.errors == []
    page.context.close()


def test_a_save_from_a_marathon_loads_unchanged_without_the_more_to_do_pack(chromium, base):
    page = _open(chromium, base)
    page.wait_for_selector("#af-goals button")
    saved = page.evaluate("""(() => {
        window.pyodide.globals.get('start_marathon')();
        return window.pyodide.runPython("import json; json.dumps(get_state())");
    })()""")
    page.context.close()
    assert json.loads(saved)["marathon"] is True

    page = _open(chromium, base, block=("aftermath_extras.py",))
    page.locator("#noyvj-pack-card").wait_for(state="visible", timeout=60000)
    restored = page.evaluate("""saved => {
        window.pyodide.globals.set('saved_json', saved);
        return window.pyodide.runPython("import json; load_state(json.loads(saved_json)); json.dumps(get_state())");
    }""", saved)
    assert json.loads(restored) == json.loads(saved)
    page.click("#noyvj-pack-card .noyvj-pack-close")
    _invest(page)
    assert page.errors == []
    page.context.close()
