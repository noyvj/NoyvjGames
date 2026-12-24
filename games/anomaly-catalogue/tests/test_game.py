"""The game through `handle`: every room can be surveyed by tapping and by the list view, mistakes cost nothing, floors open, and hints climb."""

import json

import game
import rooms
import scene
from helpers import file_all, file_room, fresh, h, tap


def test_every_room_can_be_surveyed_by_tapping():
    fresh()
    out = file_all()
    assert out["totals"]["surveyed"] == 24 and out["totals"]["entries"] == 105 and out["totals"]["kinds"] == 7 and out["totals"]["floors_done"] == 6


def test_every_room_can_be_surveyed_from_the_list_view_alone():
    fresh()
    for rid in rooms.ORDER:
        out = h("room", id=rid)
        lists = out["room"]["lists"]
        now = {row["key"]: row["text"] for row in lists["now"]}
        last = {row["key"]: row["text"] for row in lists["last"]}
        differing = [k for k in set(now) | set(last) if now.get(k) != last.get(k)]
        assert len(differing) == len(rooms.anomalies(rid)), rid
        for key in differing:
            out = h("spot", key=key, frame="now" if key in now else "last")
            kind = next(a["kind"] for a in rooms.anomalies(rid) if a["id"] == key)
            assert out["room"]["pending"]["id"] == key and h("file", kind=kind)["ok"]
        assert h("open")["room"]["surveyed"], rid


def test_a_tap_at_a_moved_things_old_or_new_place_finds_it():
    fresh()
    rid = "r02"
    anomaly = next(a for a in rooms.anomalies(rid) if a["kind"] == "moved")
    h("room", id=rid)
    assert len(anomaly["rects"]) == 2
    for which in (0, 1):
        assert tap(anomaly, which)["room"]["pending"]["id"] == anomaly["id"]


def test_a_tap_on_nothing_and_a_wrong_kind_cost_nothing():
    fresh()
    before = h("open")
    out = h("tap", x=180, y=20)
    assert out["message"] == "Nothing different there." and out["room"]["pending"] is None and out["totals"]["taps"] == 1
    anomaly = rooms.anomalies("r01")[0]
    tap(anomaly)
    for kind in scene.KINDS:
        if kind != anomaly["kind"]:
            out = h("file", kind=kind)
            assert not out["ok"] and out["message"] == "Not that, try another." and out["room"]["pending"]["id"] == anomaly["id"]
    assert out["totals"]["entries"] == before["totals"]["entries"] == 0
    assert set(game.get_state()) <= {"taps", "schema"}
    out = h("file", kind=anomaly["kind"])
    assert out["totals"]["entries"] == 1 and out["room"]["notes"][0]["number"] == 1
    assert "Already filed" in tap(anomaly)["message"]
    assert h("file", kind="missing")["message"] == "Tap something that has changed first."


def test_floors_open_at_three_of_four_and_stay_open():
    fresh()
    assert not h("room", id="r05")["ok"]
    file_room("r01")
    file_room("r02")
    assert [f["open"] for f in h("open")["floors"]] == [True, False, False, False, False, False]
    out = file_room("r04")
    assert "The Canteen is now open." in out["message"]
    assert [f["open"] for f in out["floors"]][:3] == [True, True, False]
    assert h("room", id="r05")["ok"] and not h("room", id="r09")["ok"]


def test_next_goes_to_an_open_unsurveyed_room():
    fresh()
    assert h("next")["room"]["id"] == "r02"
    for rid in rooms.on_floor(1):
        file_room(rid)
    assert h("next")["room"]["id"] == "r05"
    fresh()
    file_all()
    assert not h("next")["ok"]


def test_difficulty_changes_help_only():
    fresh("easy")
    anomaly = rooms.anomalies("r01")[0]
    out = tap(anomaly)
    kinds = [k["id"] for k in out["room"]["pending"]["kinds"]]
    assert len(kinds) == 3 and anomaly["kind"] in kinds and "Still to find" in out["room"]["left"]
    out = h("difficulty", level="normal")
    assert len(out["room"]["pending"]["kinds"]) == 7 and out["room"]["total"] == 3
    out = h("difficulty", level="hard")
    assert out["room"]["total"] is None and " of " not in out["room"]["left"]
    assert not h("difficulty", level="extreme")["ok"]
    h("difficulty", level="normal")


def test_easy_always_offers_the_right_kind_among_three():
    fresh("easy")
    import view
    for anomaly in rooms.everything():
        choices = [c["id"] for c in view.kind_choices(anomaly, "easy")]
        assert len(choices) == 3 == len(set(choices)) and anomaly["kind"] in choices, anomaly["number"]
    h("difficulty", level="normal")


def test_the_hint_ladder_points_names_and_circles():
    fresh()
    anomaly = rooms.anomalies("r01")[0]
    assert h("open")["room"]["hint"]["rung"] == 0
    out = h("hint")
    assert scene.quadrant(anomaly["rects"][0]) in out["room"]["hint"]["nudge"] and not out["room"]["hint"]["hint"]
    out = h("hint")
    assert scene.KIND_NAMES[anomaly["kind"]] in out["room"]["hint"]["hint"] and "answer-ring" not in out["room"]["frames"]["now"]
    out = h("hint")
    assert anomaly["name"] in out["room"]["hint"]["answer"] and "answer-ring" in out["room"]["frames"]["now"]
    assert not h("hint")["ok"]
    out = tap(anomaly)
    out = h("file", kind=anomaly["kind"])
    assert out["room"]["hint"]["rung"] == 0 and "answer-ring" not in out["room"]["frames"]["now"]
    file_room("r01")
    assert not h("hint")["ok"]        # a surveyed room has nothing left to point at


def test_hard_has_no_answer_step():
    fresh("hard")
    h("hint")
    h("hint")
    out = h("hint")
    assert not out["ok"] and "Hard" in out["message"] and not out["room"]["hint"]["answer"]
    h("difficulty", level="normal")


def test_look_closer_counts_and_gives_a_box_inside_the_room():
    fresh()
    for x, y in ((0, 0), (360, 270), (180, 100)):
        box = h("lens", x=x, y=y)["lens"]
        assert box[0] >= 0 and box[1] >= 0 and box[0] + box[2] <= 360 and box[1] + box[3] <= 270 and box[2:] == [120, 90]
    assert h("open")["totals"]["lens"] == 3
    assert h("compare")["totals"]["compares"] == 1


def test_the_catalogue_fills_and_points_back_to_earlier_sightings():
    fresh()
    out = h("catalogue")
    assert [g["kind"] for g in out["catalogue"]] == list(scene.KINDS)
    assert sum(g["total"] for g in out["catalogue"]) == 105 and not any("thumb" in e for g in out["catalogue"] for e in g["entries"])
    file_all()
    entries = [e for g in h("catalogue")["catalogue"] for e in g["entries"]]
    assert all(e["found"] and e["thumb"].startswith("<svg") and e["note"] for e in entries)
    assert sum(1 for e in entries if e["seen"].startswith("Seen before: entry")) > 30


def test_bad_requests_never_crash():
    fresh()
    assert "error" in json.loads(game.handle("nonsense")) and "error" in h("fly")
    for request in ({"x": True, "y": 1}, {"x": "3", "y": 2}, {"x": -1, "y": 5}, {"x": 500, "y": 5}, {}):
        assert not h("tap", **request)["ok"]
        assert not h("lens", **request)["ok"]
    assert not h("spot", key="nothing", frame="now")["ok"] and not h("spot", key="clock", frame="side")["ok"]
    assert not h("room", id=7)["ok"] and not h("room", id="r99")["ok"]
