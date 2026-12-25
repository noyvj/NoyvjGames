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
