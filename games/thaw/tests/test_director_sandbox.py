"""GG-8: the Director sandbox (shared practice-sandbox toggle). The real game is set aside whole and put back unchanged; nothing
inside earns an achievement, banks a record or writes browser storage; the save always answers with the real game."""

import hashlib
import json
import sys
import types

from .fakes import FakeStorage
from .test_golden_core_numbers import GOLDEN_FIGURES, GOLDEN_SAVE_HASH, _figures, _play


class _T:
    def __init__(self, action):
        self.a = action

    def closest(self, _s):
        return self

    def getAttribute(self, _n):
        return self.a


def _click(env, action):
    env.elements["station-desk"].dispatch("click", types.SimpleNamespace(target=_T(action)))


def _hash(env):
    return hashlib.sha256(json.dumps(env.module.get_state(), sort_keys=True).encode()).hexdigest()


def _storage():
    storage = FakeStorage()
    sys.modules["js"].localStorage = storage
    return storage


def test_entering_and_leaving_with_no_play_changes_nothing(game_env):
    m = game_env.module
    _play(game_env)
    before = _hash(game_env)
    assert m.sandbox_is_active() is False
    assert m.sandbox_enter() is True and m.sandbox_is_active() is True
    assert m.sandbox_leave() is True and m.sandbox_is_active() is False
    assert _hash(game_env) == before == GOLDEN_SAVE_HASH
    assert _figures(game_env) == GOLDEN_FIGURES


def test_a_whole_sandbox_session_leaves_the_real_game_byte_identical(game_env):
    m = game_env.module
    _play(game_env)
    before = _hash(game_env)
    real_log = len(m.science_log)
    m.sandbox_enter()
    assert m.region.round_number == 1 and m.region.funds != 702.0  # a fresh game
    for _ in range(10):
        _click(game_env, "director:bump:soot")
        _click(game_env, "director:bump:heat_dome:B")
        game_env.advance_round()
    _click(game_env, "director:skill:novice")
    _click(game_env, "director:restart")
    for _ in range(3):
        game_env.advance_round()
    m.sandbox_leave()
    assert _hash(game_env) == before
    assert _figures(game_env) == GOLDEN_FIGURES
    assert len(m.science_log) == real_log
    assert m.survey == {"on": False, "seed": 0, "revealed": []} and m.stabilise["on"] is False


def test_get_state_answers_with_the_real_game_while_the_sandbox_is_on(game_env):
    m = game_env.module
    _play(game_env)
    real = m.get_state()
    m.sandbox_enter()
    game_env.advance_round()
    assert m.get_state() == real and m.get_state()["region"]["round_number"] == 25
    assert m.live_state()["region"]["round_number"] == 2


def test_nothing_in_the_sandbox_writes_browser_storage_or_banks_a_record(game_env):
    m = game_env.module
    storage = _storage()
    _play(game_env)
    assert storage.writes > 0  # the fake storage does see the real game's writes
    writes, best, archive, pace = storage.writes, json.dumps(m.personal_best), json.dumps(m.climate_archive), json.dumps(m.pace_best)
    notes = len(m.field_notes)
    m.sandbox_enter()
    for _ in range(30):
        game_env.advance_round()
    m.record_field_note()
    assert storage.writes == writes
    assert (json.dumps(m.personal_best), json.dumps(m.climate_archive), json.dumps(m.pace_best)) == (best, archive, pace)
    assert len(m.field_notes) == notes
    assert m.record_compare_result(70, 100) is False
    m._write_local_storage_item("anything", "x")  # the backstop: even a direct write is dropped
    assert storage.writes == writes and "anything" not in storage.data
    m.sandbox_leave()


def test_no_achievement_is_earned_and_no_toast_shows_in_the_sandbox(game_env):
    m = game_env.module
    real_earned = m.achievement_ids_earned()
    m.sandbox_enter()
    for _ in range(12):
        game_env.invest("preserve")
        game_env.advance_round()
    assert m.achievement_ids_earned() == real_earned
    assert m.get_state()["achievements_earned"] == real_earned
    assert m._check_new_achievements_for_toast() is None
    m.sandbox_leave()
    assert m.achievement_ids_earned() == real_earned


def test_the_weekly_card_and_undo_are_off_in_the_sandbox(game_env):
    m = game_env.module
    m.sandbox_enter()
    game_env.advance_round()
    assert m.can_undo() is False and m._undo_snapshot is None
    called = []
    m.sync_weekly(lambda: called.append(1))
    assert called == []


