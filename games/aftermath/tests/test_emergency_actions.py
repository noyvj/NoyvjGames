"""GE-6: one-time-per-run emergency actions (Deploy Crews, Open Shelters, Ration Supplies), unlocked by skills."""

import pytest

ACTIONS = {"deploy_crews": ("reinforced_infrastructure", 40, 0.25), "open_shelters": ("community_reserves", 30, 0.20),
           "ration_supplies": ("adaptive_growth", 20, 0.15)}


def _own(game_env, *skills):
    game_env.skill_tree.unlocked.update(skills)


def _press(game_env, key):
    game_env.elements[f"emergency-{key}-button"].dispatch("click", None)


def test_the_catalogue_matches_the_spec_and_each_needs_a_real_skill(game_env):
    m = game_env.module
    assert {k: (a["skill"], a["cost"], a["bonus"]) for k, a in m.EMERGENCY_ACTIONS.items()} == ACTIONS
    assert all(a["skill"] in m.SKILLS for a in m.EMERGENCY_ACTIONS.values())


def test_a_locked_action_cannot_be_armed_and_says_which_skill_unlocks_it(game_env):
    run = game_env.run
    assert run.emergency_status("deploy_crews") == ("locked", "Unlocked by the Reinforced Infrastructure skill.")
    assert run.arm_emergency("deploy_crews") is False and run.resources == 200
    text, disabled, pressed = game_env.module.emergency_label(run, "deploy_crews")
    assert disabled is True and "needs the Reinforced Infrastructure skill" in text and pressed is False


def test_arming_pays_the_cost_and_adds_mitigation_to_the_next_event_only(game_env):
    m = game_env.module
    _own(game_env, "reinforced_infrastructure")
    run = m.RunState()
    base = run.mitigation_for(run.next_event_type())
    resources = run.resources
    assert run.arm_emergency("deploy_crews") is True
    assert run.resources == resources - 40
    assert abs(run.mitigation_for(run.next_event_type()) - (base + 0.25)) < 1e-9
    damage_before = m.expected_next_event_damage(run)[0]
    run.resolve_next_event()
    assert run.event_log[0]["emergency"] == "deploy_crews"
    assert run.emergency_used == ["deploy_crews"] and run.emergency_armed is None
    assert abs(run.event_log[0]["damage"] - damage_before) < 1e-9  # the preview already held the burst
    assert abs(run.mitigation_for(run.next_event_type()) - base) < 1e-9  # the next event gets no burst
    assert run.emergency_status("deploy_crews")[0] == "used"
    assert run.arm_emergency("deploy_crews") is False


def test_cancelling_before_the_event_gives_the_cost_back(game_env):
    _own(game_env, "community_reserves")
    run = game_env.module.RunState()
    start = run.resources
    run.arm_emergency("open_shelters")
    assert run.resources == start - 30
    assert run.disarm_emergency() is True and run.resources == start and run.emergency_armed is None
    assert run.emergency_used == [] and run.emergency_status("open_shelters")[0] == "ready"
    assert run.disarm_emergency() is False


def test_one_action_per_event_and_the_cap_is_respected(game_env):
    m = game_env.module
    _own(game_env, "reinforced_infrastructure", "community_reserves", "adaptive_growth")
    run = m.RunState()
    run.arm_emergency("ration_supplies")
    assert run.emergency_status("deploy_crews") == ("busy", "One emergency action per event.")
    assert run.arm_emergency("deploy_crews") is False
    run.disarm_emergency()
    run.resilience_capacity = 16  # 80% mitigation: a 25% burst can only add the last 5 points
    assert run.arm_emergency("deploy_crews") is True
    assert run.mitigation_for(run.next_event_type()) == m.MAX_MITIGATION
    run.disarm_emergency()
    run.resilience_capacity = 17
    assert run.emergency_status("deploy_crews")[0] == "capped"


def test_an_unaffordable_action_is_disabled_with_the_reason(game_env):
    m = game_env.module
    _own(game_env, "reinforced_infrastructure")
    run = m.RunState()
    run.resources = 10
    state, why = run.emergency_status("deploy_crews")
    assert state == "short" and why == "Needs 40 resources."
    text, disabled, _pressed = m.emergency_label(run, "deploy_crews")
    assert disabled and "(you have 10)" in text


def test_each_action_can_be_used_once_in_the_same_run_across_events(game_env):
    m = game_env.module
    _own(game_env, "reinforced_infrastructure", "community_reserves")
    run = m.RunState()
    run.arm_emergency("deploy_crews")
    run.resolve_next_event()
    run.arm_emergency("open_shelters")
    run.resolve_next_event()
    assert run.emergency_used == ["deploy_crews", "open_shelters"]
    assert [e.get("emergency") for e in run.event_log] == ["deploy_crews", "open_shelters"]
    run.resolve_next_event()
    assert "emergency" not in run.event_log[2]


def test_a_challenge_run_has_no_emergency_actions(game_env):
    m = game_env.module
    _own(game_env, "reinforced_infrastructure")
    run = m.RunState(normalised=True, draw=2)
    assert run.emergency_status("deploy_crews")[0] == "closed" and run.arm_emergency("deploy_crews") is False


