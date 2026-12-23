"""GI-9 Legacy Points: what a finished run banks, the permanent perk tree bought with those points (shared/skill_tree.py
rules), the panel that lets a new region ask for perks or Hard Mode, and the save helpers.

The points store is per browser (localStorage `drift-legacy-v1`) and also rides a save code; a save merges into it and can
only add runs. Nothing changes in a region unless the player switches perks or Hard Mode on before round 1."""

import json

from js import document

import drift_runstate as runstate
import skill_tree
from drift_assist import tag_legacy_run
from drift_collection import AFTER_ROUND_HOOKS
from drift_model_region import region
from drift_pages import _read_local_storage_item, _write_local_storage_item
from drift_rules import (
    CAPACITY_PER_INVESTMENT, COMMUNITY_CAPACITY, COMMUNITY_COST, HARD_NAMES, HARD_NODES, LEGACY_BASE_POINTS, LEGACY_MAX_RUNS, LEGACY_PERK_IDS, LEGACY_RUN_ROUND, LEGACY_STORAGE_KEY, LEGACY_TIER_BONUS, LEGACY_TREE, MODEL_REGION_WELLBEING_SCORE, _finite_number, _small_int, is_custom_id,
)
from drift_tiers import _now_ms, current_tier_id
from drift_undo import _take_round_start_snapshot

# Later modules (the mentor guide) hook in: extra points at banking (round -> (points, note)), extra HTML for the end of
# the Legacy panel, and extra HTML above the Community Spaces row.
BONUS_HOOKS = []
PANEL_HOOKS = []
ROW_HOOKS = []


def _clean_legacy(raw):
    """{"runs": {run id: points}, "owned": [perk ids]} from anything; unreadable parts are dropped."""
    out = {"runs": {}, "owned": []}
    if not isinstance(raw, dict):
        return out
    runs = raw.get("runs")
    if isinstance(runs, dict):
        for run_id, points in list(runs.items())[-LEGACY_MAX_RUNS:]:
            if isinstance(run_id, str) and run_id and _small_int(points, 1) and points <= 20:
                out["runs"][run_id[:40]] = points
    out["owned"] = skill_tree.sanitize_owned(
        LEGACY_TREE, raw.get("owned"), earned=sum(out["runs"].values()), overspend="trim"
    )
    return out


def _load_legacy():
    raw = _read_local_storage_item(LEGACY_STORAGE_KEY)
    if not raw:
        return {"runs": {}, "owned": []}
    try:
        return _clean_legacy(json.loads(raw))
    except (ValueError, TypeError):
        return {"runs": {}, "owned": []}


legacy = _load_legacy()


def _store():
    _write_local_storage_item(LEGACY_STORAGE_KEY, json.dumps(legacy))


def points_earned():
    return sum(legacy["runs"].values())


def points_left():
    return skill_tree.points_left(LEGACY_TREE, legacy["owned"], points_earned())


def unlocked_hard_levels():
    """Hard Mode levels the tree has unlocked, 0 (off) always among them."""
    return [0] + [i + 1 for i, node in enumerate(HARD_NODES) if node in legacy["owned"]]


def owned_perks():
    return [p for p in LEGACY_PERK_IDS if p in legacy["owned"]]


# ---- banking a finished run ----
def run_points():
    """What this region banks if it finishes now: base, plus the tier's and Hard Mode's extra."""
    return LEGACY_BASE_POINTS + LEGACY_TIER_BONUS.get(current_tier_id(), 0) + region.hard_mode


