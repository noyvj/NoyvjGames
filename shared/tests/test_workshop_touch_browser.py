"""The dream-game puzzle sets on a 360px phone: the shared chrome (back link, Main menu, save pill, legend toggle and the
Desktop page's icon buttons) is at least 44 x 44. One game per set, on both pages, plus a check that every game in every set
takes its chrome from shared/workshop.css and that the save pill covers no title. The Python engine is not needed, so the CDN is blocked."""

import contextlib
import functools
import http.server
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SETS = ("workshop", "sawmill", "mine", "library", "farm", "bench", "apothecary", "observatory", "tavern", "smithy", "healer")
GAMES = {s: sorted(p.name for p in (ROOT / "games").glob(s + "-*") if (p / "index.html").exists()) for s in SETS}
CHROME = ("a.hub-back-link", "#noyvj-menu-button", "#save-widget .save-widget-toggle", "details.legend > summary")

SIZES = """([chrome]) => {
  const shown = (e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden';
  const size = (e) => { const r = e.getBoundingClientRect(); return [Math.round(r.width * 10) / 10, Math.round(r.height * 10) / 10]; };
  const out = {};
  for (const s of chrome) { const e = document.querySelector(s); if (e && shown(e)) out[s] = size(e); }
  document.querySelectorAll('#pc-topbar button, .game-toolbar button').forEach((e, i) => { if (shown(e)) out['button ' + i + ' ' + (e.id || e.textContent.trim())] = size(e); });
  return out;
}"""


@pytest.fixture(scope="module")
def site():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % server.server_address[1]
    server.shutdown()
    server.server_close()


@contextlib.contextmanager
def opened(site, path, width, height):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
            context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(site) else r.abort())
            page = context.new_page()
            page.goto(site + path + "#play")
            page.wait_for_selector("#save-widget .save-widget-toggle")
            yield page
        finally:
            browser.close()


@pytest.mark.parametrize("name", SETS)
def test_every_game_of_the_set_uses_the_shared_workshop_look(name):
    assert GAMES[name], name
    for game in GAMES[name]:
        style = (ROOT / "games" / game / "style.css").read_text(encoding="utf-8")
        assert '@import url("../../shared/workshop.css")' in style, game
        for page in ("index.html", "pc.html"):
            text = (ROOT / "games" / game / page).read_text(encoding="utf-8")
            assert 'href="style.css"' in text and "shared/save-widget.js" in text, (game, page)


@pytest.mark.parametrize("name", SETS)
@pytest.mark.parametrize("page_name", ["index.html", "pc.html"])
def test_the_shared_chrome_is_44px_on_a_360px_phone(site, name, page_name):
    with opened(site, "/games/%s/%s" % (GAMES[name][0], page_name), 360, 740) as page:
        if page_name == "index.html":
            page.wait_for_selector("#noyvj-menu-button")
        sizes = page.evaluate(SIZES, [list(CHROME)])
        assert "a.hub-back-link" in sizes and "#save-widget .save-widget-toggle" in sizes
        assert "details.legend > summary" in sizes
        assert {s: v for s, v in sizes.items() if min(v) < 43.9} == {}


TITLE_UNDER_PILL = """() => {
  const pill = document.querySelector('#save-widget').getBoundingClientRect();
  const range = document.createRange(); range.selectNodeContents(document.querySelector('h1'));
  return [...range.getClientRects()].some((r) => r.left < pill.right && r.right > pill.left && r.top < pill.bottom && r.bottom > pill.top);
}"""


@pytest.mark.parametrize("page_name", ["index.html", "pc.html"])
def test_the_save_pill_covers_no_title_on_a_360px_phone(site, page_name):
    with opened(site, "/games/%s/%s" % (GAMES["workshop"][0], page_name), 360, 740) as page:
        covered = []
        for game in [g for s in SETS for g in GAMES[s]]:
            page.goto("%s/games/%s/%s#play" % (site, game, page_name))
            page.wait_for_selector("#save-widget .save-widget-toggle")
            page.wait_for_function("document.querySelector('#save-widget').style.getPropertyValue('--save-widget-right') !== ''")
            if page.evaluate(TITLE_UNDER_PILL):
                covered.append(game)
        assert covered == []


def test_a_desktop_window_keeps_the_small_pill_and_back_link(site):
    with opened(site, "/games/%s/index.html" % GAMES["mine"][0], 1280, 800) as page:
        sizes = page.evaluate(SIZES, [list(CHROME)])
        assert sizes["a.hub-back-link"][1] < 30 and sizes["#save-widget .save-widget-toggle"][1] <= 31
