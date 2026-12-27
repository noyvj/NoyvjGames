"""The engine as the page uses it: moves, refusals, cataloguing, marks, suggestions, difficulty, Night walks and achievements."""

import json
import random
from pathlib import Path

import achievements
import game
import landmarks
import terrain
import world
from helpers import finish, fresh, h

GAME_DIR = Path(__file__).resolve().parent.parent


def lit_spot(skip=()):
    valley, run = game.game.valley, game.game.run
    light = terrain.lit(valley, run["lamps"])
    return next(c for c in terrain.bits(terrain.standable(valley)) if light >> c & 1 and c not in run["lamps"] and c not in skip)


def test_setting_a_lantern_pushes_the_fog_back_and_the_map_remembers():
    fresh()
    before = h("start", valley="v1")["valley"]
    assert before["spare"] == 4 and before["found"] == 0
    cell = lit_spot()
    after = h("set", cell=cell)["valley"]
    assert after["mapped"] >= before["mapped"] and after["moves"] == 1 and after["cells"][cell]["lamp"] == "lamp"
    gone = h("lift", cell=cell)["valley"]
    assert gone["mapped"] == after["mapped"] and gone["spare"] == 4
    assert all(c["state"] != "fog" for c, was in zip(gone["cells"], after["cells"]) if was["state"] == "lit")


def test_refusals_change_nothing():
    fresh()
    assert not h("set", cell=3)["ok"], "no valley yet"
    h("start", valley="v1")
    saved = json.dumps(game.get_state())
    for request in ({"cell": 0}, {"cell": -1}, {"cell": 999}, {"cell": "3"}, {"cell": game.game.valley["gate"]}, {}):
        reply = h("set", **request)
        assert not reply["ok"] and reply["refused"], request
    assert not h("lift", cell=3)["ok"] and not h("pin", cell=3)["ok"] and not h("start", valley="v99")["ok"]
    assert json.dumps(game.get_state()) == saved
    assert "error" in h("nonsense") and "error" in json.loads(game.handle("[1"))


def test_the_oldest_unkept_lantern_comes_and_a_kept_one_stays():
    fresh()
    h("start", valley="v1")
    placed = []
    for _ in range(4):
        cell = lit_spot()
        h("set", cell=cell)
        placed.append(cell)
    h("pin", cell=placed[0])
    target = lit_spot(skip=placed)
    assert h("set", cell=target)["ok"]
    lamps = game.game.run["lamps"]
    assert placed[0] in lamps and target in lamps and len(lamps) == 4
    for cell in list(lamps):
        if cell not in game.game.run["pins"]:
            h("pin", cell=cell)
    reply = h("set", cell=lit_spot())
    assert not reply["ok"] and "kept" in reply["message"]


def test_finishing_a_valley_files_its_landmarks_and_marks():
    fresh()
    view = finish("v1")
    assert view["stats"]["entries"] == 4 and view["stats"]["valleys"] == 1 and view["valley"]["complete"]
    stars = {s["id"]: s["on"] for s in view["valley"]["stars"]}
    assert stars["catalogued"] and stars["unaided"]
    assert {"first_light", "first_valley"} <= set(game.get_state()["achievements_earned"])
    again = h("restart")["valley"]
    assert again["found"] == 0 and again["mapped"] == view["valley"]["mapped"] and again["spare"] == 4
    assert h("open")["stats"]["entries"] == 4
    full = finish("v1", everything=True)
    assert full["valley"]["mapped"] == 100 and "first_chart" in game.get_state()["achievements_earned"]


def test_suggestions_climb_a_ladder_then_play_the_valley_and_cost_unaided():
    fresh()
    h("start", valley="v2")
    first, second = h("hint"), h("hint")
    assert "of the gate" in first["message"] and game.game.run["moves"] == 0 and ":" in second["message"]
    for _ in range(300):
        reply = h("hint")
        if reply["message"].startswith("There is nothing left"):
            break
    assert reply["valley"]["complete"] and reply["valley"]["mapped"] == 100
    stars = {s["id"]: s["on"] for s in reply["valley"]["stars"]}
    assert stars["catalogued"] and stars["charted"] and not stars["unaided"]


def test_difficulty_only_changes_what_is_told():
    fresh("easy")
    easy = h("start", valley="v3")["valley"]
    state = json.dumps(game.get_state())
    h("difficulty", level="hard")
    hard = h("open")["valley"]
    assert any(c["glimmer"] for c in easy["cells"]) and not any(c["glimmer"] for c in hard["cells"])
    assert all(m["where"] for m in easy["marks"]) and not any(m["where"] or m["rule"] for m in hard["marks"])
    assert all(m["name"] == "Something unfiled" and not m["note"] for m in easy["marks"])
    assert json.dumps(game.get_state()) == state and not h("difficulty", level="x")["ok"]
    h("difficulty", level="normal")


def test_fog_never_shows_what_is_under_it():
    fresh("hard")
    view = h("start", valley="v4")
    fog = [c for c in view["valley"]["cells"] if c["state"] == "fog"]
    assert fog and all("mark-art" not in c["svg"] and not c["mark"] and c["label"].endswith("fog") for c in fog)
    h("difficulty", level="normal")


def test_a_night_walk_counts_once_and_leaves_the_book_alone():
    fresh()
    view = finish("n-3")
    assert view["stats"]["walks"] == 1 and view["stats"]["entries"] == 0 and view["stats"]["next_walk"] == 4
    h("restart")
    finish("n-3")
    assert h("open")["stats"]["walks"] == 1
    assert "night_walker" in game.get_state()["achievements_earned"]


def test_everything_can_be_earned():
    fresh()
    for vid in world.IDS:
        finish(vid, everything=True)
    finish("n-1")
    view = h("open")
    assert view["achievements_summary"]["earned"] == achievements.TOTAL, [a for a in view["achievements"] if not a["earned"]]
    assert view["stats"]["entries"] == landmarks.TOTAL and view["stats"]["charted"] == 12 and view["goals"] == []


def test_light_step_can_be_earned_on_a_second_visit():
    import planner
    for vid in world.IDS:
        assert planner.sets_needed(world.CAMPAIGN[vid]) <= world.CAMPAIGN[vid]["par"]
    fresh()
    finish("v1")
    assert game.game.stars["v1"]["light"], "the walker's own route is inside the mark"


def test_the_manifest_matches_the_code():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in manifest] == [(i, l, d) for i, l, d, _f, _n in achievements.ACHIEVEMENTS]


def test_a_suggestion_leaves_kept_lanterns_alone_and_never_goes_round_in_circles():
    rng = random.Random(1)
    for vid in world.IDS:
        fresh()
        h("start", valley=vid)
        spots = list(terrain.bits(terrain.standable(game.game.valley)))
        for cell in rng.sample(spots, min(20, len(spots))):
            h("set", cell=cell)
        for cell in list(game.game.run["lamps"])[:rng.randint(1, 3)]:
            h("pin", cell=cell)
        kept, seen = set(game.game.run["pins"]), set()
        for _ in range(120):
            reply = h("hint")
            assert game.game.run["pins"] == kept, vid
            if "moved" not in reply:
                if reply["message"].startswith(("Lift the lanterns", "There is nothing left")):
                    break
                continue
            state = (tuple(game.game.run["lamps"]), game.game.seen(), tuple(sorted(game.game.run["found"])))
            assert state not in seen, (vid, reply["message"])
            seen.add(state)
