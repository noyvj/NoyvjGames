"""GE-4: the optional Compound Disaster boss (a storm, then an infrastructure failure, two phases at the end of a run)."""

import json


def _tick(game_env, on):
    game_env.elements["boss-toggle"].checked = on
    game_env.elements["boss-toggle"].dispatch("change", None)


def _finish(run):
    while not run.is_complete():
        run.resolve_next_event()
    return run


def test_the_boss_is_two_fixed_phases_with_stated_numbers(game_env):
    m = game_env.module
    assert m.BOSS_PHASES == ("storm", "infrastructure_failure")
    assert m.BOSS_SEVERITY_FACTOR == 1.25
    assert (m.BOSS_FACED_KNOWLEDGE, m.BOSS_HELD_KNOWLEDGE) == (4, 4)
    assert m.BOSS_REUSES_EMERGENCY_ACTIONS is True  # Af3: the recommended answer, one constant
    assert m.boss_phase_text(1) == "Compound Disaster, phase 1 of 2: Storm"
    assert m.boss_phase_text(2) == "Compound Disaster, phase 2 of 2: Infrastructure Failure"


def test_turning_it_on_adds_two_phases_to_a_copy_and_off_removes_them(game_env):
    m = game_env.module
    classic = list(m.SCENARIOS["classic"]["schedule"])
    run = m.RunState()
    assert run.set_boss(True) is True
    assert run.schedule == classic + ["storm", "infrastructure_failure"] and len(run.schedule) == 9
    assert m.SCENARIOS["classic"]["schedule"] == classic  # the scenario's own list is never changed
    assert [run.boss_phase_at(i) for i in range(9)] == [0] * 7 + [1, 2]
    assert run.set_boss(False) is True and run.schedule == classic and run.boss is False
    long = m.RunState(extended=True)
    long.set_boss(True)
    assert len(long.schedule) == 16 and long.boss_phase_at(14) == 1 and long.boss_phase_at(15) == 2


def test_it_cannot_be_chosen_once_the_run_is_under_way_or_for_a_challenge_or_built_schedule(game_env):
    m = game_env.module
    run = m.RunState()
    run.resolve_next_event()
    assert run.set_boss(True) is False and len(run.schedule) == 7
    assert m.RunState(normalised=True, draw=3).set_boss(True) is False
    built = m.RunState(custom_events=["flood", "storm"], custom_name="mine")
    assert built.set_boss(True) is False and built.schedule == ["flood", "storm"]


def test_each_phase_is_one_and_a_quarter_times_the_fixed_severity_for_that_slot(game_env):
    m = game_env.module
    run = m.RunState(run_number=4)
    run.set_boss(True)
    strength = m.skill_tree_strength()
    for index in (7, 8):
        assert abs(run.severity_at(index) - m.event_severity(4, index, strength) * 1.25) < 1e-9
    assert abs(run.severity_at(3) - m.event_severity(4, 3, strength)) < 1e-9  # ordinary events are untouched
    # nothing random: asking twice (or in a new run object) gives the same numbers
    twin = m.RunState(run_number=4)
    twin.set_boss(True)
    assert twin.severity_at(7) == run.severity_at(7)


def test_facing_the_boss_pays_four_and_holding_both_phases_pays_eight(game_env):
    m = game_env.module
    faced = m.RunState()
    faced.set_boss(True)
    _finish(faced)
    info = faced.knowledge_breakdown()
    assert (info["boss_bonus"], info["boss_held"]) == (4, False)
    assert [e.get("boss") for e in faced.event_log] == [None] * 7 + [1, 2]

    held = m.RunState()
    held.set_boss(True)
    held.resources = 5000.0
    held.invest_steps("resilience", "max")  # the 85% cap: each phase prevents far more than half
    _finish(held)
    info = held.knowledge_breakdown()
    assert (info["boss_bonus"], info["boss_held"]) == (8, True)
    plain = m.RunState()
    plain.resources = 5000.0
    plain.invest_steps("resilience", "max")
    _finish(plain)
    assert plain.knowledge_breakdown()["boss_bonus"] == 0
    # an unfinished boss run earns no boss bonus yet (nothing is paid for a half-faced boss)
    partial = m.RunState()
    partial.set_boss(True)
    for _ in range(8):
        partial.resolve_next_event()
    assert partial.knowledge_breakdown()["boss_bonus"] == 0


def test_a_bad_boss_run_still_pays_at_least_the_floor_and_the_boss_bonus(game_env):
    m = game_env.module
    run = m.RunState()
    run.set_boss(True)
    run.resources = 0.0
    run.growth_capacity = 0
    _finish(run)
    assert run.resources == 0.0
    assert run.knowledge_points_earned() >= 1 + 4  # nothing is lost: the floor of 1 plus the boss


def test_the_emergency_actions_are_reused_between_the_phases(game_env):
    m = game_env.module
    game_env.skill_tree.unlocked.update({"reinforced_infrastructure", "community_reserves"})
    run = m.RunState()
    run.set_boss(True)
    run.event_index = 7
    run.resources = 300.0
    assert run.emergency_status("deploy_crews")[0] == "ready"
    assert run.arm_emergency("deploy_crews") is True
    run.resolve_next_event()
    assert run.event_log[-1]["emergency"] == "deploy_crews" and run.event_log[-1]["boss"] == 1
    assert run.emergency_status("deploy_crews")[0] == "used"  # once per run, as everywhere
    assert run.emergency_status("open_shelters")[0] == "ready"  # a second, different action before phase 2
    assert run.arm_emergency("open_shelters") is True
    run.resolve_next_event()
    assert run.event_log[-1]["emergency"] == "open_shelters" and run.event_log[-1]["boss"] == 2