def bank_legacy(completed_round):
    """After each round: once a region has played LEGACY_RUN_ROUND rounds and stands at Model Region, bank its points
    (once per region). Returns a sentence, or None."""
    if region.run_id is None:
        region.run_id = str(int(_now_ms()))
    if is_custom_id(region.atlas_region):  # I-2
        return None
    if (completed_round < LEGACY_RUN_ROUND or region.legacy_banked is not None
            or region.wellbeing_score() < MODEL_REGION_WELLBEING_SCORE):
        return None
    region.legacy_banked = completed_round
    if region.run_id in legacy["runs"]:
        return None  # this run already banked (an earlier save of it was loaded again)
    points = run_points()
    notes = []
    for hook in BONUS_HOOKS:
        extra, note = hook(completed_round)
        points += extra
        if note:
            notes.append(note)
    legacy["runs"][region.run_id] = points
    while len(legacy["runs"]) > LEGACY_MAX_RUNS:
        del legacy["runs"][next(iter(legacy["runs"]))]
    _store()
    return " ".join([f"Legacy Points: this Model Region banked {points} (you have {points_left()} to spend)."] + notes)


AFTER_ROUND_HOOKS.append(bank_legacy)


# ---- the tree ----
def buy_perk(node_id):
    result = skill_tree.buy(LEGACY_TREE, legacy["owned"], node_id, earned=points_earned())
    if not result["ok"]:
        return False
    legacy["owned"] = result["owned"]
    _store()
    return True


def refund_perks():
    """Hand every point back (free; the current region keeps what it started with)."""
    if not legacy["owned"]:
        return False
    legacy["owned"] = []
    _store()
    return True


# ---- this region ----
def set_region_legacy(perks, hard_mode):
    """Apply to the live region (only before round 1). Returns the sentence to announce, or ""."""
    if hard_mode not in unlocked_hard_levels() or not region.apply_legacy([p for p in perks if p in legacy["owned"]], hard_mode):
        return ""
    if region.legacy_perks or region.hard_mode:
        tag_legacy_run()
    runstate.round_start_snapshot = _take_round_start_snapshot()
    return this_region_text()


def this_region_text():
    parts = []
    if region.legacy_funds_bonus():
        parts.append(f"+{region.legacy_funds_bonus():.0f} starting funds")
    if region.has_community_spaces():
        parts.append("Community Spaces" + (" with Open Commons" if "open_commons" in region.legacy_perks else ""))
    if region.hard_mode:
        parts.append(f"Hard Mode {HARD_NAMES[region.hard_mode]}")
    return "This region uses: " + (", ".join(parts) if parts else "no Legacy perks") + "."


def legacy_action(arg):
    """"use:on", "use:off", "hard:<level>" or "community"."""
    verb, _, value = arg.partition(":")
    if verb == "community":
        if region.invest_community():
            return f"Built Community Spaces. Funds {region.funds:.0f}."
        return f"Community Spaces cost {COMMUNITY_COST:.0f} funds."
    if verb == "use":
        return set_region_legacy(owned_perks() if value == "on" else [], region.hard_mode)
    if verb == "hard" and value.isdigit():
        return set_region_legacy(region.legacy_perks, int(value))
    return ""


def _button(action, label, pressed=False, disabled=False):
    return (
        f'<button type="button" class="secondary difficulty-toggle{" active" if pressed else ""}" data-act="{action}" '
        f'aria-pressed="{"true" if pressed else "false"}"{" disabled" if disabled else ""}>{label}</button>'
    )


def legacy_panel_html():
    earned = points_earned()
    lines = [
        f'<p class="comparison-message">Legacy Points: {points_left()} to spend ({earned} earned). A region banks points '
        f"once, when it has played {LEGACY_RUN_ROUND} rounds and stands at Model Region: {LEGACY_BASE_POINTS}, plus 1 to 3 "
        "for the Standard to Demanding tiers and 1 to 3 for Hard Mode.</p>",
        f'<p class="comparison-message">{this_region_text()}</p>',
    ]
    if not earned and not region.legacy_perks:
        return "".join(lines + [hook() for hook in PANEL_HOOKS])
    open_start = region.can_set_start()
    using = bool(region.legacy_perks)
    buttons = []
    if owned_perks():
        buttons.append(_button(f"legacy:use:{'off' if using else 'on'}",
                               "Use my perks here: " + ("ON" if using else "OFF"), using, not open_start))
    if len(unlocked_hard_levels()) > 1:
        buttons += [_button(f"legacy:hard:{n}", f"Hard Mode {HARD_NAMES[n]}", region.hard_mode == n, not open_start)
                    for n in unlocked_hard_levels()]
    if buttons:
        lines.append(f'<div class="decision-buttons">{"".join(buttons)}</div>')
        lines.append(
            '<p class="comparison-message">'
            + ("Choose before round 1. " if open_start else "These can only be chosen before round 1 of a new region. ")
            + "A region that uses them is tagged like Planner assist: it does not update personal or tier bests.</p>"
        )
    return "".join(lines + [hook() for hook in PANEL_HOOKS])


