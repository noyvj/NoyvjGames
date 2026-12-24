"""Z-6: Grid's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Grid's modifiers are campaign levels it already has: Coal town, Old guard and Net-zero grid. Taking the challenge on starts that
level for you when nothing has been built yet (a campaign run is never filed in the career, so it is unranked like any
other); the card's progress line reads the level's own state, and the week is recorded as done when the level says "won".
Nothing here changes a number, a save or a rule: the level and its goal are the campaign's own."""

import weekly as weekly_lib

import grid_runstate as runstate
from grid_campaign import CAMPAIGN_LEVELS, goal_text

WEEKLY_LEVELS = {
    "grid_level_coal_town": "coal_town",
    "grid_level_old_guard": "old_guard",
    "grid_level_net_zero_grid": "net_zero_grid",
}


def _make_check(level_id):
    level = CAMPAIGN_LEVELS[level_id]

    def check(ctx=None):
        state = runstate.state
        if state.campaign_level != level_id:
            return False, f"Open the {level['name']} level from the Campaign panel to begin.", ""
        played = max(0, state.round_number - 1)
        if state.campaign_result == "won":
            return True, f"{level['name']}: goal reached in round {state.campaign_won_round}.", ""
        if state.campaign_result == "ended":
            return False, f"{level['name']}: the level ended after {level['rounds']} rounds without the goal.", "Nothing is lost: start the level again from the Campaign panel whenever you like."
        return False, f"{level['name']}: round {played} of {level['rounds']} played. {goal_text(level)}", ""

    return check


def _make_apply(level_id):
    level = CAMPAIGN_LEVELS[level_id]

    def apply(ctx=None):
        state = runstate.state
        if state.campaign_level == level_id:
            return ""
        if state.start_campaign_level(level_id):
            return f"The {level['name']} level was started for you. It is a campaign run, so it is unranked."
        return f"A run is already under way, so it was left alone. Pick the {level['name']} level in the Campaign panel before your first build."

    return apply


weekly_adapter = weekly_lib.Adapter(
    "grid",
    {modifier: _make_check(level) for modifier, level in WEEKLY_LEVELS.items()},
    {modifier: _make_apply(level) for modifier, level in WEEKLY_LEVELS.items()},
)
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge. Redraws once when it set the level up."""
    if runstate.watch_active:  # QI-56: a level the watched copy wins is not the player's
        return
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
    if weekly_adapter.just_applied:
        render_fn()
