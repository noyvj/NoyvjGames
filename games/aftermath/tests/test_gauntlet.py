"""GE-11: the challenge gauntlet: fixed schedules and severities, a PROVED par for each, a completion tick."""

import json
import random

KEYS = ("three_floods", "blackout_week", "everyone_is_angry", "long_hot_summer")


def _replay(m, key, line):
    """Plays a line of (resilience, growth) purchases through the REAL engine and returns the finished run."""
    run = m.RunState(gauntlet=key)
    for r, g in line:
        for _ in range(r):
            assert run.invest_resilience() is True
        for _ in range(g):
            assert run.invest_growth() is True
        run.resolve_next_event()
    assert run.is_complete()
    return run


def _start(game_env, key):
    game_env.elements[f"gauntlet-{key}-start-button"].dispatch("click", None)
    return game_env.run


def _finish(run):
    while not run.is_complete():
        run.resolve_next_event()


def test_the_table_has_four_hand_built_gauntlets_with_a_severity_for_every_event(game_env):
    m = game_env.module
    assert m.GAUNTLET_ORDER == KEYS
    for key in KEYS:
        spec = m.GAUNTLETS[key]
        assert len(spec["events"]) == len(spec["severities"]) == 7
        assert all(event in m.EVENT_LABEL for event in spec["events"])
        assert all(0.85 <= s <= 1.25 for s in spec["severities"])
        assert spec["label"] and spec["blurb"]
    assert m.GAUNTLETS["three_floods"]["events"].count("flood") == 3  # The Three Floods
    assert m.GAUNTLETS["blackout_week"]["events"].count("infrastructure_failure") == 4
    assert m.GAUNTLETS["everyone_is_angry"]["events"].count("civil_unrest") == 4


def test_every_par_is_proved_by_an_exact_search_and_by_replaying_its_line_in_the_engine(game_env):
    m = game_env.module
    assert m.GAUNTLET_PAR_SHARE == 0.9
    for key in KEYS:
        spec = m.GAUNTLETS[key]
        best, line = m.best_line(spec["events"], spec["severities"])
        assert round(best, 2) == spec["optimum"], key  # the stored best score is the searched one
        assert spec["par"] == m.par_for(spec["optimum"]) == int(spec["optimum"] * 0.9), key
        assert 0 < spec["par"] <= spec["optimum"]
        replayed = _replay(m, key, line)
        assert abs(replayed.run_score() - best) < 1e-6, key  # the best line really scores that in the real game
        assert replayed.run_score() >= spec["par"]  # so par is reachable


