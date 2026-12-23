"""Z-14 in the real page: the recorder keeps only accepted requests, the Replay panel plays a finished run read-only
(Play, Pause, Step, speed, scrubber, keyboard), a pasted code works, hostile text is refused, and nothing a replay does
reaches the player's save. Also the phone layout."""
import json

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

SCHEMA = {"game": "signal", "actions": ["ping", "mark", "clear_marks", "commit", "give_up"],
          "args": {"ping": ["r", "c"], "mark": ["r", "c"]}, "max_inputs": 120, "max_arg": 63}
STATE = "signal:state"
LAST = "signal:last-run"


def ready(page):
    page.wait_for_function("window.SignalPage.engineReady")


def play_a_run(page):
    """Three accepted pings (one repeat is refused), one marker, then give up: a finished run."""
    page.evaluate("window.SignalApp.act({action: 'practice', mode: 'easy'})")
    page.wait_for_function("window.SignalApp.getView().session.type === 'practice'")
    for rc in ((4, 4), (2, 6), (4, 4), (6, 2)):
        page.click("#board .cell[data-r='%d'][data-c='%d']" % rc)
    page.evaluate("window.SignalApp.act({action: 'mark', r: 3, c: 3})")
    page.evaluate("window.SignalApp.act({action: 'give_up'})")
    page.wait_for_function("window.SignalApp.getView().status === 'lost'")


