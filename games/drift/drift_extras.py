"""The optional systems panel (Seasons, and the other opt-in rules added after it): one row per system with its On/Off
button and a status line, plus the one click handler that serves every button these systems render."""

import importlib

from js import document

import drift_runstate as runstate
from drift_model_region import region
from drift_archive import archive_action
from drift_advisors import advisor_action, advisors_state_fields, load_advisors, render_advisors
from drift_civics import (
    FESTIVAL_COST, FESTIVAL_EVERY, MIX_BONUS, MODULE_COST, MODULE_UPKEEP, PERMANENT_COST, PERMANENT_ROUNDS,
)
from drift_community import home_action, partner_action, shape_action
from drift_decisions import (
    cast_vote_action, emergency_action, emergency_state_fields, emergency_status_text, load_emergency, load_votes,
    render_decision_card, votes_state_fields, votes_status_text, festival_action, volunteer_action,
)
from drift_rules import LUCKY_FUNDS, LUCKY_SPACING, LUCKY_TEXT, _small_int
from drift_assist import tag_loaded_systems, tag_opt_in_run
from drift_dual import dual_action, render_dual
from drift_grants import grants_state_fields, grants_status_text, load_grants
from drift_legacy import ROW_HOOKS, legacy_action, render_legacy
from drift_mentor import follow_mentor
from drift_seasons import render_seasons, seasons_status_text


def _toggle_seasons():
    region.seasons_enabled = not region.seasons_enabled
    if region.seasons_enabled:
        tag_opt_in_run()
    return "Seasons are on: the rounds now cycle through the four seasons." if region.seasons_enabled else "Seasons are off."


def _toggle_grants():
    region.grants_enabled = not region.grants_enabled
    if region.grants_enabled:
        tag_opt_in_run()
    return (
        "Grant Applications are on: a funding grant is offered from round 4." if region.grants_enabled
        else "Grant Applications are off."
    )


def _toggle_votes():
    region.votes_enabled = not region.votes_enabled
    if region.votes_enabled:
        tag_opt_in_run()
    return (
        "Council votes are on: a vote appears when your funds cover only one of Housing or Integration Services."
        if region.votes_enabled else "Council votes are off."
    )


def _toggle_emergency():
    region.emergency_enabled = not region.emergency_enabled
    if region.emergency_enabled:
        tag_opt_in_run()
    return (
        "Emergency Response is on: surge rounds offer three responses." if region.emergency_enabled
        else "Emergency Response is off."
    )


def _toggle_lucky():
    region.lucky_enabled = not region.lucky_enabled
    if region.lucky_enabled:
        tag_opt_in_run()
    return (
        f"Lucky Break is on: about once every {LUCKY_SPACING} rounds a small windfall arrives." if region.lucky_enabled
        else "Lucky Break is off."
    )


def _toggle_festivals():
    region.civics["festivals"] = not region.civics["festivals"]
    if region.civics["festivals"]:
        tag_opt_in_run()
        return f"Festivals are on: every {FESTIVAL_EVERY} rounds you can hold one with a theme of your choice."
    return "Festivals are off."


def festivals_status_text():
    if region.civics["festivals"]:
        return f"On: a festival is offered every {FESTIVAL_EVERY} rounds, above Advance Round."
    return (
        f"Off. Every {FESTIVAL_EVERY} rounds, pick one festival theme (food, sport or craft) for {FESTIVAL_COST:.0f} funds, "
        "or none; each helps a different part of the community."
    )


def _toggle_volunteers():
    region.civics["volunteers"] = not region.civics["volunteers"]
    if region.civics["volunteers"]:
        tag_opt_in_run()
        return "Volunteer hours are on: they arrive at the end of each round, faster as social cohesion grows."
    return "Volunteer hours are off."


def volunteers_status_text():
    if region.civics["volunteers"]:
        return "On: hours arrive each round; spend them above Advance Round."
    return "Off. A second budget that grows with social cohesion, spent on things money cannot buy."


def lucky_status_text():
    if region.lucky_enabled:
        return "On: a small windfall arrives on rounds set by a fixed schedule."
    return f"Off. A small windfall ({LUCKY_FUNDS:.0f} funds or a free Housing) about once every {LUCKY_SPACING} rounds."


def lucky_row_html():
    """The sparkle line above the investment buttons, in the round a windfall arrived."""
    if not region.lucky_enabled or region.lucky_last is None or region.lucky_last[0] != region.round_number:
        return ""
    return f'<p class="comparison-message lucky-break" role="status">✨ Lucky Break: {LUCKY_TEXT[region.lucky_last[1]]}.</p>'


ROW_HOOKS.append(lucky_row_html)


def _toggle_mix():
    region.civics["mix_on"] = not region.civics["mix_on"]
    if region.civics["mix_on"]:
        tag_opt_in_run()
        return "Arrival mix is on: buying what each arriving group needs helps some of them settle in at once."
    return "Arrival mix is off: the bar stays, without a settling bonus."


def mix_status_text():
    most = f"{MIX_BONUS * 100:.0f}%"
    if region.civics["mix_on"]:
        return f"On: up to {most} of a round's arrivals settle in at once, by how many had their need bought that round."
    return (
        f"Off. Switch it on and buying the capacity a group needs during the round helps them settle: up to {most} of the "
        "round's arrivals at once. Nothing is taken away when a need is not bought."
    )


def _toggle_homes():
    region.civics["homes_mode"] = not region.civics["homes_mode"]
    if region.civics["homes_mode"]:
        tag_opt_in_run()
        return "Modular or permanent homes is on: the Housing button now builds modular units, with permanent homes below it."
    return "Modular or permanent homes is off: the Housing button builds ordinary Housing again."


