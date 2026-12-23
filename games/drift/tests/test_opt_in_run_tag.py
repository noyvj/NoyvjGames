"""FY-D3: a run that uses an opt-in system (seasons, votes, emergency response, grants, an advisor) is tagged like a
Planner-assist run, so personal bests and tier bests stay clean. Achievements still count."""
import json
import sys

from fakes import FakeStorage
from systems_helpers import click_act


def _storage():
    storage = FakeStorage()
    sys.modules["js"].localStorage = storage
    return storage


def test_a_plain_run_is_not_tagged(game_env):
    m = game_env.module
    assert m.opt_in_run is False and m.assisted_run is False
    assert "assist" not in m.get_state()


def test_each_opt_in_toggle_tags_the_run_when_it_goes_on_and_off_keeps_the_tag(game_env):
    m = game_env.module
    for key in ("seasons", "votes", "emergency", "grants"):
        game_env.module.load_state({"round_number": 1})
        assert m.assisted_run is False
        click_act(game_env, "extras-body", f"toggle:{key}")
        assert m.opt_in_run is True and m.assisted_run is True, key
        click_act(game_env, "extras-body", f"toggle:{key}")
        assert m.opt_in_run is True and m.assisted_run is True, "switching it off does not remove the tag"


def test_hiring_an_advisor_tags_the_run_but_a_refused_hire_does_not(game_env):
    m = game_env.module
    game_env.region.funds = 1.0
    click_act(game_env, "advisors-body", "advisor:hire:housing_planner")
    assert m.opt_in_run is False
    game_env.region.funds = 500.0
    game_env.module.render()
    click_act(game_env, "advisors-body", "advisor:hire:housing_planner")
    assert m.opt_in_run is True and m.assisted_run is True


def test_a_tagged_run_moves_neither_a_personal_best_nor_a_tier_best_but_earns_achievements(game_env):
    m = game_env.module
    storage = _storage()
    before = m.personal_best["wellbeing_score"]
    click_act(game_env, "extras-body", "toggle:seasons")
    game_env.invest("housing")
    game_env.invest("housing")
    for _ in range(3):
        game_env.advance_round()
    assert m.personal_best["wellbeing_score"] == before and m.tier_bests == {}
    assert "drift_tier_bests_v1" not in storage.data
    assert "first_investment" in m.achievement_ids_earned()


def test_the_notes_say_why(game_env):
    click_act(game_env, "extras-body", "toggle:grants")
    assert "optional system" in game_env.elements["tier-best-note"].innerText
    assert "optional system" in game_env.elements["assist-note"].innerText
    assert "(assisted run)" in game_env.elements["tier-summary"].innerText
    assert "tags the run" in game_env.elements["extras-body"].innerHTML


def test_the_tag_rides_the_save_and_an_old_save_with_a_system_on_is_tagged_on_load(game_env):
    m = game_env.module
    click_act(game_env, "extras-body", "toggle:votes")
    state = json.loads(json.dumps(m.get_state()))
    assert state["assist"] == {"mode": "off", "assisted": True, "systems": True}
    m.load_state({"round_number": 1})
    assert m.opt_in_run is False and m.assisted_run is False
    assert m.load_state(state) and m.opt_in_run is True and m.assisted_run is True
    # a save made before this tag existed, with seasons on and no "assist" part
    m.load_state({"round_number": 1})
    assert m.load_state({"round_number": 2, "systems": {"seasons": True}})
    assert m.opt_in_run is True and m.assisted_run is True
    # a damaged tag falls back to untagged, and an advisor-only save is tagged
    m.load_state({"round_number": 1, "assist": {"assisted": True, "systems": "yes"}})
    assert m.assisted_run is True and m.opt_in_run is False
    m.load_state({"round_number": 1, "systems": {"advisors": {"hired": ["language_teacher"]}}})
    assert m.opt_in_run is True


def test_plain_assist_does_not_claim_an_optional_system(game_env):
    m = game_env.module
    game_env.elements["assist-suggest-button"].dispatch("click", None)
    assert m.assisted_run is True and m.opt_in_run is False
    assert "optional system" not in game_env.elements["assist-note"].innerText
    assert "systems" not in m.get_state()["assist"]
