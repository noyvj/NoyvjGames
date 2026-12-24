"""E-10: named local profiles. The shared save widget owns the menu; these tests play its part (it writes
forests:aftermath, then calls load_state for a profile with a save, or startNew for a new one)."""

import json
import re

import pytest

from .pagefiles import page_text


def _open(game_env, profile_id):
    storage = game_env.localStorage if hasattr(game_env, "localStorage") else game_env.module.localStorage
    storage.setItem("forests:aftermath", json.dumps({"v": 1, "active": profile_id, "list": []}))


def _progress(game_env, name):
    m = game_env.module
    m.skill_tree.add_knowledge(20)
    assert m.skill_tree.unlock("early_warning")
    game_env.elements["settlement-name-input"].value = name
    m.set_settlement_name(name)
    while not m.run.is_complete():
        game_env.resolve_event()


def test_no_profiles_means_nothing_moves(game_env):
    m = game_env.module
    assert m.sync_profile_storage() is False
    m.load_state(m.get_state())
    assert m.localStorage.getItem("aftermath_profile_owner_v1") is None
    _open(game_env, "f1")
    assert m.sync_profile_storage() is False


def test_a_new_profile_starts_empty_and_the_first_keeps_everything(game_env):
    m = game_env.module
    _progress(game_env, "Alder Bay")
    tree, history, saved = m.skill_tree.to_dict(), list(m.run_history), m.get_state()
    earned = set(saved["achievements_earned"])
    _open(game_env, "fnew1")
    m.profile_start_new()
    assert m.skill_tree.unlocked == set() and m.run_history == [] and m.run_log_history == []
    assert m.meta["settlement_name"] == "" and m.run.run_number == 1 and m.run.event_index == 0
    assert game_env.elements["settlement-name-input"].value == ""
    assert "first_run" not in m.get_state()["achievements_earned"] and len(m.get_state()["achievements_earned"]) == 0
    _progress(game_env, "Birch Point")
    second = m.skill_tree.to_dict()
    second_save = m.get_state()
    _open(game_env, "f1")
    m.load_state(saved)
    assert m.skill_tree.to_dict() == tree and m.run_history == history and m.meta["settlement_name"] == "Alder Bay"
    assert set(m.get_state()["achievements_earned"]) == earned
    assert m.run.run_number == saved["run_number"]
    _open(game_env, "fnew1")
    m.load_state(second_save)
    assert m.skill_tree.to_dict() == second and m.meta["settlement_name"] == "Birch Point"


def test_pins_move_with_the_profile_and_settings_do_not(game_env):
    m = game_env.module
    m.toggle_pin_skill("adaptive_growth")
    m.localStorage.setItem("aftermath-reduced-motion", "true")
    _open(game_env, "fnew1")
    m.profile_start_new()
    assert m.meta["pinned_skills"] == []
    assert m.localStorage.getItem("aftermath-reduced-motion") == "true"
    _open(game_env, "f1")
    m.profile_sync()
    assert m.meta["pinned_skills"] == ["adaptive_growth"]


def test_if_the_old_profile_cannot_be_stored_nothing_is_switched(game_env, monkeypatch):
    m = game_env.module
    _progress(game_env, "Alder Bay")
    tree = m.localStorage.getItem("aftermath_skill_tree_v1")
    real = m.localStorage.setItem

    def full(key, value):
        if key.startswith("aftermath_profile_data_v1:"):
            raise RuntimeError("quota")
        real(key, value)

    monkeypatch.setattr(m.localStorage, "setItem", full)
    _open(game_env, "fnew1")
    with pytest.raises(RuntimeError):
        m.profile_start_new()
    assert m.localStorage.getItem("aftermath_skill_tree_v1") == tree and m.skill_tree.unlocked


def test_every_player_record_key_is_part_of_a_profile(game_env):
    from aftermath_profiles import PROFILE_KEYS
    import aftermath_achievements
    import aftermath_persist
    import aftermath_rules

    stored = set()
    for module in (aftermath_achievements, aftermath_persist, aftermath_rules):
        stored |= {v for k, v in vars(module).items() if k.endswith("_STORAGE_KEY") and isinstance(v, str) and v.startswith("aftermath_")}
    assert stored == set(PROFILE_KEYS)


def test_the_page_sets_the_widget_hook_before_the_widget_loads():
    scripts = re.findall(r'<script src="([^"]+)"', page_text())
    assert scripts.index("profiles.js") < scripts.index("../../shared/save-widget.js")
