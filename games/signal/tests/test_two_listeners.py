"""R4-PU-5: two listeners split one board's pings; nothing solo (stats, share, efficiency badges) is touched."""
import json

CODE = "P-E4K7Q2"


def open_seat(g, seat, code=CODE):
    return g.call("practice", code=code, seat=seat)


def test_the_two_halves_add_up_to_the_whole_budget(g):
    g.call("boot")
    for mode in ("easy", "hard", "wide", "bigsky"):
        assert g.m.seat_budget(mode, "a") + g.m.seat_budget(mode, "b") == g.m.PRESETS[mode]["budget"]
        assert g.m.seat_budget(mode, "a") - g.m.seat_budget(mode, "b") in (0, 1)


def test_both_seats_get_the_same_board_and_half_the_pings(g):
    g.call("boot")
    a = open_seat(g, "a")["view"]
    truth = g.truth()
    assert a["pings_left"] == 4 and a["session"]["seat"] == "a" and "listener A" in a["session"]["label"]
    for i in range(4):
        assert g.call("ping", r=4, c=i)["ok"]
    assert not g.call("ping", r=4, c=5)["ok"]
    b = open_seat(g, "b")["view"]
    assert g.truth() == truth and b["pings"] == [] and b["pings_left"] == 4


def test_a_seat_win_counts_as_a_solve_but_not_in_solo_stats_or_badges(g):
    g.call("boot")
    open_seat(g, "a")
    resp = g.win_current()
    assert resp["view"]["status"] == "won"
    assert "lucky_guess" not in g.m.S["earned"] and "first_contact" in g.m.S["earned"]
    assert g.m.S["practice_stats"]["easy"] == {"played": 0, "won": 0, "pings_hist": [0] * 8}
    assert g.m.solves() == 1
    assert not g.call("share")["ok"]


def test_a_seat_survives_reload_and_save(g):
    g.call("boot")
    open_seat(g, "b")
    g.call("ping", r=4, c=4)
    assert g.call("boot")["view"]["session"]["seat"] == "b"
    saved = json.loads(json.dumps(g.m.get_state()))
    g.m.reset_engine()
    g.call("boot")
    assert g.m.load_state(saved)
    g.call("boot")
    view = open_seat(g, "b")["view"]          # re-joining from the link finds the merged record
    assert view["session"]["seat"] == "b" and view["pings_left"] == 3


def test_a_bad_seat_is_refused(g):
    g.call("boot")
    assert not open_seat(g, "c")["ok"]
    g.call("practice", code=CODE, seat="a")
    saved = json.loads(json.dumps(g.m.get_state()))
    saved["practice"]["seat"] = "z"
    g.m.reset_engine()
    g.call("boot")
    g.m.load_state(saved)
    assert g.m.S["practice"] is None
