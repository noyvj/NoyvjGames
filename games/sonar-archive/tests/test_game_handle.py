"""The engine through handle(): instruments, marking, own pings, stars, checks, suggestions, difficulty."""

import json

import game
import logic
import waters
from helpers import fresh, h, play, water_cell


def test_a_fresh_game_saves_as_nothing_and_offers_the_first_chart():
    view = fresh()
    assert game.get_state() == {} and view["chart"] is None and view["stats"]["next_chart"] == "c1-1"
    assert len(view["board"]) == 6 and view["stats"]["entries"] == 0
    assert not any(r["seen"] or r["note"] for z in view["catalogue"] for r in z["rows"])


def test_an_unfiled_contact_has_no_name_until_it_is_filed():
    fresh()
    view = h("start", chart="c1-1")
    assert [c["name"] for c in view["chart"]["contacts"]] == ["Unknown contact"] * 2
    assert not any(sp["name"] in json.dumps(view["chart"]) for sp, _m in waters.chart("c1-1")["contacts"])
    play("c1-1")
    view = h("start", chart="c1-1")
    assert [c["name"] for c in view["chart"]["contacts"]] == [sp["name"] for sp, _m in waters.chart("c1-1")["contacts"]]


def test_sending_an_instrument_is_free_and_says_what_it_reads():
    fresh()
    h("start", chart="c3-1")
    chart = waters.chart("c3-1")
    view = h("send", inst=0)
    assert view["ok"] and str(chart["readings"][0][1]) in view["message"]
    buoy = chart["instruments"][1][1]
    assert h("ping", cell=buoy)["ok"] and game.game.run["sent"] == {0, 1} and not game.game.run["own"]
    view = h("send_all")
    assert view["chart"]["unsent"] == 0 and view["chart"]["silent"] and view["chart"]["unaided"]


def test_an_own_ping_is_heard_marks_the_square_and_costs_only_the_silent_star():
    fresh()
    h("start", chart="c1-1")
    chart = waters.chart("c1-1")
    cell = water_cell(chart)
    view = h("ping", cell=cell)
    assert view["ok"] and view["chart"]["cells"][cell]["mark"] == "water" and view["chart"]["cells"][cell]["own"] >= 1
    assert not view["chart"]["silent"] and not h("ping", cell=cell)["ok"]
    assert h("mark", cell=cell, to="echo")["refused"], "a heard square is settled"
    echo = next(logic.bits(chart["solution"]))
    view = h("ping", cell=echo)
    assert "directly below" in view["message"] and view["chart"]["cells"][echo]["mark"] == "echo"


def test_pinging_every_square_files_the_chart_without_the_silent_star():
    fresh()
    h("start", chart="c1-2")
    for cell in range(36):
        if game.game.run is None:
            break
        h("ping", cell=cell)
    assert game.game.run is None and game.get_state()["filed"]["c1-2"] == {"unaided": True}


def test_marks_instrument_squares_and_filing():
    fresh()
    h("start", chart="c1-1")
    chart = waters.chart("c1-1")
    buoy = chart["instruments"][0][1]
    view = h("mark", cell=buoy, to="echo")
    assert not view["ok"] and view["refused"]
    cell = water_cell(chart)
    assert h("mark", cell=cell, to="water")["ok"] and h("mark", cell=cell, to="clear")["ok"]
    assert game.get_state()["bench"] == {"id": "c1-1"}
    view = play("c1-1")
    assert view["filed"] and view["chart"] is None
    done = view["done"]
    assert len(done["found"]) == 2 and all(f["new"] for f in done["found"]) and done["next"] == "c1-2" and "<svg" in done["map"]
    assert game.get_state()["filed"] == {"c1-1": {"silent": True, "unaided": True}}
    assert view["stats"]["entries"] == 2