def homes_status_text():
    if region.civics["homes_mode"]:
        return "On: choose under Housing between cheap modular units (running cost) and slower permanent homes."
    return (
        f"Off. Splits Housing in two: modular units ({MODULE_COST:.0f} funds, up at once, {MODULE_UPKEEP:.0f} a round to keep) "
        f"or permanent homes ({PERMANENT_COST:.0f} funds, {PERMANENT_ROUNDS} rounds to build, bigger, free to keep)."
    )


# toggle id -> (label, is it on, status text, toggle function)
SYSTEMS = {
    "seasons": ("Seasons", lambda: region.seasons_enabled, seasons_status_text, _toggle_seasons),
    "votes": ("Council votes", lambda: region.votes_enabled, votes_status_text, _toggle_votes),
    "emergency": ("Emergency Response", lambda: region.emergency_enabled, emergency_status_text, _toggle_emergency),
    "grants": ("Grant Applications", lambda: region.grants_enabled, grants_status_text, _toggle_grants),
    "lucky": ("Lucky Break", lambda: region.lucky_enabled, lucky_status_text, _toggle_lucky),
    "volunteers": ("Volunteer hours", lambda: region.civics["volunteers"], volunteers_status_text, _toggle_volunteers),
    "festivals": ("Festivals", lambda: region.civics["festivals"], festivals_status_text, _toggle_festivals),
    "mix": ("Arrival mix", lambda: region.civics["mix_on"], mix_status_text, _toggle_mix),
    "homes": ("Modular or permanent homes", lambda: region.civics["homes_mode"], homes_status_text, _toggle_homes),
}


def district_module():
    """GI-8 is a content pack (modules.json): None until drift_district.py has been fetched."""
    try:
        return importlib.import_module("drift_district")
    except ImportError:
        return None


def render_district():
    """Draws the District Planner, fetching its pack the first time it is opened (boot.js driftLoadPack)."""
    opened = runstate.district_open
    module = district_module() if opened else None
    if module is not None:
        module.render_district()
        return
    document.getElementById("district-toggle-button").innerText = (
        "Hide District Planner" if opened else "\U0001f3d8\ufe0f District Planner")
    document.getElementById("district-panel").hidden = not opened
    if opened:
        from js import window  # noqa: PLC0415 -- Pyodide only

        document.getElementById("district-body").innerHTML = '<p class="panel-note">Loading the District Planner...</p>'
        window.driftLoadPack("district")


def district_pack_loaded(ok):
    """boot.js calls this when the district pack has arrived, or the player gave up on it."""
    if not ok:
        runstate.district_open = False
    render_district()


def render_extras():
    rows = []
    for key, (label, is_on, status, _toggle) in SYSTEMS.items():
        on = is_on()
        rows.append(
            f'<div class="extras-row"><button type="button" class="secondary difficulty-toggle{" active" if on else ""}" '
            f'data-act="toggle:{key}" aria-pressed="{"true" if on else "false"}">{label}: {"ON" if on else "OFF"}</button>'
            f'<p class="comparison-message">{status()}</p></div>'
        )
    rows.append(
        '<p class="comparison-message">Switching any of these on, or hiring an advisor, tags the run like Planner assist: '
        "it will not update personal bests or tier bests, and the tag stays if you switch it off. Achievements still count.</p>"
    )
    document.getElementById("extras-body").innerHTML = "".join(rows)
    render_seasons()
    render_decision_card()
    render_advisors()
    render_legacy()
    render_dual()
    render_district()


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
    if kind == "volunteer":
        return volunteer_action(arg)
    if kind == "festival":
        return festival_action(arg)
    if kind == "partner":
        return partner_action(arg)
    if kind == "home":
        return home_action(arg)
    if kind == "shape":
        return shape_action(arg)
    if kind == "toggle" and arg in SYSTEMS:
        return SYSTEMS[arg][3]()
    if kind == "vote":
        return cast_vote_action(arg)
    if kind == "district":
        module = district_module()
        return module.district_action(arg) if module is not None else ""
    if kind == "dual":
        return dual_action(arg)
    if kind == "archive":
        return archive_action(arg)
    if kind == "mentor":
        return follow_mentor(arg)
    if kind == "legacy":
        return legacy_action(arg)
    if kind == "advisor":
        return advisor_action(arg)
    if kind == "emergency":
        return emergency_action(arg)
    return ""


def systems_state_fields():
    """The save fragment for the optional systems: one "systems" dict, present only when something in it is not the
    default, so an old save and a save that never used them look the same."""
    saved = {}
    if region.seasons_enabled:
        saved["seasons"] = True
    saved.update(grants_state_fields())
    saved.update(votes_state_fields())
    saved.update(emergency_state_fields())
    saved.update(advisors_state_fields())
    if region.lucky_enabled:
        saved["lucky"] = True
    if region.lucky_homes:
        saved["lucky_homes"] = region.lucky_homes
    return {"systems": saved} if saved else {}


def load_systems(data):
    """Reads the optional systems back; a missing, mistyped or damaged "systems" part leaves them all at the default."""
    raw = data.get("systems") if isinstance(data, dict) else None
    raw = raw if isinstance(raw, dict) else {}
    region.seasons_enabled = raw.get("seasons") is True
    load_grants(raw.get("grants"))
    load_votes(raw.get("votes"))
    load_emergency(raw.get("emergency"))
    load_advisors(raw.get("advisors"))
    homes = raw.get("lucky_homes")
    region.lucky_enabled = raw.get("lucky") is True
    region.lucky_homes = homes if _small_int(homes, 0) else 0
    region.lucky_last = None
    tag_loaded_systems()
