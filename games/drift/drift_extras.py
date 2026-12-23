"""The optional systems panel (Seasons, and the other opt-in rules added after it): one row per system with its On/Off
button and a status line, plus the one click handler that serves every button these systems render."""

from js import document

from drift_model_region import region
from drift_decisions import render_decision_card
from drift_grants import grants_state_fields, grants_status_text, load_grants
from drift_seasons import render_seasons, seasons_status_text


def _toggle_seasons():
    region.seasons_enabled = not region.seasons_enabled
    return "Seasons are on: the rounds now cycle through the four seasons." if region.seasons_enabled else "Seasons are off."


def _toggle_grants():
    region.grants_enabled = not region.grants_enabled
    return (
        "Grant Applications are on: a funding grant is offered from round 4." if region.grants_enabled
        else "Grant Applications are off."
    )


# toggle id -> (label, is it on, status text, toggle function)
SYSTEMS = {
    "seasons": ("Seasons", lambda: region.seasons_enabled, seasons_status_text, _toggle_seasons),
    "grants": ("Grant Applications", lambda: region.grants_enabled, grants_status_text, _toggle_grants),
}


def render_extras():
    rows = []
    for key, (label, is_on, status, _toggle) in SYSTEMS.items():
        on = is_on()
        rows.append(
            f'<div class="extras-row"><button type="button" class="secondary difficulty-toggle{" active" if on else ""}" '
            f'data-act="toggle:{key}" aria-pressed="{"true" if on else "false"}">{label}: {"ON" if on else "OFF"}</button>'
            f'<p class="comparison-message">{status()}</p></div>'
        )
    document.getElementById("extras-body").innerHTML = "".join(rows)
    render_seasons()
    render_decision_card()


def action_from_event(event):
    """The data-act value of the button an event came from (None when it came from anywhere else)."""
    target = getattr(event, "target", None)
    closest = getattr(target, "closest", None)
    button = closest("button[data-act]") if closest is not None else None
    if button is None or getattr(button, "disabled", False):
        return None
    return button.getAttribute("data-act")


def handle_action(action):
    """Runs one rendered button's action. Returns the message to announce, or "" when nothing happened."""
    kind, _, arg = str(action).partition(":")
    if kind == "toggle" and arg in SYSTEMS:
        return SYSTEMS[arg][3]()
    return ""


def systems_state_fields():
    """The save fragment for the optional systems: one "systems" dict, present only when something in it is not the
    default, so an old save and a save that never used them look the same."""
    saved = {}
    if region.seasons_enabled:
        saved["seasons"] = True
    saved.update(grants_state_fields())
    return {"systems": saved} if saved else {}


def load_systems(data):
    """Reads the optional systems back; a missing, mistyped or damaged "systems" part leaves them all at the default."""
    raw = data.get("systems") if isinstance(data, dict) else None
    raw = raw if isinstance(raw, dict) else {}
    region.seasons_enabled = raw.get("seasons") is True
    load_grants(raw.get("grants"))
