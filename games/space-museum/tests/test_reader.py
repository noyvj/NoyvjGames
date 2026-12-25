"""The catalogue, and the read-only reader of other games' saves."""

import copy
import json
import warnings
from pathlib import Path

import build_catalogue
import catalogue
import game
import reader
from helpers import call, fresh

GAME_DIR = Path(__file__).resolve().parent.parent
ROOT = GAME_DIR.parent.parent


def catalogue_data():
    return json.loads((GAME_DIR / "catalogue.json").read_text(encoding="utf-8"))


def test_every_achievement_file_in_the_repo_maps_to_exactly_one_object():
    games, rows, missing = build_catalogue.build()
    assert not missing
    ids = ["s.%s.%s" % (r[0], r[1]) for r in rows]
    assert len(set(ids)) == len(ids) and all(catalogue.SITE_ID.match(i) for i in ids)
    for path in (ROOT / "games").glob("*/achievements.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data["achievements"] if isinstance(data, dict) else data
        for entry in entries:
            assert ids.count("s.%s.%s" % (path.parent.name, entry["id"])) == 1
    assert games == {r[0]: games[r[0]] for r in rows}


def test_the_committed_catalogue_is_well_formed_and_loads_in_full():
    data = catalogue_data()
    cat = catalogue.Catalogue()
    cat.load(data)
    assert len(cat.objects) == len(catalogue.MUSEUM) + len(data["objects"])
    assert len(data["objects"]) >= 800
    current = build_catalogue.text(*build_catalogue.build()[:2])
    if current != (GAME_DIR / "catalogue.json").read_text(encoding="utf-8"):
        warnings.warn("catalogue.json is out of date (python3 tools/build_catalogue.py); the page still tops it up itself")


def test_minting_is_stable_and_newer_achievements_are_topped_up():
    first = catalogue.mint("tide", "underway", "Underway", "Begin.", "Tide")
    assert first == catalogue.mint("tide", "underway", "Underway", "Begin.", "Tide")
    cat = catalogue.Catalogue()
    assert cat.extend("new-game", [{"id": "first_thing", "label": "First Thing", "description": "Do it."}, {"id": 5}, "x", {"label": "no id"}]) == 1
    obj = cat.get("s.new-game.first_thing")
    assert obj["source"] == "New Game" and obj["why"] == "Do it." and obj["theme"] in catalogue.THEMES
    assert cat.extend("new-game", [{"id": "first_thing", "label": "Other"}]) == 0


def test_the_reader_reads_every_games_save_without_changing_it():
    data = catalogue_data()
    by_game = {}
    for row in data["objects"]:
        by_game.setdefault(row[0], []).append(row[1])
    account = [{"game_id": slug, "save_data": {"achievements_earned": ids[:2], "other": 1}, "updated_at": "2026-12-01"}
               for slug, ids in by_game.items()]
    local = {slug: json.dumps({"achievements_earned": ids[:3]}) for slug, ids in by_game.items()}
    before = copy.deepcopy((account, local))
    found = reader.read(account, local)
    assert (account, local) == before, "read only"
    assert {slug for slug, _a in found} == set(by_game)
    for slug, ids in by_game.items():
        assert {a for s, a in found if s == slug} == set(ids[:3])


def test_the_reader_skips_anything_malformed():
    junk = [None, 5, {"game_id": "../x", "save_data": {"achievements_earned": ["a"]}}, {"game_id": "tide", "save_data": None},
            {"game_id": "tide", "save_data": {"achievements_earned": "a"}}, {"game_id": "tide", "save_data": {"achievements_earned": [3, "x y"]}}]
    assert reader.read(junk, {"tide": "{", "sol": "[1]", "BAD": "{}", "grid": 7}) == []
    assert reader.read(None, None) == [] and reader.read("x", []) == []


def test_reading_adds_new_arrivals_once_and_unknown_ids_are_asked_about():
    fresh()
    call({"action": "catalogue", "data": catalogue_data()})
    request = {"action": "read", "local": {"tide": json.dumps({"achievements_earned": ["underway", "brand_new"]})}, "today": "2026-12-24"}
    view = call(request)
    assert "1 new arrival" in view["message"] and view["unknown"] == {"tide": ["brand_new"]}
    arrived = [o for o in view["objects"] if o["game"] == "tide"]
    assert arrived[0]["new"] and arrived[0]["day"] == "2026-12-24" and arrived[0]["name"] == "Glass Float"
    assert view["donations"] == {"count": 1, "by_game": [["Tide", 1]]}
    assert call(request)["message"] == ""
    call({"action": "extend", "game": "tide", "achievements": [{"id": "brand_new", "label": "Brand New", "description": "x"}]})
    assert call(request)["donations"]["count"] == 2
    assert view["totals"]["percent"] == 0, "donations never count towards the museum"


def test_a_donation_is_kept_and_a_missing_object_never_breaks_a_layout():
    fresh()
    call({"action": "catalogue", "data": catalogue_data()})
    call({"action": "read", "local": {"tide": json.dumps({"achievements_earned": ["underway"]})}, "today": "2026-12-24"})
    call({"action": "place", "object": "s.tide.underway", "slot": "1"})
    saved = game.get_state()
    saved["layout"]["r01"]["2"] = "s.gone-game.gone"
    saved["seen"]["s.gone-game.gone"] = ""
    game.load_state(json.loads(json.dumps(saved)))
    view = call({"action": "open"})
    assert "Glass Float" in view["room"]["svg"]
    assert view["room"]["slots"][1]["object"] == "", "an unknown object shows as an empty place"
    assert game.get_state()["layout"]["r01"]["2"] == "s.gone-game.gone", "and is remembered"
    call({"action": "place", "object": "m.s01", "slot": "2"})
    assert game.get_state()["layout"]["r01"]["2"] == "m.s01"
    call({"action": "reset"})
