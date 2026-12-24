"""Run setup: the difficulty presets (G-6), the daily boon (GG-30), the Run setup panel and the station desk that show them."""

import datetime
import json

from js import document

import thaw_runstate as runstate
from thaw_achievements import _achievement_label, achievement_ids_earned
from thaw_bridge import _escape, _read_local_storage_item, _write_local_storage_item
from thaw_model import difficulty_setting, region, region_b, region_c, region_d
from thaw_rules import (
    BOON_CHOICES, BOON_FUNDS, BOON_MONITOR_DISCOUNT, BOON_STORAGE_KEY, DIFFICULTIES, DIFFICULTY_KEYS,
    LOADOUT_UNLOCKS_KEY, LOADOUTS,
)
from thaw_events import (
    can_toggle_crises, can_toggle_grants, crises_desk_html, crises_setup_text, grants_desk_html, grants_setup_text,
    set_crises, set_grants, take_grant,
)
from thaw_stabilise import (
    can_toggle_stabilise, export_stabilise_state, handle_action as handle_stabilise_action, import_stabilise_state,
    stabilise_desk_html, stabilise_setup_text,
)
from thaw_challenge import (
    cold_setup_html, export_challenge_state, handle_cold_action, handle_ladder_action, ladder_desk_html, ladder_setup_html,
)
from thaw_director import desk_html as director_desk_html, handle_action as handle_director_action, is_active as sandbox_on, setup_note_html
from thaw_station import dampening_on, station_warning_html
from thaw_survey import (
    export_survey_state, handle_action as handle_survey_action, import_survey_state, survey_desk_html, survey_setup_html,
)
from thaw_sciencelog import _log_action

_ALL_REGIONS = (region, region_b, region_c, region_d)
_last_html = {}  # container id -> the markup last written, so an unchanged panel is not rebuilt (keeps keyboard focus)


# ===========================================================================
# G-6: difficulty presets. Chosen once before round 1 (like the long game); each shifts every region's
# starting funds by the same amount, so switching back and forth before the first round is exact.
# ===========================================================================
def can_set_difficulty():
    return not runstate.run_over and all(r.round_number == 1 for r in _ALL_REGIONS)


def set_difficulty(key):
    """Picks a preset. Returns True when it took (a known key, before round 1)."""
    if key not in DIFFICULTIES or not can_set_difficulty():
        return False
    shift = DIFFICULTIES[key]["funds"] - difficulty_setting("funds")
    runstate.difficulty = key
    for r in _ALL_REGIONS:
        r.funds = max(0.0, r.funds + shift)
    return True


def difficulty_summary(key):
    d = DIFFICULTIES[key]
    funds = f"{d['funds']:+.0f}" if d["funds"] else "no change to"
    return (
        f"{d['label']}: background rise x{d['rise']:g}, methane feedback x{d['feedback']:g}, "
        f"starting funds {funds}, Monitoring costs {d['monitor_cost']}."
    )


def difficulty_text():
    text = difficulty_summary(runstate.difficulty)
    if runstate.difficulty != "standard":
        text += " This makes it an unranked run: it is kept out of the community comparison."
    if not can_set_difficulty():
        text += " (Locked once the first round has been played.)"
    return text


def _difficulty_html():
    locked = not can_set_difficulty()
    buttons = "".join(
        f'<button type="button" id="setup-difficulty-{key}" class="secondary" data-action="difficulty:{key}" '
        f'aria-pressed="{"true" if runstate.difficulty == key else "false"}"'
        f'{" disabled" if locked and runstate.difficulty != key else ""}>{DIFFICULTIES[key]["label"]}</button>'
        for key in DIFFICULTY_KEYS
    )
    return (
        '<p class="meter-label">Difficulty</p>'
        f'<div class="policy-stance-buttons" role="group" aria-label="Difficulty">{buttons}</div>'
        f'<p class="comparison-message">{_escape(difficulty_text())}</p>'
    )


# ===========================================================================
# GG-29: loadouts (Scout, Builder, Gambler). Chosen once for Region A before anything is invested; each shifts the
# starting funds and the permafrost-protection head start. Scout is open from the start; the others unlock through
# achievements, and an unlock is kept for good on this device (localStorage), like the map skins.
# ===========================================================================
_unlocked_loadouts = set()
_unlocks_read = []  # holds one item once the stored list has been read


def _loadout(key):
    for entry in LOADOUTS:
        if entry[0] == key:
            return entry
    return None


