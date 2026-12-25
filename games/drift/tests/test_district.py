"""GI-8: the District Planner, a separate puzzle beside the main game."""

import importlib

from fakes import FakeStorage

# A layout meeting all three goals on each lot, found by search: every lot can be completed.
SOLUTIONS = {
    "flat": [["homes", 3, 1, False], ["school", 3, 3, False], ["homes", 0, 4, True], ["clinic", 2, 0, False],
             ["homes", 2, 4, False], ["homes", 2, 1, False], ["school", 0, 2, True], ["clinic", 0, 5, False],
             ["homes", 1, 0, False]],
    "river": [["homes", 1, 1, False], ["clinic", 0, 1, True], ["homes", 0, 0, True], ["school", 2, 4, False],
              ["homes", 4, 4, False], ["homes", 2, 3, True], ["clinic", 4, 2, True], ["school", 2, 0, True],
              ["homes", 4, 0, False]],
    "hill": [["school", 2, 3, True], ["homes", 0, 4, True], ["clinic", 0, 5, False], ["school", 1, 1, False],
             ["homes", 2, 5, True], ["homes", 2, 0, True], ["clinic", 4, 0, True], ["homes", 3, 1, False],
             ["homes", 4, 2, False]],
}


def _district(game_env):
    """The planner is a content pack (modules.json), so it is its own module rather than part of game.py."""
    return importlib.import_module("drift_district")


def test_every_lot_can_meet_all_three_goals(game_env):
    m = _district(game_env)
    for site, layout in SOLUTIONS.items():
        assert m.clean_layout(site, layout) == layout, site
        result = m.score_layout(layout)
        assert result["score"] == 120 and all(met for _text, met in m.district_goals(result)), site


def test_pieces_cannot_overlap_leave_the_lot_or_exceed_the_kit(game_env):
    m = _district(game_env)
    assert m.fits("flat", [], "school", 0, 0, False)
    assert not m.fits("flat", [["school", 0, 0, False]], "homes", 1, 1, False)
    assert not m.fits("flat", [], "homes", 0, 5, False)
    assert not m.fits("river", [], "homes", 0, 2, False)
    assert not m.fits("flat", [["homes", r, 0, False] for r in range(5)], "homes", 0, 3, False)


def test_adjacency_scores(game_env):
    m = _district(game_env)
    alone = m.score_layout([["homes", 0, 0, False]])
    beside = m.score_layout([["homes", 0, 0, False], ["school", 1, 0, False]])
    corner = m.score_layout([["homes", 0, 0, False], ["school", 1, 2, False]])
    assert (alone["score"], beside["score"], corner["score"]) == (10, 16, 10)


def test_playing_places_removes_and_scores(game_env):
    m = _district(game_env)
    m.district.update(m._blank())
    assert m.district_action("cell:0,0").startswith("Homes block placed. District score 10")
    assert m.district_action("pick:school") == "School chosen."
    assert m.district_action("cell:1,0").endswith("score 16.")
    assert m.district_action("cell:0,1") == "Homes block removed."
    assert m.district["best"]["flat"] == 16
    assert m.district_action("cell:x") == "" and m.district_action("nonsense") == ""


def test_the_main_game_is_untouched_and_the_lot_is_kept_in_the_browser(game_env, monkeypatch):
    import js
    m, game = _district(game_env), game_env.module
    storage = FakeStorage()
    monkeypatch.setattr(js, "localStorage", storage, raising=False)
    m.district.update(m._blank())
    before = game.get_state()
    game_env.elements["district-toggle-button"].dispatch("click", None)
    assert "district-grid" in game_env.elements["district-body"].innerHTML
    game.handle_action("district:cell:0,0")
    assert game.get_state() == before and game.assisted_run is False
    assert m.load_district()["layouts"]["flat"] == [["homes", 0, 0, False]]
    storage.setItem(m.DISTRICT_STORAGE_KEY, '{"site": "nowhere", "layouts": {"flat": [["castle", 0, 0, false]]}}')
    assert m.load_district()["site"] == "flat" and m.load_district()["layouts"]["flat"] == []
