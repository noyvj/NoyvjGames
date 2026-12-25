"""R4-PA: the More to do extras (goals, keepsakes, night view, convoys, clinic, marathon)."""
import json


def _extras(game_env):
    import aftermath_extras

    return json.loads(aftermath_extras.extras_state())


def test_three_goals_show_from_the_start_and_count_owned_skills(game_env):
    rows = _extras(game_env)["goals"]
    assert [r["id"] for r in rows] == ["weather", "community", "building"]
    assert all(r["level"] == 0 and not r["done"] and r["next"].startswith("Next: unlock") for r in rows)
    game_env.module.skill_tree.unlocked = {"community_reserves", "civic_preparedness"}
    community = _extras(game_env)["goals"][1]
    assert community["level"] == 2 and "Mutual Aid Network" in community["next"]


def test_a_branch_reaches_five_through_ranks(game_env):
    import aftermath_extrasdata

    rows = aftermath_extrasdata.goal_rows(
        {"early_warning", "climate_hardening"}, lambda skill: 3,
        {skill: skill for b in aftermath_extrasdata.GOAL_BRANCHES.values() for skill in b["skills"]})
    assert rows[0]["done"] and rows[0]["level"] == 5 and "Aurora sky" in rows[0]["next"]


def test_the_cabinet_fills_from_events_this_settlement_has_faced(game_env):
    empty = _extras(game_env)["cabinet"]
    assert empty["owned"] == 0 and empty["of"] == len(game_env.module.EVENT_LABEL) and empty["percent"] == 0
    game_env.module.legacy_events.add("storm")
    game_env.resolve_event()
    after = _extras(game_env)["cabinet"]
    owned = {item["id"] for item in after["items"] if item["owned"]}
    assert owned == {"storm", "flood"} and after["percent"] == round(200 / after["of"])


def test_the_night_view_darkens_windows_for_damage_but_never_all_of_them(game_env):
    import aftermath_extrasdata

    calm = _extras(game_env)["night"]
    assert calm["lit"] == calm["households"] == 48 and calm["touches"] == []
    assert aftermath_extrasdata.night_view(80, 2)["lit"] == 38
    assert aftermath_extrasdata.night_view(10_000, 7)["lit"] == 12
    game_env.resolve_event()
    assert _extras(game_env)["night"]["lit"] == 43


def _send(amount=20, town="lowmarsh"):
    import aftermath_extras

    return json.loads(aftermath_extras.send_convoy(town, amount))


def test_a_convoy_costs_what_you_give_and_returns_a_quarter_more_next_run(game_env):
    assert not _send()["ok"]  # before any event
    game_env.resolve_event()
    before = game_env.run.resources
    assert _send()["ok"] and game_env.run.resources == before - 20
    assert not _send()["ok"]  # one a run
    assert _extras(game_env)["convoys"]["note"].startswith("Owed to you: +25")
    while not game_env.run.is_complete():
        game_env.resolve_event()
    game_env.start_new_run()
    assert "Help on the road" in _extras(game_env)["convoys"]["note"]
    game_env.resolve_event()
    assert game_env.run.event_log[0]["convoy"] == 25 and game_env.run.off_records
    game_env.resolve_event()
    assert "convoy" not in game_env.run.event_log[1]


def test_convoy_records_are_cleaned_on_load(game_env):
    import aftermath_extrasdata

    kept = aftermath_extrasdata.clean_extras({
        "convoys": [{"town": "ridgeway", "sent": 10, "run": 2}, {"town": "nowhere", "sent": 10, "run": 2},
                    {"town": "ridgeway", "sent": 9999, "run": 2}],
        "given": {"ridgeway": 10, "nowhere": 4}, "junk": 1})
    assert kept == {"convoys": [{"town": "ridgeway", "sent": 10, "run": 2, "arrived": None}], "given": {"ridgeway": 10}}
    assert aftermath_extrasdata.clean_extras("nonsense") == {}


def test_every_clinic_puzzle_has_a_plan_and_the_first_choices_never_work(game_env):
    import aftermath_extrasdata as data

    for run_number in range(1, 60):
        for index in range(7):
            cases, shelf = data.clinic_puzzle(run_number, index)
            plans = data.working_plans(cases, shelf)
            assert 1 <= len(plans) <= 3 and [0] * 4 not in plans
            assert data.judge_clinic(cases, shelf, plans[0]) == ""
            assert data.judge_clinic(cases, shelf, [0, 0, 0, 0]).startswith("That plan needs")
    assert data.clinic_puzzle(3, 1) == data.clinic_puzzle(3, 1)


def test_the_clinic_opens_after_a_heatwave_and_recovery_is_paid_once(game_env):
    import aftermath_extras
    import aftermath_extrasdata as data

    game_env.resolve_event()  # flood: no clinic
    assert not _extras(game_env)["clinic"]["open"]
    game_env.resolve_event()  # heatwave
    clinic = _extras(game_env)["clinic"]
    assert clinic["open"] and clinic["recovers"] > 0
    cases, shelf = data.clinic_puzzle(game_env.run.run_number, 1)
    before = game_env.run.resources
    wrong = json.loads(aftermath_extras.solve_clinic("[0,0,0,0]"))
    assert not wrong["ok"] and game_env.run.resources == before
    right = json.loads(aftermath_extras.solve_clinic(json.dumps(data.working_plans(cases, shelf)[0])))
    assert right["ok"] and game_env.run.resources == before + clinic["recovers"]
    assert game_env.run.event_log[1]["clinic"] == clinic["recovers"]
    after = _extras(game_env)["clinic"]
    assert not after["open"] and after["helped"] == 4


def test_a_marathon_is_forty_events_kept_as_you_go_and_capped(game_env):
    import aftermath_extras
    import aftermath_extrasdata as data

    assert data.marathon_schedule(4) == data.marathon_schedule(4)
    assert len(data.marathon_schedule(4)) == 40 and set(data.marathon_schedule(4)) == set(data._MARATHON_TYPES)
    assert json.loads(aftermath_extras.start_marathon())["ok"]
    assert game_env.run.marathon and len(game_env.run.schedule) == 40 and game_env.run.off_records
    game_env.resolve_event()
    assert not _extras(game_env)["marathon"]["can_start"]
    aftermath_extras.keep_marathon()
    saved = game_env.module.get_state()
    assert saved["marathon"] is True
    game_env.module.load_state(json.loads(json.dumps(saved)))
    assert game_env.run.marathon and game_env.run.event_index == 1
    game_env.start_new_run()
    assert _extras(game_env)["marathon"]["resume"] == 1
    assert json.loads(aftermath_extras.resume_marathon())["ok"] and game_env.run.marathon
    for _ in range(10):
        for _step in range(5):
            game_env.invest_growth()
        game_env.resolve_event()
    history_before = list(game_env.module.run_history)
    knowledge = game_env.module.skill_tree.knowledge_points
    while not game_env.run.is_complete():
        game_env.resolve_event()
    assert game_env.module.skill_tree.knowledge_points - knowledge == data.MARATHON_KNOWLEDGE_CAP
    assert game_env.module.run_history == history_before
    after = _extras(game_env)["marathon"]
    assert after["finished"] == 1 and after["best"] > 0 and after["resume"] is None


def test_an_older_save_loads_as_an_ordinary_run(game_env):
    game_env.resolve_event()
    saved = game_env.module.get_state()
    assert "marathon" not in saved
    game_env.module.load_state(saved)
    assert not game_env.run.marathon