def test_the_constant_can_close_the_emergency_actions_for_the_boss(game_env, monkeypatch):
    m = game_env.module
    game_env.skill_tree.unlocked.add("reinforced_infrastructure")
    monkeypatch.setattr(m, "BOSS_REUSES_EMERGENCY_ACTIONS", False)
    run = m.RunState()
    run.set_boss(True)
    run.resources = 300.0
    run.event_index = 6
    assert run.emergency_status("deploy_crews")[0] == "ready"  # an ordinary event still allows it
    run.event_index = 7
    state, why = run.emergency_status("deploy_crews")
    assert state == "closed" and "Compound Disaster" in why and run.arm_emergency("deploy_crews") is False


def test_the_hint_says_what_the_boss_needs_before_and_during_it(game_env):
    m = game_env.module
    run = m.RunState()
    assert m.boss_hint(run) == ""
    run.set_boss(True)
    before = m.boss_hint(run)
    assert before.startswith("Compound Disaster comes last (7 events before it)")
    assert "50% mitigation" in before and "0% against the storm" in before and "more resilience unit" in before
    run.invest_steps("resilience", "max")
    assert "(enough already)" not in m.boss_hint(run)  # 8 units is 40%, still short of 50%
    run.event_index = 7
    during = m.boss_hint(run)
    assert during.startswith("Compound Disaster, phase 1 of 2: Storm.") and "needs 50%" in during
    run.event_index = 8
    assert m.boss_hint(run).startswith("Compound Disaster, phase 2 of 2: Infrastructure Failure.")
    assert "Arm one emergency action" in m.boss_hint(run)
    done = m.RunState()
    done.set_boss(True)
    _finish(done)
    assert m.boss_hint(done) == "Compound Disaster faced: not both phases held, +4 knowledge."


def test_a_boss_run_is_kept_off_records_ghosts_codes_and_monuments(game_env):
    m = game_env.module
    for _ in range(5):  # four earlier runs so a monument could be earned
        game_env.start_new_run()
        _finish(game_env.run)
    assert len(m.run_history) >= 4
    _tick(game_env, True)
    game_env.start_new_run()
    run = game_env.run
    assert run.boss is True
    run.resources = 5000.0
    run.invest_steps("resilience", "max")  # a clear top score
    monuments_before = len(m.monuments())
    _finish(run)
    assert m.run_log_history[-1]["boss"] is True
    assert len(m.run_log_history) - 1 not in m.new_record_run_indexes()
    assert m.run_code_fields(run) is None and m.ghost_run_eligible(run) is False
    assert len(m.monuments()) == monuments_before
    assert m.run_mode_label(m.run_log_history[-1]) == "Classic mix, Compound Disaster"


def test_the_boss_is_saved_only_when_on_and_old_or_bad_saves_load_unchanged(game_env):
    m = game_env.module
    assert "boss" not in m.get_state()
    run = game_env.run
    run.set_boss(True)
    for _ in range(8):
        run.resolve_next_event()
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["boss"] is True and saved["event_index"] == 8
    game_env.start_new_run()
    m.load_state(saved)
    assert game_env.run.boss is True and len(game_env.run.schedule) == 9
    assert game_env.run.boss_phase_at(game_env.run.event_index) == 2
    game_env.run.resolve_next_event()
    assert game_env.run.is_complete() and game_env.run.event_log[-1]["boss"] == 2
    saved.pop("boss")
    m.load_state(dict(saved, event_index=7, event_log=saved["event_log"][:7]))
    assert game_env.run.boss is False and len(game_env.run.schedule) == 7
    m.load_state(dict(saved, boss="yes", event_index=7, event_log=saved["event_log"][:7]))
    assert game_env.run.boss is False  # only a real true counts


def test_the_boss_checkbox_is_built_wired_and_changes_the_next_run_and_its_lines(game_env):
    m = game_env.module
    box = game_env.elements["boss-toggle"]
    assert box.getAttribute("type") == "checkbox" and box._listeners["change"]
    assert "boss-toggle" in m.RUN_OPTION_IDS
    assert game_env.elements["boss-blurb"].innerText.startswith("Off.")
    _tick(game_env, True)
    assert game_env.run.boss is True and game_env.elements["progress-display"].innerText == "Event 1 of 9"
    assert "Compound Disaster boss" in game_env.elements["run-options-status"].innerText
    assert game_env.elements["boss-note"].hidden is False
    assert game_env.elements["boss-note"].innerText.startswith("Compound Disaster comes last")
    assert game_env.elements["boss-blurb"].innerText.startswith("Compound Disaster:")
    game_env.resolve_event()
    assert box.disabled is True  # locked once the run is under way
    for _ in range(6):
        game_env.resolve_event()
    assert "phase 1 of 2" in game_env.elements["next-event-display"].innerText
    game_env.resolve_event()
    game_env.resolve_event()
    assert game_env.run.is_complete()
    assert "Compound Disaster faced" in "".join(m.knowledge_breakdown_lines(game_env.run))
    assert game_env.elements["event-actions"].hidden is True  # the panel (and its boss note) closes with the run
    _tick(game_env, False)
    game_env.start_new_run()
    assert game_env.run.boss is False and len(game_env.run.schedule) == 7


def test_scenario_change_keeps_the_boss(game_env):
    _tick(game_env, True)
    game_env.elements["scenario-select"].value = "coastal"
    game_env.elements["scenario-select"].dispatch("change", None)
    assert game_env.run.scenario == "coastal" and game_env.run.boss is True and len(game_env.run.schedule) == 9
