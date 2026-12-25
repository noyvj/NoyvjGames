"""FY-D6: Trade Empire's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Trade Empire's modifier is one of its own Chain Builder puzzles, Ore to Alloy, locked in at silver or gold. Taking the
challenge on opens the puzzle for you when you have not sold anything yet (the Chain Builder sets your corporation aside and
gives it back untouched). The card's progress line reads the board, and the week is recorded as done on the lock-in itself,
so an older medal does not count on its own. Nothing here changes a number, a save or a rule."""

import weekly as weekly_lib

import trade_runstate as runstate
from trade_chain_rules import CHAIN_BY_ID

WEEKLY_PUZZLES = {"trade_empire_ore_to_alloy": "ore_to_alloy"}
open_puzzle = None  # trade_handlers_modes (later in the list) puts its chain_enter here


def _make_check(puzzle_id):
    title = CHAIN_BY_ID[puzzle_id]["title"]

    def check(ctx=None):
        if runstate.chain_active != puzzle_id:
            return False, f"Open the Chain Builder and choose {title} to begin.", ""
        locked = runstate.chain_done
        if locked is None:
            return False, f"{title}: build the chain, then lock it in for silver or gold.", ""
        if locked["medal"] in ("silver", "gold"):
            return True, f"{title}: locked in at {locked['medal']}.", ""
        return False, f"{title}: locked in at bronze; silver or gold finishes the week.", "Change the chain and lock it in again whenever you like."

    return check


def _make_apply(puzzle_id):
    title = CHAIN_BY_ID[puzzle_id]["title"]

    def apply(ctx=None):
        if runstate.chain_active == puzzle_id:
            return ""
        if not runstate.sandbox_active and runstate.total_sales_count == 0 and open_puzzle and open_puzzle(puzzle_id):
            return f"The {title} puzzle was opened for you. Your corporation waits untouched."
        return f"Your corporation is under way, so it was left alone. Choose {title} in the Chain Builder whenever you like."

    return apply


weekly_adapter = weekly_lib.Adapter(
    "trade-empire",
    {modifier: _make_check(puzzle) for modifier, puzzle in WEEKLY_PUZZLES.items()},
    {modifier: _make_apply(puzzle) for modifier, puzzle in WEEKLY_PUZZLES.items()},
)
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge. Redraws once when it opened the puzzle."""
    if runstate.watch_active:  # QI-56: the watched copy completes no challenge
        return
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
    if weekly_adapter.just_applied:
        render_fn()
