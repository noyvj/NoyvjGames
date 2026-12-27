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


STORED = """async () => { const names = (await caches.keys()).filter((n) => n.startsWith("site-cache-v"));
  const out = [];
  for (const n of names) for (const r of await (await caches.open(n)).keys()) out.push(new URL(r.url).pathname + new URL(r.url).search);
  return out.sort(); }"""


def fetched(page, url):
    """The status of a fetch through the worker, after the worker has had time to store what it got."""
    status = page.evaluate("(u) => fetch(u).then((r) => r.text().then(() => r.status))", url)
    page.wait_for_timeout(200)
    return status


def test_query_spellings_of_one_file_are_stored_once_and_the_newest_is_served_offline(visit):
    site, page = visit
    for n in range(5):
        site.files["/data.txt"] = "version %d" % n
        assert fetched(page, "/data.txt?v=%d" % n) == 200
    assert [p for p in page.evaluate(STORED) if "data.txt" in p] == ["/data.txt"]
    site.stop()
    assert page.evaluate("() => fetch('/data.txt?v=99').then((r) => r.text())") == "version 4"


def test_a_file_the_site_no_longer_has_is_dropped_from_the_offline_copy(visit):
    site, page = visit
    del site.files["/game/index.html"]
    assert fetched(page, "/game/index.html") == 404
    assert "/game/index.html" not in page.evaluate(STORED)


def test_an_update_keeps_what_was_stored_along_the_way_in_one_copy_per_file(visit):
    site, page = visit
    site.files["/extra.txt"] = "downloaded earlier"
    page.evaluate("""async () => {
      const cache = await caches.open((await caches.keys()).find((n) => n.startsWith("site-cache-v")));
      for (const v of [1, 2]) await cache.put("/extra.txt?v=" + v, new Response("copy " + v));   // as an older worker stored them
      await cache.put("/kept.txt", new Response("kept"));
    }""")
    site.files["/sw.js"] = re.sub(r"SW_VERSION = (\d+)", lambda m: "SW_VERSION = %d" % (int(m[1]) + 1), site.files["/sw.js"])
    page.evaluate("""() => new Promise((done) => {
      navigator.serviceWorker.getRegistration().then((registration) => {
        registration.addEventListener("updatefound", () => {
          const next = registration.installing;
          next.addEventListener("statechange", () => { if (next.state === "activated") done(); });
        });
        registration.update();
      });
    })""")
    stored = page.evaluate(STORED)
    assert "/kept.txt" in stored and stored.count("/extra.txt") == 1 and not [p for p in stored if "?" in p]
    site.stop()
    assert page.evaluate("() => fetch('/extra.txt').then((r) => r.text())") == "copy 2"
