"""The proof that every brief is fair (tools/solver.py)."""

import briefs
import check
import materials
import solver


def test_every_brief_is_solvable_ranked_briefs_have_one_clear_winner_and_no_limit_is_borderline():
    found = [p for b in briefs.ALL for p in solver.problems(b)]
    assert not found, found


def test_every_stored_answer_clears_its_brief():
    for b in briefs.ALL:
        assert check.judge(b, b["answer"])["cleared"], b["id"]


def test_brief_data_is_well_formed():
    assert len({b["id"] for b in briefs.ALL}) == briefs.TOTAL
    for chapter in briefs.CHAPTERS:
        assert len(chapter["briefs"]) == 8 and chapter["blurb"]
    for b in briefs.ALL:
        assert 1 <= len(b["parts"]) <= 3 and b["title"] and len(b["story"]) > 30 and len(b["nudge"]) > 20
        assert len({p["id"] for p in b["parts"]}) == len(b["parts"])
        assert bool(b.get("pair")) <= briefs.is_pair(b)
        for v in briefs.views_of(b):
            assert v["source"] in materials.SOURCES and len(v["says"]) > 30, (b["id"], v["who"])
        if briefs.views_of(b):
            assert all(v["who"] for v in b["views"])


def test_the_solver_would_catch_an_unfair_brief():
    import brief_kit
    import rules
    borderline = brief_kit.brief("x", "x", "x" * 40, [brief_kit.part("p", "P", [rules.at_least("density", 7700)])],
                                 {"p": "steel"}, "x" * 30)
    assert any("too close" in p for p in solver.problems(borderline))
    tied = brief_kit.brief("y", "y", "y" * 40, [brief_kit.part("p", "P", [rules.family("plastic")], best=("density", "high"))],
                           {"p": "ptfe"}, "y" * 30)
    assert solver.problems(tied) == []
    nothing = brief_kit.brief("z", "z", "z" * 40, [brief_kit.part("p", "P", [rules.at_least("density", 10 ** 6)])],
                              {"p": "lead"}, "z" * 30)
    assert "nothing on the shelf" in solver.problems(nothing)[0]
