"""GG-10: sensor routing, the untimed 'route N sensors' puzzle (Th8). Optional, off by default, never gates the sim."""

import json
import re
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent


class _Target:
    def __init__(self, action=None, cell=False):
        self._action, self._cell = action, cell

    def closest(self, selector):
        if selector == ".sensor-cell":
            return self if self._cell else None
        return self if self._action else None

    def getAttribute(self, _name):
        return self._action


class _Event:
    def __init__(self, action=None, key=None, cell=False):
        self.target = _Target(action, cell)
        self.key = key
        self.prevented = False

    def preventDefault(self):
        self.prevented = True


def _click(env, action):
    env.elements["station-desk"].dispatch("click", _Event(action))


def _go_critical(env, label="A"):
    """Puts a region just under the critical tier so the next Advance Round tips it."""
    m = env.module
    r = {"A": m.region, "B": m.region_b, "C": m.region_c}[label]
    r.temperature = 15.5
    env.advance_round()
    return r


def _on(env):
    assert env.module.set_stabilise(True)


def test_off_by_default_changes_nothing(game_env):
    m = game_env.module
    assert m.stabilise["on"] is False
    assert "stabilise" not in m.get_state()
    assert "sensor routing" not in m.unranked_reasons()
    _go_critical(game_env)
    assert m.stabilise["open"] == []
    assert game_env.elements["station-desk"].innerHTML == ""


def test_toggle_before_round_one_and_locked_after(game_env):
    m = game_env.module
    _click_toggle = lambda: _click(game_env, "stabilise-toggle")  # noqa: E731
    _click_toggle()
    assert m.stabilise["on"] is True
    assert "sensor routing" in m.unranked_reasons()
    _click_toggle()
    assert m.stabilise["on"] is False
    game_env.advance_round()
    assert m.can_toggle_stabilise() is False
    assert m.set_stabilise(True) is False


