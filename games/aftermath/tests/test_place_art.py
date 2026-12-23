"""E-8: place art (the settlement picture follows the scenario) and the per-event weather overlay."""

import re

from .pagefiles import game_css

PLACES = ("classic", "coastal", "inland", "urban", "san_francisco", "houston", "phoenix", "chicago", "heat_season")


def _classes(game_env):
    return game_env.elements["settlement-visual"].classList


def test_every_scenario_has_a_place_with_a_label_and_a_glyph(game_env):
    m = game_env.module
    assert set(m.PLACE_ART) == set(m.SCENARIOS) == set(PLACES)
    assert all(label and glyph for label, glyph in m.PLACE_ART.values())
    assert len({label for label, _g in m.PLACE_ART.values()}) == len(PLACES)
    assert m.place_art_for("coastal") == ("coastal", "Coastal harbor", m.PLACE_ART["coastal"][1])
    assert m.place_art_for("bogus")[0] == "classic" and m.place_art_for("houston", custom=True)[0] == "classic"


def test_the_art_class_and_tooltip_follow_the_scenario(game_env):
    m = game_env.module
    m.render()
    assert _classes(game_env).contains("settlement-visual--place-classic")
    for scenario in ("coastal", "urban", "phoenix"):
        game_env.elements["scenario-select"].value = scenario
        game_env.elements["scenario-select"].dispatch("change", None)
        assert game_env.run.scenario == scenario
        assert _classes(game_env).contains(f"settlement-visual--place-{scenario}")
        assert not any(_classes(game_env).contains(f"settlement-visual--place-{other}") for other in PLACES if other != scenario)
        assert game_env.elements["settlement-visual"].title == m.PLACE_ART[scenario][0]
        assert game_env.elements["settlement-place-mark"].innerText == m.PLACE_ART[scenario][1]
        assert game_env.elements["settlement-place-mark"].getAttribute("aria-hidden") == "true"


def test_a_hand_built_schedule_gets_the_mixed_settlement(game_env):
    m = game_env.module
    m.run = m.RunState(scenario="coastal", custom_events=["flood", "storm", "heatwave"], custom_name="Mine")
    m.render()
    assert _classes(game_env).contains("settlement-visual--place-classic")


def test_the_place_look_is_art_only_so_the_numbers_do_not_change(game_env):
    m = game_env.module
    a, b = m.RunState(run_number=3, scenario="coastal"), m.RunState(run_number=3, scenario="coastal")
    m.run = a
    m.render()
    m.run = b
    m.render()
    a.resolve_next_event()
    b.resolve_next_event()
    assert a.event_log == b.event_log


def test_each_resolved_event_lays_its_weather_over_the_art_for_a_moment(game_env):
    m = game_env.module
    expected = {"flood": "rain", "storm": "storm", "heatwave": "heat", "heat_mortality": "heat",
                "supply_chain": "haze", "infrastructure_failure": "haze", "civil_unrest": "haze"}
    assert m.WEATHER_OVERLAY == expected
    game_env.resolve_event()  # run 1 opens with a flood
    weather = game_env.elements["settlement-weather"]
    assert weather.classList.contains("weather--rain") and weather.getAttribute("aria-hidden") == "true"
    game_env.timers.flush()
    assert not weather.classList.contains("weather--rain")
    game_env.resolve_event()  # then a heatwave
    assert weather.classList.contains("weather--heat")
    assert m.WEATHER_OVERLAY_MS == 2400


def test_every_event_type_has_an_overlay_and_a_css_rule():
    css = game_css()
    from aftermath_variants import WEATHER_OVERLAY
    for name in set(WEATHER_OVERLAY.values()):
        assert f".settlement-weather.weather--{name}" in css, name
    for place in PLACES[1:]:  # the classic settlement is the base art: it needs no override
        assert f".settlement-visual--place-{place} .settlement-visual-sky" in css, place
        assert f".settlement-visual--place-{place} .settlement-visual-ground" in css, place


def test_reduced_motion_and_the_effects_switch_remove_the_overlay(game_env):
    m = game_env.module
    for key, value in (("aftermath-reduced-motion", "true"), ("aftermath-effects", "false")):
        game_env.local_storage.setItem(key, value)
        m.run = m.RunState()
        m.render()
        game_env.resolve_event()
        weather = game_env.elements.get("settlement-weather")
        assert weather is None or not any(weather.classList.contains(f"weather--{n}") for n in ("rain", "storm", "heat", "haze")), key
        game_env.local_storage.removeItem(key)
    css = game_css()
    assert 'html[data-effects="false"] .settlement-weather' in css and 'html[data-reduced-motion="true"] .settlement-weather' in css
    assert re.search(r"@media \(prefers-reduced-motion: reduce\) \{ \.settlement-weather \{ display: none; \} \}", css)


def test_a_page_without_the_art_still_resolves_events(game_env):
    m = game_env.module
    real = m._el
    m._el = lambda element_id: None if element_id == "settlement-visual" else real(element_id)
    m.render()
    game_env.resolve_event()
    assert len(m.run.event_log) == 1


def test_a_quick_second_event_replaces_the_weather_instead_of_stacking(game_env):
    game_env.resolve_event()  # flood: rain
    game_env.resolve_event()  # heatwave, before the rain's timer has fired
    weather = game_env.elements["settlement-weather"]
    assert weather.classList.contains("weather--heat") and not weather.classList.contains("weather--rain")


def test_the_desktop_script_opens_the_run_options_window_by_default():
    from .pagefiles import GAME_DIR
    text = (GAME_DIR / "pc.js").read_text(encoding="utf-8")
    assert '"run-options-panel"' in text.split("DOMContentLoaded", 1)[1]
