"""The engine's one entry point: building, running, medals, suggestions, the Design Book, the Free Floor and achievements."""

import json

import floors
import game
import hints
import line
from helpers import fresh, h, lay, ship


def test_a_fresh_game_saves_as_nothing_and_offers_the_first_order():
    view = fresh()
    assert game.get_state() == {} and view["chart"] is None and view["stats"]["next"] == "o1-1"
    assert "error" in h("nonsense") and json.loads(game.handle("not json"))["error"]


def test_every_order_can_be_shipped_and_every_medal_held():
    fresh()
    for fid in floors.IDS:
        for metric in floors.METRICS:
            ship(fid, metric)
        assert game.game.medals[fid] == set(floors.METRICS)
    view = h("open")
    assert view["stats"]["medals"] == 108 and view["achievements_summary"]["earned"] == view["achievements_summary"]["total"] == 14
    assert all(c["seen"] for c in view["cabinet"]) and all(s["made"] for s in view["shelf"])


def test_suggestions_alone_reach_every_medal_on_every_order():
    fresh()
    for fid in floors.IDS:
        for _round in range(3):
            h("start", order=fid)
            h("clear")
            if len(game.game.medals.get(fid, ())) == 3:
                break
            for _i in range(200):
                if h("hint")["message"] == "Run the line to ship it.":
                    break
            assert h("run")["report"]["ok"], fid
        assert game.game.medals[fid] == set(floors.METRICS), fid
    assert h("open")["stats"]["medals"] == 108 and not game.game.own
    assert h("hint")["message"] == "All three medals on this order are yours."


def test_a_suggestion_clears_what_is_in_the_way():
    fresh()
    h("start", order="o2-2")
    want = hints.reference("o2-2", "cost")
    first = hints.in_walk_order("o2-2", want)[0]
    h("place", cell=first, tool="thrower", dir=2)
    h("place", cell=13, tool="belt", dir=0)
    for _i in range(100):
        if h("hint")["message"] == "Run the line to ship it.":
            break
    assert game.game.layout == want


def test_delivering_without_a_suggestion_counts_as_own_work():
    fresh()
    ship("o1-3", "cost")
    assert "o1-3" in game.game.own
    h("start", order="o1-4")
    h("hint")
    ship("o1-4", "cost")
    assert "o1-4" not in game.game.own and h("open")["chart"]["delivered"]


def test_placing_follows_the_player_and_tapping_again_turns():
    fresh()
    h("start", order="o1-2")
    want = hints.reference("o1-2", "cost")
    for anchor in hints.in_walk_order("o1-2", want):
        assert h("place", cell=anchor, tool=want[anchor][0])["ok"]
    assert h("run")["report"]["ok"]
    cell = sorted(game.game.layout)[0]
    before = game.game.layout[cell]
    assert h("place", cell=cell, tool=before[0])["ok"]
    assert game.game.layout[cell][1] == (before[1] + 1) % 4
    assert h("undo")["ok"] and game.game.layout[cell] == before


def test_building_rules_are_enforced():
    fresh()
    assert not h("place", cell=1, tool="belt")["ok"], "nothing on screen"
    h("start", order="o5-1")
    o = floors.get("o5-1")
    assert h("place", cell=o["dock"], tool="belt").get("refused")
    assert h("place", cell=o["pillars"][0], tool="belt").get("refused")
    for bad in ({"cell": -1, "tool": "belt"}, {"cell": "3", "tool": "belt"}, {"cell": 1, "tool": "press"}, {"cell": 1, "tool": "belt", "dir": 7}):
        assert not h("place", **bad)["ok"], bad
    assert not h("run")["ok"] and not h("undo")["ok"] and not h("erase", cell=1)["ok"] and not h("clear")["ok"]
    h("place", cell=1, tool="belt", dir=1)
    assert h("place", cell=1, tool="red", dir="auto")["ok"] and game.game.layout[1] == ("red", 1), "a new tool replaces the old piece"
    assert h("rotate", cell=1)["ok"] and h("erase", cell=1)["ok"] and not game.game.layout


