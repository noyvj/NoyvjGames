"""GI-12 Region of the Week: one starting profile and event schedule per ISO week, the same for everyone, worked out
from the week's number alone (no backend). The score is the average wellbeing over the first WEEK_ROUNDS rounds; the
best for each week stays in this browser. A week region is an Atlas-style start ("week:2026-W52" in
region.atlas_region), so tier bests, the personal best and the ghost already leave it out. Not the Z-6 weekly card."""

import json
from datetime import date

from js import document

import drift_runstate as runstate
from drift_civics import is_shaped
from drift_model_region import region
from drift_rules import (
    CALENDAR_KINDS, WEEK_BESTS_MAX, WEEK_PREFIX, WEEK_ROUNDS, _finite_number, is_week_id, start_profile, week_key,
)
from drift_pages import _read_local_storage_item, _write_local_storage_item
from drift_collection import AFTER_ROUND_HOOKS
from drift_undo import _take_round_start_snapshot

WEEK_STORAGE_KEY = "drift-region-week-v1"


def current_week_id():
    return WEEK_PREFIX + week_key(date.today())


def load_week_bests():
    """{week key: {"score": average wellbeing, "thriving": round or None}}; anything malformed is dropped."""
    try:
        raw = json.loads(_read_local_storage_item(WEEK_STORAGE_KEY) or "{}")
    except (TypeError, ValueError):
        return {}
    out = {}
    for key, entry in (raw.items() if isinstance(raw, dict) else []):
        if is_week_id(WEEK_PREFIX + str(key)) and isinstance(entry, dict):
            score = _finite_number(entry.get("score"), None)
            thriving = entry.get("thriving")
            if score is not None:
                out[key] = {"score": score, "thriving": thriving if isinstance(thriving, int) else None}
    return out


week_bests = load_week_bests()


def week_score(source=None):
    """Average wellbeing over the first WEEK_ROUNDS rounds, or None before they have all been played."""
    log = (source or region).wellbeing_log[:WEEK_ROUNDS]
    return sum(log) / WEEK_ROUNDS if len(log) >= WEEK_ROUNDS else None


def record_week_best(completed_round):
    if not is_week_id(region.atlas_region) or completed_round != WEEK_ROUNDS:
        return None
    score = week_score()
    if score is None:
        return None
    if runstate.assisted_run or is_shaped(region):
        return f"Region of the Week: {score:.1f} average wellbeing (assisted, so it is not kept as your best)."
    key = region.atlas_region[len(WEEK_PREFIX):]
    old = week_bests.get(key)
    if old is not None and old["score"] >= score:
        return f"Region of the Week: {score:.1f} average wellbeing. Your best this week stays {old['score']:.1f}."
    week_bests[key] = {"score": round(score, 2), "thriving": region.thriving_round}
    for extra in sorted(week_bests)[:-WEEK_BESTS_MAX]:
        del week_bests[extra]
    _write_local_storage_item(WEEK_STORAGE_KEY, json.dumps(week_bests))
    return f"Region of the Week: {score:.1f} average wellbeing, your best for this week."


def toggle_region_week():
    """Start this week's region, or go back to the home region. Returns (ok, message)."""
    leaving = is_week_id(region.atlas_region)
    if not region.apply_atlas(None if leaving else current_week_id()):
        return False, ("The Region of the Week is chosen when a new region starts: before round 1 and before anything is "
                       "bought. Use New Game on the opening screen to start one.")
    runstate.round_start_snapshot = _take_round_start_snapshot()
    return True, "Back to the home region." if leaving else week_status_text()


def week_status_text():
    profile = start_profile(region.atlas_region)
    key = region.atlas_region[len(WEEK_PREFIX):]
    built = ", ".join(f"{amount:.0f} {kind}" for kind, amount in profile["capacity"].items() if amount) or "nothing built"
    events = ", ".join(
        f"round {r} {CALENDAR_KINDS[kind]['label'].lower()}" for r, kind in sorted(profile["events"].items())
    )
    best = week_bests.get(key)
    best_text = f" Your best this week: {best['score']:.1f}." if best else " No score for this week yet."
    score = week_score()
    now = f" This run: {score:.1f}." if score is not None else ""
    return (
        f"{profile['name']}: {profile['funds']:.0f} funds, {profile['income']:.0f} income a round, {built}. "
        f"Fixed events: {events}. Score: average wellbeing over rounds 1 to {WEEK_ROUNDS}.{now}{best_text}"
    )


def render_region_week():
    button = document.getElementById("region-week-button")
    on_week = is_week_id(region.atlas_region)
    button.innerText = "Leave Region of the Week" if on_week else "\U0001f4c5 Region of the Week"
    button.hidden = not region.can_set_start()
    if on_week:
        document.getElementById("atlas-status").innerText = week_status_text()


AFTER_ROUND_HOOKS.append(record_week_best)
