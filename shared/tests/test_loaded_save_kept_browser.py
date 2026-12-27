"""A save loaded through the save widget must survive a reload (headless Chromium, every game that keeps its game in
this browser under "<slug>:state" and has its own `window.<name>Refresh` hook).

The widget calls the Python `load_state()` directly, and the game's load path then calls that hook. If the hook only
redraws, the loaded game shows and the next reload brings the older one back. New games are picked up automatically.
"""
import contextlib
import functools
import http.server
import socket
import threading

import pytest

from game_browser import READY, ROOT, _online

playwright = pytest.importorskip("playwright.sync_api")


def _games():
    found = []
    for folder in sorted((ROOT / "games").iterdir()):
        source = "".join(f.read_text(encoding="utf-8") for f in sorted(folder.glob("*.js")))
        if "Refresh = function" in source and '"%s:state"' % folder.name in source:
            found.append(folder.name)
    return found


@pytest.fixture(scope="module")
def site():
    if not _online():
        pytest.skip("Pyodide's CDN is not reachable")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = functools.partial(Quiet, directory=str(ROOT))
    with contextlib.closing(socket.socket()) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")   # one context, so Pyodide is fetched once
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        yield context, "http://localhost:%d/games/" % port
        browser.close()
    server.shutdown()


@pytest.mark.parametrize("game", _games())
def test_a_loaded_save_is_written_to_this_browser(site, game):
    context, games_url = site
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    try:
        page.goto(games_url + game + "/index.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_timeout(700)   # the boot script takes the opening screen's answer just after the engine is up
        key = game + ":state"
        page.evaluate("key => localStorage.removeItem(key)", key)
        page.evaluate("window.pyodide.globals.get('load_state')(window.pyodide.globals.get('get_state')())")
        page.wait_for_function("key => localStorage.getItem(key) !== null", arg=key, timeout=5000)
        assert errors == []
    finally:
        page.close()