def test_recorder_keeps_only_accepted_requests_and_the_last_run_slot(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        ready(page)
        play_a_run(page)
        slot = json.loads(page.evaluate("localStorage.getItem('%s')" % LAST))
        assert slot["game"] == "signal" and slot["seed"].startswith("P-") and slot["mode"] == "easy"
        assert [i["action"] for i in slot["inputs"]] == ["ping", "ping", "ping", "mark", "give_up"]      # the repeated ping was refused
        assert slot["result"]["won"] is False and slot["result"]["score"] == 3
        assert LAST not in json.loads(page.evaluate("localStorage.getItem('%s')" % STATE)).values()
        assert "replay" not in page.evaluate("localStorage.getItem('%s')" % STATE).lower()
        assert page.is_visible("#replay-watch-button")
        assert page.page_errors == []
        browser.close()


def test_watching_a_replay_is_read_only_and_steppable(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        ready(page)
        play_a_run(page)
        state_before = page.evaluate("localStorage.getItem('%s')" % STATE)
        live_pinged = page.locator("#board .cell.pinged").count()
        page.evaluate("document.documentElement.setAttribute('data-reduced-motion', 'true')")
        page.click("#replay-watch-button")
        page.wait_for_selector("#replay-stage", state="visible")
        page.wait_for_function("document.querySelectorAll('#replay-board .cell').length === 81")
        assert "Reduced motion" in page.inner_text("#replay-status")
        assert page.input_value("#replay-scrub") == "0" and page.get_attribute("#replay-scrub", "max") == "5"
        assert page.locator("#replay-board .cell.pinged").count() == 0
        assert page.locator("#replay-board .cell:not([disabled])").count() == 0       # every tile is read-only
        page.click("#replay-next-button")
        assert page.locator("#replay-board .cell.pinged").count() == 1
        assert "Step 1 of 5" in page.inner_text("#replay-step-text")
        assert page.locator("#replay-board .cell.replay-last").count() == 1
        page.click("#replay-next-button")
        page.click("#replay-next-button")
        assert page.locator("#replay-board .cell.pinged").count() == 3
        page.click("#replay-prev-button")
        assert page.locator("#replay-board .cell.pinged").count() == 2
        page.fill("#replay-scrub", "5")
        page.wait_for_function("document.querySelector('#replay-step-text').innerText.includes('Lost the signal')")
        assert page.locator("#replay-board .cell.truth-miss, #replay-board .cell.truth-hit").count() >= 1
        assert page.is_disabled("#replay-next-button")
        # speed is a viewer control
        page.click("#replay-speed-4")
        assert page.get_attribute("#replay-speed-4", "aria-pressed") == "true" and page.get_attribute("#replay-speed-1", "aria-pressed") == "false"
        # the live board and the save are untouched
        assert page.locator("#board .cell.pinged").count() == live_pinged
        assert page.evaluate("localStorage.getItem('%s')" % STATE) == state_before
        assert page.page_errors == []
        browser.close()


def test_play_pause_keyboard_and_close_stop_the_timer(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        ready(page)
        play_a_run(page)
        page.click("#replay-watch-button")                      # motion is allowed here: it starts playing at 1x
        page.wait_for_selector("#replay-stage", state="visible")
        page.click("#replay-speed-8")
        page.wait_for_function("document.querySelector('#replay-step-text').innerText.includes('Lost the signal')", timeout=8000)
        assert page.inner_text("#replay-play-button").endswith("Play again")
        page.focus("#replay-stage")
        page.keyboard.press("Space")                            # restarts from the beginning and plays
        assert page.inner_text("#replay-play-button").endswith("Pause")
        page.keyboard.press("Space")
        assert page.inner_text("#replay-play-button").endswith("Play")
        at = page.input_value("#replay-scrub")
        page.keyboard.press("ArrowRight")
        assert int(page.input_value("#replay-scrub")) == min(5, int(at) + 1)
        page.keyboard.press("ArrowLeft")
        assert page.input_value("#replay-scrub") == at
        page.keyboard.press("Space")
        page.click("#replay-toggle-button")                     # closing the panel pauses and clears the timer
        assert page.is_hidden("#replay-panel")
        page.wait_for_timeout(300)
        idx = page.input_value("#replay-scrub")
        page.wait_for_timeout(700)
        assert page.input_value("#replay-scrub") == idx
        assert page.page_errors == []
        browser.close()


def test_a_pasted_code_plays_after_a_reload_and_hostile_text_is_refused(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        ready(page)
        play_a_run(page)
        page.click("#replay-toggle-button")
        page.click("#replay-make-button")
        code = page.input_value("#replay-code")
        assert code.startswith("REPLAY-SIGNAL-") and len(code) < 200
        page.reload()
        ready(page)
        page.evaluate("document.documentElement.setAttribute('data-reduced-motion', 'true')")
        page.click("#replay-toggle-button")
        for junk in ("", "hello", code[:-2] + "00", "REPLAY-TIDE-ABCDE-FGHJ", "<script>alert(1)</script>"):
            page.fill("#replay-code", junk)
            page.click("#replay-load-button")
            assert page.is_hidden("#replay-stage")
            assert page.inner_text("#replay-status").strip() != ""
        page.fill("#replay-code", code.lower().replace("-", " "))
        page.click("#replay-load-button")
        page.wait_for_selector("#replay-stage", state="visible")
        page.fill("#replay-scrub", "4")
        page.wait_for_function("document.querySelectorAll('#replay-board .cell.pinged').length === 3")
        assert "Practice" in page.inner_text("#replay-title") and "read-only" in page.inner_text("#replay-title")
        # a code for a future day is refused by the engine, not shown
        future = page.evaluate("""(schema) => NoyvjReplay.encode({v: 1, game: 'signal', seed: '2999-01-01', mode: 'easy',
            inputs: [{action: 'give_up'}], result: null}, schema)""", SCHEMA)
        page.fill("#replay-code", future)
        page.click("#replay-load-button")
        page.wait_for_function("document.querySelector('#replay-status').innerText.includes('not been broadcast')")
        assert page.page_errors == []
        browser.close()


@pytest.mark.parametrize("size", [(1440, 900), (360, 740)])
def test_panel_layout_and_targets(base, size):
    with sync_playwright() as p:
        browser, page = open_game(p, base, size[0], size[1])
        ready(page)
        play_a_run(page)
        # Signal's page already scrolls 9px sideways at 360px (the Credits link sits beside #game in a flex row: not part
        # of Z-14), so the check is that opening the panel does not make it any wider.
        baseline = page.evaluate("document.documentElement.scrollWidth")
        page.evaluate("document.documentElement.setAttribute('data-reduced-motion', 'true')")
        page.click("#replay-toggle-button")
        page.click("#replay-watch-button")
        page.wait_for_selector("#replay-stage", state="visible")
        assert page.evaluate("document.documentElement.scrollWidth") <= max(baseline, size[0])
        assert page.evaluate("document.querySelector('#replay-panel').getBoundingClientRect().right") <= size[0]
        if size[0] < 600:
            for sel in ("#replay-play-button", "#replay-next-button", "#replay-prev-button", "#replay-speed-1", "#replay-load-button", "#replay-scrub"):
                assert page.locator(sel).bounding_box()["height"] >= 43.5, sel
        page.evaluate("document.documentElement.setAttribute('data-theme', 'light')")
        assert page.evaluate("getComputedStyle(document.querySelector('#replay-board .cell:not(.pinged)')).color") != "rgb(0, 0, 0, 0)"
        assert page.page_errors == []
        browser.close()


def test_desktop_boot_shows_the_replay_in_its_own_window_not_the_stage(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        page.page_errors = []
        page.on("pageerror", lambda error: page.page_errors.append(str(error)))
        page.goto(base + "pc.html#play")
        ready(page)
        play_a_run(page)
        page.evaluate("document.documentElement.setAttribute('data-reduced-motion', 'true')")
        page.click("#replay-watch-button")
        page.wait_for_selector("#replay-stage", state="visible")
        assert page.is_visible(".pc-window-frame:has(#replay-panel)")
        assert page.locator("#pc-stage #replay-board").count() == 0          # the shell must not adopt it as the stage board
        assert page.locator("#pc-stage #board").count() == 1
        assert page.locator("#replay-board .cell").count() == 81
        box = page.locator("#replay-scrub").bounding_box()
        assert box["y"] + box["height"] <= 900                                # the whole player fits the window
        page.click("#replay-next-button")
        assert page.locator("#replay-board .cell.pinged").count() == 1
        page.keyboard.press("Escape")
        assert page.is_hidden("#replay-panel")
        assert page.page_errors == []
        browser.close()
