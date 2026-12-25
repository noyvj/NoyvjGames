"""Made for you: time away. R4-PN-15, the welcome-back rescue: after a break of a few real days the overdue plots show as
resting, and a ten-question walk wakes them all together. Nothing is ever lost. R4-PN-16, memory fog: an optional soft
fog over plots not watered for a few farm days, which lifts when they are watered.
Part of the split of the old single-file game.py: see "File map" in games/champ-de-mots/CLAUDE.md.
"""

from calendar import timegm

import champ_runstate as runstate
from champ_arrange import PLOT_MARKS
from champ_calendar import _parse_iso_date, study_today
from champ_extras import ui_button, ui_text
from champ_mine import STRIP, Run, register_tool, show_tool, strip_button
from champ_model import is_wilting, state
from champ_util import pref_get, pref_set
from champ_mine_routines import questions_for


AWAY_DAYS = 3
WALK_SIZE = 10
rescue = {"done": ""}  # the date the offer was taken or put aside
rescue_run = Run("rescue", "rescue")


def _day_number(iso):
    parsed = _parse_iso_date(iso)
    return timegm((*parsed, 0, 0, 0)) // 86400 if parsed else None


def days_away():
    """Whole real days since the last study day before today, or 0 when unknown."""
    today = study_today()
    earlier = [d for d in runstate.study_days if d < today] if today else []
    now, then = _day_number(today), _day_number(max(earlier)) if earlier else None
    return now - then if now is not None and then is not None else 0


def rescue_offered():
    return days_away() >= AWAY_DAYS and rescue["done"] != study_today() and any(p.last_reviewed is not None
                                                                              for p in state.plots)


def walk_plots():
    """Ten planted plots, the longest overdue first."""
    planted = [p for p in state.plots if p.last_reviewed is not None]
    return sorted(planted, key=lambda p: (p.next_due if p.next_due is not None else 0, p.sequence, p.plot_id))[:WALK_SIZE]


def wake_all(run=None):
    """Clear the droop from every overdue plot: each is simply due today, with its stage and spacing unchanged."""
    for plot in state.plots:
        if is_wilting(plot, state.current_day):
            plot.next_due = state.current_day
    rescue["done"] = study_today() or ""


def start_walk():
    return rescue_run.start(questions_for(walk_plots()), wake_all)


def put_aside():
    rescue["done"] = study_today() or ""


def _resting_mark(plot):
    if rescue_offered() and is_wilting(plot, state.current_day):
        return "plot--resting", "resting while you were away"
    return None


def _strip_rescue(strip):
    if not rescue_offered():
        return False
    box = ui_text("div", "", "mine-welcome")
    box.id = "mine-welcome"
    box.appendChild(ui_text("p", "Welcome back. Your plots have been resting; nothing is lost."))
    strip_button(box, "Take the rescue walk", lambda: show_tool("rescue"), "rescue-open-button", "primary")
    strip_button(box, "Not today", put_aside, "rescue-skip-button")
    strip.appendChild(box)
    return True


def _render_rescue(body):
    if rescue_run.active:
        rescue_run.render(body)
        return
    if rescue_run.done:
        rescue_run.render(body)
        body.appendChild(ui_text("p", f"The walk is done: {rescue_run.right} of {len(rescue_run.items)} right. Every "
                                 "resting plot is awake again.", "status-line"))
        return
    if rescue_offered():
        body.appendChild(ui_button("Start the ten-question walk", start_walk, "rescue-start-button", "primary"))
    else:
        body.appendChild(ui_text("p", f"No rescue needed. This walk appears after {AWAY_DAYS} or more days away.",
                                 "row-blurb"))


def _save_rescue():
    return {"done": rescue["done"]} if rescue["done"] else None


def _load_rescue(raw):
    done = raw.get("done") if isinstance(raw, dict) else None
    rescue["done"] = done if _parse_iso_date(done) else ""
    rescue_run.clear()


PLOT_MARKS.append(_resting_mark)
STRIP.append(_strip_rescue)
register_tool("rescue", "Welcome-back walk", "🌅", "Today", _render_rescue,
              note="For after a break: ten questions, then every resting plot wakes. Right answers water their plots.",
              save=_save_rescue, load=_load_rescue)


# --- R4-PN-16: memory fog ----------------------------------------------------

PREF_FOG = "champ-mine-fog"
FOG_AFTER_DAYS = 3


def fog_on():
    return pref_get(PREF_FOG, "0") == "1"


def is_foggy(plot):
    """Planted, and neither watered nor answered for FOG_AFTER_DAYS farm days."""
    if plot.last_reviewed is None:
        return False
    fresh = max(d for d in (plot.last_reviewed, plot.last_watered) if d is not None)
    return state.current_day - fresh >= FOG_AFTER_DAYS


def _fog_mark(plot):
    if fog_on() and is_foggy(plot):
        return "plot--fog", "under fog: not watered lately"
    return None


def _render_fog(body):
    on = fog_on()
    button = ui_button(f"Memory fog: {'on' if on else 'off'} (press to change)",
                       lambda: pref_set(PREF_FOG, "0" if on else "1"), "fog-toggle-button")
    button.setAttribute("aria-pressed", "true" if on else "false")
    body.appendChild(button)
    count = sum(1 for p in state.plots if is_foggy(p))
    body.appendChild(ui_text("p", f"Plots that would be under fog right now: {count}.", "status-line"))


PLOT_MARKS.append(_fog_mark)
register_tool("fog", "Memory fog", "🌫️", "Looks and friends", _render_fog,
              note="A moody picture of how fresh your memory is. Fog only changes the look; water a plot and it lifts.")
