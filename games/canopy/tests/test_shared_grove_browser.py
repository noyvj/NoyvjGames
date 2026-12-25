"""R4-PC-13 in a real browser against a stand-in backend (nothing is sent to the live one): the shared grove asks
nothing until opened, an invite link fills the code without joining, a move and a help are sent with words from the
fixed lists, and the grid fits a narrow phone."""
import json

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import READY, base  # noqa: E402, F401

CORS = {"access-control-allow-origin": "*", "access-control-allow-headers": "authorization,content-type",
        "access-control-allow-methods": "GET,POST,DELETE"}


class FakeApi:
    def __init__(self):
        self.calls, self.sent, self.groves = [], [], []

    def grove(self):
        plots = [{"name": "ABCD"[i % 4] + str(i // 4 + 1), "growth": 1 if i in (0, 3) else 0, "nest": False,
                  "yours": i % 4 > 1} for i in range(16)]
        return {"id": "g1", "code": None, "seat": 2, "partner_joined": True, "acts_left": 3, "helps_left": 1, "grown": 0,
                "helps_sent": 0, "helps_received": 0, "plots": plots, "log": []}

    def __call__(self, route):
        req = route.request
        path = req.url.split("fastapicloud.dev")[-1]
        if req.method == "OPTIONS":
            return route.fulfill(status=204, headers=CORS)
        if path == "/users/me/grove" and req.method == "GET":
            body = {"groves": self.groves, "max_groves": 3}
        elif path == "/users/me/grove/join":
            self.sent.append(json.loads(req.post_data))
            self.groves = [self.grove()]
            body = self.groves[0]
        elif path in ("/users/me/grove/g1/act", "/users/me/grove/g1/help"):
            self.sent.append(json.loads(req.post_data))
            body = self.groves[0]
        else:
            return route.abort()
        self.calls.append((req.method, path))
        route.fulfill(status=200, headers=CORS, content_type="application/json", body=json.dumps(body))


def press(page, selector):
    page.locator(selector).first.evaluate("e => { e.scrollIntoView({block: 'center'}); e.click(); }")


@pytest.mark.parametrize("page_name,width,height", [("index.html", 320, 700), ("index.html", 1280, 800), ("pc.html", 1280, 800)])
def test_an_invite_link_joins_only_on_press_and_both_kinds_of_move(base, page_name, width, height):  # noqa: F811
    api = FakeApi()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", api)
        ctx.add_init_script("localStorage.setItem('hub_bearer_token', 'test-token')")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + page_name + "#grove=ABCD-EFGH-JKLM")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function("document.querySelector('#shared-grove-code-input')"
                               " && document.querySelector('#shared-grove-code-input').value === 'ABCD-EFGH-JKLM'",
                               timeout=30000)
        assert page.locator("#session-summary-panel:not([hidden])").count() == 1
        assert not [c for c in api.calls if c[0] == "POST"]
        press(page, "#shared-grove-join")
        page.wait_for_selector("#shared-grove-body .shared-grove-cell", state="attached")
        assert api.sent[-1] == {"code": "ABCD-EFGH-JKLM", "opt_in": True}
        press(page, ".shared-grove-cell[data-plot='2']")
        press(page, "[data-move=plant]")
        page.wait_for_function("document.querySelector('#shared-grove-message').textContent === 'You planted C1.'")
        assert api.sent[-1] == {"action": "plant", "plot": 2}
        press(page, ".shared-grove-cell[data-plot='0']")
        press(page, "[data-move=water]")
        page.wait_for_function("document.querySelector('#shared-grove-message').textContent === 'You watered A1.'")
        assert api.sent[-1] == {"kind": "water", "plot": 0}
        assert page.evaluate("(() => { const g = document.querySelector('.shared-grove-grid');"
                             " return g.scrollWidth <= g.clientWidth + 1"
                             " && document.documentElement.scrollWidth <= window.innerWidth + 1; })()")
        assert errors == []
        browser.close()


def test_signed_out_the_panel_sends_nothing(base):  # noqa: F811
    api = FakeApi()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(service_workers="block")
        ctx.route("**/*fastapicloud*/**", api)
        page = ctx.new_page()
        page.goto(base + "index.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.evaluate("document.getElementById('shared-grove-details').open = true")
        page.wait_for_function("document.querySelector('#shared-grove-message').textContent.startsWith('Sign in')")
        assert not [c for c in api.calls if "grove" in c[1]]
        browser.close()
