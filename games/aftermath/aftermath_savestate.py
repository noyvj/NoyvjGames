"""steward_summary(), get_state() and load_state(): the save format."""

import copy
import json
import math

import ghost as ghost_lib

import aftermath_runstate as runstate
from aftermath_achievements import (
    _clean_event_badges, _season_hook, _seed_achievement_toast_baseline, achievement_ids_earned,
)
from aftermath_actions import challenge_run_from_code
from aftermath_bonuses import TIMER_MAX_SECONDS, run_timer_enabled
from aftermath_challenges import _load_resources_log, daily_seed_of_code, ghost_run_eligible
from aftermath_citizens import CITIZEN_MAX, CITIZEN_WAGE, clean_citizens
from aftermath_mutation import clean_mutation
from aftermath_districts import clean_layout, layout_to_lists
from aftermath_gauntlet import clean_gauntlet_key
from aftermath_model_run import RunState
from aftermath_persist import _now, skill_tree_strength
from aftermath_profiles import sync_profile_storage
from aftermath_renderer import render
from aftermath_rules import DEFAULT_SCENARIO, EVENT_LABEL, SKILLS
from aftermath_variants import (
    DEFAULT_TWIST, TWISTS, clean_cover, clean_curses, clean_emergency_key, clean_emergency_used, clean_twist,
)


# B-23: a few honest, already-computed numbers for the hub's Climate Steward page. Written into the save as a
# read-only `summary` list ({label, value, unit, note?}); never read back by load_state().
def steward_summary():
    return [
        {"label": "Resilience skills unlocked", "value": skill_tree_strength(), "unit": f"of {len(SKILLS)}"},
        {"label": "Run number", "value": int(runstate.run.run_number), "unit": ""},
        {"label": "Resilience built this run", "value": int(runstate.run.resilience_capacity), "unit": ""},
    ]