def load_loadout_unlocks():
    _unlocked_loadouts.clear()
    try:
        listed = json.loads(_read_local_storage_item(LOADOUT_UNLOCKS_KEY) or "[]")
    except (ValueError, TypeError):
        listed = []
    if isinstance(listed, list):
        _unlocked_loadouts.update(k for k in listed if isinstance(k, str) and _loadout(k) and _loadout(k)[5])


def record_loadout_unlocks():
    """Adds every loadout whose achievement is currently earned to the stored list; returns the new ones."""
    if not _unlocks_read:
        load_loadout_unlocks()
        _unlocks_read.append(True)
    earned = set(achievement_ids_earned())
    fresh = [k for k, _l, _b, _f, _d, ach in LOADOUTS if ach and ach in earned and k not in _unlocked_loadouts]
    if fresh:
        _unlocked_loadouts.update(fresh)
        _write_local_storage_item(LOADOUT_UNLOCKS_KEY, json.dumps(sorted(_unlocked_loadouts)))
    return fresh


def loadout_available(key):
    entry = _loadout(key)
    return entry is not None and (entry[5] is None or key in _unlocked_loadouts)


def can_choose_loadout():
    return (
        runstate.loadout is None and not runstate.run_over and region.round_number == 1
        and sum(region.capacity.values()) == 0
    )


def choose_loadout(key):
    """Applies a loadout to Region A. Returns True when it took."""
    record_loadout_unlocks()
    if not can_choose_loadout() or not loadout_available(key):
        return False
    _key, _label, _blurb, funds, dampening, _ach = _loadout(key)
    runstate.loadout = key
    region.loadout_dampening = dampening
    region.funds = max(0.0, region.funds + funds)
    _log_action("A", f"the {_label} loadout was chosen for the station.")
    return True


def loadout_text():
    if runstate.loadout:
        entry = _loadout(runstate.loadout)
        return f"{entry[1]} loadout chosen. {entry[2]}"
    if not can_choose_loadout():
        return "No loadout. It can only be picked before anything is invested in Region A."
    return "Optional: pick one before you invest anything. It stacks with the policy stance."


def _loadout_html():
    free = can_choose_loadout()
    buttons = []
    for key, label, blurb, _f, _d, ach in LOADOUTS:
        locked = not loadout_available(key)
        pressed = runstate.loadout == key
        tip = _escape(blurb + (f" Unlocks with the achievement {_achievement_label(ach)}." if locked else ""))
        extra = " (locked)" if locked else ""
        disabled = " disabled" if (locked or not free) and not pressed else ""
        buttons.append(
            f'<button type="button" id="setup-loadout-{key}" class="secondary" data-action="loadout:{key}" '
            f'title="{tip}" aria-pressed="{"true" if pressed else "false"}"{disabled}>{label}{extra}</button>'
        )
    lines = "".join(
        f'<li>{_escape(label)}: {_escape(blurb)}'
        + (f" Unlocks with: {_escape(_achievement_label(ach))}." if not loadout_available(key) else "")
        + "</li>"
        for key, label, blurb, _f, _d, ach in LOADOUTS
    )
    return (
        '<p class="meter-label">Starting loadout (Region A, optional)</p>'
        f'<div class="policy-stance-buttons" role="group" aria-label="Starting loadout">{"".join(buttons)}</div>'
        f'<p class="comparison-message">{_escape(loadout_text())}</p>'
        f'<ul class="setup-list">{lines}</ul>'
    )


# ===========================================================================
# GG-30: the daily boon. Opt-in (off by default) and per device: the choice, the day it was made and the on/off
# switch live in localStorage, never in a save. The first session of a calendar day offers two tiny boons; there is no
# streak and skipping costs nothing. "+10 funds" is paid once into Region A; "cheaper Monitoring" lasts that day.
# ===========================================================================
_boon = {}  # the stored boon record, read from localStorage once and then kept in step with it


def _today():
    return datetime.date.today().isoformat()


def _clean_boon(raw):
    out = {"on": False, "day": None, "choice": None}
    if not isinstance(raw, dict):
        return out
    out["on"] = raw.get("on") is True
    day = raw.get("day")
    if isinstance(day, str) and len(day) == 10 and day[4] == "-" and day[7] == "-":
        out["day"] = day
        choice = raw.get("choice")
        out["choice"] = choice if choice in BOON_CHOICES else "skip"
    return out