def test_the_waterfall_names_the_emergency_burst(game_env):
    m = game_env.module
    _own(game_env, "reinforced_infrastructure")
    m.run = m.RunState()
    m.run.arm_emergency("deploy_crews")
    m.run.resolve_next_event()
    labels = [s["label"] for s in m.run.last_breakdown["sources"]]
    assert "Emergency action" in labels
    assert abs(m.run.last_breakdown["final"] - m.run.event_log[0]["damage"]) < 1e-9


def test_the_buttons_arm_and_cancel_and_show_cost_and_effect(game_env):
    m = game_env.module
    _own(game_env, "reinforced_infrastructure")
    m.render()
    button = game_env.elements["emergency-deploy_crews-button"]
    assert button.innerText.endswith("pay 40 for +25% mitigation on this event.") and button.disabled is False
    _press(game_env, "deploy_crews")
    assert game_env.run.emergency_armed == "deploy_crews" and game_env.run.resources == 160
    assert "is armed" in button.innerText and button.getAttribute("aria-pressed") == "true"
    assert game_env.elements["event-actions-status"].innerText == "Armed for the next event: Deploy Crews."
    assert game_env.elements["emergency-open_shelters-button"].disabled is True
    _press(game_env, "deploy_crews")
    assert game_env.run.emergency_armed is None and game_env.run.resources == 200
    assert game_env.elements["event-actions-status"].innerText == "Nothing armed for the next event."
    _press(game_env, "deploy_crews")
    game_env.resolve_event()
    assert button.disabled is True and button.innerText.endswith("used this run.")
    assert "Emergency" not in game_env.elements["event-actions-status"].innerText


def test_the_panel_hides_when_the_run_is_over_and_for_challenge_runs(game_env):
    m = game_env.module
    box = game_env.elements["event-actions"]
    m.render()
    assert box.hidden is False
    for _ in range(7):
        game_env.resolve_event()
    assert box.hidden is True
    m.run = m.RunState(normalised=True, draw=1)
    m.render()
    assert box.hidden is True


def test_emergency_state_round_trips_through_a_save(game_env):
    m = game_env.module
    _own(game_env, "reinforced_infrastructure", "community_reserves")
    state = m.get_state()
    assert not {"emergency_used", "emergency_armed", "cover"} & set(state)
    m.run = m.RunState()
    m.run.arm_emergency("deploy_crews")
    m.run.resolve_next_event()
    m.run.arm_emergency("open_shelters")
    saved = m.get_state()
    assert saved["emergency_used"] == ["deploy_crews"] and saved["emergency_armed"] == "open_shelters"
    resources = m.run.resources
    m.run = m.RunState()
    m.load_state(saved)
    assert m.run.emergency_used == ["deploy_crews"] and m.run.emergency_armed == "open_shelters"
    assert m.run.resources == resources  # the saved resources are already net of the armed cost
    assert m.run.disarm_emergency() is True and m.run.resources == resources + 30
    m.load_state(saved)
    assert m.run.resources == resources  # loading twice gives the same run


@pytest.mark.parametrize("bad", [{"emergency_armed": "free_win"}, {"emergency_used": ["x", 4, "deploy_crews", "deploy_crews"]},
                                 {"emergency_armed": 5}, {"emergency_used": "deploy_crews"}])
def test_bad_saved_values_fall_back_to_nothing(game_env, bad):
    m = game_env.module
    saved = {**m.get_state(), **bad}
    m.load_state(saved)
    assert m.run.emergency_armed is None
    assert m.run.emergency_used == (["deploy_crews"] if bad.get("emergency_used") == ["x", 4, "deploy_crews", "deploy_crews"] else [])


def test_an_armed_action_that_was_already_used_is_not_armed_twice(game_env):
    m = game_env.module
    saved = {**m.get_state(), "emergency_used": ["deploy_crews"], "emergency_armed": "deploy_crews"}
    m.load_state(saved)
    assert m.run.emergency_armed is None and m.run.emergency_used == ["deploy_crews"]


def test_the_buttons_are_built_with_labels_and_wired(game_env):
    for key in ACTIONS:
        button = game_env.elements[f"emergency-{key}-button"]
        assert button.getAttribute("type") == "button" and button.getAttribute("data-key") == key
        assert button._listeners["click"], key
    assert "event-actions" in game_env.elements


def test_locked_actions_are_listed_in_words_instead_of_taking_up_buttons(game_env):
    m = game_env.module
    m.render()
    assert game_env.elements["emergency-deploy_crews-button"].hidden is True
    text = game_env.elements["event-actions-locked"].innerText
    assert text.startswith("Emergency actions still locked (the skill that unlocks each): ")
    assert "Deploy Crews (Reinforced Infrastructure)" in text and "Ration Supplies (Adaptive Growth Practices)" in text
    _own(game_env, "reinforced_infrastructure")
    m.render()
    assert game_env.elements["emergency-deploy_crews-button"].hidden is False
    assert "Deploy Crews" not in game_env.elements["event-actions-locked"].innerText
    _own(game_env, "community_reserves", "adaptive_growth")
    m.render()
    assert game_env.elements["event-actions-locked"].hidden is True
