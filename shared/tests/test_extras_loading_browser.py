"""R4-XG-13: a tip and the last thing you did, while a game loads."""

import json

from conftest import ROOT
from extras_support import open_demo, open_tools

NOTE = "localStorage.setItem('resume-note:demo', JSON.stringify({t: 1, text: 'Day 4, two seedlings'}))"


def test_the_card_shows_while_loading_never_takes_a_tap_and_goes_when_ready(chromium):
    harness = open_demo(chromium, init_scripts=[NOTE], size=(360, 740))
    page = harness.page
    page.wait_for_selector("#noyvj-loading-tip")
    text = page.text_content("#noyvj-loading-tip")
    assert "Tip:" in text and "Last time: Day 4, two seedlings" in text
    assert page.eval_on_selector("#noyvj-loading-tip", "n => getComputedStyle(n).pointerEvents") == "none"
    page.evaluate("window.CHANGELOG_JSON = '[]'")
    page.wait_for_selector("#noyvj-loading-tip", state="detached")
    assert not harness.errors
    harness.close()


def test_on_the_opening_screen_it_sits_under_the_buttons(chromium):
    body = '<div id="opening-screen" style="position:fixed;inset:0;z-index:9000"><div class="opening-card">' \
           '<button type="button">Continue</button></div></div>'
    harness = open_demo(chromium, body=body)
    page = harness.page
    page.wait_for_selector("#opening-screen .opening-card > #noyvj-loading-tip")
    page.evaluate("document.getElementById('opening-screen').remove()")
    page.wait_for_selector("body > #noyvj-loading-tip")
    harness.close()


def test_off_means_no_card(chromium):
    harness = open_demo(chromium)
    page = harness.page
    open_tools(harness)
    page.click("#noyvj-toggle-loading")
    page.reload()
    page.wait_for_selector("#noyvj-tools-button")
    page.wait_for_timeout(500)
    assert page.query_selector("#noyvj-loading-tip") is None
    harness.close()


def test_every_tip_belongs_to_a_game_and_is_short():
    data = json.loads((ROOT / "shared" / "loading-tips.json").read_text(encoding="utf-8"))
    for slug, tips in data.items():
        if slug.startswith("_"):
            continue
        assert slug == "*" or (ROOT / "games" / slug).is_dir(), slug
        assert tips and all(0 < len(tip) <= 110 for tip in tips), slug
