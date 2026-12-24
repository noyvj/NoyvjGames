"""Z-3f and Z-16 in a real browser (skipped without Playwright or Pyodide's CDN). The backend is a stand-in built into the
test: nothing is ever sent to the live one. The site median is fetched only when its box is ticked and draws a dotted
line; the Shared forest panel asks nothing until opened, starts a forest, queues one turn and shows it waiting."""
import json

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY, base  # noqa: E402, F401

TRACE = {"v": 1, "turns": 60, "values": list(range(1, 61)), "label": "site median"}
CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "authorization,content-type",
        "access-control-allow-methods": "GET,POST,DELETE"}


class FakeApi:
    def __init__(self):
        self.calls, self.worlds = [], []

    def world(self):
        plots = [{"name": "ABCDE"[i % 5] + str(i // 5 + 1), "state": "forest", "age": 0, "clears": 0, "days": 0, "worth": 1}
                 for i in range(25)]
        return {"id": "w1", "code": "ABCD-EFGH-JKLM", "day": "2026-12-24", "merged_today": False, "your_turn": None,
                "partner_joined": False, "partner_played": False, "income": 0, "standing": 25, "plots": plots, "log": []}

    def __call__(self, route):
        req = route.request
        path = req.url.split("fastapicloud.dev")[-1]
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers=CORS)
        if path == "/stats/games/canopy/ghost":
            body = {"suppressed": False, "min_bucket": 3, "count": 4, "trace": TRACE}
        elif path == "/users/me/coop" and req.method == "GET":
            body = {"worlds": self.worlds, "max_worlds": 3}
        elif path == "/users/me/coop" and req.method == "POST":
            self.worlds = [self.world()]
            body = self.worlds[0]
        elif path == "/users/me/coop/w1/turn":
            sent = json.loads(req.post_data)
            self.worlds[0]["your_turn"] = {"action": sent["action"], "plot": sent["plot"], "plot_name": "B1"}
            body = self.worlds[0]
        else:
            return route.abort()
        self.calls.append((req.method, path))
        route.fulfill(status=200, headers=CORS, content_type="application/json", body=json.dumps(body))


def press(page, selector):
    page.locator(selector).first.evaluate("e => { e.scrollIntoView({block: 'center'}); e.click(); }")


@pytest.mark.parametrize("page_name,width,height", [("index.html", 1440, 900), ("index.html", 320, 700), ("pc.html", 1440, 900)])
def test_the_site_median_and_the_shared_forest(base, page_name, width, height):  # noqa: F811
    api = FakeApi()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", api)
        ctx.add_init_script("localStorage.setItem('hub_bearer_token', 'test-token')")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + page_name + "#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function("!!window.pyodide.globals.get('set_site_median')", timeout=30000)
        press(page, "#session-summary-toggle-button")
        assert not [c for c in api.calls if "ghost" in c[1] or "coop" in c[1]]

        press(page, "#site-median-toggle")
        page.wait_for_function("document.querySelector('#site-median-status').textContent.startsWith('Site median from 4')")
        page.wait_for_function("!!document.querySelector('[data-testid=median-line]')", timeout=10000)

        page.evaluate("document.getElementById('coop-details').open = true")
        page.wait_for_selector("#coop-body .coop-join button", state="attached")
        press(page, "#coop-body .coop-join button")
        page.wait_for_selector("#coop-body .coop-plot", state="attached")
        assert page.locator("#coop-body .coop-plot").count() == 25
        assert page.locator("#coop-send").is_disabled()
        press(page, "#coop-body .coop-plot >> nth=1")
        press(page, "#coop-send")
        page.wait_for_function("document.querySelector('.coop-turn-status').textContent.startsWith('Waiting: tend B1')")
        assert page.evaluate("(() => { const g = document.querySelector('.coop-grid');"
                             " return g.scrollWidth <= g.clientWidth + 1; })()")
        assert errors == []
        browser.close()
