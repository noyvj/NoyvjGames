"""D-13 living harbour scene, GD-15 flood ripple/foam/shake and GD-16 boat traffic (tide_scene.py, tide_prefs.py, the
coastline renderer), plus the Settings switches that turn each one off."""
import json

import pytest

from .pagefiles import game_css, page_text


@pytest.fixture
def store(game_env, monkeypatch):
    values = {}
    monkeypatch.setattr(game_env.module, "_read_local_storage_item", lambda key: values.get(key))
    monkeypatch.setattr(game_env.module, "_write_local_storage_item", lambda key, value: values.__setitem__(key, value))
    return values


def scene(game_env):
    game_env.module.render()
    return game_env.elements["tide-scene"]._attributes


# ---- D-13: the sky, the water, the storm sky -------------------------------------------------------------------------
def test_the_sky_cycles_through_the_four_seasons_of_the_year(game_env):
    m = game_env.module
    assert [m.sky_for_season(n) for n in (1, 2, 3, 4, 5, 8, 9)] == [
        "spring", "summer", "autumn", "winter", "spring", "winter", "spring"]


def test_water_tint_follows_acidity_with_clear_cloudy_murky_bands(game_env):
    m = game_env.module
    assert [m.water_for_acidity(a) for a in (0, 4.9, 5, 14.9, 15, 80)] == ["clear", "clear", "cloudy", "cloudy", "murky", "murky"]


def test_render_sets_the_scene_attributes_from_the_live_state(game_env, store):
    game_env.state.season = 2
    game_env.state.acidity = 20.0
    attrs = scene(game_env)
    assert (attrs["data-living"], attrs["data-sky"], attrs["data-water"], attrs["data-storm"]) == ("on", "summer", "murky", "false")
    assert game_env.elements["tide-scene-caption"].innerText.startswith("Summer sky · murky water")


def test_a_storm_season_gives_a_stormy_sky_and_says_so_in_words(game_env, store):
    game_env.state.storm_mode = True
    game_env.state.season = game_env.module.coast_storm_interval(game_env.state.coastline)
    attrs = scene(game_env)
    assert attrs["data-storm"] == "true"
    assert "storm sky" in game_env.elements["tide-scene-caption"].innerText


def test_hatch_patterns_back_up_the_water_tint_in_the_stylesheet():
    css = game_css()
    assert '[data-water="cloudy"]::after' in css and '[data-water="murky"]::after' in css
    assert "repeating-linear-gradient(45deg" in css.split('[data-water="murky"]::after')[1][:400]


def test_the_living_scene_switch_hides_the_caption_and_the_overlays(game_env, store):
    store["tide-scene-living"] = "off"
    attrs = scene(game_env)
    assert attrs["data-living"] == "off"
    assert game_env.elements["tide-scene-caption"].hidden is True
    assert '.tide-scene[data-living="on"]' in game_css()  # every overlay rule is gated on the switch


# ---- GD-16: boats --------------------------------------------------------------------------------------------------
def test_boat_count_rises_with_yield_and_population_and_is_zero_in_a_crash(game_env):
    boats = game_env.module.boat_count
    assert boats(1.0, 100, False) == 4
    assert boats(0.9, 50, False) == 3
    assert boats(0.6, 120, False) == 3
    assert boats(0.6, 50, False) == 2
    assert boats(0.3, 50, False) == 1
    assert boats(1.0, 100, True) == 0


def test_a_fresh_harbour_shows_four_boats_and_no_hull(game_env, store):
    scene(game_env)
    layer = game_env.elements["tide-boats"].innerHTML
    assert layer.count("tide-boat tide-boat--") == 4 and "tide-hull" not in layer
    assert "4 boats out" in game_env.elements["tide-scene-caption"].innerText


def test_after_a_crash_the_boats_vanish_and_one_hull_stays(game_env, store):
    state = game_env.state
    state.fish_crash_open = True
    state.min_fish_yield_ever = 0.5
    scene(game_env)
    layer = game_env.elements["tide-boats"].innerHTML
    assert "tide-boat tide-boat--" not in layer and layer.count("tide-hull") == 1
    assert "no boats out" in game_env.elements["tide-scene-caption"].innerText
    # the stock recovers: the boats return, the hull is still there as a quiet reminder, nothing was lost
    state.fish_crash_open = False
    scene(game_env)
    layer = game_env.elements["tide-boats"].innerHTML
    assert layer.count("tide-boat tide-boat--") == 4 and layer.count("tide-hull") == 1


def test_the_boats_are_only_rebuilt_when_their_number_changes(game_env, store):
    scene(game_env)
    first = game_env.elements["tide-boats"].innerHTML
    game_env.elements["tide-boats"].innerHTML = "marker"
    scene(game_env)
    assert game_env.elements["tide-boats"].innerHTML == "marker"  # an unchanged scene is not redrawn (no animation restart)
    game_env.state.fish_crash_open = True
    scene(game_env)
    assert game_env.elements["tide-boats"].innerHTML != "marker" != first


def test_the_boats_switch_removes_boats_and_hull(game_env, store):
    store["tide-scene-boats"] = "off"
    game_env.state.min_fish_yield_ever = 0.3
    scene(game_env)
    assert game_env.elements["tide-boats"].innerHTML == ""


def test_boat_animation_is_off_under_reduced_motion():
    css = game_css()
    assert "@media (prefers-reduced-motion: reduce) { .tide-boat { animation: none; } }" in css
    assert 'html[data-reduced-motion="true"] .tide-boat { animation: none; }' in css