# SAVE-BUTTON-INTEGRATION.md contract for the shared shared/save-widget.js:
# get_state()/load_state() cover Aftermath's in-memory *per-run* state
# only — the current RunState (run_number, event_index, resources,
# resilience_capacity, growth_capacity, damage_taken, event_log) — which
# is what needs to round-trip so a saved-and-reloaded run resumes at the
# exact point it was saved. The persistent skill tree (SkillTreeState),
# run_history, and legacy_events are deliberately NOT part of this
# round trip: per CLAUDE.md's Tech notes, those are a distinct,
# already-working persistence mechanism keyed to localStorage (not to a
# save code) that survives across runs and browser visits on its own.
# Folding them into this save system would mean a loaded save code could
# silently overwrite a browser's separately-accumulated skill tree with
# whatever it looked like at save time — the wrong behavior for state
# that's supposed to be permanent. A save code loaded on a different
# browser/device therefore resumes the exact in-progress run, but keeps
# whatever skill tree/legacy history (or lack of it) already exists
# locally — consistent with how that persistence already behaves
# independent of any one run.
def get_state():
    """Return the current run's in-memory state as a plain JSON-safe dict.
    `event_log` is deep-copied — it's a list of dicts, and a shallow copy
    would still alias it, so continued play after taking a "snapshot"
    would silently mutate the saved copy."""
    if runstate.watch_active:  # QI-56: a save or autosave while watching gets the real game
        return copy.deepcopy(runstate.watch_real["snapshot"])
    return {
        "run_number": runstate.run.run_number,
        "event_index": runstate.run.event_index,
        "resources": runstate.run.resources,
        "resilience_capacity": runstate.run.resilience_capacity,
        "growth_capacity": runstate.run.growth_capacity,
        "damage_taken": runstate.run.damage_taken,
        "event_log": copy.deepcopy(runstate.run.event_log),
        # E18: whether this run is using the doubled-length schedule.
        # Added after this save contract first shipped -- load_state()
        # below defaults it to False for any older save code that
        # predates the field, rather than the KeyError every other key
        # here deliberately gets.
        "extended": runstate.run.extended,
        **({"scenario": runstate.run.scenario} if runstate.run.scenario != DEFAULT_SCENARIO else {}),
        # E-4 / E-13: a challenge run keeps its run code (the schedule and draw are rebuilt from it) and a
        # run on a built schedule keeps the events and name. Absent for ordinary runs.
        **({"challenge_code": runstate.run.challenge["code"]} if runstate.run.normalised and runstate.run.challenge else {}),
        # Z-5c: set only for a run begun with the Today's run button (the seed is rebuilt from the code on load).
        **({"challenge_daily": True} if runstate.run.normalised and runstate.run.challenge and runstate.run.challenge.get("daily_seed") else {}),
        **({"custom_events": list(runstate.run.custom_events), "custom_name": runstate.run.custom_name or ""}
           if runstate.run.custom_events and not runstate.run.normalised else {}),
        **({"marathon": True} if runstate.run.marathon else {}),  # R4-PA-5 (its 40 events are saved as custom_events)
        # GE-11: a challenge gauntlet run keeps its key (the events and severities are rebuilt from the table on load).
        **({"gauntlet": runstate.run.gauntlet} if runstate.run.gauntlet else {}),
        # GE-24: the starting twist, only when the run has one.
        **({"twist": runstate.run.twist} if runstate.run.twist != DEFAULT_TWIST else {}),
        # GE-27: lucky breaks and dark omens, only when switched on.
        **({"omens": True} if runstate.run.omens else {}),
        # GE-28: critical insights, only when switched on.
        **({"insight": True} if runstate.run.insight else {}),
        # GE-19: the daily mutation this run is played under.
        **({"mutation": runstate.run.mutation} if runstate.run.mutation else {}),
        # GE-9: the citizens serving and the wages paid for them (the resources are saved net of them).
        **({"citizens": {"ids": list(runstate.run.citizens), "wages": runstate.run.citizen_wages}} if runstate.run.citizens else {}),
        # E-6: the custom sliders, only for a custom-rules run.
        **({"tuning": dict(runstate.run.tuning)} if runstate.run.tuning else {}),
        # FY-34: fog of war, only when switched on.
        **({"fog": True} if runstate.run.fog else {}),
        # GE-4: the Compound Disaster boss (two more events at the end of the schedule), only when switched on.
        **({"boss": True} if runstate.run.boss else {}),
        # GE-8: the districts mode and where every unit is placed, only when switched on.
        **({"districts": layout_to_lists(runstate.run.layout)} if runstate.run.layout is not None else {}),
        # GE-7: the curses taken, only when there are any.
        **({"curses": list(runstate.run.curses)} if runstate.run.curses else {}),
        # GE-6 / GE-12: emergency actions spent, the one armed for the next event and the cover held for it (resources
        # are saved already net of what they cost, so the armed ones must be saved too).
        **({"emergency_used": list(runstate.run.emergency_used)} if runstate.run.emergency_used else {}),
        **({"emergency_armed": runstate.run.emergency_armed} if runstate.run.emergency_armed else {}),
        **({"cover": dict(runstate.run.cover)} if runstate.run.cover else {}),
        # GE-23: the run timer's seconds so far, only for a run that is being timed.
        **({"timer_seconds": int(runstate.run.elapsed)} if runstate.run.timed and runstate.run.elapsed >= 1 else {}),
        # Z-3d: the resources after each event, only while the run can be compared with a ghost.
        **({"resources_log": [ghost_lib.clean_number(v) for v in runstate.run.resources_log]}
           if runstate.run.resources_log and ghost_run_eligible(runstate.run) and len(runstate.run.resources_log) == runstate.run.event_index else {}),
        # Write-only projection (ACHIEVEMENTS-SYSTEM-DESIGN.md §1) — always
        # freshly recomputed, never read back by load_state() below.
        "summary": steward_summary(),  # B-23: write-only, never read back
        "achievements_earned": achievement_ids_earned(),
        **({"event_badges": list(runstate.event_badges)} if runstate.event_badges else {}),
        # E9: a write-only number for the community resilience index (how many
        # resilience skills this player's tree has unlocked); never read back.
        "skill_tree_strength": skill_tree_strength(),
    }