def test_check_shows_wrong_marks_and_costs_the_unaided_star():
    fresh()
    h("start", chart="c1-1")
    chart = waters.chart("c1-1")
    cell = water_cell(chart)
    h("mark", cell=cell, to="echo")
    view = h("check")
    assert view["wrong"] == 1 and view["chart"]["cells"][cell]["wrong"] and not view["chart"]["unaided"]
    assert h("mark", cell=cell, to="clear")["chart"]["cells"][cell]["wrong"] is False
    assert h("check")["wrong"] == 0
    for square in logic.bits(chart["solution"]):
        h("mark", cell=square, to="echo")
    assert game.get_state()["filed"]["c1-1"] == {"silent": True}


def test_stars_are_kept_on_a_replay():
    fresh()
    play("c1-2", own=True, hint=True)
    assert game.get_state()["filed"]["c1-2"] == {}
    play("c1-2")
    play("c1-2", own=True, hint=True)
    assert game.get_state()["filed"]["c1-2"] == {"silent": True, "unaided": True}


def test_the_suggestions_alone_finish_charts_from_every_zone():
    for cid in ("c1-3", "c2-1", "c3-2", "c4-5", "c5-5", "c6-3", "drift-11"):
        fresh()
        h("start", chart=cid)
        for _ in range(500):
            if game.game.run is None:
                break
            first = h("hint")
            second = h("hint")
            assert first["message"] and second["message"] and first["message"] != second["message"], cid
            assert h("hint")["ok"]
        assert game.game.run is None, cid


def test_a_suggestion_points_at_a_wrong_mark_first():
    fresh()
    h("start", chart="c2-2")
    cell = water_cell(waters.chart("c2-2"))
    h("mark", cell=cell, to="echo")
    assert "cannot be right" in h("hint")["message"]
    assert waters.square_name(cell, 6) in h("hint")["message"]
    assert h("hint")["ok"] and not game.game.run["echo"] >> cell & 1


def test_difficulty_changes_only_what_is_shown():
    fresh("easy")
    h("start", chart="c1-1")
    easy = h("send_all")["chart"]
    assert any(c["ruled"] for c in easy["cells"]) and all(c["places"] for c in easy["contacts"])
    hard = h("difficulty", level="hard")["chart"]
    assert not any(c["ruled"] for c in hard["cells"]) and all(c["places"] is None for c in hard["contacts"])
    assert game.get_state()["bench"] == {"id": "c1-1", "sent": [0, 1, 2, 3]}
    h("difficulty", level="normal")


def test_restart_leave_and_reset():
    fresh()
    h("start", chart="c1-1")
    h("send_all")
    assert h("restart")["chart"]["unsent"] == 4
    assert h("leave")["chart"] is None and not h("leave")["ok"]
    play("c1-1")
    assert h("reset")["done"] is None and game.get_state() == {}


def test_drift_charts_count_once_per_number():
    fresh()
    view = play("drift-1")
    assert view["stats"]["drift"] == 1 and view["done"]["next"] == "drift-2" and view["stats"]["entries"] == 2
    play("drift-1")
    assert h("open")["stats"]["drift"] == 1
    play("drift-2")
    assert h("open")["stats"]["drift"] == 2


def test_bad_requests_never_crash():
    fresh()
    assert json.loads(game.handle("nonsense"))["error"] == "bad request"
    assert "error" in h("fly")
    for request in ({"chart": "c9-9"}, {"chart": ["x"]}, {"chart": "drift-0"}, {}):
        assert not h("start", **request)["ok"], request
    for action in ("send", "send_all", "ping", "mark", "check", "hint", "restart"):
        assert not h(action)["ok"], action
    h("start", chart="c1-1")
    for cell in (-1, 36, "0", True, None):
        assert not h("mark", cell=cell, to="echo")["ok"] and not h("ping", cell=cell)["ok"]
    assert not h("mark", cell=0, to="rock")["ok"]
    for inst in (-1, 99, "0", None):
        assert not h("send", inst=inst)["ok"]
    assert not h("difficulty", level="silly")["ok"]
