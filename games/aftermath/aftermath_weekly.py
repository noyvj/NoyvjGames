"""Z-6: Aftermath's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Aftermath's modifiers are two of its own opt-in run options paired with a result to finish with: the Deluge and Famine curses,
or the Fortified Slum starting twist, on a plain classic run. Taking the challenge on sets the option for you while the run
has not started (the game's own rule for changing run options). The progress line and the "done" check read the run's own
state: its curses, its twist, whether it is complete and the resources it has left. Nothing here changes a number, a save or
a rule."""

import weekly as weekly_lib

import aftermath_runstate as runstate
from aftermath_rules import DEFAULT_SCENARIO

CURSES_NEEDED = ("deluge", "famine")
CURSE_TARGET = 25
TWIST_NEEDED = "fortified_slum"
TWIST_TARGET = 120
WEEKLY_MODIFIERS = ("aftermath_deluge_famine", "aftermath_fortified_slum")
NOT_PLAIN = "This challenge needs a plain classic run (not extended, a built schedule or a friend's challenge)."


def _plain(run):
    """A classic run of the player's own: not a friend's challenge, not a built schedule, not extended."""
    return run.scenario == DEFAULT_SCENARIO and not run.extended and not run.normalised and not run.custom_events and not run.off_records


def _result(run, target):
    """(done, progress text, note) for a run that has the needed option on."""
    if not run.is_complete():
        return False, f"Run {run.run_number}: event {run.event_index} of {len(run.schedule)} faced, {run.resources:.0f} resources now (aim for {target} or more at the end).", ""
    score = run.run_score()
    if score >= target:
        return True, f"Run {run.run_number} is complete with {score:.0f} resources left, at least {target}.", ""
    return False, f"Run {run.run_number} is complete with {score:.0f} resources left; {target} was the target.", "Nothing is lost: a new run can try it again whenever you like."


def check_deluge_famine(ctx=None):
    run = runstate.run
    if not _plain(run):
        return False, NOT_PLAIN, ""
    if set(CURSES_NEEDED) - set(run.curses):
        return False, "This challenge needs the Deluge and Famine curses on, chosen before the first event.", ""
    return _result(run, CURSE_TARGET)


def check_fortified_slum(ctx=None):
    run = runstate.run
    if not _plain(run):
        return False, NOT_PLAIN, ""
    if run.twist != TWIST_NEEDED:
        return False, "This challenge needs the Fortified Slum twist, chosen before the first event.", ""
    return _result(run, TWIST_TARGET)


def apply_deluge_famine(ctx=None):
    run = runstate.run
    if not _plain(run) or not set(CURSES_NEEDED) - set(run.curses):
        return ""
    if run.can_change_options():
        run.set_curses(sorted(set(run.curses) | set(CURSES_NEEDED)))
        return "The Deluge and Famine curses were set for you."
    return "The run has already started, so its options were left alone. Start a new classic run to take the curses first."


def apply_fortified_slum(ctx=None):
    run = runstate.run
    if not _plain(run) or run.twist == TWIST_NEEDED:
        return ""
    if run.set_twist(TWIST_NEEDED):
        return "The Fortified Slum twist was set for you."
    return "The run has already started, so its options were left alone. Start a new classic run to take the twist first."


weekly_adapter = weekly_lib.Adapter(
    "aftermath",
    {"aftermath_deluge_famine": check_deluge_famine, "aftermath_fortified_slum": check_fortified_slum},
    {"aftermath_deluge_famine": apply_deluge_famine, "aftermath_fortified_slum": apply_fortified_slum},
)
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge. Redraws once when it set the run's option."""
    if runstate.watch_active:  # QI-56: the watched copy completes no challenge
        return
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
    if weekly_adapter.just_applied:
        render_fn()
