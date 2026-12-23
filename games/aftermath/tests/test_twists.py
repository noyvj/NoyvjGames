"""GE-24: starting twists (Rich Start, Fortified Slum, Steady Hands, or a surprise fixed by the run number)."""

import json
from pathlib import Path

from .pagefiles import page_text

GAME_DIR = Path(__file__).resolve().parent.parent


def _pick(game_env, value):
    game_env.elements["twist-select"].value = value
    game_env.elements["twist-select"].dispatch("change", None)


def test_rich_start_adds_resources_and_locks_growth(game_env):
    m = game_env.module
    base = game_env.run.resources
    assert game_env.run.set_twist("rich_start") is True
    assert game_env.run.resources == base + 60
    assert game_env.run.starting_resources == base + 60
    assert game_env.run.growth_locked() is True
    assert game_env.run.invest_growth() is False
    assert game_env.run.step_units("growth", "max") == 0
    assert game_env.run.growth_capacity == 0
    m.render()
    assert game_env.elements["growth-invest-button"].disabled is True
    assert game_env.elements["growth-invest-button"].innerText == "Growth is locked this run (Rich Start)"


def test_fortified_slum_adds_resilience_and_the_first_growth_unit_pays_nothing(game_env):
    run = game_env.run
    base_resilience = run.resilience_capacity
    run.set_twist("fortified_slum")
    assert run.resilience_capacity == base_resilience + 2
    assert run.growth_income() == 0
    run.resources = 500
    run.invest_growth()
    assert run.growth_capacity == 1 and run.growth_income() == 0
    run.invest_growth()
    assert run.growth_capacity == 2 and run.growth_income() == 8
    before = run.resources
    run.resolve_next_event()
    # income of one paying unit (8) was added before the event's damage
    assert run.event_log[0]["damage"] > 0
    assert run.resources == before + 8 - run.event_log[0]["damage"]


def test_steady_hands_trades_resources_for_a_growth_unit(game_env):
    run = game_env.run
    base = run.resources
    run.set_twist("steady_hands")
    assert run.resources == base - 30 and run.growth_capacity == 1
    assert run.growth_income() == 8


def test_choosing_a_twist_again_never_stacks(game_env):
    run = game_env.run
    base, resilience = run.resources, run.resilience_capacity
    run.set_twist("rich_start")
    run.set_twist("fortified_slum")
    assert run.resources == base and run.resilience_capacity == resilience + 2
    run.set_twist("none")
    assert run.resources == base and run.resilience_capacity == resilience and run.twist == "none"
    run.set_twist("steady_hands")
    run.set_twist("steady_hands")
    assert run.resources == base - 30 and run.growth_capacity == 1


def test_a_twist_cannot_change_once_the_run_is_under_way(game_env):
    run = game_env.run
    run.invest_resilience()
    assert run.can_change_options() is False
    assert run.set_twist("rich_start") is False and run.twist == "none"
    fresh = game_env.module.RunState()
    fresh.resolve_next_event()
    assert fresh.set_twist("rich_start") is False


def test_a_challenge_run_ignores_twists(game_env):
    m = game_env.module
    run = m.RunState(normalised=True, draw=3)
    assert run.set_twist("rich_start") is False and run.twist == "none"


def test_surprise_is_fixed_by_the_run_number_and_never_none(game_env):
    m = game_env.module
    picks = {n: m.twist_for_run_number(n) for n in range(1, 40)}
    assert all(key in m.TWISTS and key != "none" for key in picks.values())
    assert picks == {n: m.twist_for_run_number(n) for n in range(1, 40)}
    assert len(set(picks.values())) == 3
    assert m.resolve_twist_choice("surprise", 5) == m.twist_for_run_number(5)
    assert m.resolve_twist_choice("bogus", 5) == "none"
    assert m.resolve_twist_choice(None, 5) == "none"


def test_the_select_changes_the_untouched_run_and_describes_it(game_env):
    base = game_env.run.resources
    _pick(game_env, "rich_start")
    assert game_env.run.twist == "rich_start" and game_env.run.resources == base + 60
    assert "+60 resources" in game_env.elements["twist-blurb"].innerText
    assert game_env.elements["run-options-status"].innerText == "Active in this run: Rich Start."
    _pick(game_env, "none")
    assert game_env.run.resources == base
    assert game_env.elements["run-options-status"].innerText == "No run options are active in this run."


