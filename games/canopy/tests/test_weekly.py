"""FY-D6: Canopy's side of the weekly hub-wide challenge. The modifier is a "patchwork forest" read from the main grid: 8 regrown
plots with wildlife and no plot bare or replanting, at the same moment. There is nothing to set up and no tick count."""

import pytest
import weekly as weekly_lib


@pytest.fixture
def card(monkeypatch):
    """Stands in for shared/weekly.js: the week's status plus a log of what the game reports to the card."""
    box = {"status": None, "reports": [], "finished": 0}
    monkeypatch.setattr(weekly_lib, "status", lambda game: box["status"])
    monkeypatch.setattr(weekly_lib, "report", lambda game, text, done=False, note="": box["reports"].append((text, done, note)) or True)

    def finish(game):
        box["finished"] += 1
        return True

    monkeypatch.setattr(weekly_lib, "finish", finish)

    def week(modifier, accepted=True, done=False):
        box["status"] = {"week": "2027-W11", "modifier": modifier, "title": "t", "accepted": accepted, "done": done}

    box["week"] = week
    return box


def test_nothing_happens_when_it_is_not_this_games_week(game_env, card):
    m = game_env.module
    assert m.weekly_adapter.sync() is None
    card["week"]("grid_level_coal_town")
    m.render()
    assert card["reports"] == [] and m.current_level is None


def test_the_card_shows_without_setting_up_or_judging_a_run_not_taken_on(game_env, card):
    m = game_env.module
    card["week"]("canopy_patchwork", accepted=False)
    m.render()
    assert card["reports"][-1] == ("", False, "")
    assert card["finished"] == 0 and m.current_level is None


def test_a_week_already_done_shows_done_and_sets_nothing_up(game_env, card):
    m = game_env.module
    card["week"]("canopy_patchwork", done=True)
    m.render()
    assert card["reports"][-1] == ("", True, "") and m.current_level is None


def test_the_week_never_reaches_the_save(game_env, card):
    m = game_env.module
    card["week"]("canopy_patchwork")
    m.render()
    assert "weekly" not in str(m.get_state()).lower()


def _regrow(m, count):
    """The first `count` plots cleared, replanted and grown back with wildlife."""
    for plot in m.plots[:count]:
        plot.clear()
        assert plot.replant()
        plot.finish_recovery()
        plot.biodiversity = 1.0


def test_taking_it_on_reports_both_conditions(game_env, card):
    m = game_env.module
    card["week"]("canopy_patchwork")
    m.render()
    text, done, _ = card["reports"][-1]
    assert done is False and "0 regrown plots with wildlife (need 8)" in text and "0 bare or replanting" in text


def test_eight_regrown_plots_and_no_gaps_finish_the_week(game_env, card):
    m = game_env.module
    card["week"]("canopy_patchwork")
    _regrow(m, 8)
    m.render()
    text, done, _ = card["reports"][-1]
    assert done is True and text.count("✓") == 2 and card["finished"] >= 1


def test_one_gap_holds_it_open(game_env, card):
    m = game_env.module
    card["week"]("canopy_patchwork")
    _regrow(m, 8)
    m.plots[10].clear()
    m.render()
    text, done, _ = card["reports"][-1]
    assert done is False and "1 bare or replanting" in text and card["finished"] == 0


def test_play_alone_reaches_it(game_env, card):
    m = game_env.module
    card["week"]("canopy_patchwork")
    for plot in m.plots[:8]:
        plot.clear()
        plot.replant()
    for _ in range(40):
        game_env.tick()
    assert card["reports"][-1][1] is True


def test_a_level_run_is_not_judged(game_env, card):
    m = game_env.module
    card["week"]("canopy_patchwork")
    _regrow(m, 8)
    m.runstate.current_level = "wren_hollow"
    m.sync_weekly(m.render)
    text, done, _ = card["reports"][-1]
    assert done is False and "your own forest" in text and card["finished"] == 0
