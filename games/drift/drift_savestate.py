"""get_state(), steward_summary() and load_state(): the save format."""

import copy

from js import document

import drift_runstate as runstate
from drift_achievements import achievement_ids_earned, announce
from drift_assist import _assist_state_fields, _load_assist_state
from drift_calendar import _reset_civic_notes
from drift_civics import civics_state_fields, load_civics
from drift_extras import load_systems, systems_state_fields
from drift_legacy import legacy_state_fields, load_legacy
from drift_mentor import load_mentor, mentor_state_fields
from drift_slots import load_slots, slots_state_fields
from drift_collection import _seed_achievement_toast_baseline, merge_collection
from drift_desktop import load_town_log, town_log_state_fields
from drift_loading import (
    _ledger_state_fields, _load_civic_state, _load_ledger, _load_neighbor, _load_roi_log, _load_spend_dict,
    _neighbor_state_fields, _set_load_note, load_report,
)
from drift_messages import CODA_LEGACY_CHOICES
from drift_model_region import region
from drift_plans import autopilot_log
from drift_renderer import render
from drift_report import _after_load_batch3
from drift_rules import (
    ATLAS_BY_ID, BASE_REGIONAL_INCOME_PER_ROUND, DECISION_LOG_MAX, DECISION_VERBS, MAX_SAVED_ROUND, is_week_id, start_profile, CAPACITY_TYPES, POLICIES, POLICY_MAX_LEVEL, REGION_NAME_MAX_LENGTH, SECOND_WAVE_ROUNDS, STRAIN_LEVEL_THRESHOLDS, _finite_number, _number_list, _small_int, is_custom_id,
)
from drift_undo import _reset_undo_state


MAX_SAVED_SEVERITY = 1_000_000


def get_state():
    return {
        "round_number": region.round_number,
        "funds": region.funds,
        "capacity": copy.deepcopy(region.capacity),
        "background_severity": region.background_severity,
        "total_arrivals": region.total_arrivals,
        "arrivals_log": copy.deepcopy(region.arrivals_log),
        "strain_log": copy.deepcopy(region.strain_log),
        # Z25: strain_log's decoupled running consumers -- see
        # RegionState.__init__'s comment and load_state()'s recompute
        # fallback for an old save that predates these three fields.
        "strain_sum": region._strain_sum,
        "strain_count": region._strain_count,
        "ever_critical_strain": region._ever_critical_strain,
        "wellbeing_log": copy.deepcopy(region.wellbeing_log),
        "integrated_population": region.integrated_population,
        "cumulative_services_investment": region.cumulative_services_investment,
        "cumulative_integration_contribution": region.cumulative_integration_contribution,
        "net_positive_round": region.net_positive_round,
        "current_stable_streak": region.current_stable_streak,
        "best_stable_streak": region.best_stable_streak,
        "thriving_round": region.thriving_round,
        "coda_ever_viewed": region.coda_ever_viewed,
        "last_milestone_round": region.last_milestone_round,
        "last_milestone_snapshot": copy.deepcopy(region.last_milestone_snapshot),
        "accelerated_severity_enabled": region.accelerated_severity_enabled,
        "severity_toggle_dot_baseline": region.severity_toggle_dot_baseline,
        "severity_density_callout_shown": region.severity_density_callout_shown,
        "subscore_log": copy.deepcopy(region.subscore_log),
        "region_name": region.region_name,
        "coda_legacy_choice": region.coda_legacy_choice,
        "crisis_start_enabled": region.crisis_start_enabled,
        **({"atlas_region": region.atlas_region} if region.atlas_region else {}),  # GI-4
        **({"policy_level": dict(region.policy_level)} if any(region.policy_level.values()) else {}),
        **({"decision_log": copy.deepcopy(region.decision_log)} if region.decision_log else {}),  # GI-10
        **({"learning_active": True} if region.learning_active else {}),
        **(
            {"second_wave": {
                "status": region.second_wave_status, "rounds_left": region.second_wave_rounds_left,
                "peak_strain": region.second_wave_peak_strain, "result": region.second_wave_result,
                **({"start_round": region.second_wave_start_round} if region.second_wave_start_round is not None else {}),
            }}
            if region.second_wave_status is not None else {}
        ),
        **({"roi_log": list(region.roi_log)} if region.roi_log else {}),
        **_neighbor_state_fields(),
        **_ledger_state_fields(),
        **town_log_state_fields(),
        **_assist_state_fields(),
        **systems_state_fields(),
        **legacy_state_fields(),
        **mentor_state_fields(),
        **civics_state_fields(region),
        **slots_state_fields(),  # I-6
        "coda_visible": runstate.coda_visible,
        "info_page_open": runstate.info_page_open,
        # I17: a write-only number for the community capacity index; never read back.
        "wellbeing_score": region.wellbeing_score(),
        # Write-only projection (ACHIEVEMENTS-SYSTEM-DESIGN.md §1) — always
        # freshly recomputed, never read back in load_state() below.
        "summary": steward_summary(),  # B-23: write-only, never read back
        "achievements_earned": achievement_ids_earned(),
    }


