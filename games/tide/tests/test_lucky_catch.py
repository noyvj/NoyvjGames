"""GD-13 Lucky Catch: a shoal waits after every third resolved season, the player casts the net, the haul follows the
fishing yield and the species arrive in a fixed, visible order. There is no dice anywhere (engine in tide_model_extras.py,
collection and board in tide_catch.py)."""
import copy
import json
import re
from pathlib import Path

import pytest

from .pagefiles import game_css
from .test_reef_builder import Click, Target, click

GAME_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture
def store(game_env, monkeypatch):
    values = {}
    monkeypatch.setattr(game_env.module, "_read_local_storage_item", lambda key: values.get(key))
    monkeypatch.setattr(game_env.module, "_write_local_storage_item", lambda key, value: values.__setitem__(key, value))
    return values


def at_season(game_env, season):
    game_env.state.season = season


def test_a_shoal_comes_after_every_third_resolved_season_and_waits(game_env):
    state = game_env.state
    due = []
    for season in range(1, 11):
        state.season = season
        due.append(state.catch_due())
    assert due == [0, 0, 0, 1, 1, 1, 2, 2, 2, 3]  # unclaimed shoals wait; none is lost


def test_seasons_until_the_next_shoal_counts_down_to_zero_then_resets_after_a_cast(game_env, store):
    state = game_env.state
    at_season(game_env, 1)
    assert state.catch_seasons_until() == 3
    at_season(game_env, 3)
    assert state.catch_seasons_until() == 1
    at_season(game_env, 4)
    assert state.catch_seasons_until() == 0
    game_env.module.cast_the_net()
    assert state.catch_due() == 0 and state.catch_seasons_until() == 3


def test_the_haul_is_35_at_full_yield_and_shrinks_with_the_stock_but_never_below_five(game_env, monkeypatch):
    state = game_env.state
    assert state.catch_haul() == 35
    for fish_yield, haul in ((0.5, 18), (0.7, 24), (0.2, 7), (0.05, 5)):
        monkeypatch.setattr(state, "fish_yield_multiplier", lambda y=fish_yield: y)
        assert state.catch_haul() == haul


def test_casting_adds_the_haul_logs_the_species_and_uses_up_the_shoal(game_env, store):
    state = game_env.state
    at_season(game_env, 4)
    funds = state.funds
    species = game_env.module.cast_the_net()
    assert species == "sardine"
    assert state.funds == funds + 35 and state.catch_species == ["sardine"] and state.catch_due() == 0
    assert any("+35 lucky catch" in line and "sardine" in line for line in state.ticker_log)
    assert game_env.module.cast_the_net() is None and state.funds == funds + 35  # nothing waiting: nothing happens


def test_the_species_arrive_in_the_fixed_listed_order_across_runs(game_env, store):
    m = game_env.module
    order = [s[0] for s in m.FISH_SPECIES]
    assert len(order) == 12 and len(set(order)) == 12
    got = []
    for n in range(1, 13):
        game_env.state.catch_species = []  # a new run each time: the browser's collection carries on
        at_season(game_env, 4)
        got.append(m.cast_the_net())
    assert got == order
    assert json.loads(store["tide-fish-collection"]) == order
    game_env.state.catch_species = []
    at_season(game_env, 4)
    assert m.cast_the_net() == "sardine"  # everything collected: the rotation simply starts again


def test_what_the_next_cast_brings_is_named_on_the_board_before_it_is_cast(game_env, store):
    at_season(game_env, 4)
    game_env.module.render()
    assert "logs Sardine" in game_env.elements["catch-board-body"].innerHTML
    game_env.module.cast_the_net()
    game_env.module.render()
    assert "Fish collection: 1 of 12" in game_env.elements["catch-board-body"].innerHTML


def test_unknown_species_ids_are_refused_by_the_engine(game_env):
    at_season(game_env, 4)
    assert game_env.state.cast_net("kraken") is None
    assert game_env.state.catch_species == []


def test_the_collection_merge_is_a_union_and_loading_twice_changes_nothing(game_env, store):
    m = game_env.module
    assert m.merge_collection(["cod", "sardine", "kraken"]) == ["sardine", "cod"]
    assert m.merge_collection(["cod"]) == ["sardine", "cod"]
    assert m.merge_collection([]) == ["sardine", "cod"]


@pytest.mark.parametrize("raw", ["not json", "42", '{"a": 1}', '[1, 2]', '["cod", 5]', ""])
def test_a_damaged_stored_collection_reads_as_empty(game_env, store, raw):
    store["tide-fish-collection"] = raw
    assert game_env.module.load_collection() == []


