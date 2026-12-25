"""FY-D6: Loop's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Loop's modifier is one of its own puzzle levels, Factory floor (Bottleneck mode), which is open from the start. Taking the
challenge on enters the level for you when your own chain has not started yet (the level plays on a chain of its own, so your
chain is never touched); the card's progress line reads the level's own state, and the week is recorded as done when the level
says "won". Nothing here changes a number, a save or a rule: the level and its goal are the puzzle's own."""

import weekly as weekly_lib

import loop_runstate as runstate
from loop_puzzles import PUZZLE_BY_ID, enter_puzzle

WEEKLY_LEVELS = {"loop_factory_floor": "factory_floor"}


def _name(level):
    return level["title"].split(" (")[0]  # the mode's name in brackets is left off the card


def _make_check(level_id):
    level = PUZZLE_BY_ID[level_id]
    name = _name(level)

    def check(ctx=None):
        chain = runstate.chain
        if chain.puzzle is None or chain.puzzle["id"] != level_id:
            return False, f"Open the {name} level under Chain puzzles to begin.", ""
        used = len(chain.circular_fraction_log)
        outcome = chain.puzzle_outcome()
        if outcome == "won":
            return True, f"{name}: solved in {used} cycle{'' if used == 1 else 's'}.", ""
        if outcome == "failed":
            return False, f"{name}: all {level['limit']} cycles are used.", "Nothing is wasted: Retry starts the level again whenever you like."
        return False, f"{name}: {used} of {level['limit']} cycles used, {chain.circular_fraction_this_cycle() * 100:.0f}% circular now.", ""

    return check


def _make_apply(level_id):
    name = _name(PUZZLE_BY_ID[level_id])

    def apply(ctx=None):
        chain = runstate.chain
        if chain.puzzle is not None and chain.puzzle["id"] == level_id:
            return ""
        if chain.puzzle is None and chain.can_choose_mode() and enter_puzzle(level_id):
            return f"The {name} level was opened for you. Your own chain waits untouched."
        return f"Your chain is under way, so it was left alone. Open {name} under Chain puzzles whenever you like."

    return apply


weekly_adapter = weekly_lib.Adapter(
    "loop",
    {modifier: _make_check(level) for modifier, level in WEEKLY_LEVELS.items()},
    {modifier: _make_apply(level) for modifier, level in WEEKLY_LEVELS.items()},
)
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge. Redraws once when it opened the level."""
    if runstate.watch_active:  # QI-56: the watched copy completes no challenge
        return
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
    if weekly_adapter.just_applied:
        render_fn()
