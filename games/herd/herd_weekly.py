"""FY-D6: Herd's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Herd's modifier is one of its own challenge-ladder goals, "Profit under a 15 methane cap", at bronze or better: 20 rounds in
which no round adds more than 15 methane, ending with at least 350 funds. It is read from the farm you are already playing with
the ladder's own rule, so there is nothing to set up. A farm the ladder gives no medals to (custom Ranch Rules, a starting
loadout or the sandbox) is not judged. This is separate from Herd's own Ranch of the Week. Nothing here changes a number, a
save or a rule."""

import weekly as weekly_lib

import herd_runstate as runstate
from herd_ladder import CAP_FUNDS, MEDALS, _evaluate_cap
from herd_model import rules_unranked

WEEKLY_MODIFIERS = ("herd_cap_profit",)


def check_cap_profit(ctx=None):
    if rules_unranked():
        return False, "This challenge needs a farm on standard rules, with no starting loadout or sandbox.", ""
    result = _evaluate_cap(runstate.farm)
    if result["medal"] >= 1:
        return True, f"Methane cap: {MEDALS[result['medal']]} reached. {result['text']}", ""
    if result["state"] == "open":
        return False, f"{result['text']} Bronze needs {CAP_FUNDS[1]:g} funds.", ""
    return False, result["text"], "Nothing is wasted: a new farm can try it again whenever you like."


weekly_adapter = weekly_lib.Adapter("herd", {"herd_cap_profit": check_cap_profit})
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge."""
    if runstate.watch_active or runstate.sandbox_active:  # QI-56 watch copy and the practice sandbox complete no challenge
        return
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