def boon_state():
    if not _boon:
        try:
            _boon.update(_clean_boon(json.loads(_read_local_storage_item(BOON_STORAGE_KEY) or "null")))
        except (ValueError, TypeError):
            _boon.update(_clean_boon(None))
    return _boon


def _save_boon():
    _write_local_storage_item(BOON_STORAGE_KEY, json.dumps(boon_state()))


def boon_offer_open():
    """True when the boon is switched on and today's pick has not been made yet."""
    b = boon_state()
    return b["on"] and b["day"] != _today()


def refresh_boon_discount():
    b = boon_state()
    active = b["on"] and b["day"] == _today() and b["choice"] == "monitor"
    runstate.boon_monitor_discount = BOON_MONITOR_DISCOUNT if active else 0


def set_boon_enabled(on):
    boon_state()["on"] = bool(on)
    _save_boon()
    refresh_boon_discount()
    return True


def claim_boon(choice):
    """Makes today's pick. Returns True when it was taken (the offer was open and the choice is known)."""
    if choice not in BOON_CHOICES or not boon_offer_open():
        return False
    b = boon_state()
    b["day"], b["choice"] = _today(), choice
    if choice == "funds":
        region.funds += BOON_FUNDS
        runstate.boon_in_run = True
        _log_action("A", f"today's daily boon: {BOON_FUNDS:.0f} funds for the station.")
    elif choice == "monitor":
        runstate.boon_in_run = True
        _log_action("A", f"today's daily boon: Monitoring costs {BOON_MONITOR_DISCOUNT} less.")
    _save_boon()
    refresh_boon_discount()
    return True


def boon_text():
    b = boon_state()
    if not b["on"]:
        return (
            "Off. Switch it on to be offered one tiny boon the first time you play each day: "
            f"+{BOON_FUNDS:.0f} funds, or Monitoring {BOON_MONITOR_DISCOUNT} cheaper for the day. "
            "No streak, nothing lost by skipping. A run that uses a boon is unranked."
        )
    if b["day"] == _today():
        what = {
            "funds": f"+{BOON_FUNDS:.0f} funds taken.",
            "monitor": f"Monitoring costs {BOON_MONITOR_DISCOUNT} less today.",
        }.get(b["choice"], "skipped for today.")
        return f"On. Today's boon: {what} A new pick opens tomorrow."
    return "On. Today's pick is waiting at the station desk."


def _boon_html():
    on = boon_state()["on"]
    return (
        '<p class="meter-label">Daily boon (optional)</p>'
        f'<button type="button" id="setup-boon-toggle" class="secondary" data-action="boon-toggle" '
        f'aria-pressed="{"true" if on else "false"}">Daily boon: {"on" if on else "off"}</button>'
        f'<p class="comparison-message">{_escape(boon_text())}</p>'
    )


def _boon_desk_html():
    if not boon_offer_open():
        return ""
    return (
        '<div class="desk-card"><p class="meter-label">Daily boon</p>'
        '<p class="comparison-message">Pick one tiny boon for today. No streak, no pressure.</p>'
        '<div class="policy-stance-buttons">'
        f'<button type="button" id="desk-boon-funds" class="secondary" data-action="boon:funds">+{BOON_FUNDS:.0f} funds (Region A)</button>'
        f'<button type="button" id="desk-boon-monitor" class="secondary" data-action="boon:monitor">Monitoring {BOON_MONITOR_DISCOUNT} cheaper today</button>'
        '<button type="button" id="desk-boon-skip" class="secondary" data-action="boon:skip">Not today</button>'
        '</div></div>'
    )


def _toggle_html(block_id, action, label, on, text, locked):
    return (
        f'<button type="button" id="{block_id}" class="secondary" data-action="{action}" '
        f'aria-pressed="{"true" if on else "false"}"{" disabled" if locked else ""}>{label}: {"on" if on else "off"}</button>'
        f'<p class="comparison-message">{_escape(text)}{" (Locked once the first round has been played.)" if locked else ""}</p>'
    )


