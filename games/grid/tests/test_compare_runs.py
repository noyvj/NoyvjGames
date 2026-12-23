"""FY-1: save two runs as A and B and lay their trend graphs over each other."""
import json

from .test_career import _install_storage, _play


class _Target:
    def __init__(self, action):
        self.action = action

    def getAttribute(self, name):
        return self.action if name == "data-action" else None


class _Click:
    def __init__(self, action):
        self.target = _Target(action)


def _click(game_env, action):
    game_env.elements["compare-body"].dispatch("click", _Click(action))


def _body(game_env):
    return game_env.elements["compare-body"].innerHTML


def test_a_run_needs_two_rounds_before_it_can_be_saved(game_env):
    _install_storage()
    m = game_env.module
    assert m.run_record(game_env.state) is None
    _play(game_env, 1)
    assert m.run_record(game_env.state) is None
    _play(game_env, 1)
    record = m.run_record(game_env.state)
    assert record["rounds"] == 2 and record["scenario"] == "Standard start"
    assert set(record["series"]) == {"clean", "emissions", "funds", "demand"}


def test_saving_two_runs_overlays_them_and_tells_them_apart_without_colour(game_env):
    store = _install_storage()
    m = game_env.module
    game_env.build("coal")
    _play(game_env, 3)
    _click(game_env, "save-A")
    m._start_new_run()
    game_env.build("solar")
    _play(game_env, 4)
    _click(game_env, "save-B")
    held = m.load_compare()
    assert held["A"]["rounds"] >= 3 and held["B"]["rounds"] == 4
    assert m.COMPARE_STORAGE_KEY in store.data
    body = _body(game_env)
    assert "compare-line--a" in body and "compare-line--b" in body
    assert "<circle" in body and "<rect" in body  # the point shapes differ
    assert "A: solid line" in body and "<table" in body
    assert game_env.elements["compare-summary"].innerText == "Compare two runs: 2 saved"


def test_the_measure_can_be_changed_and_a_slot_cleared(game_env):
    _install_storage()
    m = game_env.module
    _play(game_env, 3)
    _click(game_env, "save-A")
    _click(game_env, "metric-funds")
    assert m.compare_metric == "funds"
    assert "Funds of each saved run" in _body(game_env)
    _click(game_env, "metric-nonsense")
    assert m.compare_metric == "funds"
    _click(game_env, "clear-A")
    assert m.load_compare()["A"] is None
    assert "Run A: empty." in _body(game_env)


def test_saving_the_comparison_never_changes_the_run_or_the_save(game_env):
    _install_storage()
    m = game_env.module
    _play(game_env, 3)
    before = m.get_state()
    _click(game_env, "save-A")
    assert m.get_state() == before


def test_damaged_browser_storage_reads_as_empty(game_env):
    m = game_env.module
    for text in ("not json", json.dumps([1]), json.dumps({"A": {"rounds": "x", "series": {}}, "B": 5})):
        _install_storage({m.COMPARE_STORAGE_KEY: text})
        assert m.load_compare() == {"A": None, "B": None}
        m.render_compare()


def test_long_runs_are_thinned_but_keep_both_ends(game_env):
    m = game_env.module
    points = m._series(list(range(500)))
    assert len(points) == m.COMPARE_MAX_POINTS and points[0] == [1, 0.0] and points[-1] == [500, 499.0]
    assert m.clean_record({"rounds": 500, "score": 1, "series": {"funds": points}})["series"]["funds"] == points


def test_a_closed_panel_is_not_built(game_env):
    _install_storage()
    panel = game_env.elements["compare-panel"]
    panel.open = False
    body = game_env.elements["compare-body"]
    body.innerHTML = ""
    game_env.module.render_compare()
    assert body.innerHTML == ""
    panel.open = True
    panel.dispatch("toggle", None)
    assert "Save this run as A" in body.innerHTML
