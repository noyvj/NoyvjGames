"""A weekly routine, made only when the player asks for one: each weekday (the day number, counted in sevens) keeps its own
ring. Until then the ring simply carries over, as it always has. Once it exists, finishing a day files the ring under that weekday
and puts tomorrow's on. The day on the ring is always the live one: `run["plan"]`."""

import day as planner
import runs


def weekday(run):
    return run["body"]["day"] % runs.WEEKDAYS


def ensure(run):
    """The seven plans, made from today's ring if there are none. Today's entry is refreshed either way."""
    week = run.get("week")
    if week is None:
        week = run["week"] = {str(d): [list(b) for b in run["plan"]] for d in range(runs.WEEKDAYS)}
    week[str(weekday(run))] = [list(b) for b in run["plan"]]
    return week


def after_run(char, run, before, day, report):
    week = run.get("week")
    if not week:
        return
    week[str(before["day"] % runs.WEEKDAYS)] = [list(b) for b in run["plan"]]
    run["plan"] = [list(b) for b in week[str(weekday(run))]]


planner.after_run.append(after_run)
