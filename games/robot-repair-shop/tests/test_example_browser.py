"""Example browser test: copy this file for a new browser test of Robot Repair Shop's page.

It opens the real page (the shared helper starts a server and waits for the Python engine), moves the first robot's cables into place with the
keyboard (pick up a cable, press the port's number) and checks the Test Rig says it is fixed and the page threw no script errors."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

import robots  # noqa: E402


def fix_first_robot_with_the_keyboard(page):
    cables, _parts = robots.ALL_ROBOTS[0].fix()
    for socket, port in enumerate(cables[0]):
        page.focus('.rr-jack[data-bay="0"][data-socket="%d"]' % socket)
        jack_port = page.get_attribute('.rr-jack[data-bay="0"][data-socket="%d"]' % socket, "aria-label")
        if "plugged into port %d." % (port + 1) in jack_port:
            continue
        page.keyboard.press("Enter")
        page.keyboard.press(str(port + 1))
    page.click("#test-button")


def test_repairing_the_first_robot_with_the_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.text_content("#bench-heading") == "Pip"
        page.click('[data-testid="robot-repair-shop-press-0"]')
        assert "Pip turns right" in page.inner_text("#last-lines")
        fix_first_robot_with_the_keyboard(page)
        page.wait_for_selector("#verdict-card", state="visible")
        assert "Pip is fixed!" in page.inner_text("#verdict-title")
        assert page.inner_text("#stat-fixed") == "1/%d" % len(robots.ALL_ROBOTS)
        assert page.page_errors == []
        browser.close()


def test_dragging_a_cable_onto_a_port_moves_it(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.drag_and_drop('.rr-jack[data-socket="0"]', '.rr-port[data-port="2"]')
        assert "plugged into port 3." in page.get_attribute('.rr-jack[data-socket="0"]', "aria-label")
        assert page.page_errors == []
        browser.close()
