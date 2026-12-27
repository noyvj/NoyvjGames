"""Strip Down's own rules: covering, catches, order, tool changes, and that the stored order really is a cheapest one."""

import levels
import teardown

ALL = [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_twenty_machines_each_with_a_cheapest_order_proved_by_search():
    assert len(ALL) == 20
    for level in ALL:
        assert teardown.done(level, level["solution"]), level["id"]
        best = teardown.cheapest(level)
        assert teardown.cost(level, best) == teardown.cost(level, level["solution"]), level["id"]
        out = []
        for pid in level["solution"]:
            assert teardown.free(level, pid, out), (level["id"], pid)
            out.append(pid)


def test_every_reachable_state_can_still_be_finished():
    for level in ALL:
        seen, stack = set(), [()]
        while stack:
            out = stack.pop()
            if frozenset(out) in seen:
                continue
            seen.add(frozenset(out))
            if not teardown.done(level, out):
                nxt = [p["id"] for p in level["parts"] if teardown.free(level, p["id"], out)]
                assert nxt, (level["id"], out)
                stack.extend(out + (pid,) for pid in nxt)


def test_covers_catches_and_tool_changes():
    level = {"ordered": True, "wanted": ["a", "c"], "parts": [
        {"id": "a", "rect": [0, 0, 1, 2], "tool": "spanner"}, {"id": "b", "rect": [0, 1, 1, 1], "tool": "screwdriver"},
        {"id": "c", "rect": [3, 3, 1, 1], "tool": "screwdriver", "catches": [["d", "e"]]},
        {"id": "d", "rect": [4, 4, 1, 1], "tool": "pliers"}, {"id": "e", "rect": [5, 5, 1, 1], "tool": "screwdriver"}]}
    assert not teardown.free(level, "a", []) and teardown.free(level, "a", ["b"])
    assert not teardown.free(level, "c", ["b", "e"]) and teardown.free(level, "c", ["b", "a", "e"])
    assert teardown.cost(level, ["b", "a", "e", "c"]) == 1 + 2 + 2 + 1
    assert teardown.cheapest(level) == ["b", "e", "a", "c"] or teardown.cost(level, teardown.cheapest(level)) == 6
