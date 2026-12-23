"""Z-3d2: Tide runs the ghost of your best run through the shared ghost (shared/ghost.py). One fishing-yield percentage
per season is recorded when a run beats the stored best (most damage avoided, standard rules only), the NEXT page load
draws it as a faint labelled dashed line on the acidity and fishing-yield graph, one shared sentence says whether you are
ahead, an off switch hides line and sentence together, hostile stored data is dropped and a save never carries it."""
import json
from types import SimpleNamespace

import ghost
import pytest


@pytest.fixture
def store(game_env, monkeypatch):
    values = {}
    monkeypatch.setattr(game_env.module, "_read_local_storage_item", lambda key: values.get(key))
    monkeypatch.setattr(game_env.module, "_write_local_storage_item", lambda key, value: values.__setitem__(key, value))
    return values


def play(game_env, seasons, plan=("adaptation", "reduction")):
    for _ in range(seasons):
        for category in plan:
            game_env.state.invest(category)
        game_env.state.advance_season()


def reload_page(m):
    """What a fresh page load does: the stored record becomes the baseline for the session."""
    m.runstate.ghost_best = m.load_ghost_record()
    m.runstate.ghost_baseline = m.runstate.ghost_best


def stored_record(**overrides):
    record = {"result": 40.0, "trace": ghost.make_trace([100, 100, 90, 80, 70], label="best run")}
    record.update(overrides)
    return record


def test_nothing_is_recorded_before_four_seasons(game_env, store):
    play(game_env, 3)
    assert game_env.module.maybe_update_ghost() is False
    assert game_env.module.GHOST_STORAGE_KEY not in store


def test_a_best_run_records_one_fishing_yield_percentage_per_season(game_env, store):
    m = game_env.module
    play(game_env, 6)
    assert m.maybe_update_ghost() is True
    record = json.loads(store[m.GHOST_STORAGE_KEY])
    expected = [round(v * 100, 2) for v in game_env.state.fish_yield_history]
    assert len(expected) == 6 and record["trace"]["values"] == expected and record["trace"]["turns"] == 6
    assert record["result"] == pytest.approx(game_env.state.damage_saved())
    assert ghost.load(record["trace"]) == record["trace"]  # already a clean shared trace


def test_a_worse_run_never_replaces_the_stored_best(game_env, store):
    m = game_env.module
    play(game_env, 8)
    m.maybe_update_ghost()
    first = store[m.GHOST_STORAGE_KEY]
    fresh = m.SettlementState()
    m.runstate.state = fresh
    for _ in range(6):
        fresh.advance_season()  # nothing bought: no damage avoided at all
    assert m.maybe_update_ghost() is False
    assert store[m.GHOST_STORAGE_KEY] == first


def test_the_baseline_is_fixed_at_page_load_so_the_ghost_never_chases_your_own_line(game_env, store):
    m = game_env.module
    play(game_env, 6)
    m.maybe_update_ghost()
    assert m.runstate.ghost_baseline is None and m.ghost_values(6) is None  # nothing was stored when this page loaded
    reload_page(m)
    assert m.ghost_values(6) == [v for v in (round(v * 100, 2) / 100.0 for v in game_env.state.fish_yield_history)]
    play(game_env, 4)
    m.maybe_update_ghost()  # a better stored record now, but the line on screen is still the one from page load
    assert len(m.ghost_values(10)) == 6 and m.runstate.ghost_best["trace"]["turns"] == 10


@pytest.mark.parametrize("make_ineligible", [
    lambda m, s: setattr(s, "daily", {"date": "2026-01-02", "seed": "x", "storms": [3], "done": False}),
    lambda m, s: s.workshop.__setitem__("funds", 450),
    lambda m, s: setattr(s, "chess_mode", True),
])
def test_custom_rule_daily_and_chess_runs_neither_record_nor_race_a_ghost(game_env, store, make_ineligible):
    m = game_env.module
    store[m.GHOST_STORAGE_KEY] = json.dumps(stored_record())
    reload_page(m)
    make_ineligible(m, game_env.state)
    play(game_env, 6)
    assert m.maybe_update_ghost() is False
    assert m.ghost_values(6) is None and m.ghost_sentence() == ""
    assert "not used on custom-rule" in m.ghost_note_text()
    assert json.loads(store[m.GHOST_STORAGE_KEY]) == stored_record()  # untouched


def test_the_graph_draws_a_labelled_dashed_ghost_behind_the_live_lines(game_env, store):
    m = game_env.module
    store[m.GHOST_STORAGE_KEY] = json.dumps(stored_record())
    reload_page(m)
    play(game_env, 5)
    svg = m.acidity_fish_history_svg()
    assert 'data-testid="ghost-line"' in svg and "Ghost: best run" in svg and 'class="ghost-polyline"' in svg
    assert svg.index("ghost-line") < svg.index('stroke="#4c9c6e"')  # behind the live fishing-yield line
    assert "faint long-dashed line is your best earlier run" in svg and "Ghost: " in svg.split('aria-label="')[1]


def test_the_ghost_line_stops_where_the_live_run_is_and_follows_the_graph_range(game_env, store):
    m = game_env.module
    store[m.GHOST_STORAGE_KEY] = json.dumps({"result": 5, "trace": ghost.make_trace([100] * 30)})
    reload_page(m)
    play(game_env, 12)
    full = m.ghost_values(len(game_env.state.fish_yield_history))
    assert len(full) == 12
    m.runstate.graph_range = "10"
    svg = m.acidity_fish_history_svg()
    points = svg.split('class="ghost-polyline"')[0].rsplit('points="', 1)[1].split('"')[0].split()
    assert len(points) == 10  # only the seasons in view


