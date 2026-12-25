"""H-5: three named chain slots inside one save. The chain in play is always the top level of the save (so every old save
and every other module works unchanged); the other two chains wait in `slot_table` as full snapshots and travel in the
save under `slots`. This module holds the table, its save/load and the strip drawn in the header; the switch itself is
in loop_slotactions.py (it needs get_state and load_state, which come later)."""

import copy
import time

from js import document

import loop_runstate as runstate

SLOT_COUNT = 3
SLOT_NAME_MAX = 20
# Keys of get_state() that belong to the whole career, not to one chain (or are write-only): a slot snapshot leaves them
# out, and a chain switched in takes the live ones.
SHARED_KEYS = (
    "career", "past_chains", "chains_completed_count", "goods_categories_tried", "regional_hint_seen", "summary",
    "achievements_earned", "lifetime_circular_fraction", "slots", "slot_active", "juggle",
)
REQUIRED_STATE_KEYS = {
    "cycle_number": int, "funds": (int, float), "total_extracted": (int, float), "total_produced": (int, float),
    "circularity_investment": dict, "circular_fraction_log": list,
}


def default_name(index):
    return f"Chain {index + 1}"


def _empty(index):
    return {"name": default_name(index), "state": None, "played": 0, "pct": 0}


slot_table = [_empty(i) for i in range(SLOT_COUNT)]  # name, snapshot (None for the active slot or an empty one), epoch secs, percent
slot_report = []  # [(name, "reset" | "repaired")] from the most recent load


def slot_now():
    return int(time.time())


def clean_name(text, index):
    """A slot name as stored: one plain line, trimmed, at most SLOT_NAME_MAX characters (empty = the default name)."""
    if not isinstance(text, str):
        return default_name(index)
    return " ".join(text.split())[:SLOT_NAME_MAX] or default_name(index)


def live_percent():
    return round(runstate.chain.circular_fraction_this_cycle() * 100)


def _plain_number(value, low, high):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and low <= value <= high


# QA-2: the range each of those numbers must be in (a NaN or an infinity is in none; a cycle count in the billions
# would hang the page).
REQUIRED_RANGES = {
    "cycle_number": (1, 1_000_000), "funds": (-1e12, 1e12), "total_extracted": (0, 1e12), "total_produced": (0, 1e12),
}


def state_is_usable(state):
    """True when a saved snapshot has the keys load_state() cannot do without, each of the right kind."""
    if not isinstance(state, dict):
        return False
    for key, kind in REQUIRED_STATE_KEYS.items():
        value = state.get(key)
        if isinstance(value, bool) or not isinstance(value, kind):
            return False
    if not all(_plain_number(state[key], low, high) for key, (low, high) in REQUIRED_RANGES.items()):
        return False
    if state["cycle_number"] != int(state["cycle_number"]):
        return False
    return all(_plain_number(v, 0, 1) for v in state["circular_fraction_log"])


def slots_to_save():
    """{} for the ordinary case (one chain, default names), else the active index and one row per slot."""
    occupied = any(entry["state"] is not None for entry in slot_table)
    renamed = any(entry["name"] != default_name(i) for i, entry in enumerate(slot_table))
    if runstate.active_slot == 0 and not occupied and not renamed:
        return {}
    rows = []
    for i, entry in enumerate(slot_table):
        row = {"name": entry["name"]}
        if i == runstate.active_slot:
            row["played"], row["pct"] = slot_now(), live_percent()
        else:
            row["played"], row["pct"] = entry["played"], entry["pct"]
            if entry["state"] is not None:
                row["state"] = copy.deepcopy(entry["state"])
        rows.append(row)
    return {"slot_active": runstate.active_slot, "slots": rows}


