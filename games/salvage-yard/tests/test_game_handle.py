"""The engine through handle(): sorting, fitting, refusals, hints, undo, Odd Lots."""

import json

import game
import jobs
import solver
from helpers import fresh, h, play, sort_all


def test_a_fresh_game_saves_as_nothing_and_offers_the_first_job():
    view = fresh()
    assert game.get_state() == {} and view["bench"] is None and view["stats"]["next_job"] == "c1-1"
    assert len(view["board"]) == 5 and view["shelf"] == [] and view["achievements_summary"]["earned"] == 0


def test_sorting_refuses_the_wrong_place_and_costs_only_the_tidy_star():
    fresh()
    h("start", job="c1-1")
    job = game.game.job
    real = next(i for i, item in enumerate(job["pile"]) if item["part"])
    stray = next(i for i, item in enumerate(job["pile"]) if not item["part"])
    view = h("sort", item=real, to="scrap")
    assert not view["ok"] and view["refused"] and "slot" in view["message"] and view["bench"]["left_to_sort"] == len(job["pile"])
    assert not h("sort", item=stray, to="keep")["ok"]
    assert h("sort", item=stray, to="scrap")["ok"]
    assert not h("sort", item=stray, to="scrap")["ok"], "a sorted part stays sorted"
    assert view["bench"]["tidy"] is False


def test_fitting_follows_the_sheet_and_undo_is_free():
    fresh()
    h("start", job="c3-1")
    assert not h("fit", part="frame")["ok"], "sort first"
    sort_all()
    view = h("fit", part="eye")
    assert not view["ok"] and "nothing to fix to" in view["message"]
    assert h("fit", part="frame")["ok"] and h("fit", part="brain")["ok"]
    assert h("fit", part="neck")["ok"]
    view = h("fit", part="cell")
    assert not view["ok"] and "straight away" in view["message"]
    assert h("unfit")["ok"] and game.game.run["fitted"] == ["frame", "brain"]
    assert h("unfit")["ok"] and h("unfit")["ok"] and not h("unfit")["ok"]


def test_every_refusal_reason_has_words():
    job_needs = {}
    for job in jobs.JOBS:
        h("start", job=job["id"])
        built = game.game.job
        sort_all()
        fitted = []
        while len(fitted) < len(built["parts"]):
            for part in built["needs"]:
                refused = solver.check(part, fitted, built["needs"], built["follow"])
                if refused:
                    job_needs[refused[0]] = game.views.refusal(built, part, *refused)
            fitted.append(solver.moves(fitted, built["needs"], built["follow"])[0])
    assert set(job_needs) >= {"already", "needs", "after", "waiting"}
    assert all(text.endswith(".") for text in job_needs.values())


def test_restoring_puts_a_machine_on_the_shelf_with_stars_and_a_log():
    fresh()
    view = play("c1-1")
    assert view["restored"] and view["bench"] is None
    done = view["done"]
    assert done["log"] and done["next"] == "c1-2" and "Tidy star" in " ".join(done["notes"]) and "awake" in done["art"]
    assert view["shelf"][0]["id"] == "c1-1" and view["shelf"][0]["tidy"] and view["stats"]["logs"] == 1
    assert game.get_state()["shelf"] == {"c1-1": {"tidy": True, "unaided": True}}


def test_stars_are_kept_on_a_replay():
    fresh()
    play("c1-2")
    play("c1-2", slip=True, hint=True)
    assert game.get_state()["shelf"]["c1-2"] == {"tidy": True, "unaided": True}
    play("c1-3", slip=True, hint=True)
    assert game.get_state()["shelf"]["c1-3"] == {}
    play("c1-3")
    assert game.get_state()["shelf"]["c1-3"] == {"tidy": True, "unaided": True}


def test_the_hint_ladder_looks_then_tells_then_does_it():
    fresh()
    h("start", job="c5-5")
    moves = 0
    while game.game.run:
        first, second = h("hint"), h("hint")
        assert first["ok"] and second["bench"]["rung"] == 2 and first["message"] != second["message"]
        assert h("hint")["ok"]
        moves += 1
        assert moves < 60
    assert game.get_state()["shelf"]["c5-5"] == {"tidy": True}


def test_odd_lots_count_once_per_code_and_fill_the_catalogue():
    fresh()
    view = play("odd-1")
    assert view["stats"]["odd"] == 1 and view["done"]["next"] == "odd-2" and view["shelf"] == []
    assert view["stats"]["parts"] >= 6
    play("odd-1")
    assert h("open")["stats"]["odd"] == 1
    play("odd-2")
    assert h("open")["stats"]["odd"] == 2


def test_difficulty_changes_only_what_is_shown():
    fresh("easy")
    h("start", job="c1-1")
    easy = h("open")["bench"]
    h("difficulty", level="hard")
    hard = h("open")["bench"]
    assert easy["pile"][0]["label"] != hard["pile"][0]["label"] == "Part 1"
    assert 'class="part slot"' in easy["drawing"] and 'class="part slot"' not in hard["drawing"]
    assert game.get_state()["bench"] == {"job": "c1-1"}
    h("difficulty", level="normal")


def test_restart_leave_and_reset():
    fresh()
    h("start", job="c1-1")
    sort_all()
    assert h("restart")["bench"]["phase"] == "sort"
    assert h("leave")["bench"] is None and not h("leave")["ok"]
    play("c1-1")
    assert h("reset")["shelf"] == [] and game.get_state() == {}


def test_bad_requests_never_crash():
    fresh()
    assert json.loads(game.handle("nonsense"))["error"] == "bad request"
    assert "error" in h("fly")
    for request in ({"job": "c9-9"}, {"job": ["x"]}, {"job": "odd-0"}, {"job": "odd-01"}, {"job": "odd-1000000"}):
        assert not h("start", **request)["ok"], request
    h("start", job="c1-1")
    for item, to in ((-1, "keep"), (99, "keep"), ("0", "keep"), (True, "keep"), (0, "bin")):
        assert not h("sort", item=item, to=to)["ok"]
    for part in (None, 3, "nothing", ["frame"]):
        assert not h("fit", part=part)["ok"]
    assert not h("difficulty", level="silly")["ok"]