# ---- GD-15: ripple, foam, shake ----------------------------------------------------------------------------------------
def flood_next_row(game_env):
    """Pushes the sea up to just before the next row's threshold, renders, then crosses it with one advance."""
    state = game_env.state
    m = game_env.module
    game_env.module.render()
    dry = [row for row in range(m.COASTLINE_ROWS) if m.tile_row_state(row, state.sea_level, state.coastline) != m.FLOODED]
    state.sea_level = m.row_flood_threshold(dry[0], state.coastline) - 0.01
    m.render()
    state.sea_level = m.row_flood_threshold(dry[0], state.coastline) + 0.01
    m.render()
    return dry[0]


def tiles_of_row(game_env, row):
    return [t for t in game_env.elements["coastline-grid"].children if t.id.startswith(f"coastline-tile-{row}-")]


def test_a_newly_flooded_row_ripples_in_column_order_with_a_foam_edge(game_env, store):
    row = flood_next_row(game_env)
    tiles = tiles_of_row(game_env, row)
    assert len(tiles) == 8
    for col, tile in enumerate(tiles):
        assert "coastline-flash" in tile.className and "coastline-foam" in tile.className
        assert f"coastline-ripple--c{col}" in tile.className
    delays = [int(line.split("animation-delay:")[1].split("ms")[0]) for line in game_css().splitlines() if ".coastline-ripple--c" in line]
    assert delays == sorted(delays) and len(set(delays)) == 8  # one later start per column: they ripple in sequence


def test_the_ripple_switch_keeps_the_flash_but_drops_ripple_and_foam(game_env, store):
    store["tide-flood-ripple"] = "off"
    row = flood_next_row(game_env)
    for tile in tiles_of_row(game_env, row):
        assert "coastline-flash" in tile.className
        assert "coastline-ripple" not in tile.className and "coastline-foam" not in tile.className


def test_a_flood_gives_one_short_shake_that_removes_itself(game_env, store):
    flood_next_row(game_env)
    grid = game_env.elements["coastline-grid"]
    assert "coastline-grid--shake" in grid.classList
    game_env.timers.flush()
    assert "coastline-grid--shake" not in grid.classList


def test_shake_has_its_own_switch_and_obeys_reduce_motion(game_env, store, monkeypatch):
    store["tide-flood-shake"] = "off"
    flood_next_row(game_env)
    assert "coastline-grid--shake" not in game_env.elements["coastline-grid"].classList
    store["tide-flood-shake"] = "on"
    monkeypatch.setattr(game_env.module, "motion_reduced", lambda: True)
    assert game_env.module._shake_scene() is False


def test_no_flash_effects_on_an_unchanged_coastline(game_env, store):
    game_env.module.render()
    game_env.module.render()
    assert all("coastline-ripple" not in t.className for t in game_env.elements["coastline-grid"].children)
    assert "coastline-grid--shake" not in game_env.elements["coastline-grid"].classList


def test_flood_animations_are_dropped_under_reduced_motion():
    css = game_css()
    assert "@media (prefers-reduced-motion: reduce) {\n  .coastline-flash, .coastline-flash.coastline-ripple, .coastline-grid--shake" in css
    assert 'html[data-reduced-motion="true"] .coastline-flash.coastline-ripple' in css
    assert "@keyframes coastline-foam" in css and "@keyframes coastline-shake" in css


# ---- the Settings switches -------------------------------------------------------------------------------------------
def test_every_effect_has_a_default_on_switch_stored_per_browser(game_env, store):
    m = game_env.module
    assert [p[0] for p in m.SCENE_PREFS] == ["living", "boats", "ripple", "shake", "netcast"]
    assert all(m.pref_on(p[0]) for p in m.SCENE_PREFS)
    m.set_pref("boats", False)
    assert store["tide-scene-boats"] == "off" and not m.pref_on("boats")
    m.reset_scene_prefs()
    assert all(m.pref_on(p[0]) for p in m.SCENE_PREFS)


def test_the_switch_changes_never_enter_a_save(game_env, store):
    game_env.module.set_pref("living", False)
    assert "tide-scene-living" not in json.dumps(game_env.module.get_state())


def test_settings_rows_are_built_once_into_the_empty_container(game_env, store):
    box = game_env.elements["tide-extra-settings"]
    assert len(box.children) == 5
    game_env.module.build_scene_settings()
    assert len(box.children) == 5  # a second call adds nothing
    html = " ".join(child.innerHTML for child in box.children)
    for pref_id in ("living", "boats", "ripple", "shake", "netcast"):
        assert f'id="scene-pref-{pref_id}"' in html


def test_page_has_the_scene_id_the_boards_container_and_the_extra_settings_slot():
    text = page_text()
    assert 'id="tide-scene"' in text and 'id="tide-boards"' in text and 'id="tide-extra-settings"' in text


def test_the_settings_reset_calls_the_python_reset():
    assert "on_reset_scene_prefs" in page_text()


# ---- FY-21: fish follow the fishing yield, and the picture reads as words ----------------------------------------------
def test_fish_in_the_scene_follow_the_fishing_yield(game_env, store):
    count = game_env.module.fish_count
    assert [count(y) for y in (1.0, 0.75, 0.5, 0.1, 0.0)] == [6, 5, 3, 1, 0]
    scene(game_env)
    assert game_env.elements["tide-fish"].innerHTML.count("tide-live-fish--") == 6
    assert "6 of 6 fish in view" in game_env.elements["tide-scene-caption"].innerText


def test_the_scene_is_a_labelled_picture_only_while_it_is_on(game_env, store):
    attrs = scene(game_env)
    assert attrs["aria-hidden"] == "false" and attrs["role"] == "img"
    assert attrs["aria-label"].startswith("Harbour picture: Spring sky")
    store["tide-scene-living"] = "off"
    assert scene(game_env)["aria-hidden"] == "true"
    assert '.tide-scene[data-living="off"] .tide-fish { display: none; }' in game_css()