def load_slots(data):
    """Reads `slot_active` / `slots` back. Anything wrong falls back to one chain with the default names (a damaged
    snapshot is dropped, not the whole save); what was dropped is listed in slot_report."""
    slot_table[:] = [_empty(i) for i in range(SLOT_COUNT)]
    slot_report.clear()
    runstate.active_slot = 0
    raw_rows, raw_active = data.get("slots"), data.get("slot_active")
    if raw_rows is None and raw_active is None:
        return
    if not (isinstance(raw_rows, list) and len(raw_rows) == SLOT_COUNT):
        slot_report.append(("Chain slots", "reset"))
        return
    active = raw_active if isinstance(raw_active, int) and not isinstance(raw_active, bool) and 0 <= raw_active < SLOT_COUNT else 0
    if active != raw_active:
        slot_report.append(("Active chain slot", "repaired"))
    runstate.active_slot = active
    for i, row in enumerate(raw_rows):
        if not isinstance(row, dict):
            slot_report.append((f"Chain slot {i + 1}", "reset"))
            continue
        entry = slot_table[i]
        entry["name"] = clean_name(row.get("name"), i)
        played, pct = row.get("played"), row.get("pct")
        entry["played"] = int(played) if _plain_number(played, 0, 4_000_000_000) else 0
        entry["pct"] = int(round(pct)) if _plain_number(pct, 0, 100) else 0
        if i != active and row.get("state") is not None:
            if state_is_usable(row["state"]):
                entry["state"] = copy.deepcopy(row["state"])
            else:
                slot_report.append((f"{entry['name']} (slot {i + 1})", "reset"))


def ago_text(seconds):
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60} min ago"
    if seconds < 86400:
        return f"{seconds // 3600} h ago"
    days = seconds // 86400
    return f"{days} day{'' if days == 1 else 's'} ago"


def slot_detail(index):
    """The second line of a slot's button: circular share and when it was last played."""
    entry = slot_table[index]
    if index == runstate.active_slot:
        return f"{live_percent()}% circular, playing now"
    if entry["state"] is None:
        return "empty, starts a new chain"
    when = ago_text(max(0, slot_now() - entry["played"])) if entry["played"] else "a while ago"
    return f"{entry['pct']}% circular, played {when}"


def _element(tag, text="", class_name=None, element_id=None):
    item = document.createElement(tag)
    if element_id:
        item.id = element_id
    if class_name:
        item.className = class_name
    if text:
        item.innerText = text
    return item


def build_slots():
    """Makes the header strip (three buttons) and the Rename fold-out once, inside the empty #slot-switcher."""
    holder = document.getElementById("slot-switcher")
    holder.innerHTML = ""
    holder.setAttribute("role", "group")
    holder.setAttribute("aria-label", "Chain slots")
    row = _element("div", "", "slot-row")
    for i in range(SLOT_COUNT):
        button = _element("button", "", "secondary slot-button", f"slot-{i}-button")
        button.setAttribute("type", "button")
        button.setAttribute("aria-pressed", "false")
        row.appendChild(button)
    holder.appendChild(row)
    names = _element("details", "", "slot-rename", "slot-rename-panel")
    names.appendChild(_element("summary", "Rename chains", "", "slot-rename-summary"))
    for i in range(SLOT_COUNT):
        label = _element("label", f"Name for slot {i + 1}", "slot-rename-label")
        label.setAttribute("for", f"slot-{i}-name-input")
        field = _element("input", "", "slot-name-input", f"slot-{i}-name-input")
        field.setAttribute("type", "text")
        field.setAttribute("maxlength", str(SLOT_NAME_MAX))
        names.appendChild(label)
        names.appendChild(field)
    holder.appendChild(names)
    status = _element("p", "", "slot-status", "slot-status")  # read out by screen readers; the buttons show the state
    status.setAttribute("role", "status")
    holder.appendChild(status)


def render_slots():
    for i in range(SLOT_COUNT):
        button = document.getElementById(f"slot-{i}-button")
        active = i == runstate.active_slot
        button.innerText = f"{i + 1}. {slot_table[i]['name']}\n{slot_detail(i)}"
        button.setAttribute("aria-pressed", "true" if active else "false")
        button.setAttribute("aria-label", f"Chain {i + 1}, {slot_table[i]['name']}: {slot_detail(i)}")
        if active:
            button.classList.add("selected")
        else:
            button.classList.remove("selected")
        field = document.getElementById(f"slot-{i}-name-input")
        if getattr(field, "value", None) != slot_table[i]["name"] and not _is_focused(field):
            field.value = slot_table[i]["name"]


def _is_focused(element):
    try:
        return document.activeElement is element
    except AttributeError:
        return False