# B-23: a few honest, already-computed numbers for the hub's Climate Steward page. Written into the save as a
# read-only `summary` list ({label, value, unit, note?}); never read back by load_state().
def steward_summary():
    return [
        {"label": "Newcomers integrated", "value": round(region.integration_fraction() * 100), "unit": "%"},
        {"label": "Wellbeing score", "value": round(region.wellbeing_score()), "unit": "of 100"},
        {"label": "Rounds played", "value": max(0, int(region.round_number) - 1), "unit": ""},
    ]


def clean_decision_log(raw):
    """GI-10: the saved decision log, or [] when anything in it is not well formed (that run just cannot be replayed)."""
    if not isinstance(raw, list) or len(raw) > DECISION_LOG_MAX:
        return []
    out, last_round = [], 1
    for entry in raw:
        if not (isinstance(entry, list) and len(entry) == 4):
            return []
        rnd, verb, arg, count = entry
        if not (_small_int(rnd, 1) and last_round <= rnd <= MAX_SAVED_ROUND and verb in DECISION_VERBS
                and _small_int(count, 1) and count <= MAX_SAVED_ROUND):
            return []
        if arg is not None and not isinstance(arg, str):
            return []
        out.append([rnd, verb, arg, count])
        last_round = rnd
    return out


def _saved_count(value, default):
    return value if _small_int(value) else default


def _saved_round(data, key, default):
    """A "round it first happened" mark: a round number, or None for not yet."""
    value = data.get(key, default)
    return value if value is None or _small_int(value, 1) else default


def clean_milestone_snapshot(raw):
    """The last milestone card's numbers, or None when any of them is missing or not a number."""
    if not isinstance(raw, dict):
        return None
    numbers = ("total_arrivals", "integrated_population", "average_strain", "wellbeing_score")
    if not _number_list([raw.get(key) for key in numbers]):
        return None
    out = {key: raw[key] for key in numbers}
    out["trend"] = raw["trend"] if isinstance(raw.get("trend"), str) else ""
    return out