def test_pieces_stay_on_their_floor_when_you_leave():
    fresh()
    h("start", order="o1-1")
    h("place", cell=1, tool="saw", dir=1)
    h("start", order="o4-1")
    h("leave")
    assert h("start", order="o1-1")["chart"]["pieces"] == 1
    assert h("open")["board"][0]["orders"][0]["status"] == "Half built"


def test_the_preview_depends_on_the_difficulty():
    fresh("easy")
    h("start", order="o1-1")
    view = h("place", cell=1, tool="saw", dir=1)
    assert view["chart"]["preview"]["words"] and view["chart"]["squares"][2]["item"]["name"] == "plank"
    view = h("difficulty", level="normal")
    assert view["chart"]["preview"] and "item" not in view["chart"]["squares"][2]
    view = h("difficulty", level="hard")
    assert view["chart"]["preview"] is None and view["chart"]["goals"][0]["target"] is None
    ship("o1-1", "cost")
    assert h("open")["chart"]["goals"][0]["target"] == floors.get("o1-1")["targets"][0], "targets show once delivered"
    assert not h("difficulty", level="silly")["ok"]
    h("difficulty", level="normal")


def test_the_design_book_keeps_loads_and_trims_designs():
    fresh()
    ship("o2-1", "parts")
    ship("o2-1", "space")
    ship("o2-1", "parts")
    view = h("book", order="o2-1")
    assert [d["number"] for d in view["book"]["designs"]] == [1, 2] and view["book"]["total"] == 2
    h("start", order="o2-1")
    h("clear")
    assert h("load", order="o2-1", index=0)["ok"] and line.encode(game.game.layout) == floors.get("o2-1")["refs"][0]
    assert not h("load", order="o2-1", index=9)["ok"] and not h("load", order="o9-9", index=0)["ok"]


def _free_designs():
    """Many different working lines on the Free Floor: the block's line with paints in different places."""
    path = [1, 2, 3, 4, 11, 18, 19]
    for n in range(60):
        layout = {c: ("belt", 1) for c in (1, 2, 3)}
        layout.update({4: ("belt", 2), 11: ("belt", 2), 18: ("belt", 1), 19: ("belt", 1)})
        for k, cell in enumerate(path):
            if n >> k & 1:
                layout[cell] = ("red", layout[cell][1])
        yield layout


def test_the_free_floor_keeps_what_it_makes_and_the_book_has_a_limit():
    fresh()
    h("start", order="free")
    for layout in _free_designs():
        game.game.change(layout)
        view = h("run")
        assert view["report"]["ok"], view["message"]
    assert len(game.game.book["free"]) == 30 and not game.game.medals
    assert game.game.cabinet == {"block"}
    assert h("hint")["message"].startswith("The Free Floor has no target")
    best = min(line.figures(floors.decode("free", c))[2] for c in game.game.book["free"])
    assert best == line.figures(next(_free_designs()))[2], "the cheapest design is never dropped"


def test_the_free_floor_takes_several_deliveries_and_a_join():
    fresh()
    h("start", order="free")
    for cell, tool, d in ((1, "bench-press", 1), (3, "belt", 1), (4, "belt", 1), (5, "belt", 1), (6, "belt", 2), (13, "belt", 2)):
        h("place", cell=cell, tool=tool, dir=d)
    view = h("run")
    assert not view["report"]["ok"]
    h("clear")
    h("start", order="free")
    for cell, tool, d in ((8, "bench-press", 1), (10, "belt", 1), (11, "belt", 1), (12, "belt", 1), (13, "belt", 2), (29, "bench-wind", 1)):
        h("place", cell=cell, tool=tool, dir=d)
    view = h("run")
    assert view["report"]["ok"], view["message"]
    assert "cup" in game.game.cabinet


def test_reset_empties_everything():
    ship("o1-1", "cost")
    assert h("reset")["ok"] and game.get_state() == {}
    assert lay("o1-1", floors.get("o1-1")["refs"][0])["chart"]["pieces"]
