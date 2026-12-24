"""Click handlers for the optional modes panel (#modes-panel): daily perk, crate, commodity contracts, the two opt-in
toggles and the snapshot code. One listener on the panel reads each button's data-act ("kind:argument").
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

from js import document

import herd_runstate as runstate
import herd_modifiers as mods
from herd_mix import MIX_EVEN, shift
from herd_achievements import _display_milestone_toast
from herd_crate import open_crate
from herd_paddocks import PLOT_KINDS, clear_plot, place_plot
from herd_purchases import _confirm_dialog_ask
from herd_savegame import get_state
from herd_snapshot import make_snapshot, read_snapshot
from herd_loading import load_state
from herd_renderer import render


def pick_daily(boon_id):
    """Takes today's perk (or puts it down again when it is already the one in use). True when the pick changed."""
    day = mods.today()
    if runstate.sandbox_active or boon_id not in mods.daily_pair(day):
        return False
    if runstate.daily_boon and runstate.daily_boon[0] == mods.day_key(day) and runstate.daily_boon[1] == boon_id:
        runstate.daily_boon = None
    else:
        runstate.daily_boon = [mods.day_key(day), boon_id]
    return True


def set_mode(name, on):
    """Turns the opt-in commodity, disaster, rival or work-split mode on or off for this farm. True when it changed."""
    farm = runstate.farm
    if name == "mix":  # F-8: offered once poultry is unlocked
        if runstate.sandbox_active or bool(on) == (farm.mix is not None) or (on and not farm.poultry_unlocked()):
            return False
        farm.mix = list(MIX_EVEN) if on else None
        return True
    if runstate.sandbox_active or name not in ("commodities", "disasters", "rivals"):
        return False
    attr = f"{name}_enabled"
    if getattr(farm, attr) == bool(on):
        return False
    setattr(farm, attr, bool(on))
    if name == "commodities" and not on:
        farm.contracts = {}
    return True


def move_work(segment, direction):
    """F-8: one button press on the work split. True when it changed."""
    farm = runstate.farm
    if runstate.sandbox_active or farm.mix is None:
        return False
    new = shift(farm.mix, segment, direction)
    if new is None:
        return False
    farm.mix = new
    return True


def on_map_plot(cell):
    """Builds the chosen plot kind on a square, or clears it with the Clear tool. True when the map changed."""
    try:
        row, col = (int(part) for part in cell.split(","))
    except ValueError:
        return False
    if runstate.sandbox_active:
        return False
    if runstate.map_tool == "clear":
        return clear_plot(runstate.farm, row, col)
    return place_plot(runstate.farm, row, col, runstate.map_tool)


def _refocus(act):
    """The panel is redrawn after every action, so keyboard users get their place back."""
    finder = getattr(document, "querySelector", None)
    if finder is None:
        return
    element = finder(f'#modes-panel [data-act="{act}"]')
    if element is not None:
        element.focus()


def on_modes_click(event=None):
    target = getattr(event, "target", None)
    act = target.getAttribute("data-act") if target is not None else None
    if not act:
        return
    kind, _, arg = str(act).partition(":")
    if kind == "daily":
        changed = pick_daily(arg)
    elif kind == "crate":
        label = open_crate(arg)
        changed = label is not None
        if changed:
            _display_milestone_toast(f"\U0001F381 Crate opened: {label}.")
    elif kind == "toggle":
        changed = set_mode(arg, bool(getattr(target, "checked", False)))
    elif kind == "tool":
        changed = arg in PLOT_KINDS or arg == "clear"
        if changed:
            runstate.map_tool = arg
    elif kind == "plot":
        changed = on_map_plot(arg)
    elif kind == "mix":
        segment, _, step = arg.partition(":")
        changed = step in ("+1", "-1") and move_work(segment, int(step))
    elif kind == "contract":
        changed = mods.sign_contract(runstate.farm, arg)
    else:
        return
    if changed:
        render()
        _refocus(act)


def _snapshot_status(text):
    document.getElementById("snapshot-status").innerText = text


def on_snapshot_make(event=None):
    if runstate.sandbox_active:
        _snapshot_status("Leave the practice sandbox first; a snapshot is always of your real farm.")
        return
    box = document.getElementById("snapshot-code-box")
    box.value = make_snapshot(get_state())
    select = getattr(box, "select", None)
    if select is not None:
        select()
    _snapshot_status("Challenge code ready. Copy it whole and send it: whoever loads it plays your farm from this round and tries to beat your best score.")


def on_snapshot_load(event=None):
    if runstate.sandbox_active:
        _snapshot_status("Leave the practice sandbox first.")
        return
    ok, payload = read_snapshot(document.getElementById("snapshot-code-box").value)
    if not ok:
        _snapshot_status(payload)
        return
    state = dict(payload["state"])
    state.setdefault("challenge_beat", [payload["beat"], payload.get("round", 0)])

    def do_load():
        try:
            load_state(state)
        except ValueError as problem:
            _snapshot_status(f"That snapshot could not be loaded: {problem}")
            return
        _snapshot_status(f"Snapshot loaded. Beat {payload['beat']:g}.")
        render()

    _confirm_dialog_ask(
        "herd-snapshot-load",
        "Loading a snapshot replaces the farm you are playing now. Save yours first if you want it back.",
        "Load the snapshot", do_load, allow_skip=False,
    )
