"""The real page in headless Chromium: saves are read and never written, the camera and rooms work by keyboard, a card
link visits, and nothing scrolls sideways at 320px. The backend is blocked (or faked) in every test."""

import json

from playwright.sync_api import sync_playwright

from browser_helpers import open_game

SEED = {"hull-repair:state": {"achievements_earned": ["first_spark", "ten_lit"]},
        "pattern-match:state": {"achievements_earned": ["chapter_clear"], "best": {"c1t1": "x"}}}


def seeded(p, base, width=1280, height=800, extra=None, token=None, routes=None):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", routes or (lambda route: route.abort()))
    items = {k: json.dumps(v) for k, v in SEED.items()}
    items.update(extra or {})
    if token:
        items["hub_bearer_token"] = token
    ctx.add_init_script("(items => { if (!sessionStorage.getItem('seeded')) { sessionStorage.setItem('seeded','1');"
                        " for (const k in items) localStorage.setItem(k, items[k]); } })(%s)" % json.dumps(items))
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function("() => document.querySelector('#engine-status').textContent === ''", timeout=90000)
    page.wait_for_function("() => /This browser/.test(document.querySelector('#scan-status').textContent)")
    return browser, page


def test_local_saves_light_rooms_and_are_never_written(base):
    with sync_playwright() as p:
        browser, page = seeded(p, base)
        assert page.inner_text("#stat-lit") == "2/60"
        for key, value in SEED.items():
            assert json.loads(page.evaluate("k => localStorage.getItem(k)", key)) == value
        page.click("#ring-row [data-ring='3']")
        page.click("#room-row [data-room='r34']")
        assert page.inner_text("#room-title") == "Patch Deck" and "Lit" in page.inner_text("#room-state")
        assert page.get_attribute("#room-link", "href") == "../hull-repair/"
        # the lights are remembered even when the game's save goes away
        page.evaluate("localStorage.removeItem('hull-repair:state')")
        page.reload()
        page.wait_for_function("() => /This browser/.test(document.querySelector('#scan-status').textContent)", timeout=90000)
        assert page.inner_text("#stat-lit") == "2/60" and not page.page_errors
        browser.close()


def test_keyboard_play_hints_and_visits(base):
    with sync_playwright() as p:
        browser, page = seeded(p, base)
        page.focus("#station-panel")
        page.keyboard.press("]")
        assert page.inner_text("#room-title") == "Drill Bay"
        page.keyboard.press("ArrowRight")
        assert page.inner_text("#room-title") == "Counting Room"
        page.keyboard.press("h")
        assert "Nudge: A light waits in Trade Empire" in page.inner_text("#hint-nudge")
        page.keyboard.press("0")
        assert page.get_attribute("#ring-row [data-ring='all']", "aria-pressed") == "true"
        page.click("#visit-toggle-button")
        page.click("[data-crew='kettle']")
        assert "Amber Kettle" in page.text_content("#visit-title") and page.is_hidden("#hint-box")
        page.click("#wave-button")
        assert page.inner_text("#guests-toggle-button") == "Guest shelf (1)"
        page.click("#leave-button")
        assert page.is_hidden("#visit-banner") and page.is_visible("#hint-box")
        page.click("#card-toggle-button")
        page.select_option("#name-adjective", "3")
        page.click("#card-button")
        link = page.input_value("#card-link")
        assert "index.html#card=KSTN-SILVER.HERON-" in link and not page.page_errors

        # A friend opens the link in a clean browser: read-only, the two lit rooms and nothing else.
        other = browser.new_context(service_workers="block")
        other.route("**/*fastapicloud*/**", lambda route: route.abort())
        friend = other.new_page()
        errors = []
        friend.on("pageerror", lambda e: errors.append(str(e)))
        friend.goto(link)
        friend.wait_for_function("() => !document.querySelector('#visit-banner').hidden", timeout=90000)
        assert "Silver Heron" in friend.text_content("#visit-title") and "2 of 60" in friend.inner_text("#visit-note")
        assert friend.evaluate("location.hash") == "#play"
        friend.click("#wave-button")
        wave = friend.input_value("#reply-link")
        assert "#wave=KSWV-QUIET.HERON-01-" in wave and not errors
        page.goto(wave)
        page.wait_for_function("() => document.querySelector('#guests-toggle-button').textContent === 'Guest shelf (2)'", timeout=30000)
        browser.close()


def test_account_saves_and_save_codes_are_read_with_get_only(base):
    seen = []

    def backend(route):
        request = route.request
        seen.append((request.method, request.url.split("fastapicloud.dev")[1]))
        body = None
        if request.url.endswith("/users/me/saves"):
            body = [{"game_id": "canopy", "save_data": {"achievements_earned": ["first_clear"]}}]
        elif "/saves/ABCD1234" in request.url:
            body = {"game_id": "sol", "save_data": {"achievements_earned": ["automated"]}}
        if body is None:
            route.fulfill(status=404, body="{}")
        else:
            route.fulfill(status=200, content_type="application/json", body=json.dumps(body),
                          headers={"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"})

    with sync_playwright() as p:
        browser, page = seeded(p, base, extra={"savecode:sol": "ABCD1234"}, token="test-token", routes=backend)
        page.wait_for_function("() => document.querySelector('#stat-lit').textContent === '4/60'", timeout=30000)
        assert "account saves were read" in page.inner_text("#scan-status")
        mine = [m for m in seen if m[1] in ("/users/me/saves", "/saves/ABCD1234")]
        assert mine and all(method in ("GET", "OPTIONS") for method, _ in mine)
        browser.close()


def test_320px_has_no_sideways_scroll_and_big_targets(base):
    with sync_playwright() as p:
        browser, page = seeded(p, base, width=320, height=640)
        for button in ("card", "visit", "guests", "achievements", "settings", "info-page", "changelog"):
            page.click("#%s-toggle-button" % button)
        page.click("#card-button")
        page.click("[data-crew='moth']")
        page.click("#wave-button")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        page.click("#leave-button")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        small = page.evaluate("[...document.querySelectorAll('#room-row button, #ring-row button')]"
                              ".filter(b => b.getBoundingClientRect().height < 40).length")
        assert small == 0 and not page.page_errors
        browser.close()


def test_the_opening_screen_tutorial_and_new_game_keep_the_memory(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("localStorage.setItem('shared-station:state', JSON.stringify({lit: ['r02']}))")
        page.goto(base + "index.html")
        page.wait_for_function("() => document.querySelector('#engine-status').textContent === ''", timeout=90000)
        page.get_by_role("button", name="New Game").click()
        page.wait_for_selector("text=Start empty", timeout=90000)
        page.get_by_role("button", name="Cancel").click()
        assert page.inner_text("#stat-lit") == "1/60" and not page.page_errors
        browser.close()