def test_no_line_beats_the_searched_best_in_the_engine_or_in_a_separate_brute_force(game_env):
    m = game_env.module
    rng = random.Random(1103)
    for key in KEYS:
        spec = m.GAUNTLETS[key]
        best = m.best_line(spec["events"], spec["severities"])[0]
        for _ in range(120):  # random lines, replayed through the real engine
            run = m.RunState(gauntlet=key)
            for _event in spec["events"]:
                for _ in range(rng.randint(0, 6)):
                    run.invest_resilience() if rng.random() < 0.5 else run.invest_growth()
                run.resolve_next_event()
            assert run.run_score() <= best + 1e-9, key

    def brute(events, severities, resources=200.0, rc=0, gc=0):
        if not events:
            return resources
        top = 0.0
        for r in range(int(resources // 25) + 1):
            for g in range(int((resources - 25 * r) // 20) + 1):
                left = resources - 25 * r - 20 * g
                nrc, ngc = rc + r, gc + g
                after = max(0.0, left + ngc * 8 - m.EVENT_BASE_DAMAGE[events[0]] * severities[0] * (1 - min(0.85, nrc * 0.05)))
                top = max(top, brute(events[1:], severities[1:], after, nrc, ngc))
        return top
    spec = m.GAUNTLETS["blackout_week"]
    assert abs(brute(spec["events"][:3], spec["severities"][:3]) - m.best_line(spec["events"][:3], spec["severities"][:3])[0]) < 1e-9


def test_a_gauntlet_run_has_the_fixed_schedule_and_severities_whatever_the_tree_or_run_number(game_env):
    m = game_env.module
    game_env.skill_tree.unlocked.update(m.SKILLS)  # a full tree changes nothing here
    m.societal_memory.add("flood")
    spec = m.GAUNTLETS["three_floods"]
    first, later = m.RunState(run_number=1, gauntlet="three_floods"), m.RunState(run_number=57, gauntlet="three_floods")
    for run in (first, later):
        assert run.schedule == spec["events"] and run.resources == 200.0 and run.resilience_capacity == 0
        assert [run.severity_at(i) for i in range(7)] == spec["severities"]
        assert run.mitigation_for("flood") == 0.0
        assert m.expected_damage_range(run)[0] == m.expected_damage_range(run)[1]  # exact: nothing is a roll
    assert first.normalised is m.GAUNTLET_TREE_OFF is True  # Af4: the recommended answer, one constant


def test_a_gauntlet_earns_no_knowledge_and_leaves_history_alone(game_env):
    m = game_env.module
    knowledge = game_env.skill_tree.knowledge_points
    history, logs, awarded = list(m.run_history), len(m.run_log_history), m.highest_awarded_run
    run = _start(game_env, "everyone_is_angry")
    _finish(run)
    assert game_env.skill_tree.knowledge_points == knowledge
    assert list(m.run_history) == history and len(m.run_log_history) == logs and m.highest_awarded_run == awarded
    assert m.run_code_fields(run) is None and m.ghost_run_eligible(run) is False


def test_finishing_ticks_the_gauntlet_and_a_worse_try_never_removes_it(game_env):
    m = game_env.module
    assert "gauntlet" not in m.meta
    run = _start(game_env, "blackout_week")
    _finish(run)  # buys nothing: a finished run, below par
    first_score = int(round(run.run_score()))
    assert first_score < m.GAUNTLETS["blackout_week"]["par"]
    assert m.meta["gauntlet"]["blackout_week"] == {"best": first_score, "par": False}
    best_line = m.best_line(m.GAUNTLETS["blackout_week"]["events"], m.GAUNTLETS["blackout_week"]["severities"])[1]
    done = _start(game_env, "blackout_week")
    for r, g in best_line:
        for _ in range(r):
            done.invest_resilience()
        for _ in range(g):
            done.invest_growth()
        done.resolve_next_event()
    assert m.meta["gauntlet"]["blackout_week"] == {"best": 408, "par": True}
    again = _start(game_env, "blackout_week")
    _finish(again)  # worse again: tick, best and par stay
    assert m.meta["gauntlet"]["blackout_week"] == {"best": 408, "par": True}
    assert json.loads(game_env.local_storage.getItem("aftermath_meta_v1"))["gauntlet"]["blackout_week"] == {"best": 408, "par": True}


def test_the_result_text_names_par_and_shows_the_line_and_never_says_failed(game_env):
    m = game_env.module
    run = _start(game_env, "three_floods")
    _finish(run)
    text = m.challenge_result_text(run)
    assert text.startswith("Gauntlet finished: The Three Floods.") and "par is 371" in text
    assert "your tick stays" in text and "event 1: 10 growth" in text and "fail" not in text.lower()
    assert "Par is 371 resources" in m.challenge_banner_text(run)
    assert "Gauntlets finished: 1 of 4" in m.challenge_stats_text()


def test_the_saved_ticks_are_checked_and_old_metas_load_unchanged(game_env):
    m = game_env.module
    assert "gauntlet" not in m._sanitize_meta({})  # a meta from before the gauntlet has no key
    good = {"three_floods": {"best": 300, "par": True}}
    assert m._sanitize_meta({"gauntlet": good})["gauntlet"] == good
    messy = {"gauntlet": {"three_floods": {"best": True, "par": "yes"}, "nope": {"best": 5, "par": True}, "blackout_week": 7}}
    assert m._sanitize_meta(messy)["gauntlet"] == {"three_floods": {"best": 0, "par": False}}
    assert "gauntlet" not in m._sanitize_meta({"gauntlet": "all"})


def test_a_gauntlet_run_saves_and_loads_and_old_saves_are_unchanged(game_env):
    m = game_env.module
    assert "gauntlet" not in m.get_state()
    run = _start(game_env, "long_hot_summer")
    run.invest_growth()
    run.resolve_next_event()
    saved = json.loads(json.dumps(m.get_state()))
    assert saved["gauntlet"] == "long_hot_summer"
    game_env.start_new_run()
    assert game_env.run.gauntlet is None
    m.load_state(saved)
    loaded = game_env.run
    assert loaded.gauntlet == "long_hot_summer" and loaded.event_index == 1 and loaded.schedule == m.GAUNTLETS["long_hot_summer"]["events"]
    assert loaded.severity_at(1) == m.GAUNTLETS["long_hot_summer"]["severities"][1]
    saved.pop("gauntlet")
    m.load_state(saved)
    assert game_env.run.gauntlet is None
    m.load_state(dict(saved, gauntlet="not_a_gauntlet"))
    assert game_env.run.gauntlet is None
    m.load_state(dict(saved, gauntlet=7))
    assert game_env.run.gauntlet is None


def test_the_list_is_built_labelled_wired_and_starts_a_gauntlet_only_between_runs(game_env):
    m = game_env.module
    for key in KEYS:
        button = game_env.elements[f"gauntlet-{key}-start-button"]
        assert button.innerText == f"Start {m.GAUNTLETS[key]['label']}" and button._listeners["click"]
        assert game_env.elements[f"gauntlet-{key}-status"].innerText == "Not finished yet."
    assert game_env.elements["gauntlet-summary"].innerText == "Gauntlets finished: 0 of 4. Par matched on 0."
    run = _start(game_env, "everyone_is_angry")
    assert run.gauntlet == "everyone_is_angry" and game_env.elements["progress-display"].innerText == "Event 1 of 7"
    assert game_env.elements["challenge-banner"].hidden is False
    assert game_env.elements["challenge-banner"].innerText.startswith("Challenge gauntlet: Everyone Is Angry")
    run.resolve_next_event()  # now under way: the buttons close and a press changes nothing
    game_env.elements["gauntlet-three_floods-start-button"].dispatch("click", None)
    assert game_env.run is run and game_env.elements["challenge-status"].innerText.startswith("Finish your current run first")
    m.render()
    assert game_env.elements["gauntlet-three_floods-start-button"].disabled is True
    _finish(run)
    m.render()
    assert game_env.elements["gauntlet-three_floods-start-button"].disabled is False
    assert game_env.elements["gauntlet-everyone_is_angry-status"].innerText.startswith("Finished (best ")
    assert game_env.elements["gauntlet-summary"].innerText.startswith("Gauntlets finished: 1 of 4.")
    assert game_env.elements["run-end-code-wrap"].hidden is True  # no run code for a fixed gauntlet


def test_finishing_all_four_says_so_and_the_run_options_do_not_apply_inside_a_gauntlet(game_env):
    m = game_env.module
    for key in KEYS:
        _finish(_start(game_env, key))
    m.render()
    assert game_env.elements["gauntlet-summary"].innerText.endswith("Every gauntlet is finished.")
    run = _start(game_env, "three_floods")
    assert run.can_change_options() is False
    assert run.set_boss(True) is False and run.set_curses(["deluge"]) is False and run.set_twist("rich_start") is False
    assert run.emergency_status("deploy_crews")[0] == "closed"
    m.leave_challenge()
    assert game_env.run.gauntlet is None and game_env.run.normalised is False
    game_env.start_new_run()
    assert game_env.run.gauntlet is None


def test_picking_a_scenario_never_swaps_a_gauntlet_schedule(game_env):
    run = _start(game_env, "three_floods")
    game_env.elements["scenario-select"].value = "coastal"
    game_env.elements["scenario-select"].dispatch("change", None)
    assert game_env.run is run and run.schedule == game_env.module.GAUNTLETS["three_floods"]["events"]
