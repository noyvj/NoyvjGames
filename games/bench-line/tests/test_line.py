"""Robot Line's own rules: capacity, skills, order, and that the stored belt really is a cheapest one."""

import itertools

import balance
import levels

ALL = [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_thirty_products_each_with_a_proved_cheapest_belt():
    assert len(ALL) == 30
    for level in ALL:
        assert balance.complete(level, level["solution"]), level["id"]
        assert balance.cost(level, balance.cheapest(level)) == balance.cost(level, level["solution"]), level["id"]


def test_the_search_agrees_with_trying_every_belt_by_hand_on_the_smallest_products():
    for level in [lv for lv in ALL if len(lv["jobs"]) <= 5]:
        ids = [j["id"] for j in level["jobs"]]
        prices = []
        for stations in range(1, 5):
            for kinds in itertools.product([k["id"] for k in level["kinds"]], repeat=stations):
                for where in itertools.product(range(stations), repeat=len(ids)):
                    belt = [{"kind": kinds[at], "jobs": [j for j, w in zip(ids, where) if w == at]} for at in range(stations)]
                    able = all(balance.job(level, j)["skill"] in balance.kind(level, s["kind"])["skills"] for s in belt for j in s["jobs"])
                    if able and balance.complete(level, belt):
                        prices.append(balance.cost(level, belt))
        assert min(prices) == balance.cost(level, level["solution"]), level["id"]


def test_capacity_order_and_skills(kit):
    game, rules, _ = kit
    level = {"jobs": [{"id": "a", "name": "A", "skill": "shape", "work": 3}, {"id": "b", "name": "B", "skill": "join", "work": 3}], "after": {"b": ["a"]},
             "kinds": [{"id": "press", "name": "Press", "skills": ["shape"], "capacity": 4, "cost": 1},
                       {"id": "bench", "name": "Bench", "skills": ["shape", "join"], "capacity": 5, "cost": 5}], "belt": 2, "solution": []}
    assert balance.early(level, [{"kind": "bench", "jobs": ["b"]}, {"kind": "press", "jobs": ["a"]}]) == [("b", "a")]
    assert balance.over(level, [{"kind": "bench", "jobs": ["a", "b"]}]) == [0]
    assert rules.move(level, {"belt": [{"kind": "press", "jobs": []}]}, {"do": "assign", "job": "b", "at": 0})[0] is None
    full = {"belt": [{"kind": "press", "jobs": []}, {"kind": "press", "jobs": []}]}
    assert rules.move(level, full, {"do": "add", "kind": "press"})[0] is None
    for request in ({"do": "shift", "at": 0, "by": -1}, {"do": "assign", "job": [], "at": 0}, {"do": "remove", "at": "0"}, {"do": "add", "kind": 4}):
        assert rules.move(level, full, request)[0] is None