def test_every_layout_is_fair_and_the_par_plan_solves_it(game_env):
    m = game_env.module
    for label in "ABC":
        for round_number in range(1, 61):
            p = m.make_puzzle(label, round_number)
            assert p == m.make_puzzle(label, round_number)  # a fixed function of (region, round)
            assert len(p["sensors"]) == m.sensor_count(round_number)
            fixed = [p["station"], *p["sensors"], *p["blocked"]]
            assert len(set(fixed)) == len(fixed)
            plan = m.par_solution(p)
            assert set(plan) <= set(m.free_cells(p))
            assert m.is_solved(p, plan)
            assert not m.is_solved(p, [])
            assert m.par(p) >= m.STABILISE_MIN_PAR
            # the par plan is a plain route: never more cable than walking each sensor to the station alone
            assert len(plan) <= sum(abs(s // 5 - 2) + abs(s % 5 - 2) for s in p["sensors"])
            assert m.par(p) == len(plan)


def test_the_number_of_sensors_grows_with_the_round(game_env):
    m = game_env.module
    assert [m.sensor_count(r) for r in (1, 11, 12, 23, 24, 80)] == [3, 3, 4, 4, 5, 5]


def test_a_region_going_critical_puts_a_puzzle_on_the_desk(game_env):
    m = game_env.module
    _on(game_env)
    _go_critical(game_env)
    assert [e["region"] for e in m.stabilise["open"]] == ["A"]
    html = game_env.elements["station-desk"].innerHTML
    assert "Route the sensors: Region A" in html
    assert html.count('class="sensor-cell') == 25
    assert html.count("aria-label=") >= 26  # every cell and the group are labelled
    assert html.count('tabindex="0"') == 1  # one tab stop
    assert game_env.elements["station-desk"].hidden is False


def test_solving_by_hand_gives_the_bonus_and_counts(game_env):
    m = game_env.module
    _on(game_env)
    r = _go_critical(game_env)
    entry = m.stabilise["open"][0]
    puzzle = m.make_puzzle("A", entry["round"])
    before = r.effective_dampening_fraction()
    _click(game_env, "stab-finish")  # nothing laid yet
    assert m.stabilise["open"] and r.stabilise_rounds_left == 0
    for cell in m.par_solution(puzzle):
        _click(game_env, f"stab-cell:{cell}")
    assert "All sensors are connected" in game_env.elements["station-desk"].innerHTML
    _click(game_env, "stab-finish")
    assert m.stabilise["open"] == []
    assert r.stabilise_rounds_left == 3
    assert abs(r.effective_dampening_fraction() - min(0.95, before + 0.10)) < 1e-9
    assert (m.stabilise["hand"], m.stabilise["tidy"], m.stabilise["auto"]) == (1, 1, 0)
    assert "Puzzles solved by hand: 1" in game_env.elements["run-setup-body"].innerHTML  # the count is on screen


def test_the_bonus_lowers_the_warming_for_exactly_its_rounds(game_env):
    m = game_env.module
    _on(game_env)
    r = _go_critical(game_env)
    r.temperature = 16.0
    plain = r.current_rise_rate()
    _click(game_env, "stab-auto")
    assert r.stabilise_rounds_left == 2 and r.current_rise_rate() < plain
    game_env.advance_round()
    assert r.stabilise_rounds_left == 1
    game_env.advance_round()
    assert r.stabilise_rounds_left == 0
    assert m.stabilise["auto"] == 1


def test_solve_it_for_me_gives_a_shorter_bonus_and_never_blocks_play(game_env):
    m = game_env.module
    _on(game_env)
    r = _go_critical(game_env)
    game_env.advance_round()  # the puzzle is still waiting: the sim is never gated
    assert game_env.elements["advance-round-button"].disabled is False
    _click(game_env, "stab-auto")
    assert r.stabilise_rounds_left == 2 and m.stabilise["hand"] == 0 and m.stabilise["auto"] == 1


def test_not_now_costs_nothing(game_env):
    m = game_env.module
    _on(game_env)
    r = _go_critical(game_env)
    funds = r.funds
    _click(game_env, "stab-dismiss")
    assert m.stabilise["open"] == [] and r.stabilise_rounds_left == 0 and r.funds == funds
    assert (m.stabilise["hand"], m.stabilise["auto"]) == (0, 0)


def test_cable_can_only_go_on_free_squares_and_toggles(game_env):
    m = game_env.module
    _on(game_env)
    _go_critical(game_env)
    entry = m.stabilise["open"][0]
    puzzle = m.make_puzzle("A", entry["round"])
    for fixed in (puzzle["station"], puzzle["sensors"][0], *puzzle["blocked"][:1]):
        assert m.toggle_cell(fixed) is False
    free = m.free_cells(puzzle)[0]
    assert m.toggle_cell(free) and entry["cells"] == [free]
    assert m.toggle_cell(free) and entry["cells"] == []
    assert m.toggle_cell("x") is False


def test_arrow_keys_move_the_one_tab_stop(game_env):
    m = game_env.module
    _on(game_env)
    _go_critical(game_env)
    event = _Event(key="ArrowRight", cell=True)
    game_env.elements["station-desk"].dispatch("keydown", event)
    assert event.prevented and 'tabindex="0" aria-label="Row 3, column 4' in game_env.elements["station-desk"].innerHTML.replace("\n", " ") \
        or re.search(r'sensor-cell[^>]*tabindex="0"[^>]*aria-label="Row 3, column 4', game_env.elements["station-desk"].innerHTML)
    for key, expect in (("ArrowUp", 8), ("Home", 5), ("End", 9), ("ArrowDown", 14)):
        assert m.move_cursor(key) == expect
    assert m.move_cursor("a") is None
    other = _Event(key="ArrowLeft", cell=False)
    game_env.elements["station-desk"].dispatch("keydown", other)
    assert not other.prevented


def test_the_save_round_trips_and_old_saves_load(game_env):
    m = game_env.module
    _on(game_env)
    _go_critical(game_env)
    entry = m.stabilise["open"][0]
    m.toggle_cell(m.free_cells(m.make_puzzle("A", entry["round"]))[0])
    state = json.loads(json.dumps(m.get_state()))
    assert state["stabilise"]["on"] is True and state["unranked"] is True
    m.set_stabilise  # keep the name referenced
    m.stabilise = m.new_stabilise()
    assert m.load_state(state)
    assert m.stabilise["on"] and m.stabilise["open"] == state["stabilise"]["open"]
    assert not m.load_problems
    state.pop("stabilise")
    assert m.load_state(state)
    assert m.stabilise["on"] is False and m.stabilise["open"] == []


def test_the_region_bonus_is_saved_only_while_it_runs(game_env):
    m = game_env.module
    _on(game_env)
    r = _go_critical(game_env)
    assert "stabilise_rounds_left" not in m.get_state()["region"]
    _click(game_env, "stab-auto")
    state = json.loads(json.dumps(m.get_state()))
    assert state["region"]["stabilise_rounds_left"] == 2
    r.stabilise_rounds_left = 0
    m.load_state(state)
    assert m.region.stabilise_rounds_left == 2


def test_corrupt_blocks_are_replaced_and_named(game_env):
    m = game_env.module
    _on(game_env)
    _go_critical(game_env)
    state = json.loads(json.dumps(m.get_state()))
    state["stabilise"]["open"][0]["cells"] = [999, -1]
    state["region"]["stabilise_rounds_left"] = 99
    assert m.load_state(state)
    assert m.stabilise["on"] is False
    assert "sensor routing" in m.load_problems and "Region A sensor bonus rounds" in m.load_problems
    assert m.region.stabilise_rounds_left == 0


def test_nothing_in_the_feature_is_timed():
    source = (GAME_DIR / "thaw_stabilise.py").read_text(encoding="utf-8")
    assert "setTimeout" not in source and "time." not in source.replace("sometime", "")