def test_surprise_in_the_select_names_the_twist_before_the_run(game_env):
    _pick(game_env, "surprise")
    key = game_env.module.twist_for_run_number(game_env.run.run_number)
    assert game_env.run.twist == key
    text = game_env.elements["twist-blurb"].innerText
    assert text.startswith(f"Surprise me: run {game_env.run.run_number} gets ")
    assert game_env.module.TWISTS[key]["label"] in text
    # it stays on "surprise" after a redraw rather than flipping to the resolved name
    assert game_env.elements["twist-select"].value == "surprise"


def test_the_select_locks_once_the_run_is_under_way(game_env):
    _pick(game_env, "rich_start")
    game_env.resolve_event()
    assert game_env.elements["twist-select"].disabled is True
    _pick(game_env, "none")
    assert game_env.run.twist == "rich_start"
    assert game_env.elements["twist-blurb"].innerText.startswith("This run began with Rich Start")


def test_a_new_run_reads_the_select_and_a_scenario_change_keeps_the_twist(game_env):
    _pick(game_env, "fortified_slum")
    game_env.elements["scenario-select"].value = "coastal"
    game_env.elements["scenario-select"].dispatch("change", None)
    assert game_env.run.scenario == "coastal" and game_env.run.twist == "fortified_slum"
    for _ in range(7):
        game_env.resolve_event()
    assert game_env.run.is_complete()
    assert game_env.elements["twist-select"].disabled is False  # between runs: it picks the next run's twist
    _pick(game_env, "steady_hands")
    assert game_env.run.twist == "fortified_slum"  # the finished run is not changed
    game_env.start_new_run()
    assert game_env.run.twist == "steady_hands" and game_env.run.growth_capacity >= 1


def test_the_twist_round_trips_through_a_save(game_env):
    m = game_env.module
    assert "twist" not in m.get_state()
    _pick(game_env, "rich_start")
    game_env.resolve_event()
    saved = m.get_state()
    assert saved["twist"] == "rich_start"
    resources, starting = game_env.run.resources, game_env.run.starting_resources
    game_env.run.twist = "none"
    m.load_state(saved)
    assert game_env.run.twist == "rich_start"
    assert game_env.run.resources == resources
    assert game_env.run.starting_resources == starting  # the twist's +60 counts as part of the start
    m.load_state(saved)  # loading the same save twice gives the same run as loading it once
    assert game_env.run.starting_resources == starting and game_env.run.resources == resources


def test_an_old_save_without_the_key_and_a_bad_value_load_as_no_twist(game_env):
    m = game_env.module
    saved = m.get_state()
    m.load_state(saved)
    assert game_env.run.twist == "none"
    saved["twist"] = "free_money"
    m.load_state(saved)
    assert game_env.run.twist == "none"
    saved["twist"] = 7
    m.load_state(saved)
    assert game_env.run.twist == "none"


def test_the_page_holds_only_the_empty_panel_and_the_python_builds_the_controls(game_env):
    for page in ("index.html", "pc.html"):
        html = page_text(page)
        assert html.count('id="run-options-panel"') == 1 and html.count('id="run-options-body"') == 1, page
        assert 'id="twist-select"' not in html  # built by aftermath_runoptions.build_run_options (keeps index.html small)
    for element_id in ("twist-select", "twist-blurb", "run-options-status"):
        assert element_id in game_env.elements, element_id
    select = game_env.elements["twist-select"]
    assert select.getAttribute("aria-label") == "Starting twist"
    values = [child.getAttribute("value") for child in select.children]
    assert values == ["none", "rich_start", "fortified_slum", "steady_hands", "surprise"]
    assert select._listeners["change"], "game.py must wire the select's change event"
    config = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
    members = [m for comp in config["composites"] for m in comp["members"]]
    assert "#run-options-panel" in members  # Desktop: the panel is a window, not left floating
