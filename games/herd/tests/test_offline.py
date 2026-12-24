"""F-12 offline-first: the service worker must be able to install, and Herd's offline pieces are wired."""

import collections
import re
from pathlib import Path

from .pagefiles import page_text

ROOT = Path(__file__).resolve().parents[3]
SW = (ROOT / "sw.js").read_text(encoding="utf-8")


def _precache():
    block = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\];", SW, re.S).group(1)
    body = "\n".join(line for line in block.splitlines() if not line.lstrip().startswith("//"))
    return [url[2:] if url.startswith("./") and url != "./" else url for url in re.findall(r'"([^"]+)"', body)]


def test_the_precache_list_has_no_duplicates_and_no_missing_files():
    # Cache.addAll rejects the whole install on one duplicate or one 404: no offline support for anybody.
    urls = _precache()
    assert [u for u, n in collections.Counter(urls).items() if n > 1] == []
    assert [u for u in urls if u != "./" and not (ROOT / u).is_file()] == []


def test_herd_loads_the_offline_helpers_on_both_pages_and_the_worker_keeps_them():
    urls = _precache()
    for name in ("shared/offline-status.js", "games/herd/week.js", "games/herd/herd_week.py"):
        assert name in urls
    for page in ("index.html", "pc.html"):
        html = page_text(page)
        assert html.index('src="../../shared/offline-status.js"') < html.index('src="week.js"')
        assert 'id="ranch-week"' in html
    assert '"warm-cache"' in SW


def test_the_queue_drops_what_must_not_be_sent_and_keeps_what_can_be_retried(base):
    from playwright.sync_api import sync_playwright

    sent, status = [], {"code": 500}

    def api(route):
        headers = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"}
        if route.request.method == "POST":
            sent.append(route.request.post_data_json["n"])
        route.fulfill(status=status["code"], headers=headers, body="{}")

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(service_workers="block")
        context.route("**/*fastapicloud*/**", api)  # never the real backend
        page = context.new_page()
        page.goto(base + "../../manifest.json")
        page.evaluate("window.token = 'one'; window.hubAuthHeaders = () => ({ Authorization: 'Bearer ' + window.token })")
        page.add_script_tag(url=base + "../../shared/offline-status.js")
        send = "item => NoyvjOffline.send(Object.assign({ path: '/scores' }, item))"
        # The server is unwell: everything is kept, and a newer item with the same key replaces the older.
        assert page.evaluate(send, {"body": {"n": 1}, "key": "k"}) == "queued"
        assert page.evaluate(send, {"body": {"n": 2}, "key": "k"}) == "queued"
        assert page.evaluate("NoyvjOffline.pending()") == 1
        page.evaluate("localStorage.setItem('in', 'true')")
        page.evaluate(send, {"body": {"n": 3}, "optKey": "in"})
        page.evaluate(send, {"body": {"n": 4}, "notAfter": 1})
        page.evaluate(send, {"body": {"n": 5}, "auth": True})
        assert page.evaluate("JSON.stringify(localStorage.getItem('noyvj-offline-queue-v1')).includes('Bearer')") is False
        # Left the board, the week is over, another account signed in: none of those is sent.
        page.evaluate("localStorage.removeItem('in'); window.token = 'two'")
        del sent[:]
        status["code"] = 200
        page.evaluate("NoyvjOffline.flush()")
        page.wait_for_function("NoyvjOffline.pending() === 0")
        assert sent == [2]
        status["code"] = 422  # refused for good: not queued
        assert page.evaluate(send, {"body": {"n": 6}}) == "failed"
        assert page.evaluate("NoyvjOffline.pending()") == 0
        assert page.evaluate("NoyvjOffline.send({ path: '/auth/login', body: {} })") == "failed"
        browser.close()