def _events_html():
    grants, crises = runstate.grants["on"], runstate.crises["on"]
    return (
        '<p class="meter-label">Crisis events (optional)</p>'
        + _toggle_html("setup-crises-toggle", "crises-toggle", "Crisis events", crises, crises_setup_text(),
                       not can_toggle_crises())
        + '<p class="meter-label">Research grants (optional)</p>'
        + _toggle_html("setup-grants-toggle", "grants-toggle", "Research grants", grants, grants_setup_text(),
                       not can_toggle_grants())
        + '<p class="meter-label">Sensor routing (optional)</p>'
        + _toggle_html("setup-stabilise-toggle", "stabilise-toggle", "Sensor routing", runstate.stabilise["on"],
                       stabilise_setup_text(), not can_toggle_stabilise())
    )


# ===========================================================================
# The panel: one container, rebuilt from the live game and only written when its markup changed.
# ===========================================================================
def _write_if_changed(element_id, html):
    if _last_html.get(element_id) == html:
        return
    _last_html[element_id] = html
    document.getElementById(element_id).innerHTML = html


def run_setup_html():
    if sandbox_on():  # GG-8: the other run settings are paused inside the Director sandbox
        return setup_note_html()
    return "".join(f'<div class="setup-block">{part}</div>' for part in (_difficulty_html(), _loadout_html(), _boon_html(), _events_html(), survey_setup_html(), ladder_setup_html(), cold_setup_html()))


def desk_html():
    """Everything waiting at the station desk (later sections add their cards here)."""
    if sandbox_on():
        return director_desk_html()
    return "".join((crises_desk_html(), grants_desk_html(), stabilise_desk_html(), survey_desk_html(), ladder_desk_html(), station_warning_html(), _boon_desk_html()))


def render_run_setup():
    record_loadout_unlocks()
    refresh_boon_discount()
    _write_if_changed("run-setup-body", run_setup_html())
    desk = desk_html()
    _write_if_changed("station-desk", desk)
    document.getElementById("station-desk").hidden = not desk


def handle_setup_action(action):
    """One click on a data-action button of the setup panel or the station desk. Returns True when the
    game changed (the caller then redraws)."""
    kind, _, value = str(action).partition(":")
    if kind == "director":
        return handle_director_action(value)
    if sandbox_on():  # GG-8: only the Director's own buttons work inside the sandbox
        return False
    if kind in ("survey", "survey-toggle", "survey-map"):
        return handle_survey_action(action)
    if kind == "ladder":
        return handle_ladder_action(action)
    if kind == "coldcase":
        return handle_cold_action(action)
    if kind == "stabilise-toggle" or kind.startswith("stab-"):
        return handle_stabilise_action(action)
    if kind == "difficulty":
        return set_difficulty(value)
    if kind == "crises-toggle":
        return set_crises(not runstate.crises["on"])
    if kind == "grants-toggle":
        return set_grants(not runstate.grants["on"])
    if kind == "grant":
        return take_grant(value)
    if kind == "loadout":
        return choose_loadout(value)
    if kind == "boon-toggle":
        return set_boon_enabled(not boon_state()["on"])
    if kind == "boon":
        return claim_boon(value)
    return False


# ===========================================================================
# Save: the difficulty key is written only when it is not Standard, and read back only when it is a known key.
# ===========================================================================
def export_setup_state(state):
    if runstate.difficulty != "standard":
        state["difficulty"] = runstate.difficulty
    if runstate.boon_in_run:
        state["boon"] = True
    if runstate.loadout:
        state["loadout"] = runstate.loadout
    if dampening_on():
        state["station_dampening"] = True  # GG-3: this run started with the upgrade
    export_stabilise_state(state)
    export_challenge_state(state)
    export_survey_state(state)


def import_setup_state(data, problems):
    saved = data.get("difficulty")
    if isinstance(saved, str) and saved in DIFFICULTIES:
        runstate.difficulty = saved
    else:
        runstate.difficulty = "standard"
        if "difficulty" in data:
            problems.append("difficulty")
    runstate.station_run = data.get("station_dampening") is True
    if "station_dampening" in data and data.get("station_dampening") is not True:
        problems.append("station upgrade flag")
    import_stabilise_state(data, problems)
    import_survey_state(data, problems)
    runstate.boon_in_run = data.get("boon") is True
    if "boon" in data and data.get("boon") is not True:
        problems.append("daily boon flag")
    saved_loadout = data.get("loadout")
    if isinstance(saved_loadout, str) and _loadout(saved_loadout):
        runstate.loadout = saved_loadout
        region.loadout_dampening = _loadout(saved_loadout)[4]
    else:
        runstate.loadout = None
        region.loadout_dampening = 0.0
        if "loadout" in data:
            problems.append("loadout")