def load_state(data):

    if not isinstance(data, dict):
        return False

    report = load_report(data)
    region.round_number = min(MAX_SAVED_ROUND, int(_finite_number(data.get("round_number"), region.round_number, 1)))
    region.funds = _finite_number(data.get("funds"), region.funds)
    saved_capacity = data.get("capacity")
    if isinstance(saved_capacity, dict):
        for capacity_type in CAPACITY_TYPES:
            if capacity_type in saved_capacity:
                region.capacity[capacity_type] = _finite_number(saved_capacity[capacity_type], region.capacity[capacity_type])
    severity = _finite_number(data.get("background_severity"), region.background_severity)
    if severity <= MAX_SAVED_SEVERITY:  # play never gets near it; a larger one overflows the arrival sums
        region.background_severity = severity
    region.total_arrivals = _finite_number(data.get("total_arrivals"), region.total_arrivals)
    saved_arrivals_log = data.get("arrivals_log")
    if _number_list(saved_arrivals_log):
        region.arrivals_log = copy.deepcopy(saved_arrivals_log)
    saved_strain_log = data.get("strain_log")
    if _number_list(saved_strain_log):
        region.strain_log = copy.deepcopy(saved_strain_log)
    # Z25: _strain_sum/_strain_count/_ever_critical_strain ride the save
    # from here on; an old save from before this refactor won't have
    # them, so recompute all three from whatever strain_log that old
    # save still has (its full, not-yet-capped history) rather than
    # defaulting to 0/False and silently losing the correct lifetime
    # average / achievement-earned state.
    if "strain_sum" in data and "strain_count" in data:
        region._strain_sum = _finite_number(data.get("strain_sum"), region._strain_sum)
        region._strain_count = int(_finite_number(data.get("strain_count"), region._strain_count))
    else:
        region._strain_sum = sum(region.strain_log)
        region._strain_count = len(region.strain_log)
    if "ever_critical_strain" in data:
        region._ever_critical_strain = bool(
            data.get("ever_critical_strain", region._ever_critical_strain)
        )
    else:
        region._ever_critical_strain = any(
            s >= STRAIN_LEVEL_THRESHOLDS[2][0] for s in region.strain_log
        )
    saved_wellbeing_log = data.get("wellbeing_log")
    if _number_list(saved_wellbeing_log):
        region.wellbeing_log = copy.deepcopy(saved_wellbeing_log)
    region.integrated_population = _finite_number(data.get("integrated_population"), region.integrated_population)
    region.cumulative_services_investment = _finite_number(
        data.get("cumulative_services_investment"), region.cumulative_services_investment
    )
    region.cumulative_integration_contribution = _finite_number(
        data.get("cumulative_integration_contribution"), region.cumulative_integration_contribution
    )
    region.net_positive_round = _saved_round(data, "net_positive_round", region.net_positive_round)
    region.current_stable_streak = _saved_count(data.get("current_stable_streak"), region.current_stable_streak)
    region.best_stable_streak = _saved_count(data.get("best_stable_streak"), region.best_stable_streak)
    region.thriving_round = _saved_round(data, "thriving_round", region.thriving_round)
    region.coda_ever_viewed = data.get("coda_ever_viewed", region.coda_ever_viewed)
    region.last_milestone_round = _saved_count(data.get("last_milestone_round"), region.last_milestone_round)
    saved_milestone_snapshot = clean_milestone_snapshot(data.get("last_milestone_snapshot"))
    if saved_milestone_snapshot is not None:
        region.last_milestone_snapshot = saved_milestone_snapshot
    region.accelerated_severity_enabled = data.get(
        "accelerated_severity_enabled", region.accelerated_severity_enabled
    )
    saved_dot_baseline = data.get("severity_toggle_dot_baseline")
    if isinstance(saved_dot_baseline, int) and not isinstance(saved_dot_baseline, bool):
        region.severity_toggle_dot_baseline = saved_dot_baseline
    region.severity_density_callout_shown = bool(
        data.get("severity_density_callout_shown", region.severity_density_callout_shown)
    )
    saved_subscores = data.get("subscore_log")
    if isinstance(saved_subscores, list):
        region.subscore_log = [
            e for e in copy.deepcopy(saved_subscores) if isinstance(e, dict) and _number_list(list(e.values()))
        ]
    saved_name = data.get("region_name")
    if isinstance(saved_name, str):
        region.region_name = saved_name.strip()[:REGION_NAME_MAX_LENGTH]
    saved_choice = data.get("coda_legacy_choice")
    if saved_choice is None or (isinstance(saved_choice, str) and saved_choice in CODA_LEGACY_CHOICES):
        region.coda_legacy_choice = saved_choice
    region.crisis_start_enabled = bool(data.get("crisis_start_enabled", region.crisis_start_enabled))
    saved_atlas = data.get("atlas_region")  # GI-4: absent for the home region and in older saves
    known = isinstance(saved_atlas, str) and (saved_atlas in ATLAS_BY_ID or is_week_id(saved_atlas) or is_custom_id(saved_atlas))
    region.atlas_region = saved_atlas if known else None
    region.base_income = start_profile(region.atlas_region)["income"] if region.atlas_region else BASE_REGIONAL_INCOME_PER_ROUND
    region.decision_log = clean_decision_log(data.get("decision_log"))  # GI-10
    runstate.whatif = None
    # I29: a loaded region keeps whatever it began with; a save without the key began without it.
    region.learning_active = data.get("learning_active") is True
    region.second_wave_status = None
    region.second_wave_rounds_left = 0
    region.second_wave_peak_strain = 0.0
    region.second_wave_result = None
    region.second_wave_start_round = None
    saved_wave = data.get("second_wave")
    if isinstance(saved_wave, dict):
        status = saved_wave.get("status")
        left = saved_wave.get("rounds_left")
        peak = saved_wave.get("peak_strain")
        result = saved_wave.get("result")
        if status in ("warned", "active", "done"):
            region.second_wave_status = status
            if isinstance(left, int) and not isinstance(left, bool) and 0 <= left <= SECOND_WAVE_ROUNDS:
                region.second_wave_rounds_left = left
            elif status == "active":
                region.second_wave_rounds_left = SECOND_WAVE_ROUNDS
            if isinstance(peak, (int, float)) and not isinstance(peak, bool) and peak == peak and 0.0 <= peak <= 1.0:
                region.second_wave_peak_strain = float(peak)
            if status == "done":
                region.second_wave_result = result if result in ("held", "strained") else "strained"
            start_round = saved_wave.get("start_round")
            if _small_int(start_round, 1):
                region.second_wave_start_round = start_round
    region.roi_log = _load_roi_log(data.get("roi_log"))
    region.policy_level = {p: 0 for p in POLICIES}
    saved_policies = data.get("policy_level")
    if isinstance(saved_policies, dict):
        for p in POLICIES:
            level = saved_policies.get(p)
            if isinstance(level, int) and not isinstance(level, bool) and 0 <= level <= POLICY_MAX_LEVEL:
                region.policy_level[p] = level
    _load_neighbor(data.get("neighbor"))
    region.spend_by_type = _load_spend_dict(data.get("spend_by_type"))
    region.round_spend = _load_spend_dict(data.get("round_spend"))
    region.ledger = _load_ledger(data.get("ledger"))
    region.town_log = load_town_log(data.get("town_log"))
    used_round = data.get("rewind_used_round")
    region.rewind_used_round = (
        used_round if isinstance(used_round, int) and not isinstance(used_round, bool) and used_round >= 1 else None
    )
    merge_collection(data.get("collection"))
    _load_civic_state(data)
    _load_assist_state(data)
    load_systems(data)
    load_legacy(data)
    load_mentor(data)
    load_civics(region, data)
    region.last_spend = None
    load_slots(data)  # I-6
    _after_load_batch3()
    autopilot_log.clear()
    _reset_civic_notes()
    _reset_undo_state()
    name_input = document.getElementById("region-name-input")
    name_input.value = region.region_name
    runstate.coda_visible = data.get("coda_visible", runstate.coda_visible)
    runstate.info_page_open = data.get("info_page_open", runstate.info_page_open)
    # "achievements_earned" is intentionally never read back here — see
    # get_state()'s comment and ACHIEVEMENTS-SYSTEM-DESIGN.md §1.

    _set_load_note(report)
    render()
    _seed_achievement_toast_baseline()
    if runstate.load_note_text:
        announce(runstate.load_note_text)
    return True
