"""FY-D6: Continuum's side of the weekly hub-wide challenge (shared/weekly.js and shared/weekly.py).

Continuum's modifier is its own Tribal era sprint: 20 seasons from the same small town every time, finished with a bronze medal
or better. Taking the challenge on starts the sprint for you when your own city has not started (a sprint sets the real city
aside and gives it back untouched); the card's progress line reads the sprint's own state. Nothing here changes a number, a
save or a rule."""

import weekly as weekly_lib

import sim
import sprints

import continuum_runstate as runstate
from continuum_sprints import sprint_start

WEEKLY_SPRINTS = {"continuum_tribal_sprint": "tribal"}


def _make_check(era):
    label = sim.ERA_LABEL[era]

    def check(ctx=None):
        run = runstate.sprint_run
        if runstate.sprint_era != era or run is None:
            return False, f"Open Era sprints and play {label} to begin.", ""
        if not run["done"]:
            so_far = f", average {sprints.average(run):.1f} so far" if run["seasons"] else ""
            return False, f"{label} sprint: season {run['seasons']} of {sprints.SEASONS}{so_far} (bronze at {sprints.THRESHOLDS[era][0]}).", ""
        if run["medal"] is not None:
            return True, f"{label} sprint: {sprints.MEDAL_LABEL[run['medal']]} medal.", ""
        return False, f"{label} sprint finished with no medal.", "Nothing is wasted: leave it and play the sprint again whenever you like."

    return check


def _city_untouched():
    state = runstate.state
    return not runstate.sandbox_active and state.era == sim.FIRST_ERA and state.season <= 1


def _make_apply(era):
    label = sim.ERA_LABEL[era]

    def apply(ctx=None):
        if runstate.sprint_era == era:
            return ""
        if _city_untouched() and sprint_start(era):
            return f"The {label} sprint was started for you. Your own city waits untouched."
        return f"Your city is under way, so it was left alone. Open Era sprints and play {label} whenever you like."

    return apply


weekly_adapter = weekly_lib.Adapter(
    "continuum",
    {modifier: _make_check(era) for modifier, era in WEEKLY_SPRINTS.items()},
    {modifier: _make_apply(era) for modifier, era in WEEKLY_SPRINTS.items()},
)
_listening = []


def sync_weekly(render_fn):
    """Called at the end of render(): shows the card and checks the challenge. Redraws once when it started the sprint."""
    if runstate.watch_active:  # QI-56: the watched copy completes no challenge
        return
    if not _listening:
        _listening.append(weekly_lib.listen(render_fn))
    weekly_adapter.sync()
    if weekly_adapter.just_applied:
        render_fn()
