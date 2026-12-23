"""The custom scenario panel (C-9): sliders for the start, saved scenarios by name (this browser), a shareable code.
Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.

The sliders edit a DRAFT (`runstate.custom_draft`), never the running game; "Start with these settings" applies the draft to
a run that has not begun. Saved scenarios live in localStorage (`grid_custom_scenarios_v1`, up to 8, per device, like the
other browser-only choices).
"""

import json
from html import escape

from js import document

import grid_runstate as runstate
from grid_career_data import _career_storage
from grid_custom import (
    CUSTOM_DEFAULT, CUSTOM_FIELDS, CUSTOM_LIBRARY_MAX, CUSTOM_LIMITS, CUSTOM_NAME_MAX, clean_custom_spec,
    custom_share_code,
)

CUSTOM_STORAGE_KEY = "grid_custom_scenarios_v1"
SLIDER_IDS = {key: f"custom-{key}" for key in CUSTOM_FIELDS if key != "weather"}
SLIDER_LABELS = {"funds": "Funds", "demand": "Starting demand", "growth": "Demand growth per round", "coal": "Coal plants", "gas": "Gas plants", "solar": "Solar plants", "wind": "Wind plants"}


def clean_library(raw):
    """[{"name", "spec"}] with valid, uniquely named entries only (at most CUSTOM_LIBRARY_MAX)."""
    out, seen = [], set()
    if not isinstance(raw, list):
        return out
    for entry in raw:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            continue
        name = entry["name"].strip()[:CUSTOM_NAME_MAX]
        spec = clean_custom_spec(entry.get("spec"))
        if name and spec and name not in seen:
            out.append({"name": name, "spec": spec})
            seen.add(name)
    return out[:CUSTOM_LIBRARY_MAX]


def load_library():
    storage = _career_storage()
    if storage is None:
        return []
    try:
        raw = storage.getItem(CUSTOM_STORAGE_KEY)
        return clean_library(json.loads(raw)) if raw else []
    except Exception:  # noqa: BLE001 -- private mode / corrupt JSON: an empty library
        return []


def save_library(entries):
    storage = _career_storage()
    if storage is None:
        return False
    try:
        storage.setItem(CUSTOM_STORAGE_KEY, json.dumps(clean_library(entries)))
        return True
    except Exception:  # noqa: BLE001 -- a refused write must never break play
        return False


def draft():
    if runstate.custom_draft is None:
        runstate.custom_draft = dict(runstate.state.custom_scenario or CUSTOM_DEFAULT)
    return runstate.custom_draft


def set_draft_value(key, raw):
    """Move one slider. Returns True when the value was accepted (a bad or out-of-range one changes nothing)."""
    if key not in CUSTOM_FIELDS:
        return False
    try:
        value = int(float(raw))
    except (TypeError, ValueError):
        return False
    low, high, step = CUSTOM_LIMITS[key]
    value = max(low, min(high, value))
    value = low + round((value - low) / step) * step
    draft()[key] = value
    return True


def save_draft_as(name):
    """Keep the draft under a name (a name that exists is replaced). Returns a short message."""
    name = (name or "").strip()[:CUSTOM_NAME_MAX]
    if not name:
        return "Give it a name first."
    entries = [e for e in load_library() if e["name"] != name]
    if len(entries) >= CUSTOM_LIBRARY_MAX:
        return f"You can keep {CUSTOM_LIBRARY_MAX} scenarios: delete one first."
    entries.append({"name": name, "spec": dict(draft())})
    return f"Saved as {name}." if save_library(entries) else "Your browser would not keep it."


def delete_saved(name):
    entries = load_library()
    kept = [e for e in entries if e["name"] != name]
    if len(kept) == len(entries):
        return "Pick a saved scenario to delete."
    save_library(kept)
    return f"Deleted {name}."


def render_custom():
    state = runstate.state
    values = draft()
    for key, element_id in SLIDER_IDS.items():
        slider = document.getElementById(element_id)
        slider.value = str(values[key])
        document.getElementById(f"{element_id}-out").innerText = f"{SLIDER_LABELS[key]}: {values[key]}"
    document.getElementById("custom-weather").checked = bool(values["weather"])
    document.getElementById("custom-code").value = custom_share_code(values)
    locked = not state.unstarted() or bool(state.campaign_level)
    apply_button = document.getElementById("custom-apply-button")
    apply_button.disabled = locked
    apply_button.title = (
        "Locked once you build anything, advance a round or pick a campaign level." if locked
        else "Starts this run from these settings (only before the first build)."
    )
    document.getElementById("custom-summary").innerText = "Custom scenario" + (": in use" if state.custom_scenario else "")
    document.getElementById("custom-note").innerText = runstate.custom_message or (
        "This run began from a custom start." if state.custom_scenario else
        "Set a start below. Only the start changes: costs, rules and the grade stay normal."
    )
    select = document.getElementById("custom-saved")
    names = [e["name"] for e in load_library()]
    select.innerHTML = "".join(f'<option value="{escape(n, quote=True)}">{escape(n)}</option>' for n in ["(saved scenarios)"] + names)
    select.value = runstate.custom_selected if runstate.custom_selected in names else "(saved scenarios)"
    document.getElementById("custom-delete-button").disabled = runstate.custom_selected not in names
