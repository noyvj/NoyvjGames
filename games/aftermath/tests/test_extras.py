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
