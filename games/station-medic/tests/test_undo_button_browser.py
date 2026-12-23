"""FY-D2: the Undo button next to Restore (the same free single-step undo as the Z key), on the phone and the Desktop layout."""
import json

import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

import game  # noqa: E402
import progress  # noqa: E402


def _first_shift_with_a_scan():
    """(shift id, patient, scan) of some shift where a scan is open on a fresh start."""
    for sid in progress.ORDER:
        game.game.__init__()
        view = json.loads(game.handle(json.dumps({"action": "pick", "shift": sid})))
        for pt in view["patients"]:
            for a in pt["actions"]["scan"]:
                if a["ok"]:
                    return sid, pt["i"], a["t"]
    raise AssertionError("no shift offers a scan")


def test_undo_button_is_a_labelled_44px_button_beside_restore_on_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        btn = page.locator("#undo-button")
        assert btn.get_attribute("type") == "button" and btn.inner_text().strip() == "Undo last action"
        box = btn.bounding_box()
        assert box["height"] >= 44 and box["width"] >= 44
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        order = page.evaluate("[...document.querySelectorAll('.shift-buttons button')].map(b => b.id)")
        assert order == ["undo-button", "restore-button"]
        assert page.page_errors == []
        browser.close()


def test_undo_button_takes_back_one_action_and_says_so_when_there_is_none(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#undo-button")
        assert "Nothing to step back" in page.inner_text("#action-line")
        page.wait_for_selector("[data-testid='station-medic-treat-0']", state="visible")
        page.click("[data-testid='station-medic-treat-0']")
        page.wait_for_selector("#result-card", state="visible")
        page.click("#undo-button")  # the shift is finished: refused, nothing changes
        assert "finished" in page.inner_text("#action-line")
        sid, pt, scan = _first_shift_with_a_scan()
        page.click("#shifts-toggle-button")
        page.click(f"[data-testid='station-medic-shift-{sid}']")
        page.click(f"[data-testid='station-medic-patient-{pt}']")
        page.wait_for_selector(f"[data-testid='station-medic-scan-{scan}']", state="visible")
        before = page.inner_text("#log-panel")
        page.click(f"[data-testid='station-medic-scan-{scan}']")
        assert page.inner_text("#log-panel") != before
        page.click("#undo-button")
        assert "Stepped back one action" in page.inner_text("#action-line")
        assert page.inner_text("#log-panel") == before
        # the keyboard path is unchanged and focus can reach the button
        page.focus("#undo-button")
        assert page.evaluate("document.activeElement.id") == "undo-button"
        assert page.page_errors == []
        browser.close()
