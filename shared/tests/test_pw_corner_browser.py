"""TODO-NEXT section PW: corner.html, the page of totals and rewards."""

import json

from pw_support import QUIET, overflow

LEDGER = {"games": {
    "canopy": {"earned": ["a", "b", "c"], "total": 4, "actions": 1200, "levels": 2},
    "signal": {"earned": ["x", "y"], "total": 2, "actions": 30, "levels": 0},
}}
SEED = f"sessionStorage.getItem('s') || (localStorage.setItem('noyvj-ledger', '{json.dumps(LEDGER)}'), sessionStorage.setItem('s','1'))"


def open_corner(harness, init=(SEED,), size=(1280, 900)):
    h = harness(size=size, init_scripts=[QUIET] + list(init))
    h.goto("/corner.html")
    h.page.wait_for_selector("body[data-corner-ready]")
    return h


def test_lifetime_counter_adds_everything_up_and_can_be_cleared(harness):
    h = open_corner(harness)
    assert h.page.inner_text("#corner-total") == "1,237"
    assert "Canopy: 1,200 actions" in h.page.inner_text("#corner-counter")
    h.page.click("#corner-clear")
    assert h.page.inner_text("#corner-total") == "1,237"            # one press only arms it
    h.page.click("#corner-clear")
    h.page.wait_for_function("document.getElementById('corner-total').textContent === '0'")
    assert not h.errors


def test_the_corner_fits_a_phone(harness):
    h = open_corner(harness, size=(360, 740))
    assert overflow(h.page) <= 0 and not h.errors


def test_account_rank_comes_from_all_achievements(harness):
    h = open_corner(harness)
    assert h.page.inner_text("#corner-rank-title") == "Regular"                   # 5 achievements
    assert "15 more makes you Tinkerer" in h.page.inner_text("#corner-rank")
    assert not h.errors


def test_finishing_games_unlocks_pins_and_frames(harness):
    h = open_corner(harness)
    assert h.page.is_disabled("[data-frame-pick=double]")                  # canopy 75%, signal 100%: two half games
    assert h.page.is_enabled("[data-frame-pick=gold]")
    h.page.click("[data-frame-pick=gold]")
    h.page.click("[data-pin=signal]")
    assert h.page.evaluate("JSON.parse(localStorage.getItem('noyvj-extras:pw-pin')).gold") is True
    card = h.page.evaluate("(() => { const c = NoyvjPW.notice('t', {heading: 'Hi'}); return [c.dataset.frame, c.querySelector('.noyvj-pw-pin').textContent]; })()")
    assert card == ["gold", "S"]
    assert not h.errors


def test_the_host_is_off_until_chosen_and_keeps_to_the_numbers(harness):
    h = open_corner(harness)
    assert h.page.inner_text("#corner-host-line") == ""
    words = h.page.evaluate("NoyvjHost.BANDS.flatMap(b => b.lines).join(' ').toLowerCase()")
    for banned in ("kill", "die", "death", "sad", "lonely", "depress", "sleep", "therapy", "worthless", "alone"):
        assert not __import__("re").search(rf"\b{banned}\w*", words), banned
    h.page.check("#corner-host-on")
    assert h.page.inner_text("#corner-host-line")
    h.goto("/index.html")
    h.page.wait_for_selector("#pw-host-line")
    h.page.click("#pw-hub .pw-host .pw-quiet")
    assert h.page.query_selector("#pw-host-line") is None and not h.errors