# Direct key access (data["run_number"], etc.), no defensive handling --
# unlike SkillTreeState.load()'s try/except. This is intentional, not an
# oversight: a real save handed here always came from this same site's own
# get_state() via the save widget's fetch/PUT round trip, so a malformed
# payload means something upstream already went wrong, and a loud KeyError
# is preferable to silently starting a run in a half-restored state. Pinned
# by tests/test_save_system.py::test_load_state_on_a_malformed_dict_raises_rather_than_corrupting_the_run
# so this stays a deliberate choice, not something a future change reverts.
stop_watching = None  # set by aftermath_watch.py, which is imported after this module


def _number(value, name, whole=False):
    """A required save field as a finite number (a whole one, 0 or more, when `whole`); ValueError otherwise."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"the save's {name} is not a number")
    if whole and (value != int(value) or value < 0):
        raise ValueError(f"the save's {name} is not a whole number")
    return int(value) if whole else value


def _event_log(value):
    """A copy of the saved log; ValueError unless every entry has what the page draws from."""
    if not isinstance(value, list):
        raise ValueError("the save's event log is not a list")
    log = copy.deepcopy(value)
    for entry in log:
        if not isinstance(entry, dict) or entry.get("type") not in EVENT_LABEL:
            raise ValueError("the save's event log has an unknown event")
        _number(entry.get("damage"), "event damage")
        _number(entry.setdefault("severity", 1.0), "event severity")
    return log


def load_state(data):
    """The exact inverse of get_state() — rebuilds the current run from a
    saved dict and re-renders so the UI reflects the loaded run
    immediately. Constructs a fresh RunState (which reads current
    skill-tree bonuses, same as starting any new run) and then overwrites
    every field with the saved values, so the restored run matches
    exactly what was saved regardless of the skill tree's state now.

    A save that cannot be read raises and leaves the run being played as it was."""
    # data.get(...) rather than data["extended"] -- see get_state()'s
    # comment on this one field: it postdates this save contract, and an
    # older save code simply never was an extended run.
    if runstate.watch_active and stop_watching is not None:  # QI-56
        stop_watching()
    sync_profile_storage()  # E-10: the save being loaded belongs to the open profile, so its records must be in place
    saved_scenario = data.get("scenario")
    run_number = _number(data["run_number"], "run number", whole=True)
    restored = None
    if isinstance(data.get("challenge_code"), str):  # E-4: rebuild the challenge from its code
        restored, _error = challenge_run_from_code(data["challenge_code"])
        if restored is not None:
            restored.run_number = run_number
            if data.get("challenge_daily") is True:  # Z-5c: only a classic-mode code can be a Today's run
                restored.challenge["daily_seed"] = daily_seed_of_code(data["challenge_code"])
    if restored is None and clean_gauntlet_key(data.get("gauntlet")):  # GE-11: absent from older saves; an unknown name is no gauntlet
        restored = RunState(run_number=run_number, gauntlet=data["gauntlet"])
    if restored is None:
        custom = data.get("custom_events")
        restored = RunState(
            run_number=run_number, extended=data.get("extended", False),
            scenario=saved_scenario if isinstance(saved_scenario, str) else DEFAULT_SCENARIO,
            custom_events=custom if isinstance(custom, list) else None,
            custom_name=data.get("custom_name") if isinstance(data.get("custom_name"), str) else None,
        )
    restored.marathon = data.get("marathon") is True and bool(restored.custom_events) and not restored.normalised  # R4-PA-5
    if data.get("tuning") is not None:  # E-6: absent from older saves; anything out of range is a standard run
        restored.set_tuning(data["tuning"], force=True)
    if data.get("boss") is True:  # GE-4: absent from older saves; a challenge or built schedule has no boss
        restored.set_boss(True, force=True)
    restored.event_index = _number(data["event_index"], "event index", whole=True)
    restored.resources = _number(data["resources"], "resources")
    restored.resilience_capacity = _number(data["resilience_capacity"], "resilience", whole=True)
    restored.growth_capacity = _number(data["growth_capacity"], "growth", whole=True)
    restored.damage_taken = _number(data["damage_taken"], "damage")
    restored.event_log = _event_log(data["event_log"])
    restored.resources_log = _load_resources_log(data.get("resources_log"), restored.event_index)  # Z-3d: absent in older saves
    if not restored.normalised:  # GE-8: absent from older saves; a layout that does not fit the saved units is dropped
        restored.layout = clean_layout(data.get("districts"), restored.resilience_capacity, restored.growth_capacity)
    if not restored.normalised:  # GE-19: absent from older saves; an unknown name is a normal run
        restored.mutation = clean_mutation(data.get("mutation"))
    saved_crew = data.get("citizens")  # GE-9: absent from older saves; unknown names drop out
    if isinstance(saved_crew, dict) and not restored.normalised:
        restored.citizens = clean_citizens(saved_crew.get("ids"))
        paid = saved_crew.get("wages")
        if restored.citizens and isinstance(paid, int) and not isinstance(paid, bool) and 0 <= paid <= CITIZEN_MAX * CITIZEN_WAGE:
            restored.citizen_wages = paid
            restored.starting_resources -= paid
    saved_seconds = data.get("timer_seconds")  # GE-23: absent from older saves; a bad value is ignored
    if (
        isinstance(saved_seconds, (int, float)) and not isinstance(saved_seconds, bool)
        and 1 <= saved_seconds <= TIMER_MAX_SECONDS and not restored.normalised and run_timer_enabled()
    ):
        restored.timed, restored.elapsed, restored._timer_last = True, float(int(saved_seconds)), _now()
    saved_twist = clean_twist(data.get("twist"))  # GE-24: absent from older saves; an unknown name is no twist
    if saved_twist != DEFAULT_TWIST and not restored.normalised:
        restored.twist = saved_twist  # the saved resources, resilience and growth already contain its changes
        restored.starting_resources += TWISTS[saved_twist]["resources"]
    restored.omens = data.get("omens") is True and not restored.normalised  # GE-27
    restored.insight = data.get("insight") is True and not restored.normalised  # GE-28
    restored.fog = data.get("fog") is True and not restored.normalised  # FY-34: absent from older saves
    restored.curses = () if restored.normalised else clean_curses(data.get("curses"))  # GE-7: bad values drop out
    if not restored.normalised and not restored.is_complete():  # GE-6 / GE-12: absent from older saves
        restored.emergency_used = clean_emergency_used(data.get("emergency_used"))
        armed = clean_emergency_key(data.get("emergency_armed"))
        restored.emergency_armed = armed if armed not in restored.emergency_used else None
        restored.cover = clean_cover(data.get("cover"))
    badges = _clean_event_badges(data.get("event_badges"))
    previous, previous_badges = runstate.run, runstate.event_badges
    runstate.run, runstate.event_badges = restored, badges
    if badges:
        _season_hook("aftermathAdoptBadges", json.dumps(badges))
    try:
        render()
    except Exception:  # a field only the page reads is damaged: put the run being played back
        runstate.run, runstate.event_badges = previous, previous_badges
        render()
        raise
    # "achievements_earned" is intentionally never read back here — see
    # get_state()'s comment and ACHIEVEMENTS-SYSTEM-DESIGN.md §1. Re-seed
    # the toast baseline instead of leaving it as-is, so a loaded save with
    # several achievements already earned doesn't flood the player with
    # toasts for all of them at once (same reasoning as setup()'s seed).
    _seed_achievement_toast_baseline()
    return True
