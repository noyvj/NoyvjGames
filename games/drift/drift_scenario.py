"""I-2 Scenario Builder: pick starting capacity, income, how fast pressure grows and a horizon; the choices make a short
code anyone can load before round 1. A scenario is an Atlas-style start ("custom:SC-......-X" in region.atlas_region),
tagged like Planner assist, and it earns no records, achievements, collection entries or Legacy Points."""

import json

from js import document

import drift_runstate as runstate
from drift_model_region import region
from drift_rules import (
    CUSTOM_PREFIX, SCENARIO_FIELDS, encode_scenario, is_custom_id, scenario_code, start_profile,
)
from drift_assist import tag_legacy_run
from drift_collection import AFTER_ROUND_HOOKS
from drift_undo import _take_round_start_snapshot


def scenario_options():
    """What the sliders offer, for scenario.js: [{"key", "label", "choices": [text, ...], "start": index}]."""
    return json.dumps([
        {"key": key, "label": label, "choices": [fmt.format(v) for v in values], "start": start}
        for key, label, values, fmt, start in SCENARIO_FIELDS
    ])


def start_scenario(code):
    """Start this region from a scenario code. Returns (ok, message); nothing changes when it fails."""
    code = scenario_code(code)
    if code is None:
        return False, "That is not a scenario code. Check it letter by letter (it looks like SC-222222-K)."
    if not region.apply_atlas(CUSTOM_PREFIX + code):
        return False, ("A scenario is chosen when a new region starts: before round 1 and before anything is bought. "
                       "Use New Game on the opening screen to start one.")
    tag_legacy_run()
    runstate.round_start_snapshot = _take_round_start_snapshot()
    return True, scenario_status_text()


def build_scenario(indexes_json):
    """Start the scenario the sliders describe (a JSON list of choice numbers). Returns (ok, message)."""
    try:
        code = encode_scenario(json.loads(indexes_json))
    except (TypeError, ValueError):
        code = None
    return start_scenario(code) if code else (False, "Those choices are not available.")


def current_scenario_code():
    return region.atlas_region[len(CUSTOM_PREFIX):] if is_custom_id(region.atlas_region) else ""


def scenario_status_text():
    profile = start_profile(region.atlas_region)
    built = ", ".join(f"{amount:.0f} {kind}" for kind, amount in profile["capacity"].items() if amount) or "nothing built"
    horizon = profile["horizon"]
    done = len(region.wellbeing_log)
    end = (f" At the horizon (round {horizon}) wellbeing was {region.wellbeing_log[horizon - 1]:.0f}."
           if done >= horizon else f" Horizon: round {horizon}.")
    return (
        f"Custom scenario {current_scenario_code()}: {profile['income']:.0f} income a round, {built}, pressure grows at "
        f"{profile['severity_rate']:g}x.{end} Custom runs do not count towards bests, achievements or Legacy Points."
    )


def note_horizon(completed_round):
    if not is_custom_id(region.atlas_region) or completed_round != start_profile(region.atlas_region)["horizon"]:
        return None
    return f"Scenario horizon reached: wellbeing {region.wellbeing_score():.0f} after {completed_round} rounds."


def render_scenario():
    button = document.getElementById("scenario-toggle-button")
    button.hidden = not (region.can_set_start() or is_custom_id(region.atlas_region))
    if is_custom_id(region.atlas_region):
        document.getElementById("atlas-status").innerText = scenario_status_text()


AFTER_ROUND_HOOKS.append(note_horizon)
