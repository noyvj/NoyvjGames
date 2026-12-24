"""Milestone 6: the fourteen achievements, their manifest, that every one can be reached, and the Real figures sheets."""

import json
from fractions import Fraction
from pathlib import Path

import pytest

import achievements
import catalog
import check
import facts
import game

GAME_DIR = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def call(request):
    return json.loads(game.handle(json.dumps(request)))


@pytest.fixture(autouse=True)
def _fresh():
    call({"action": "difficulty", "level": "normal"})
    call({"action": "reset"})


def right_answer(sheet):
    if sheet["kind"] == "pick":
        return {"action": "answer", "option": catalog.winner(sheet)}
    return {"action": "answer", "text": sheet["answer"]}


def solve_all(group):
    for sheet in group:
        call({"action": "sheet", "id": sheet["id"]})
        view = call(right_answer(sheet))
        assert view["sheet"]["ticked"], sheet["id"]
    return view


def test_the_manifest_matches_the_engine():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST] == [a[:3] for a in achievements.ACHIEVEMENTS]
    assert len(MANIFEST) == 14 and len({a["id"] for a in MANIFEST}) == 14


def test_twelve_real_sheets_use_the_stored_figures_and_name_their_sources():
    assert len(catalog.REAL) == 12
    for sheet in catalog.REAL:
        assert sheet["sources"] and all(s in facts.SOURCES for s in sheet["sources"])
        used_sources = {facts.FIGURES[k][3] for k, *_ in sheet["givens"] if k in facts.FIGURES}
        assert used_sources <= set(sheet["sources"]), sheet["id"]
        for key, _label, value, unit in sheet["givens"]:
            if key in facts.FIGURES:
                assert (value, unit) == facts.FIGURES[key][:2], (sheet["id"], key)
    call({"action": "sheet", "id": "r3"})
    view = call({"action": "open"})
    assert [s["date_read"] for s in view["sheet"]["sources"]] == [facts.DATE_READ] * 2 and view["sheet"]["label"].startswith("Real figures")


def test_the_real_figures_were_checked_against_a_second_calculation():
    """Worked separately from the sheets' formulas, so a slip in one is caught."""
    f = {k: Fraction(v[0]) for k, v in facts.FIGURES.items()}
    expected = [Fraction(24 * 60) / f["iss_period"], Fraction("6.28") * f["earth_radius"], f["moon_distance"] / f["light_speed"],
                f["earth_escape"] * 3600, f["earth_orbit_speed"] * 3600, f["f9_payload"] / f["f9_mass"] * 100, f["f9_thrust"] / f["f9_engines"],
                f["f9_thrust"] * 1000 / (f["f9_mass"] * f["earth_gravity"]), f["moon_distance"] / 100 / 24, 70 * f["moon_gravity"],
                f["earth_gravity"] / f["moon_gravity"], f["f9_mass"] / f["iss_mass"]]
    for sheet, exact in zip(catalog.REAL, expected):
        assert check.text_of(exact, sheet["places"]) == sheet["answer"], sheet["id"]


def test_every_achievement_can_be_earned_and_is_then_written_to_the_save():
    solve_all(catalog.ALL)
    solve_all(catalog.REAL)
    for i in range(21):
        call({"action": "practice_next", "stage": 1})
        call(right_answer(game.game.sheet()))
    call({"action": "launch"})
    call({"action": "practice_next", "stage": 2})
    for _ in range(3):
        call({"action": "hint"})
    view = call({"action": "open"})
    missing = [a["id"] for a in view["achievements"] if not a["earned"]]
    assert not missing, missing
    assert view["achievements_summary"]["earned"] == 14 and view["goals"] == []
    assert sorted(game.get_state()["achievements_earned"]) == sorted(achievements.IDS)


def test_first_tries_can_still_be_earned_after_a_clumsy_first_pass():
    for sheet in catalog.ALL:
        call({"action": "sheet", "id": sheet["id"]})
        call({"action": "answer", "text": "1"} if sheet["kind"] == "number" else {"action": "answer", "option": (catalog.winner(sheet) + 1) % 3})
        call(right_answer(sheet))
    view = call({"action": "open"})
    assert not next(a for a in view["achievements"] if a["id"] == "first_try")["earned"]
    for _ in range(30):
        call({"action": "practice_next", "stage": 3})
        view = call(right_answer(game.game.sheet()))
    assert next(a for a in view["achievements"] if a["id"] == "thirty_firsts")["earned"]


def test_a_fresh_game_has_no_achievements_and_loading_recomputes_them():
    assert call({"action": "open"})["achievements_summary"]["earned"] == 0 and "achievements_earned" not in game.get_state()
    game.load_state({"achievements_earned": ["launch"], "ticked": ["p1"]})
    view = call({"action": "open"})
    assert [a["id"] for a in view["achievements"] if a["earned"]] == ["first_tick"]


def test_real_sheets_do_not_count_as_checklist_items():
    view = solve_all(catalog.REAL[:3])
    assert view["totals"]["ticked"] == 0 and next(a for a in view["achievements"] if a["id"] == "real_three")["earned"]
    assert view["pages"] >= 2
