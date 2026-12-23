"""GD-2 the Harbor Charter: a small skill tree (shared/skill_tree.py rules, drawn by shared/skill-tree.js) bought with Charter
Marks, kept in this browser (localStorage `tide-charter-v1`).

Marks are earned, never bought and never random, from three sources that each have a cap:
  * 1 per run played to the end of season 12 (at most CHARTER_RUN_CAP runs; a Harbor Trial does not count here)
  * 1 per CHARTER_ACH_PER_MARK achievements earned in one run, the best count this browser has seen (at most CHARTER_ACH_CAP)
  * 1 per CHARTER_STARS_PER_MARK Harbor Trial stars (at most CHARTER_STARS_CAP)
The tree (8 marks in all) has two run perks, used by a run started from the board's "Start a Charter run" button (that run
is marked and stays out of the standard records like custom rules), and three cosmetic pier styles that change the harbour
scene only and are free to wear on any run. Marks are never lost: a perk can be refunded, one at a time or all at once."""

import json

import skill_tree as tree_rules
from js import document

import tide_runstate as runstate
from tide_achievements import achievement_ids_earned
from tide_bridge import _clamped_int, _read_local_storage_item, _write_local_storage_item
from tide_trials import stars_total

CHARTER_KEY = "tide-charter-v1"
CHARTER_RUN_SEASONS = 12
CHARTER_RUN_CAP = 5
CHARTER_ACH_PER_MARK = 3
CHARTER_ACH_CAP = 6
CHARTER_STARS_PER_MARK = 3
CHARTER_STARS_CAP = 6
SANDBAG_START_CAPACITY = 3  # Adaptation capacity of the first tier ("Sandbag berms")

CHARTER_TREE = {
    "id": "harbor_charter", "title": "Harbor Charter", "currency": "Charter Marks",
    "branches": [
        {"id": "run", "title": "Run perks", "blurb": "Used by a run started from the Charter button."},
        {"id": "pier", "title": "Pier styles", "blurb": "Cosmetic: how the harbour's pier looks."},
    ],
    "nodes": [
        {"id": "sandbag_start", "branch": "run", "cost": 2, "label": "Sandbag start",
         "description": "A Charter run begins with the first adaptation tier, Sandbag berms, already built (no funds spent)."},
        {"id": "second_monitor", "branch": "run", "cost": 2, "label": "Second monitor charge",
         "description": "A Charter run may fund one more monitoring report while the cooldown is still running."},
        {"id": "pier_stone", "branch": "pier", "cost": 1, "label": "Stone pier",
         "description": "A pier of grey blocks, drawn in the harbour scene."},
        {"id": "pier_lantern", "branch": "pier", "cost": 1, "label": "Lantern pier", "requires": ["pier_stone"],
         "description": "A pier with a row of lanterns along its edge."},
        {"id": "pier_coral", "branch": "pier", "cost": 2, "label": "Coral pier", "requires": ["pier_lantern"],
         "description": "A pier of pink coral stone with a scalloped edge."},
    ],
}
RUN_PERKS = ("sandbag_start", "second_monitor")
PIER_STYLES = (("driftwood", "Driftwood (the plain pier)", None), ("stone", "Stone pier", "pier_stone"),
               ("lantern", "Lantern pier", "pier_lantern"), ("coral", "Coral pier", "pier_coral"))
_charter_cursor = {"season": 1}
_charter_ui = {"confirm": False, "message": "", "view": None, "sig": None, "proxies": []}


def _empty_record():
    return {"owned": [], "runs": 0, "ach": 0, "pier": "driftwood"}


def load_charter():
    """The stored Charter record; every field is checked (unknown perks, impossible counts and a pier style that is not
    owned all fall back to the defaults), and an owned list that costs more than the marks earned is trimmed, newest first."""
    record = _empty_record()
    raw = _read_local_storage_item(CHARTER_KEY)
    try:
        data = json.loads(raw) if raw else {}
    except (ValueError, TypeError):
        data = {}
    if not isinstance(data, dict):
        return record
    record["runs"] = _clamped_int(data.get("runs"), 0, CHARTER_RUN_CAP)
    record["ach"] = _clamped_int(data.get("ach"), 0, 10**4)
    record["owned"] = tree_rules.sanitize_owned(CHARTER_TREE, data.get("owned"), marks_earned(record), "trim")
    pier = data.get("pier")
    record["pier"] = pier if pier in owned_pier_ids(record) else "driftwood"
    return record


