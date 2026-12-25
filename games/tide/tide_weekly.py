"""FY-D6: Tide's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Tide's modifier is its own first Harbor Trial, First Tide, finished at par or better. Taking the challenge on starts the trial
for you when your run has not started (the trial map's own rule: an untouched run is replaced at once, a run in progress is
asked about first). The card's progress line reads the trial's own state, and the week is recorded as done when the trial's
booked score reaches par. Nothing here changes a number, a save or a rule."""

import weekly as weekly_lib

import tide_runstate as runstate
from tide_trials import press_play, run_in_progress, trial_def

WEEKLY_TRIALS = {"tide_first_tide_par": "first_tide"}


def _make_check(trial_id):
    definition = trial_def(trial_id)

    def check(ctx=None):
        state = runstate.state
        trial = state.trial
        if not trial or trial["id"] != trial_id:
            return False, f"Open Harbor Trials and play {definition['title']} to begin.", ""
        par = definition["par"]
        if not trial.get("done"):
            left = state.trial_seasons_left()
            return False, f"{definition['title']}: {left} season{'' if left == 1 else 's'} to play; par is {par} points at the end.", ""
        if trial["score"] >= par:
            return True, f"{definition['title']}: {trial['score']} points, par was {par}.", ""
        return False, f"{definition['title']}: {trial['score']} points; par is {par}.", "Nothing is wasted: play the trial again from Harbor Trials whenever you like."

    return check


def _make_apply(trial_id):
    definition = trial_def(trial_id)

    def apply(ctx=None):
        state = runstate.state
        if state.trial and state.trial["id"] == trial_id:
            return ""
        if not state.trial and not state.daily and not run_in_progress() and press_play(trial_id):
            return f"The {definition['title']} trial was started for you."
        return f"A run is under way, so it was left alone. Open Harbor Trials and choose {definition['title']} whenever you like."

    return apply


weekly_adapter = weekly_lib.Adapter(
    "tide",
    {modifier: _make_check(trial) for modifier, trial in WEEKLY_TRIALS.items()},
    {modifier: _make_apply(trial) for modifier, trial in WEEKLY_TRIALS.items()},
)
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge. Redraws once when it started the trial."""
    if runstate.watch_active:  # QI-56: the watched copy completes no challenge
        return
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
    if weekly_adapter.just_applied:
        render_fn()