def test_the_stewards_act_each_round_and_skill_changes_the_outcome(game_env):
    m = game_env.module
    m.sandbox_enter()
    results = {}
    for skill in ("novice", "steady", "expert"):
        m.handle_action(f"skill:{skill}")
        m.handle_action("restart")
        for _ in range(16):
            game_env.advance_round()
        results[skill] = round(m.region.temperature, 3)
        assert m.region.capacity["output"] + m.region.capacity["preserve"] > 0  # the steward spent on A
    assert results["expert"] < results["novice"]
    m.sandbox_leave()


def test_bumps_cost_points_warm_the_regions_and_are_deterministic(game_env):
    m = game_env.module
    m.sandbox_enter()
    sb = m.sandbox
    start = sb["points"]
    a_before, d_before, b_before = m.region.temperature, m.region_d.temperature, m.region_b.temperature
    assert m.bump("heat_dome", "A") is True
    assert m.region.temperature == a_before + 2.0 and m.region_d.temperature == d_before + 2.0  # D mirrors A
    assert m.region_b.temperature == b_before and sb["points"] == start - 2
    assert m.bump("heat_dome") is False and m.bump("nonsense") is False and m.bump("heat_dome", "Z") is False
    assert m.bump("volcano") is False  # 2 left, costs 3
    assert sb["points"] == 2
    game_env.advance_round()
    assert sb["points"] == 2 + m.DIRECTOR_POINTS_PER_ROUND
    assert m.bump("volcano") is True and sb["bumps"] == 2
    for _ in range(30):
        game_env.advance_round()
    assert sb["points"] <= m.DIRECTOR_MAX_POINTS


def test_the_director_can_tip_a_region_and_the_first_tip_is_noted(game_env):
    m = game_env.module
    m.sandbox_enter()
    m.handle_action("skill:novice")
    for _ in range(40):
        for key in ("volcano", "heat_dome:A", "heat_dome:B", "heat_dome:C", "soot"):
            m.handle_action("bump:" + key)
        game_env.advance_round()
        if m.sandbox["first_tip"] is not None:
            break
    assert m.sandbox["first_tip"] is not None and m.sandbox["peak"] >= 1
    assert "First tip: round" in game_env.elements["station-desk"].innerHTML


def test_the_page_markup_and_buttons(game_env):
    m = game_env.module
    m.sandbox_enter()
    desk = game_env.elements["station-desk"].innerHTML
    assert "Director sandbox" in desk and 'id="director-skill-expert"' in desk and 'aria-pressed="true"' in desk
    assert desk.count("data-action=\"director:bump:") == 5
    assert "Director sandbox: the stewards run the regions" in game_env.elements["run-setup-body"].innerHTML
    _click(game_env, "survey-toggle")  # the real run settings are paused
    assert m.survey["on"] is False
    _click(game_env, "director:skill:expert")
    assert m.sandbox["skill"] == "expert"
    m.sandbox_leave()
    assert "Director sandbox" not in game_env.elements["station-desk"].innerHTML


def test_loading_a_save_leaves_the_sandbox_first(game_env):
    m = game_env.module
    _play(game_env)
    saved = json.loads(json.dumps(m.get_state()))
    m.sandbox_enter()
    game_env.advance_round()
    assert m.load_state(saved) is True
    assert m.sandbox_is_active() is False and m.sandbox is None
    assert _hash(game_env) == GOLDEN_SAVE_HASH


def test_entering_twice_keeps_the_first_stash(game_env):
    m = game_env.module
    _play(game_env)
    m.sandbox_enter()
    game_env.advance_round()
    m.sandbox_enter()
    assert m.region.round_number == 2
    m.sandbox_leave()
    assert _hash(game_env) == GOLDEN_SAVE_HASH
    m.sandbox_leave()  # leaving again is harmless


def test_the_page_wiring_is_in_place():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    html = (root / "index.html").read_text(encoding="utf-8")
    assert 'data-sandbox-toggle' in html and "shared/sandbox-mode.js" in html and "shared/sandbox-mode.css" in html
    assert "sandbox-toggle-button" in json.loads((root / "pc-config.json").read_text(encoding="utf-8"))["toolbar"]["menu"][0]["ids"]
    assert "thaw_director.py" in (root / "boot.js").read_text(encoding="utf-8")
