"""E-10: up to three named local profiles, each with its own tree, history, pins and achievements.

The menu (names, switching, the three-profile limit, each profile's save code) is the shared save widget's local profiles
(`window.NoyvjSaveProfiles`, set in profiles.js). This module keeps Aftermath's own progress per profile: everything in
localStorage that belongs to a player moves with the profile. The live keys always hold the active profile's data, so the
rest of the game never knows about profiles. Switching puts them away under the profile being left and brings out the
other's. Settings (motion, contrast, the ghost note and so on) stay per device.

Nothing happens for a player who never adds a profile: the first profile is simply what the browser already held."""

import json
import re

from js import localStorage

import aftermath_runstate as runstate
from aftermath_achievements import ACHIEVEMENT_PROGRESS_STORAGE_KEY, _seed_achievement_toast_baseline, load_achievement_progress
from aftermath_challenges import _reset_run_ui_state
from aftermath_model_run import RunState
from aftermath_persist import (
    META_STORAGE_KEY, SOCIETAL_MEMORY_STORAGE_KEY, CURRICULUM_STORAGE_KEY, _el, _storage_write, load_curriculum_progress,
    load_highest_awarded_run, load_legacy_event_counts, load_legacy_events, load_meta, load_run_history,
    load_run_log_history, load_societal_memory, run_log_history, societal_memory,
)
from aftermath_renderer import render
from aftermath_rules import (
    MARATHON_STORAGE_KEY,
    AWARDED_RUN_STORAGE_KEY, LEGACY_COUNTS_STORAGE_KEY, LEGACY_STORAGE_KEY, RUN_HISTORY_STORAGE_KEY,
    RUN_LOG_HISTORY_STORAGE_KEY, SKILL_TREE_STORAGE_KEY,
)
from aftermath_runoptions import apply_run_options
from aftermath_skilltree import SkillTreeState


PROFILE_KEYS = (
    SKILL_TREE_STORAGE_KEY, RUN_HISTORY_STORAGE_KEY, AWARDED_RUN_STORAGE_KEY, LEGACY_STORAGE_KEY,
    LEGACY_COUNTS_STORAGE_KEY, SOCIETAL_MEMORY_STORAGE_KEY, CURRICULUM_STORAGE_KEY, RUN_LOG_HISTORY_STORAGE_KEY,
    META_STORAGE_KEY, ACHIEVEMENT_PROGRESS_STORAGE_KEY, MARATHON_STORAGE_KEY,
)
WIDGET_PROFILES_KEY = "forests:aftermath"  # written by the shared save widget: {"active": id, "list": [...]}
FIRST_PROFILE_ID = "f1"  # the widget's id for the profile that adopts whatever the browser already held
OWNER_KEY = "aftermath_profile_owner_v1"  # whose data is in the live keys
STASH_PREFIX = "aftermath_profile_data_v1:"
_ID = re.compile(r"^[a-z0-9]{1,16}$")


def _active_profile():
    """The profile the save widget says is open, or None (nothing stored, or unreadable)."""
    try:
        data = json.loads(localStorage.getItem(WIDGET_PROFILES_KEY) or "null")
    except ValueError:
        return None
    active = data.get("active") if isinstance(data, dict) else None
    return active if isinstance(active, str) and _ID.match(active) else None


def _owner():
    owner = localStorage.getItem(OWNER_KEY)
    return owner if isinstance(owner, str) and _ID.match(owner) else FIRST_PROFILE_ID


def _read_stash(profile_id):
    try:
        data = json.loads(localStorage.getItem(STASH_PREFIX + profile_id) or "{}")
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {key: value for key, value in data.items() if key in PROFILE_KEYS and isinstance(value, str)}


def _reload_records():
    """Reads every saved record again, after the live keys changed under the game."""
    runstate.skill_tree = SkillTreeState.load()
    runstate.run_history = load_run_history()
    runstate.legacy_events = load_legacy_events()
    runstate.curriculum_progress = load_curriculum_progress()
    runstate.legacy_event_counts = load_legacy_event_counts()
    runstate.highest_awarded_run = load_highest_awarded_run()
    runstate.meta = load_meta()
    runstate.achievement_progress = load_achievement_progress()
    societal_memory.clear()
    societal_memory.update(load_societal_memory())
    run_log_history[:] = load_run_log_history()
    runstate.memory_just_formed = runstate.curriculum_just_completed = None
    runstate.skill_ranks_just_gained = []
    runstate.past_runs_compare = []
    runstate.skill_map_selected = runstate.skill_map_reveal = None
    runstate.founding_message_text = runstate.preset_selected = runstate.preset_status_text = ""
    runstate.challenge_status_text = runstate.builder_status_text = ""
    name = _el("settlement-name-input")
    if name is not None:
        name.value = runstate.meta["settlement_name"]


def sync_profile_storage():
    """Makes the live keys hold the open profile's data. Returns True when they were swapped. Raises when the profile
    being left cannot be put away (full storage): the widget then stays where it was, so nothing is lost."""
    active = _active_profile()
    if active is None:
        return False
    owner = _owner()
    if active == owner:
        return False
    live = {key: localStorage.getItem(key) for key in PROFILE_KEYS}
    if not _storage_write(STASH_PREFIX + owner, json.dumps({k: v for k, v in live.items() if isinstance(v, str)})):
        raise RuntimeError("the profile being left could not be stored, so nothing was switched")
    stash = _read_stash(active)
    for key in PROFILE_KEYS:
        if key in stash:
            _storage_write(key, stash[key])
        else:
            localStorage.removeItem(key)
    _storage_write(OWNER_KEY, active)
    _reload_records()
    return True


def _fresh_run():
    _reset_run_ui_state()
    runstate.run = RunState(run_number=runstate.highest_awarded_run + 1)
    apply_run_options(runstate.run)
    render()
    _seed_achievement_toast_baseline()


def profile_start_new():
    """The widget's startNew(): the open profile has no saved run (it is new), so it starts one of its own."""
    sync_profile_storage()
    _fresh_run()


def profile_sync():
    """The widget's afterSwitch(), and the page's first call: make the data follow the open profile."""
    if sync_profile_storage():
        _fresh_run()
