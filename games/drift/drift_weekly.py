"""Z-6: Drift's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Drift's modifiers are three of its own difficulty tiers (Standard, Rigorous, Demanding) paired with a round limit for a
milestone the region already tracks: Thriving, or integration turning net-positive. Taking the challenge on picks the tier
for you where Drift lets it be picked (Demanding only before round 1); the card's progress line and the "done" check read
`region.thriving_round` and `region.net_positive_round`. Nothing here changes a number, a save or a rule."""

import weekly as weekly_lib

import drift_runstate as runstate
from drift_model_region import region
from drift_rules import is_custom_id
from drift_tiers import apply_tier, current_tier_id, tier_available, tier_name

# modifier id -> (tier, the milestone, round limit)
WEEKLY_MODIFIERS = {
    "drift_standard_thriving": ("standard", "thriving", 16),
    "drift_rigorous_net_positive": ("rigorous", "net_positive", 14),
    "drift_demanding_thriving": ("demanding", "thriving", 12),
}
MILESTONE_WORDS = {"thriving": "Thriving", "net_positive": "a net-positive integration"}


def _reached_round(milestone):
    return region.thriving_round if milestone == "thriving" else region.net_positive_round


def _make_check(tier, milestone, limit):
    label, word = tier_name(tier), MILESTONE_WORDS[milestone]

    def check(ctx=None):
        if is_custom_id(region.atlas_region):
            return False, "A custom scenario does not count for the weekly challenge.", ""
        if current_tier_id() != tier:
            return False, f"This challenge needs the {label} tier: choose it under Difficulty.", ""
        reached = _reached_round(milestone)
        if reached is not None and reached <= limit:
            return True, f"{label} tier: {word} reached in round {reached} (the limit was round {limit}).", ""
        if reached is not None or region.round_number > limit:
            return False, f"{label} tier: round {region.round_number} is past the round {limit} limit for this region.", "Nothing is lost: a new region can try it again whenever you like."
        return False, f"{label} tier: round {region.round_number}. {word} is not reached yet (round {limit} or earlier).", ""

    return check


def _make_apply(tier):
    label = tier_name(tier)

    def apply(ctx=None):
        if current_tier_id() == tier:
            return ""
        if not tier_available(tier):
            return f"The {label} tier needs Crisis Start, which can only be chosen before round 1. Start a new region and choose it first."
        ok, message = apply_tier(tier)
        if ok:
            runstate.tier_note_text = message
            return f"The {label} tier was chosen for you."
        return f"The {label} tier could not be chosen right now: {message}"

    return apply


weekly_adapter = weekly_lib.Adapter(
    "drift",
    {modifier: _make_check(*parts) for modifier, parts in WEEKLY_MODIFIERS.items()},
    {modifier: _make_apply(parts[0]) for modifier, parts in WEEKLY_MODIFIERS.items()},
)
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge. Redraws once when it chose the tier."""
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
    if weekly_adapter.just_applied:
        render_fn()