def test_save_carries_the_catch_only_once_the_net_was_cast_and_round_trips(game_env, store):
    m = game_env.module
    assert "catch" not in m.get_state()
    at_season(game_env, 7)
    m.cast_the_net()
    m.cast_the_net()
    data = copy.deepcopy(m.get_state())
    assert data["catch"] == ["sardine", "herring"]
    game_env.state.catch_species = []
    store.clear()
    m.load_state(copy.deepcopy(data))
    m.load_state(copy.deepcopy(data))
    assert game_env.state.catch_species == ["sardine", "herring"]
    assert json.loads(store["tide-fish-collection"]) == ["sardine", "herring"]  # a save moves the collection to a new browser


def test_a_catch_that_was_cast_cannot_be_cast_again_after_a_reload(game_env, store):
    m = game_env.module
    at_season(game_env, 4)
    m.cast_the_net()
    data = copy.deepcopy(m.get_state())
    m.load_state(data)
    assert game_env.state.catch_due() == 0


@pytest.mark.parametrize("bad", [None, "cod", 5, {"x": 1}, [1, None, "kraken"], ["cod", "nope"]])
def test_damaged_catch_data_keeps_only_known_species(game_env, store, bad):
    m = game_env.module
    data = copy.deepcopy(m.get_state())
    data["catch"] = bad
    assert m.load_state(data) is True
    assert game_env.state.catch_species == (["cod"] if bad == ["cod", "nope"] else [])


def test_an_old_save_without_the_key_loads_with_no_casts(game_env, store):
    m = game_env.module
    game_env.state.catch_species = ["cod"]
    data = copy.deepcopy(m.get_state())
    del data["catch"]
    m.load_state(data)
    assert game_env.state.catch_species == []


def test_the_cast_button_is_disabled_until_a_shoal_waits_and_says_when(game_env, store):
    game_env.module.render()
    html = game_env.elements["catch-board-body"].innerHTML
    assert 'id="catch-cast-button"' in html and 'aria-disabled="true"' in html and "No shoal yet (3 to go)" in html
    at_season(game_env, 4)
    game_env.module.render()
    html = game_env.elements["catch-board-body"].innerHTML
    assert "Cast the net</button>" in html and "aria-disabled" not in html.split('id="catch-cast-button"')[1].split(">")[0]


def test_clicking_cast_the_net_pays_logs_announces_and_plays_the_net_animation_then_stops(game_env, store):
    m = game_env.module
    at_season(game_env, 4)
    m.render()
    funds = game_env.state.funds
    click(game_env, "catch-cast")
    assert game_env.state.funds == funds + 35
    html = game_env.elements["catch-board-body"].innerHTML
    assert "+35 lucky catch: Sardine logged. New for the collection!" in html
    assert 'class="catch-net catch-net--cast"' in html
    assert game_env.elements["season-announcer"].innerText.startswith("+35 lucky catch")
    assert len(game_env.timers.pending) >= 1
    game_env.timers.flush()
    m.render()
    assert 'class="catch-net"' in game_env.elements["catch-board-body"].innerHTML


def test_the_net_animation_has_a_switch_and_respects_reduced_motion(game_env, store, monkeypatch):
    m = game_env.module
    store["tide-catch-anim"] = "off"
    at_season(game_env, 4)
    m.render()
    click(game_env, "catch-cast")
    assert "catch-net--cast" not in game_env.elements["catch-board-body"].innerHTML
    store["tide-catch-anim"] = "on"
    game_env.state.season = 7
    monkeypatch.setattr(m, "motion_reduced", lambda: True)
    m.render()
    click(game_env, "catch-cast")
    assert "catch-net--cast" not in game_env.elements["catch-board-body"].innerHTML
    css = game_css()
    assert '[data-reduced-motion="true"] .catch-net--cast { animation: none; }' in css


def test_clicking_with_nothing_waiting_is_harmless(game_env, store):
    game_env.module.render()
    funds = game_env.state.funds
    click(game_env, "catch-cast")
    assert game_env.state.funds == funds
    game_env.elements["tide-boards"].dispatch("click", Click(Target()))  # a click on no button
    game_env.elements["tide-boards"].dispatch("click", None)
    assert game_env.state.funds == funds


def test_nothing_in_the_catch_code_is_random():
    for name in ("tide_catch.py", "tide_model_extras.py", "tide_rivals.py", "tide_reef.py", "tide_boards.py"):
        source = (GAME_DIR / name).read_text(encoding="utf-8")
        assert not re.search(r"import random|from random|random\.|Math\.random|shuffle|choice\(", source), name
