"""LZ-5: chapters 2 to 8 are lazy packs (modules.json). The index matches the chapter files, the game boots and counts every
shift without them, a saved shift in a missing chapter is kept, and an arriving chapter is picked up."""

import importlib
import json
import re
import sys
from pathlib import Path

import pytest

import cases
import game
import progress

GAME_DIR = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((GAME_DIR / "modules.json").read_text(encoding="utf-8"))
APP = (GAME_DIR / "app.js").read_text(encoding="utf-8")
LATER = cases.MODULES[1:]
CHAPTERS = [p for p in MANIFEST["packs"] if p["id"].startswith("chapter-")]


def send(**request):
    return json.loads(game.handle(json.dumps(request)))


def needs(**request):
    return json.loads(game.needs(json.dumps(request)))


@pytest.fixture
def fresh():
    send(action="reset")
    yield
    send(action="reset")


@pytest.fixture
def missing(monkeypatch, fresh):
    """Every later chapter is absent, as on a page that has not loaded it. Returns a function that delivers one."""
    held = {name: importlib.import_module(name) for name in LATER}
    for name in LATER:
        monkeypatch.setitem(sys.modules, name, None)          # importing it raises ImportError
    monkeypatch.setattr(game, "COMPILED", {})
    return lambda number: monkeypatch.setitem(sys.modules, "cases_%d" % number, held["cases_%d" % number])


def test_the_index_is_not_stale():
    sys.path.insert(0, str(GAME_DIR / "tools"))
    import build_cases_index
    assert (GAME_DIR / "cases_index.py").read_text(encoding="utf-8") == build_cases_index.render(), "run tools/build_cases_index.py"


def test_modules_json_lists_every_later_chapter():
    assert MANIFEST["game"] == "station-medic"
    assert [p["id"] for p in CHAPTERS] == [progress.pack_of(c["shifts"][0]) for c in progress.CHAPTERS[1:]]
    assert [p["url"] for p in CHAPTERS] == [name + ".py" for name in LATER]
    for p in MANIFEST["packs"]:
        real = (GAME_DIR / p["url"]).stat().st_size
        assert real <= p["bytes"] * 3 + 32768 and p["bytes"] <= real * 3, p["id"]
    boot = re.findall(r'"([a-z_0-9]+)\.py"', APP.split("ENGINE_MODULES = [")[1].split("]")[0])
    assert "cases_1" in boot and not set(boot) & set(LATER)


def test_totals_record_and_the_shift_list_count_every_shift_without_the_packs(missing):
    view = send(action="open")
    assert view["totals"]["shifts"] == 60 and view["totals"]["chapters"] == 8
    assert [c["total"] for c in view["rooms"]] == [len(c["shifts"]) for c in progress.CHAPTERS]
    best = {sid: 3 for sid in progress.ORDER}
    game.load_state({"best": best})
    view = send(action="open")
    assert view["totals"]["done"] == 60 and view["totals"]["chapters_done"] == 8
    assert game.get_state()["best"] == best
    assert "halfway_round" in game.get_state()["achievements_earned"]


def test_opening_a_shift_in_a_missing_chapter_asks_for_its_pack_and_changes_nothing(missing):
    assert needs(action="pick", shift="3-2") == ["chapter-3"]
    assert needs(action="pick", shift="1-2") == [] and needs(action="pick", shift=5) == [] and needs(action="open") == []
    view = send(action="pick", shift="3-2")
    assert view["ok"] is False and "not loaded" in view["message"] and view["shift"]["id"] == "1-1"
    missing(3)
    assert needs(action="pick", shift="3-2") == []
    view = send(action="pick", shift="3-2")
    assert view["ok"] and view["shift"]["id"] == "3-2"


def test_next_asks_for_the_following_chapter(missing):
    game.load_state({"best": {sid: 1 for sid in progress.CHAPTERS[0]["shifts"]}})
    assert needs(action="next") == ["chapter-2"]
    assert send(action="next")["ok"] is False
    missing(2)
    assert send(action="next")["shift"]["id"] == "2-1"


def test_a_saved_shift_in_a_missing_chapter_is_kept_and_then_adopted(missing):
    saved = {"cur": "5-1", "run": {"5-1": ["borrow:0"], "1-2": []}, "best": {"4-1": 2}}
    assert needs(action="load", save=saved) == ["chapter-5"]
    game.load_state(saved)
    kept = game.get_state()
    assert kept["cur"] == "5-1" and kept["run"] == {"5-1": ["borrow:0"]} and kept["best"] == {"4-1": 2}
    assert needs(action="open") == ["chapter-5"]
    assert send(action="open")["shift"]["id"] == "1-1"          # still waiting
    assert send(action="difficulty", level="normal")["shift"]["id"] == "1-1"
    assert game.get_state()["cur"] == "5-1"
    missing(5)
    assert send(action="open")["shift"]["id"] == "5-1"
    assert game.get_state()["cur"] == "5-1"


def test_playing_on_while_waiting_keeps_what_the_player_is_doing(missing):
    game.load_state({"cur": "5-1"})
    send(action="pick", shift="1-3")
    missing(5)
    assert send(action="open")["shift"]["id"] == "1-3"
