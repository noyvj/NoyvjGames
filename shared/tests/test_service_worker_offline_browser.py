"""sw.js in a real browser against a real local server: what a player sees when the site is unreachable or
answers with a server error. The worker is the repository's own file with a two-page precache list, served
from memory; the server is stopped or told to fail to play "offline" and "GitHub Pages is having a bad day"."""

import http.server
import re
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGE = "<!doctype html><title>t</title><h1>%s</h1>"


def small_worker():
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    sw = re.sub(r"const PRECACHE_URLS = \[.*?\n\];", 'const PRECACHE_URLS = [\n  "./",\n  "game/index.html",\n  "start.html"\n];', sw, flags=re.S)
    assert ").then(precacheRuntime)" in sw
    return sw.replace(").then(precacheRuntime)", ")")          # no CDN downloads from a test


class Site:
    def __init__(self):
        self.files = {"/sw.js": small_worker(), "/index.html": PAGE % "the hub", "/game/index.html": PAGE % "the game", "/start.html": PAGE % "start"}
        self.broken = False
        site = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                path = self.path.split("?")[0]
                body = site.files.get(path + "index.html" if path.endswith("/") else path)
                status = 503 if site.broken else 200 if body is not None else 404
                data = (body if status == 200 else PAGE % f"error {status}").encode()
                self.send_response(status)
                self.send_header("Content-Type", "text/javascript" if path.endswith(".js") else "text/html")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.stopped = False

    def stop(self):
        if not self.stopped:
            self.stopped = True
            self.server.shutdown()
            self.server.server_close()


@pytest.fixture
def visit(chromium):
    site = Site()
    context = chromium.new_context()
    page = context.new_page()
    page.goto(site.url + "/start.html")
    page.evaluate("""() => new Promise((done) => {
      navigator.serviceWorker.register("/sw.js");
      if (navigator.serviceWorker.controller) return done();
      navigator.serviceWorker.addEventListener("controllerchange", () => done());
    })""")
    yield site, page
    context.close()
    site.stop()


def heading(page, url):
    page.goto(url)
    return page.inner_text("h1")


def test_offline_a_link_with_a_query_or_a_folder_address_opens_the_cached_page(visit):
    site, page = visit
    site.stop()
    assert heading(page, site.url + "/game/index.html") == "the game"
    assert heading(page, site.url + "/game/index.html?job=ABC123") == "the game"
    assert heading(page, site.url + "/game/") == "the game"
    assert heading(page, site.url + "/index.html") == "the hub"          # precached as "./"


def test_a_server_error_serves_the_cached_copy_and_an_uncached_page_still_shows_the_error(visit):
    site, page = visit
    site.broken = True
    assert heading(page, site.url + "/game/index.html") == "the game"
    assert heading(page, site.url + "/elsewhere.html") == "error 503"


def test_online_the_network_still_wins_over_the_cached_copy(visit):
    site, page = visit
    site.files["/game/index.html"] = PAGE % "the new game"
    assert heading(page, site.url + "/game/index.html?job=ABC123") == "the new game"
    assert heading(page, site.url + "/game/index.html") == "the new game"
