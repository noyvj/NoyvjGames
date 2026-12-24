"""The 14 achievements: the manifest matches the code, each can be reached through ordinary play, and none can be lost."""

import json
from pathlib import Path

import achievements
import game
import woods
from helpers import clear, clear_all, fresh, h

MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "achievements.json").read_text(encoding="utf-8"))["achievements"]


def earned(view):
    return [a["id"] for a in view["achievements"] if a["earned"]]


def test_the_manifest_matches_the_code():
    assert [(a["id"], a["label"], a["description"]) for a in MANIFEST] == [(i, label, d) for i, label, d, _f, _n in achievements.ACHIEVEMENTS]
    assert len(MANIFEST) == 14 and len(set(achievements.IDS)) == 14


def test_every_achievement_is_reachable_on_normal():
    assert earned(fresh()) == []
    assert earned(clear("c1w1")) == ["first_light"]
    view = clear_all()
    assert set(earned(view)) == set(achievements.IDS) - {"waiting"}, [a for a in view["achievements"] if not a["earned"]]
    assert view["totals"]["tags"] == woods.TOTAL
    # a dead end and the way out of it
    wd = game.wood_of("c2w1")
    h("wood", id="c2w1")
    h("restore")
    for n in _into_dead(wd):
        h("light", n=n)
    view = h("back")
    assert sorted(earned(view)) == sorted(achievements.IDS)
    assert view["goals"] == [] and view["achievements_summary"]["earned"] == 14
    assert game.get_state()["achievements_earned"] == list(achievements.IDS)


def _into_dead(wd):
    import solver
    dead = set(solver.dead_states(wd))
    todo = [(wd.first_state(), [])]
    seen = set()
    while todo:
        state, walk = todo.pop(0)
        for n in wd.links[state[0]]:
            after = wd.light(state, n)[0]
            if after in dead:
                return walk + [n]
            if after not in seen and not wd.home(after):
                seen.add(after)
                todo.append((after, walk + [n]))
    raise AssertionError("no dead end")


def test_nothing_is_lost_by_restoring_or_opening_hints():
    fresh()
    view = clear("c1w1")
    for _ in range(3):
        h("restore")
        h("hint")
    assert earned(h("open")) == earned(view)


def test_goals_are_three_unearned_achievements_nearest_first():
    fresh()
    view = clear("c1w1")
    assert len(view["goals"]) == 3 and not set(g["id"] for g in view["goals"]) & set(earned(view))
    shares = [g["have"] / g["need"] for g in view["goals"]]
    assert shares == sorted(shares, reverse=True)
