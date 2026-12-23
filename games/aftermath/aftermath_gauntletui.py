"""GE-11: the challenge gauntlet list, built in Python into the Run options panel (so index.html stays under its cap)."""

from js import document

import aftermath_runstate as runstate
from aftermath_gauntlet import GAUNTLET_ORDER, GAUNTLETS, GAUNTLET_TREE_OFF, gauntlet_schedule_text
from aftermath_persist import _el

GAUNTLET_BUTTON_IDS = {f"gauntlet-{key}-start-button": key for key in GAUNTLET_ORDER}
INTRO = (
    "Hand-built schedules with fixed severities, the same for everyone, and a par score for each. Finish one to tick it off "
    "(nothing is timed, and a worse try never removes a tick). " + (
        "Your skill tree and memory are switched off in a gauntlet, so every par is one fixed number, and no knowledge is earned."
        if GAUNTLET_TREE_OFF else "Your skill tree applies in a gauntlet."
    )
)


def _make(tag, element_id=None, class_name="", text=""):
    element = document.createElement(tag)
    if element_id:
        element.id = element_id
    if class_name:
        element.className = class_name
    if text:
        element.innerText = text
    return element


def build_gauntlet_list(body):
    """Adds the gauntlet group to the Run options body: one row and one Start button per gauntlet."""
    group = _make("fieldset", "gauntlet-group", "run-option-group")
    group.appendChild(_make("legend", None, "", "Challenge gauntlet"))
    group.appendChild(_make("p", None, "comparison-message", INTRO))
    group.appendChild(_make("p", "gauntlet-summary", "comparison-message"))
    for key in GAUNTLET_ORDER:
        spec = GAUNTLETS[key]
        row = _make("div", f"gauntlet-{key}-row", "gauntlet-row")
        row.appendChild(_make("p", None, "gauntlet-name", spec["label"]))
        row.appendChild(_make("p", None, "comparison-message", f"{spec['blurb']} {gauntlet_schedule_text(key)}. Par {spec['par']}."))
        row.appendChild(_make("p", f"gauntlet-{key}-status", "comparison-message"))
        button = _make("button", f"gauntlet-{key}-start-button", "secondary")
        button.setAttribute("type", "button")
        button.innerText = f"Start {spec['label']}"
        row.appendChild(button)
        group.appendChild(row)
    body.appendChild(group)


def gauntlet_status_text(key):
    """'Not finished yet.' or 'Finished (best 400, par matched).' for one gauntlet, from the saved ticks."""
    done = runstate.meta.get("gauntlet", {}).get(key)
    if not done:
        return "Not finished yet."
    return f"Finished (best {done['best']}, " + ("par matched)." if done["par"] else f"par {GAUNTLETS[key]['par']} not matched yet).")


def gauntlet_summary_text():
    done = len(runstate.meta.get("gauntlet", {}))
    matched = sum(1 for item in runstate.meta.get("gauntlet", {}).values() if item["par"])
    text = f"Gauntlets finished: {done} of {len(GAUNTLET_ORDER)}. Par matched on {matched}."
    return text + (" Every gauntlet is finished." if done == len(GAUNTLET_ORDER) else "")


def render_gauntlet_list():
    """Redraws each row's tick text and enables a Start button only between runs (a run under way is never replaced)."""
    summary = _el("gauntlet-summary")
    if summary is None:
        return
    summary.innerText = gauntlet_summary_text()
    run = runstate.run
    free = run.is_complete() or run.event_index == 0
    for key in GAUNTLET_ORDER:
        status = _el(f"gauntlet-{key}-status")
        if status is not None:
            status.innerText = gauntlet_status_text(key)
        button = _el(f"gauntlet-{key}-start-button")
        if button is not None:
            button.disabled = not free
