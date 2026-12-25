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
