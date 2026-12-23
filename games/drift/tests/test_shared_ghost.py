"""Z-3e4: Drift opts in to the shared ghost (shared/ghost.py). One wellbeing number per round of the best region on this
device is kept in localStorage (never in a save), drawn as a faint dashed labelled line behind the trend graph, with the
shared sentence in words and an off switch; an assisted run neither becomes a ghost nor races one; hostile stored data is
dropped; the save is untouched."""

import json
import sys

import ghost

from .fakes import FakeStorage


def _storage(initial=None):
    storage = FakeStorage(initial)
    sys.modules["js"].localStorage = storage
    return storage


def _record(values, result=70.0):
    return {"result": result, "trace": ghost.make_trace(values, label="best region")}


def _play(env, rounds):
    for _ in range(rounds):
        env.advance_round()


def test_nothing_is_recorded_before_four_rounds_and_nothing_is_stored(game_env):
    m = game_env.module
    storage = _storage()
    _play(game_env, 3)
    assert m.maybe_update_ghost() is False
    assert m.GHOST_STORAGE_KEY not in storage.data


def test_the_best_region_is_stored_with_one_number_per_round(game_env):
    m = game_env.module
    storage = _storage()
    game_env.region.funds = 5000.0
    _play(game_env, 5)
    stored = json.loads(storage.data[m.GHOST_STORAGE_KEY])
    turns = stored["trace"]["turns"]                       # the run is kept at its best moment, which can be before round 5
    assert 4 <= turns <= 5
    assert stored["trace"]["values"] == [round(v, 2) for v in game_env.region.wellbeing_log[:turns]]
    assert stored["result"] == m.ghost_best["result"] > 0
    assert m.ghost_baseline is None      # this session's baseline is fixed at page load, not its own line


def test_a_worse_region_never_replaces_the_stored_best(game_env):
    m = game_env.module
    storage = _storage()
    m.ghost_best = _record([50, 55, 60, 65], result=500.0)
    _play(game_env, 5)
    assert m.maybe_update_ghost() is False
    assert m.GHOST_STORAGE_KEY not in storage.data


def test_an_old_device_with_no_record_loads_without_a_ghost(game_env):
    m = game_env.module
    _storage()
    assert m.load_ghost_record() is None
    assert m.ghost_values(10) is None and m.ghost_sentence() == ""


def test_the_stored_record_round_trips_and_gives_values_for_the_graph(game_env):
    m = game_env.module
    rec = _record([40, 45, 50, 55, 60])
    _storage({m.GHOST_STORAGE_KEY: json.dumps(rec)})
    assert m.load_ghost_record() == rec
    m.ghost_baseline = m.load_ghost_record()
    assert m.ghost_values(3) == [40, 45, 50]
    assert m.ghost_values(99) == [40, 45, 50, 55, 60]


def test_hostile_stored_data_is_dropped(game_env):
    m = game_env.module
    for bad in ("not json", "[]", '{"result": "x", "trace": 1}', '{"result": 5, "trace": {"values": [1]}}',
                '{"result": 1e30, "trace": {"turns": 4, "values": [1,2,3,4]}}', "null"):
        _storage({m.GHOST_STORAGE_KEY: bad})
        assert m.load_ghost_record() is None


def test_the_sentence_is_the_shared_wording_in_rounds(game_env):
    m = game_env.module
    m.ghost_baseline = _record([50, 60, 70, 80])
    game_env.region.wellbeing_log = [55.0, 62.0]
    assert m.ghost_sentence() == "Ghost: you are 2 wellbeing ahead of your best region at round 2."
    game_env.region.wellbeing_log = [55.0, 60.0]
    assert m.ghost_sentence() == "Ghost: level with your best region at round 2."
    game_env.region.wellbeing_log = [50.0, 51.0]
    assert m.ghost_sentence() == "Ghost: your best region was 9 wellbeing ahead at round 2."
    game_env.region.wellbeing_log = [50.0, 60.0, 70.0, 80.0, 90.0]
    assert m.ghost_sentence() == "Ghost: your best region ended before round 5."


def test_the_graph_draws_a_dashed_labelled_line_with_the_sentence_as_its_title(game_env):
    m = game_env.module
    svg = m.trend_graph_svg([0.1, 0.2, 0.3], [60.0, 50.0, 40.0], ghost_values=[50.0, 60.0, 70.0], ghost_note="Ghost: level.")
    assert 'data-testid="ghost-line"' in svg and "trend-line--ghost" in svg
    assert "<title>Ghost: level.</title>" in svg and "Ghost: best region" in svg
    assert svg.index("trend-line--ghost") < svg.index("trend-line--wellbeing")     # drawn behind the live lines
    assert "ghost-line" not in m.trend_graph_svg([0.1, 0.2, 0.3], [60.0, 50.0, 40.0])


def test_the_window_trims_the_ghost_the_same_way_as_the_live_lines(game_env):
    m = game_env.module
    svg = m.trend_graph_svg([0.1] * 6, [50.0] * 6, ghost_values=[10, 20, 30, 40, 50, 60], view_rounds=3)
    points = svg.split('class="trend-line trend-line--ghost"')[0].rsplit('points="', 1)[1].split('"')[0].split()
    assert len(points) == 3


def test_a_ghost_is_drawn_on_the_live_page_and_the_toggle_hides_it(game_env):
    m = game_env.module
    storage = _storage({m.GHOST_STORAGE_KEY: json.dumps(_record([40, 45, 50, 55, 60]))})
    m.ghost_baseline = m.load_ghost_record()
    _play(game_env, 3)
    el = game_env.elements
    assert "trend-line--ghost" in el["trend-graph"].innerHTML
    assert el["ghost-toggle-wrap"].hidden is False
    assert el["ghost-note"].innerText.startswith("Ghost: ")
    assert "best earlier region" in el["trend-legend"].innerText
    el["ghost-toggle"].checked = False
    el["ghost-toggle"].dispatch("change", None)
    assert storage.data[m.GHOST_PREF_KEY] == "0"
    assert "trend-line--ghost" not in el["trend-graph"].innerHTML
    assert el["ghost-note"].innerText == "" and el["ghost-note"].hidden is True
    assert el["ghost-toggle-wrap"].hidden is False       # the switch stays so it can be turned back on
    el["ghost-toggle"].checked = True
    el["ghost-toggle"].dispatch("change", None)
    assert "trend-line--ghost" in el["trend-graph"].innerHTML


def test_with_no_ghost_the_toggle_is_hidden_and_the_graph_is_unchanged(game_env):
    _storage()
    _play(game_env, 3)
    el = game_env.elements
    assert "ghost-line" not in el["trend-graph"].innerHTML
    assert el["ghost-toggle-wrap"].hidden is True and el["ghost-note"].hidden is True


def test_an_assisted_run_is_never_a_ghost_or_raced(game_env):
    m = game_env.module
    storage = _storage()
    m.ghost_baseline = _record([40, 45, 50, 55, 60])
    m.assisted_run = True
    game_env.region.funds = 5000.0
    _play(game_env, 5)
    assert m.GHOST_STORAGE_KEY not in storage.data
    assert m.ghost_values(5) is None and m.ghost_sentence() == ""
    assert "assisted run" in m.ghost_note_text()
    assert "ghost-line" not in game_env.elements["trend-graph"].innerHTML


def test_the_save_is_untouched(game_env):
    m = game_env.module
    _storage()
    game_env.region.funds = 5000.0
    _play(game_env, 5)
    assert "ghost" not in json.dumps(m.get_state()).lower()
