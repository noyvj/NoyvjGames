"""QI-54: view["plan"]["ladder"], the rungs for shared/hint-ladder.js."""
import plancheck
from test_game_handle import to_plan


def test_the_ladder_points_at_an_uncovered_step_and_the_answer_places_nothing(g):
    view = to_plan(g)["view"]
    ladder = view["plan"]["ladder"]
    assert ladder["id"].startswith("heist:pigeon_museum:") and "nobody is planned" in ladder["nudge"]
    assert "beat" in ladder["hint"] and ladder["answer"].startswith("One plan that works")
    assert view["plan"]["cells_used"] == 0


def test_the_example_plan_covers_every_required_step_for_the_hired_crew(g, C):
    to_plan(g)
    import bots
    for target in C.target_order:
        crew = ["dot", "pip", "bea", "tomasz", "hank"]
        example = bots.greedy_plan(C, target, crew, standby=False)
        missing = [r["id"] for r in plancheck.planned_requirements(C, target, crew, example) if not r["met"] and not r["optional"]]
        assert not missing, (target, missing)
        ladder = plancheck.ladder(C, target, crew, example, [], 1)
        assert "Every step of the job is covered" in ladder["nudge"]
