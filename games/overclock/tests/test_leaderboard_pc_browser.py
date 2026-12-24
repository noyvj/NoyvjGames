"""The opt-in leaderboard and the Desktop boot in the real page. The backend is faked here; nothing reaches the live one."""

import json
from pathlib import Path

from browser_helpers import READY, open_game
from playwright.sync_api import sync_playwright

PLANS = json.loads((Path(__file__).parents[1] / "tools" / "plans.json").read_text(encoding="utf-8"))


def send(page, action, **more):
    return page.evaluate("r => window.OverclockApp.send(r)", dict(more, action=action))


def clear_sector(page, sector):
    """Play the stored quick plan through the page's own requests, using only what a player can do."""
    view = send(page, "start", sector=sector)
    for fight in PLANS[sector]["quick"]:
        view = send(page, "open")
        for slot, module in enumerate(fight["ring"]):
            have = view["hangar"]["ring"]
            if have[slot] == module:
                continue
            later = [i for i in range(slot + 1, len(have)) if have[i] == module]
            if later:
                view = send(page, "move", a=slot, b=later[0])
            else:
                if have.count(module) >= 2:
                    spare = max(i for i, m in enumerate(have) if m == module)
                    send(page, "set", slot=spare, module="shield" if have.count("shield") < 2 else "coolant")
                view = send(page, "set", slot=slot, module=module)
        view = send(page, "engage")
        for swaps, overclock in fight["moves"]:
            for i in swaps:
                send(page, "swap", slot=i)
            view = send(page, "fire", overclock=bool(overclock))
    return view


def fake_backend(page, calls):
    cors = {"access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*"}

    def answer(route, request):
        if request.method == "OPTIONS":
            return route.fulfill(status=204, headers=cors)
        calls.append((request.method, request.url.split(".dev")[1].split("?")[0], request.post_data_json if request.post_data else None))
        data = {"accepted": True} if request.method == "POST" else {"entries": [], "suppressed": True, "min_visible": 3}
        return route.fulfill(status=200, headers=cors, content_type="application/json", body=json.dumps(data))

    page.route("https://noyvjgames.fastapicloud.dev/**", answer)


def test_the_total_score_is_posted_only_after_the_box_is_ticked(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            calls = []
            fake_backend(page, calls)
            view = clear_sector(page, "s01")
            assert view["phase"] == "cleared", view["message"]
            total = view["map"]["total_score"]
            assert total > 0 and not [c for c in calls if c[0] == "POST"]
            page.evaluate("localStorage.setItem('hub_bearer_token', 'test-token')")
            page.click('[data-testid="overclock-chart"]')
            page.click("#leaderboard-mount summary")
            page.locator("#leaderboard-mount input[type=checkbox]").first.check()
            page.wait_for_timeout(500)
            posted = [c[2] for c in calls if c[0] == "POST"]
            assert len(posted) == 1, calls
            body = posted[0]
            assert body["game"] == "overclock" and body["board"] == "total_score" and body["score"] == total
            assert body["opt_in"] is True and body["windows"] == ["alltime"] and body["detail"].endswith("of 36 medals")
            assert page.page_errors == []
        finally:
            browser.close()


FITS = """() => {
  const out = [];
  for (const id of ['pc-topbar', 'pc-body', 'pc-stage', 'pc-side']) {
    const r = document.getElementById(id).getBoundingClientRect();
    if (r.right > innerWidth + 1 || r.bottom > innerHeight - 40) out.push(id + ' ' + Math.round(r.right) + ' ' + Math.round(r.bottom));
  }
  return out;
}"""


def test_the_desktop_boot_fits_opens_its_windows_and_plays_a_turn(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            for width, height in ((1440, 900), (1024, 700)):
                page.set_viewport_size({"width": width, "height": height})
                page.goto(base + "pc.html#play")
                page.wait_for_function(READY, timeout=90000)
                assert page.evaluate(FITS) == []
                for name in ("tree", "collection", "achievements", "settings"):
                    page.locator("#pc-topbar .pc-icon-button").nth(("tree", "collection", "achievements", "settings").index(name)).click()
                    assert page.is_visible("#%s-panel" % name)
                    page.keyboard.press("Escape")
                    assert not page.is_visible("#%s-panel" % name), name
                page.click('[data-sector="s01"]')
                page.click("#engage-button")
                assert page.evaluate(FITS) == []
                for selector in ("#fire-button", "#enemy-name", "#heat-num"):
                    box = page.locator(selector).bounding_box()
                    assert box and box["y"] + box["height"] <= height - 40, (selector, width, box)
                panel = page.locator("#ring-panel").bounding_box()
                for slot in page.locator("#ring .slot").all():          # the whole ring is in view without scrolling
                    box = slot.bounding_box()
                    assert box["y"] + box["height"] <= panel["y"] + panel["height"], (width, box, panel)
                before = page.inner_text("#enemy-num")
                page.click("#fire-button")
                assert page.inner_text("#enemy-num") != before
                page.click("#leave-button")
                page.get_by_role("button", name="Leave", exact=True).last.click()
            page.click("#pc-menu-button")
            page.click("#tutorial-restart-button")
            steps = page.evaluate("window.OVERCLOCK_PC_TUTORIAL_STEPS.length")
            for _ in range(steps - 1):
                page.keyboard.press("ArrowRight")
            assert page.page_errors == []
        finally:
            browser.close()
