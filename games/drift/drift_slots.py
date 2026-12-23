"""I-6 Region slots: three regions side by side in one game. The region on screen is the active slot; the other two are
parked as ordinary save states, and all of it rides the save code under "region_slots". Switching itself is
switch_slot() in drift_handlers.py, which can call get_state()/load_state()."""

import copy

from js import document

from drift_model_region import region
from drift_rules import REGION_NAME_MAX_LENGTH, _small_int
from drift_trendgraph import wellbeing_band

SLOT_COUNT = 3
# Parts of a save that belong to the browser or are write-only, so a parked region does not carry them.
SLOT_DROPPED_KEYS = ("region_slots", "achievements_earned", "summary", "wellbeing_score", "collection", "legacy")

slots = {"active": 0, "parked": {}}  # parked: {slot number: {"state", "name", "band", "round", "played"}}
switcher = {"run": None}  # drift_slotswitch.py puts switch_slot here


def slot_entry(state, today):
    """The parked form of a get_state() dict, taken from the live region."""
    return {
        "state": {k: v for k, v in state.items() if k not in SLOT_DROPPED_KEYS},
        "name": region.region_name, "band": wellbeing_band(region.wellbeing_score()),
        "round": region.round_number, "played": today,
    }


def _clean_entry(raw):
    if not (isinstance(raw, dict) and isinstance(raw.get("state"), dict)):
        return None
    name, band, played = raw.get("name"), raw.get("band"), raw.get("played")
    return {
        "state": {k: v for k, v in raw["state"].items() if k not in SLOT_DROPPED_KEYS},
        "name": name[:REGION_NAME_MAX_LENGTH] if isinstance(name, str) else "",
        "band": band if band in ("Struggling", "Managing", "Thriving", "Model Region") else "Struggling",
        "round": raw["round"] if _small_int(raw.get("round"), 1) else 1,
        "played": played[:10] if isinstance(played, str) else "",
    }


def slots_state_fields():
    if not slots["parked"] and slots["active"] == 0:
        return {}
    parked = {str(n): copy.deepcopy(entry) for n, entry in slots["parked"].items()}
    return {"region_slots": {"active": slots["active"], "parked": parked}}


def load_slots(data):
    """A loaded save replaces the slots with its own (none for an older save)."""
    raw = data.get("region_slots")
    raw = raw if isinstance(raw, dict) else {}
    active = raw.get("active")
    slots["active"] = active if _small_int(active, 0) and active < SLOT_COUNT else 0
    parked = raw.get("parked")
    parked = parked if isinstance(parked, dict) else {}
    slots["parked"] = {
        n: entry for n in range(SLOT_COUNT)
        if n != slots["active"] and (entry := _clean_entry(parked.get(str(n)))) is not None
    }


def _escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render_slots():
    buttons = []
    for n in range(SLOT_COUNT):
        if n == slots["active"]:
            name, detail, attrs = region.region_name, f"playing, {wellbeing_band(region.wellbeing_score())}", ' aria-pressed="true" disabled'
        elif n in slots["parked"]:
            entry = slots["parked"][n]
            name, detail, attrs = entry["name"], f"{entry['band']}, round {entry['round']}, {entry['played']}", ' aria-pressed="false"'
        else:
            name, detail, attrs = "", "empty: start another region", ' aria-pressed="false"'
        label = _escape(name) or f"Region {n + 1}"
        buttons.append(
            f'<button type="button" class="secondary slot-button" data-act="slot:{n}"{attrs}>'
            f"<strong>{label}</strong> <small>{_escape(detail)}</small></button>"
        )
    document.getElementById("slot-bar").innerHTML = "".join(buttons)
