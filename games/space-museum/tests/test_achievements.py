"""The manifest, and that every one of the 14 achievements can really be reached."""

import json
from pathlib import Path

import achievements
import game
import rooms
from helpers import call, fresh

GAME_DIR = Path(__file__).resolve().parent.parent


def earned():
    return set(game.get_state().get("achievements_earned", []))


def test_the_manifest_matches_the_module():
    data = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [(a["id"], a["label"], a["description"]) for a in data] == [(a[0], a[1], a[2]) for a in achievements.ACHIEVEMENTS]
    assert len(data) == 14 and len({a["id"] for a in data}) == 14


def test_every_achievement_is_reachable():
    view = fresh()
    assert earned() == set() and view["achievements_summary"]["earned"] == 0
    call({"action": "catalogue", "data": json.loads((GAME_DIR / "catalogue.json").read_text(encoding="utf-8"))})
    call({"action": "place", "object": "m.s01", "slot": "1"})
    assert earned() == {"first_plinth"}
    for room_id in rooms.ORDER:
        call({"action": "room", "id": room_id})
        while call({"action": "open"})["hint"]["job"]:
            for _ in range(3):
                call({"action": "hint"})
            assert call({"action": "use"})["ok"]
        call({"action": "sign", "first": "Odd", "second": "Drawer"})
    assert {"lamp_on", "half_rings", "floor_plan", "arranged", "all_thirty_six", "forty_finds", "well_labelled", "second_opinion"} <= earned()
    assert "closing_time" not in earned()
    for room_id, slot in rooms.CASE_SLOTS:
        call({"action": "room", "id": room_id})
        call({"action": "card", "slot": slot, "word": "Kept"})
    assert "closing_time" in earned()
    call({"action": "room", "id": "r12"})
    for n, oid in enumerate(("m.s01", "m.s04", "m.s07", "m.s10", "m.s13", "m.s16", "m.s19", "m.s22")):
        call({"action": "place", "object": oid, "slot": str(n + 1)})
    assert "every_theme" in earned()

    data = json.loads((GAME_DIR / "catalogue.json").read_text(encoding="utf-8"))
    local = {}
    for slug in list(data["games"])[:12]:
        ids = [r[1] for r in data["objects"] if r[0] == slug]
        local[slug] = json.dumps({"achievements_earned": ids[:5]})
    view = call({"action": "read", "local": local, "today": "2026-12-24"})
    assert "donor" in earned()
    call({"action": "room", "id": "r09"})
    games = []
    for obj in view["objects"]:
        if obj["game"] and obj["game"] not in games:
            games.append(obj["game"])
            if len(games) <= 9:
                call({"action": "place", "object": obj["id"], "slot": str(len(games))})
    call({"action": "room", "id": "r06"})
    tenth = next(o for o in view["objects"] if o["game"] == games[9])
    call({"action": "place", "object": tenth["id"], "slot": "1"})
    assert earned() == set(achievements.IDS)
    saved = json.loads(json.dumps(game.get_state()))
    call({"action": "reset"})
    game.load_state(saved)
    assert earned() == set(achievements.IDS), "nothing is lost on reload"
    call({"action": "remove", "object": tenth["id"]})
    assert "many_games" in earned()
    call({"action": "reset"})


def test_a_tampered_marks_table_is_ignored():
    fresh()
    game.load_state({"marks": {"placed": "yes", "games": 9999, "themes": -1, "site": 1}})
    assert game.get_state() == {}
