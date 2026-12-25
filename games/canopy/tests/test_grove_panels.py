"""R4-PC-18: every panel can be solved, and drawing its line solves it."""
import json


def test_each_stored_line_solves_its_panel(game_env):
    m = game_env.module
    assert len(m.PANELS) == len(m.PANEL_GIFTS) == 12
    for index, panel in enumerate(m.PANELS):
        assert m.panel_faults(panel, list(panel[5])) == [], index
        straight = [m.panel_start(panel)]
        assert m.panel_faults(panel, straight)


def test_drawing_the_line_solves_and_counts(game_env):
    m = game_env.module
    assert m.panel_open(1) is True
    path = m.PANELS[1][5]
    for point in path[1:]:
        assert m.panel_step(point) is True
    state = json.loads(m.panel_json())
    assert state["solved"] and state["solved_total"] == 1 and state["faults"] == []
    assert m.panel_step(path[-2]) is True  # step back
    assert m.panels_solved() == [1]


def test_bad_steps_are_refused_and_arrows_move(game_env):
    m = game_env.module
    m.panel_open(0)
    assert m.panel_step(2) is False and m.panel_step("3") is False
    assert m.panel_move("down") is False and m.panel_move("up") is True
    assert json.loads(m.panel_json())["path"] == [6, 3]
    m.panel_restart()
    assert json.loads(m.panel_json())["path"] == [6] and m.panel_open(99) is False
