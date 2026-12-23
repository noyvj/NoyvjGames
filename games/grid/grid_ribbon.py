"""Ribbon-cutting juice (GC-6): a quick flash and pop-in on the plant row you just built, a bigger one for the first plant
of each type, and a skyline light-up when the grid first reaches 25, 50 and 75% clean.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

Decoration only: no number changes. The words always show in the #ribbon-note line (and are read out), the pop and
flash are CSS animations that Reduce motion turns off, and the Settings checkbox "Ribbon-cutting effects" switches them
off for good (per device, in the display prefs). Which skyline marks were already reached is saved with the run
(`ribbon_marks`, only when not empty) so a reload never cuts the same ribbon twice.
"""

from js import document

import grid_runstate as runstate
from grid_rules import PLANT_LABEL, PLANT_TYPES
from grid_state_features import feature_field

RIBBON_MARKS = (25, 50, 75)


def _clean_marks(raw):
    if not isinstance(raw, list):
        return []
    return sorted({m for m in raw if isinstance(m, int) and not isinstance(m, bool) and m in RIBBON_MARKS})


feature_field("ribbon_marks", list, _clean_marks)


def clean_percent():
    """The share of the standing grid that is not fossil, as a whole percent (0 with nothing built)."""
    state = runstate.state
    if state.total_capacity() <= 0:
        return 0
    return int((1 - state.fossil_share()) * 100 + 1e-9)


def note_build(plant_type, was_first):
    """Call right after a successful build: remembers what to celebrate on the next redraw."""
    label = PLANT_LABEL[plant_type]
    runstate.ribbon_event = {
        "plant": plant_type,
        "first": bool(was_first),
        "text": f"Ribbon cut: your first {label} plant is up!" if was_first else f"Ribbon cut: another {label} plant online.",
    }
    return runstate.ribbon_event["text"]


def note_clean_share():
    """Call after a build, retire or round: records any 25/50/75% clean mark newly reached and returns its words."""
    percent = clean_percent()
    new = [m for m in RIBBON_MARKS if percent >= m and m not in runstate.state.ribbon_marks]
    if not new:
        return ""
    runstate.state.ribbon_marks = sorted(set(runstate.state.ribbon_marks) | set(new))
    top = max(new)
    text = f"The city lights up: the grid is {top}% clean."
    event = runstate.ribbon_event or {}
    runstate.ribbon_event = {**event, "mark": top, "mark_text": text}
    return text


def ribbon_text():
    event = runstate.ribbon_event
    if not event:
        return ""
    return " ".join(t for t in (event.get("text"), event.get("mark_text")) if t)


def render_ribbon():
    """Redraw step: clear last redraw's effect classes, then (once) apply this action's, if the effects are on."""
    note = document.getElementById("ribbon-note")
    event = runstate.ribbon_event
    runstate.ribbon_event = None
    graphic = document.getElementById("skyline-graphic")
    for plant_type in PLANT_TYPES:
        row = document.getElementById(f"{plant_type}-row")
        for name in ("ribbon-a", "ribbon-b", "ribbon-first"):
            row.classList.remove(name)
    for name in ("ribbon-a", "ribbon-b"):
        graphic.classList.remove(name)
    document.getElementById("pref-ribbon-juice").checked = runstate.prefs["ribbon_juice"]
    if not event:
        return
    text = " ".join(t for t in (event.get("text"), event.get("mark_text")) if t)
    note.innerText = text
    note.hidden = not text
    if not runstate.prefs["ribbon_juice"]:
        return
    runstate.ribbon_flip = 1 - runstate.ribbon_flip
    flip = "ribbon-a" if runstate.ribbon_flip else "ribbon-b"
    if event.get("plant"):
        row = document.getElementById(f"{event['plant']}-row")
        row.classList.add(flip)
        if event.get("first"):
            row.classList.add("ribbon-first")
    if event.get("mark"):
        graphic.classList.add(flip)