def test_the_sentence_says_ahead_behind_level_or_ended_in_seasons(game_env, store):
    m = game_env.module
    play(game_env, 5)
    live = [round(v * 100, 2) for v in game_env.state.fish_yield_history]
    store[m.GHOST_STORAGE_KEY] = json.dumps({"result": 5, "trace": ghost.make_trace([v - 10 for v in live])})
    reload_page(m)
    assert m.ghost_sentence() == "Ghost: you are 10% ahead of your best run at season 5."
    store[m.GHOST_STORAGE_KEY] = json.dumps({"result": 5, "trace": ghost.make_trace([v + 7 for v in live])})
    reload_page(m)
    assert m.ghost_sentence() == "Ghost: your best run was 7% ahead at season 5."
    store[m.GHOST_STORAGE_KEY] = json.dumps({"result": 5, "trace": ghost.make_trace(live)})
    reload_page(m)
    assert m.ghost_sentence() == "Ghost: level with your best run at season 5."
    store[m.GHOST_STORAGE_KEY] = json.dumps({"result": 5, "trace": ghost.make_trace(live[:3])})
    reload_page(m)
    assert m.ghost_sentence() == "Ghost: your best run ended before season 5."


def test_the_off_switch_hides_line_and_sentence_together_and_is_remembered(game_env, store):
    m = game_env.module
    store[m.GHOST_STORAGE_KEY] = json.dumps(stored_record())
    reload_page(m)
    play(game_env, 5)
    m.render()
    note, wrap = game_env.elements["ghost-note"], game_env.elements["ghost-toggle-wrap"]
    assert wrap.hidden is False and note.hidden is False and note.innerText.startswith("Ghost: ")
    assert "ghost-line" in game_env.elements["acidity-fish-graph"].innerHTML
    toggle = game_env.elements["ghost-toggle"]
    toggle.checked = False
    toggle.dispatch("change", SimpleNamespace(target=toggle))
    assert store[m.GHOST_PREF_KEY] == "0"
    assert note.hidden is True and note.innerText == "" and wrap.hidden is False  # the switch itself stays
    assert "ghost-line" not in game_env.elements["acidity-fish-graph"].innerHTML
    toggle.checked = True
    toggle.dispatch("change", SimpleNamespace(target=toggle))
    assert store[m.GHOST_PREF_KEY] == "1" and "ghost-line" in game_env.elements["acidity-fish-graph"].innerHTML


def test_with_no_stored_best_there_is_no_ghost_and_no_switch(game_env, store):
    m = game_env.module
    play(game_env, 5)
    m.render()
    assert game_env.elements["ghost-toggle-wrap"].hidden is True and game_env.elements["ghost-note"].hidden is True
    assert "ghost-line" not in game_env.elements["acidity-fish-graph"].innerHTML


@pytest.mark.parametrize("raw", [
    "not json", "[]", "null", '{"result": "x", "trace": 3}', '{"result": 5}',
    json.dumps({"result": float("nan"), "trace": ghost.make_trace([1, 2, 3])}),
    json.dumps({"result": 5, "trace": {"turns": 3, "values": [1, "a", None]}}),
    json.dumps({"result": 5, "trace": {"turns": 9, "values": list(range(6000))}}),
    json.dumps({"result": -4, "trace": ghost.make_trace([1, 2, 3])}),
    json.dumps({"result": 1e9, "trace": ghost.make_trace([1, 2, 3])}),
])
def test_hostile_stored_data_is_dropped_without_a_crash(game_env, store, raw):
    m = game_env.module
    store[m.GHOST_STORAGE_KEY] = raw
    assert m.load_ghost_record() is None
    reload_page(m)
    play(game_env, 5)
    m.render()
    assert "ghost-line" not in game_env.elements["acidity-fish-graph"].innerHTML


def test_a_long_run_is_thinned_by_the_shared_recorder_and_keeps_its_length(game_env, store):
    m = game_env.module
    state = game_env.state
    state.fish_yield_history = [0.5 + (i % 10) / 40 for i in range(300)]
    state.undampened_damage_total, state.cumulative_damage = 100.0, 10.0
    assert m.maybe_update_ghost() is True
    trace = json.loads(store[m.GHOST_STORAGE_KEY])["trace"]
    assert trace["turns"] == 300 and len(trace["values"]) <= ghost.MAX_LEN


def test_a_save_never_carries_the_ghost_and_old_saves_load_unchanged(game_env, store):
    m = game_env.module
    play(game_env, 6)
    m.maybe_update_ghost()
    saved = m.get_state()
    assert "ghost" not in json.dumps(saved).lower()
    assert m.load_state(json.loads(json.dumps(saved))) in (True, None)
    assert m.runstate.ghost_baseline is None  # loading a save does not touch the page-load baseline


def test_the_page_carries_the_note_and_the_switch_and_boot_loads_the_shared_module():
    from .pagefiles import GAME_DIR, game_css, page_text
    for page in ("index.html", "pc.html"):
        html = (GAME_DIR / page).read_text(encoding="utf-8")
        assert 'id="ghost-note"' in html and 'id="ghost-toggle"' in html and 'id="ghost-toggle-wrap"' in html
    boot = (GAME_DIR / "boot.js").read_text(encoding="utf-8")
    assert '"ghost.py"' in boot and '"tide_ghost.py"' in boot
    css = game_css()
    assert ".ghost-polyline" in css and "stroke-dasharray: 7 4" in css and 'html[data-theme="light"] .ghost-polyline' in css
    assert "min-height: 44px" in css.split(".ghost-toggle-label")[1].split("}")[0]
    assert "ghost.py" in page_text()
