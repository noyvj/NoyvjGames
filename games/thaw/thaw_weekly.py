"""Z-6: Thaw's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Thaw's modifiers are two of its own difficulty presets with a goal read from Region A: stay out of the critical tier on
Severe, or hold the temperature below the undampened path on Standard. Taking the challenge on picks the preset for you where
Thaw allows it (before round 1; a Severe run is already unranked and stays out of the community comparison). The progress
line and the "done" check read `region.acceleration_history`, `region.temperature_saved()` and `region.round_number`.
Nothing here changes a number, a save or a rule."""

import weekly as weekly_lib

import thaw_runstate as runstate
from thaw_model import cold_case_run, region
from thaw_rules import CRITICAL_ACCELERATION_FACTOR
from thaw_setup import can_set_difficulty, set_difficulty

SEVERE_CALM_ROUNDS = 24     # reach this round on Severe with no critical reading before it
SAVED_TARGET = 20.0         # degrees below the undampened path ...
SAVED_BY_ROUND = 24         # ... in this round or earlier, on Standard
WEEKLY_PRESETS = {"thaw_severe_calm": "severe", "thaw_standard_saved": "standard"}


def _wrong_preset(preset):
    return f"This challenge needs the {preset.capitalize()} preset: it is chosen in Run setup before round 1."


COLD_CASE_LINE = "The Cold Case starts warm, so it does not count for this challenge."


def check_severe_calm(ctx=None):
    if cold_case_run():  # GG-7
        return False, COLD_CASE_LINE, ""
    if runstate.difficulty != "severe":
        return False, _wrong_preset("severe"), ""
    history = region.acceleration_history
    played = region.round_number - 1
    if history and max(history) >= CRITICAL_ACCELERATION_FACTOR:
        return False, f"Severe: a round already read critical, so this region cannot show {SEVERE_CALM_ROUNDS - 1} calm rounds.", "Nothing is lost: a new run can try it again whenever you like."
    if region.round_number >= SEVERE_CALM_ROUNDS:
        return True, f"Severe: round {region.round_number} reached with no critical round.", ""
    return False, f"Severe: round {region.round_number} of {SEVERE_CALM_ROUNDS}, {played} calm so far.", ""


def check_standard_saved(ctx=None):
    if cold_case_run():  # GG-7
        return False, COLD_CASE_LINE, ""
    if runstate.difficulty != "standard":
        return False, _wrong_preset("standard"), ""
    saved = region.temperature_saved()
    if saved >= SAVED_TARGET and region.round_number <= SAVED_BY_ROUND:
        return True, f"Standard: {saved:.1f} degrees saved in round {region.round_number}.", ""
    if region.round_number > SAVED_BY_ROUND:
        return False, f"Standard: round {region.round_number} is past round {SAVED_BY_ROUND}, with {max(0.0, saved):.1f} degrees saved.", "Nothing is lost: a new run can try it again whenever you like."
    return False, f"Standard: {max(0.0, saved):.1f} of {SAVED_TARGET:.0f} degrees saved, round {region.round_number} of {SAVED_BY_ROUND}.", ""


def _make_apply(preset):
    def apply(ctx=None):
        if runstate.difficulty == preset:
            return ""
        if can_set_difficulty() and set_difficulty(preset):
            return f"The {preset.capitalize()} preset was chosen for you."
        return f"The {preset.capitalize()} preset can only be chosen before round 1, so it was left alone. Start a new run to choose it."

    return apply


weekly_adapter = weekly_lib.Adapter(
    "thaw",
    {"thaw_severe_calm": check_severe_calm, "thaw_standard_saved": check_standard_saved},
    {modifier: _make_apply(preset) for modifier, preset in WEEKLY_PRESETS.items()},
)
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge. Redraws once when it chose the preset."""
    if runstate.sandbox is not None:  # GG-8: the sandbox never counts toward the weekly challenge
        return
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
    if weekly_adapter.just_applied:
        render_fn()