def save_charter(record):
    _write_local_storage_item(CHARTER_KEY, json.dumps(
        {"owned": record["owned"], "runs": record["runs"], "ach": record["ach"], "pier": record["pier"]}))


def owned_pier_ids(record):
    return [style for style, _label, node in PIER_STYLES if node is None or node in record["owned"]]


def marks_breakdown(record=None, stars=None):
    record = load_charter() if record is None else record
    stars = stars_total() if stars is None else stars
    return {
        "runs": min(record["runs"], CHARTER_RUN_CAP),
        "achievements": min(record["ach"] // CHARTER_ACH_PER_MARK, CHARTER_ACH_CAP),
        "trials": min(stars // CHARTER_STARS_PER_MARK, CHARTER_STARS_CAP),
    }


def marks_earned(record=None, stars=None):
    return sum(marks_breakdown(record, stars).values())


def marks_left(record=None):
    record = load_charter() if record is None else record
    return tree_rules.points_left(CHARTER_TREE, record["owned"], marks_earned(record))


def charter_resync():
    """After a new run or a loaded save: the season counter restarts from where the run is, so nothing is banked twice."""
    _charter_cursor["season"] = runstate.state.season


def charter_sync():
    """Called from render() (idempotent): banks a mark when this run has just resolved its CHARTER_RUN_SEASONS-th season,
    and remembers the most achievements any run has earned here. Returns True when the stored record changed."""
    state = runstate.state
    previous = _charter_cursor["season"]
    _charter_cursor["season"] = state.season
    record = load_charter()
    changed = False
    if (not state.trial and previous <= CHARTER_RUN_SEASONS < state.season
            and state.season - 1 >= CHARTER_RUN_SEASONS and record["runs"] < CHARTER_RUN_CAP):
        record["runs"] += 1
        changed = True
        state._log_ticker("Harbor Charter: a run to the end of season 12 earns a Charter Mark.")
    earned_now = len(achievement_ids_earned())
    if earned_now > record["ach"]:
        record["ach"] = min(earned_now, 10**4)
        changed = True
    if changed:
        save_charter(record)
    return changed


def apply_charter(state, owned):
    """Turns a fresh settlement into a Charter run with the owned run perks. Returns the perk ids applied."""
    perks = [perk for perk in RUN_PERKS if perk in owned]
    if not perks:
        return []
    state.charter = {"perks": perks, "bonus": 0}
    if "sandbag_start" in perks:
        state.capacity["adaptation"] = max(state.capacity["adaptation"], SANDBAG_START_CAPACITY)
        state._log_ticker("Harbor Charter: the run begins with Sandbag berms already built.")
    if "second_monitor" in perks:
        state._log_ticker("Harbor Charter: one extra monitoring report may be funded while the cooldown runs.")
    return perks


def clean_charter(item):
    """Save-field validator: the perks a saved Charter run was started with, or None."""
    if not isinstance(item, dict) or not isinstance(item.get("perks"), list):
        return None
    perks = [perk for perk in RUN_PERKS if perk in item["perks"]]
    if not perks:
        return None
    return {"perks": perks, "bonus": _clamped_int(item.get("bonus"), 0, 10**4)}


# ---- buying and refunding ------------------------------------------------------------------------------------------
def buy_perk(node_id):
    record = load_charter()
    result = tree_rules.buy(CHARTER_TREE, record["owned"], node_id, marks_earned(record))
    if result["ok"]:
        record["owned"] = result["owned"]
        save_charter(record)
    return result


def refund_perk(node_id):
    record = load_charter()
    result = tree_rules.refund(CHARTER_TREE, record["owned"], node_id)
    if result["ok"]:
        record["owned"] = result["owned"]
        if record["pier"] not in owned_pier_ids(record):
            record["pier"] = "driftwood"
        save_charter(record)
    return result


def refund_all_perks():
    record = load_charter()
    record["owned"], record["pier"] = [], "driftwood"
    save_charter(record)
    return True


def set_pier(style):
    record = load_charter()
    if style not in owned_pier_ids(record):
        return False
    record["pier"] = style
    save_charter(record)
    return True


def run_perks_owned(record=None):
    record = load_charter() if record is None else record
    return [perk for perk in RUN_PERKS if perk in record["owned"]]


# ---- the board and the page ----------------------------------------------------------------------------------------
def charter_summary_text(record=None):
    record = load_charter() if record is None else record
    parts = marks_breakdown(record)
    left = marks_left(record)
    return (f"Charter Marks: {marks_earned(record)} earned, {left} to spend. From runs played to the end of season 12 "
            f"({parts['runs']} of {CHARTER_RUN_CAP}), achievements ({parts['achievements']} of {CHARTER_ACH_CAP}, one per "
            f"{CHARTER_ACH_PER_MARK} earned in one run) and Harbor Trial stars ({parts['trials']} of {CHARTER_STARS_CAP}, one per "
            f"{CHARTER_STARS_PER_MARK}). Nothing is lost: every perk can be refunded.")


def charter_board_html(confirm=False):
    record = load_charter()
    perks = run_perks_owned(record)
    parts = [f'<p class="comparison-message">{charter_summary_text(record)}</p>']
    if perks:
        names = ", ".join(next(n["label"] for n in CHARTER_TREE["nodes"] if n["id"] == p) for p in perks)
        label = "Click again to replace this run" if confirm else "Start a Charter run"
        parts.append(f'<p class="comparison-message">A Charter run uses: {names}. It stays out of the Almanac, the personal best '
                     f'and the library, like custom rules.</p>'
                     f'<button id="charter-start-button" class="secondary" type="button" data-action="charter-start">{label}</button>')
        if confirm:
            parts.append('<p class="comparison-message" role="status">This replaces the run on screen: use Save first if you want to keep it.</p>')
    else:
        parts.append('<p class="comparison-message">Buy a run perk below to unlock the Charter run button.</p>')
    piers = owned_pier_ids(record)
    buttons = "".join(
        f'<button id="charter-pier-{style}" class="secondary" type="button" data-action="charter-pier" data-arg="{style}" '
        f'aria-pressed="{"true" if record["pier"] == style else "false"}">{label}</button> '
        for style, label, _node in PIER_STYLES if style in piers)
    parts.append(f'<p class="comparison-message">Pier in the harbour scene: {buttons}</p>')
    if runstate.state.charter_run():
        parts.append('<p class="comparison-message" role="status">The run on screen is a Charter run.</p>')
    return "".join(parts)


def render_pier():
    """The pier style on the harbour scene (cosmetic: nothing it draws changes a number)."""
    scene = document.getElementById("tide-scene")
    if scene is None:
        return
    if document.getElementById("tide-pier") is None:
        pier = document.createElement("div")
        pier.id = "tide-pier"
        pier.className = "tide-pier"
        scene.appendChild(pier)
    scene.setAttribute("data-pier", load_charter()["pier"])


def _js_window():
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
    except ImportError:
        return None
    return window


def _to_js(value):
    try:
        from js import Object  # noqa: PLC0415
        from pyodide.ffi import to_js  # noqa: PLC0415
    except ImportError:
        return None
    return to_js(value, dict_converter=Object.fromEntries)


def set_tree_handlers(on_buy, on_refund, on_refund_all):
    """game.py hands over the three callbacks (they re-render, so they live in tide_handlers, later in the module list)."""
    _charter_ui["handlers"] = (on_buy, on_refund, on_refund_all)


def sync_tree():
    """Draws or updates the shared skill tree in #charter-tree whenever the owned perks or the marks change."""
    record = load_charter()
    signature = json.dumps([record["owned"], marks_earned(record)])
    host = document.getElementById("charter-tree")
    window = _js_window()
    renderer = getattr(window, "NoyvjSkillTree", None) if window is not None else None
    handlers = _charter_ui.get("handlers")
    if host is None or renderer is None or handlers is None:
        return False
    earned = marks_earned(record)
    if _charter_ui["view"] is None:
        from pyodide.ffi import create_proxy  # noqa: PLC0415 -- only reached inside the browser
        proxies = [create_proxy(handler) for handler in handlers]
        _charter_ui["proxies"].extend(proxies)
        options = _to_js({"tree": CHARTER_TREE, "owned": record["owned"], "earned": earned, "refundNodes": True,
                          "heading": "Harbor Charter"})
        options.onBuy, options.onRefund, options.onRefundAll = proxies
        _charter_ui["view"] = renderer.render(host, options)
    elif _charter_ui["sig"] != signature:
        _charter_ui["view"].update(_to_js({"owned": record["owned"], "earned": earned}))
    _charter_ui["sig"] = signature
    return True
