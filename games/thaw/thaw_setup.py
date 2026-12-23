"""Run setup: the difficulty presets (G-6), the daily boon (GG-30), the Run setup panel and the station desk that show them."""

import datetime
import json

from js import document

import thaw_runstate as runstate
from thaw_bridge import _escape, _read_local_storage_item, _write_local_storage_item
from thaw_model import difficulty_setting, region, region_b, region_c, region_d
from thaw_rules import (
    BOON_CHOICES, BOON_FUNDS, BOON_MONITOR_DISCOUNT, BOON_STORAGE_KEY, DIFFICULTIES, DIFFICULTY_KEYS,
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


# ===========================================================================
# The panel: one container, rebuilt from the live game and only written when its markup changed.
# ===========================================================================
def _write_if_changed(element_id, html):
    if _last_html.get(element_id) == html:
        return
    _last_html[element_id] = html
    document.getElementById(element_id).innerHTML = html


def run_setup_html():
    return "".join(f'<div class="setup-block">{part}</div>' for part in (_difficulty_html(), _boon_html()))


def desk_html():
    """Everything waiting at the station desk (later sections add their cards here)."""
    return "".join((_boon_desk_html(),))


def render_run_setup():
    refresh_boon_discount()
    _write_if_changed("run-setup-body", run_setup_html())
    desk = desk_html()
    _write_if_changed("station-desk", desk)
    document.getElementById("station-desk").hidden = not desk


def handle_setup_action(action):
    """One click on a data-action button of the setup panel or the station desk. Returns True when the
    game changed (the caller then redraws)."""
    kind, _, value = str(action).partition(":")
    if kind == "difficulty":
        return set_difficulty(value)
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


def import_setup_state(data, problems):
    saved = data.get("difficulty")
    if isinstance(saved, str) and saved in DIFFICULTIES:
        runstate.difficulty = saved
    else:
        runstate.difficulty = "standard"
        if "difficulty" in data:
            problems.append("difficulty")
    runstate.boon_in_run = data.get("boon") is True
    if "boon" in data and data.get("boon") is not True:
        problems.append("daily boon flag")