def community_row_html():
    if not region.has_community_spaces():
        return ""
    disabled = " disabled" if region.funds < COMMUNITY_COST else ""
    return (
        f'<p class="comparison-message"><strong>Community Spaces</strong> (Legacy): {region.community_spaces:.0f} capacity. '
        f"Each buy adds {COMMUNITY_CAPACITY:.0f} capacity against strain (Housing adds {CAPACITY_PER_INVESTMENT['housing']:.0f}) "
        f"and helps people settle: {region.community_throughput():.1f} integrated a round.</p>"
        f'<button type="button" class="secondary" data-act="legacy:community"{disabled}>Invest in Community Spaces '
        f"({COMMUNITY_COST:.0f} funds)</button>"
    )


def render_legacy():
    document.getElementById("legacy-body").innerHTML = legacy_panel_html()
    document.getElementById("legacy-capacity").innerHTML = "".join(hook() for hook in ROW_HOOKS) + community_row_html()
    try:
        from js import window  # noqa: PLC0415 -- Pyodide-only, deliberately lazy

        tree = getattr(window, "DriftLegacy", None)
        if tree is not None:
            tree.update(json.dumps(LEGACY_TREE), json.dumps(legacy["owned"]), points_earned())
    except ImportError:
        pass


# ---- save ----
def legacy_state_fields():
    out = {}
    if legacy["runs"]:
        out["legacy"] = {"runs": dict(legacy["runs"]), "owned": list(legacy["owned"])}
    run = {}
    if region.legacy_perks:
        run["perks"] = list(region.legacy_perks)
    if region.hard_mode:
        run["hard"] = region.hard_mode
    if region.community_spaces:
        run["spaces"] = region.community_spaces
    if region.legacy_banked is not None:
        run["banked"] = region.legacy_banked
    if region.run_id is not None:
        run["id"] = region.run_id
    if run:
        out["legacy_run"] = run
    return out


def load_legacy(data):
    """A missing or damaged part leaves the region without perks; the points store only ever gains from a save."""
    raw = data.get("legacy_run")
    raw = raw if isinstance(raw, dict) else {}
    perks = raw.get("perks")
    region.legacy_perks = [p for p in LEGACY_PERK_IDS if isinstance(perks, list) and p in perks]
    hard = raw.get("hard")
    region.hard_mode = hard if _small_int(hard, 0) and hard <= len(HARD_NODES) else 0
    region.community_spaces = _finite_number(raw.get("spaces"), 0.0) if region.has_community_spaces() else 0.0
    banked = raw.get("banked")
    region.legacy_banked = banked if _small_int(banked, 1) else None
    run_id = raw.get("id")
    region.run_id = run_id[:40] if isinstance(run_id, str) and run_id else None
    saved = _clean_legacy(data.get("legacy"))
    if saved["runs"]:
        merged = {"runs": {**legacy["runs"], **saved["runs"]},
                  "owned": list(dict.fromkeys(legacy["owned"] + saved["owned"]))}
        legacy.update(_clean_legacy(merged))
        _store()
    if region.legacy_perks or region.hard_mode:
        tag_legacy_run()
