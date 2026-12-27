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


KIND = {"settings": {"accept_notes": True, "play_together": True}, "notes": [{"note": "proud", "date": "2026-12-27"}],
        "badges": [{"game": "signal", "date": "2026-12-27"}], "friends": [{"username": "mara", "sent_today": False}]}


def test_friends_notes_and_badges_show_on_the_corner_and_the_hub(harness):
    h = harness(init_scripts=[QUIET, "localStorage.setItem('hub_bearer_token','t')"])
    h.api_responses[("GET", "/users/me/kind")] = (200, KIND)
    h.api_responses[("POST", "/users/me/kind/notes")] = (200, {"sent": True})
    h.goto("/corner.html")
    h.page.wait_for_selector("#corner-notes")
    assert "A friend says: Nice work out there." in h.page.inner_text("#corner-notes")
    assert "Signal" in h.page.inner_text("#corner-together")
    h.page.select_option("[data-friend=mara] select", "no_rush")
    h.page.click("[data-friend=mara] button")
    h.page.wait_for_function("document.getElementById('corner-kind-status').textContent === 'Sent to mara.'")
    sent = [c for c in h.api_calls if c[0] == "POST" and c[1] == "/users/me/kind/notes"][0]
    assert json.loads(sent[2]) == {"username": "mara", "note": "no_rush"}
    h.goto("/index.html")
    h.page.wait_for_selector(".pw-notes")
    assert "A friend says: Nice work out there." in h.page.inner_text(".pw-notes")
    assert not h.errors


def test_nothing_is_asked_about_friends_when_signed_out(harness):
    h = open_corner(harness)
    assert "Sign in and add friends" in h.page.inner_text("#corner-friends")
    h.goto("/index.html")
    h.page.wait_for_selector("#pw-hub")
    assert not [c for c in h.api_calls if c[1].startswith("/users/me/kind")]


def test_the_phrases_match_the_server(harness):
    import sys
    from pathlib import Path
    code = (Path(__file__).resolve().parents[2] / "app" / "kindness.py").read_text()
    server = __import__("re").search(r"NOTES = \(([^)]*)\)", code).group(1)
    h = open_corner(harness)
    assert h.page.evaluate("Object.keys(NoyvjPW.KIND_NOTES)") == __import__("re").findall(r'"(\w+)"', server)


def test_build_a_robot_that_waves_on_the_hub(harness):
    h = open_corner(harness, size=(360, 740))
    assert h.page.evaluate("document.querySelector('[data-slot=head] option[value=crown]').disabled")
    h.page.select_option("[data-slot=eyes]", "visor")                      # 5 achievements
    assert h.page.is_checked("#corner-robot-show")
    h.goto("/index.html")
    h.page.wait_for_selector("#pw-hub .pw-greeting svg.noyvj-robot")
    assert overflow(h.page) <= 0 and not h.errors
    h.goto("/corner.html")
    h.page.wait_for_selector("body[data-corner-ready]")
    h.page.uncheck("#corner-robot-show")
    h.goto("/index.html")
    h.page.wait_for_selector("#pw-greeting-text")
    assert h.page.query_selector("#pw-hub svg.noyvj-robot") is None


def test_factions_count_standing_from_their_games(harness):
    h = open_corner(harness)
    assert "Member, 5 standing" not in h.page.inner_text("#corner-factions")
    assert "Newcomer, 3 standing" in h.page.inner_text("[data-faction=greenhands] summary")     # canopy
    h.page.click("[data-faction=greenhands] summary")
    h.page.click("[data-join=greenhands]")
    assert "(yours)" in h.page.inner_text("[data-faction=greenhands] summary")
    assert h.page.is_disabled("[data-wear=greenhands]")
    h.page.click("[data-join=greenhands]")
    assert "(yours)" not in h.page.inner_text("#corner-factions") and not h.errors


def test_every_faction_game_exists(harness):
    h = open_corner(harness)
    from pathlib import Path
    games = Path(__file__).resolve().parents[2] / "games"
    for slug in h.page.evaluate("Corner.FACTIONS.flatMap(f => f.games)"):
        assert (games / slug).is_dir(), slug
