"""Run setup: the difficulty presets (G-6) and the Run setup panel that shows them (later sections plug into the same panel)."""

from js import document

import thaw_runstate as runstate
from thaw_bridge import _escape
from thaw_model import difficulty_setting, region, region_b, region_c, region_d
from thaw_rules import DIFFICULTIES, DIFFICULTY_KEYS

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
# The panel: one container, rebuilt from the live game and only written when its markup changed.
# ===========================================================================
def _write_if_changed(element_id, html):
    if _last_html.get(element_id) == html:
        return
    _last_html[element_id] = html
    document.getElementById(element_id).innerHTML = html


def run_setup_html():
    return _difficulty_html()


def render_run_setup():
    _write_if_changed("run-setup-body", run_setup_html())


def handle_setup_action(action):
    """One click on a data-action button of the setup panel or the station desk. Returns True when the
    game changed (the caller then redraws)."""
    kind, _, value = str(action).partition(":")
    if kind == "difficulty":
        return set_difficulty(value)
    return False


# ===========================================================================
# Save: the difficulty key is written only when it is not Standard, and read back only when it is a known key.
# ===========================================================================
def export_setup_state(state):
    if runstate.difficulty != "standard":
        state["difficulty"] = runstate.difficulty


def import_setup_state(data, problems):
    saved = data.get("difficulty")
    if isinstance(saved, str) and saved in DIFFICULTIES:
        runstate.difficulty = saved
    else:
        runstate.difficulty = "standard"
        if "difficulty" in data:
            problems.append("difficulty")
