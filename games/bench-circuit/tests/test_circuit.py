"""Circuit Bench's own rules: the electrics, the parts you may place, and the plan of every board."""

import circuit
import levels

ALL = [level for chapter in levels.CHAPTERS for level in chapter["levels"]]


def test_there_are_thirty_boards_and_each_plan_behaves_with_parts_to_spare():
    assert len(ALL) == 30
    for level in ALL:
        assert circuit.meets(level, level["solution"]), level["id"]
        assert not circuit.meets(level, {}), level["id"]
        fixed = {level["battery"]["edge"]} | {d["edge"] for d in level["devices"]} | set(level["blocked"])
        assert not fixed & set(level["solution"]), level["id"]
        for part, count in level["tray"].items():
            assert sum(1 for p in level["solution"].values() if p == part) <= count


def test_every_sensor_matters_and_the_plan_needs_every_contact():
    for level in ALL:
        for edge, part in level["solution"].items():
            if part != "wire":
                less = {e: p for e, p in level["solution"].items() if e != edge}
                assert not circuit.meets(level, less), (level["id"], edge)


def test_shorts_and_series_parts():
    level = {"battery": {"edge": "h-1-0", "plus": 0}, "devices": [{"kind": "lamp", "edge": "h-0-0"}], "sensors": [], "w": 2, "h": 2}
    short, states = circuit.evaluate(level, {"v-0-0": "wire", "v-0-1": "wire"}, ())
    assert not short and states == ["on"]
    level["devices"] = [{"kind": "motor", "edge": "h-0-0", "mark": 1}]
    assert circuit.evaluate(level, {"v-0-0": "wire", "v-0-1": "wire"}, ())[1] == ["back"]
    level = {"battery": {"edge": "v-0-0", "plus": 0}, "devices": [], "sensors": [], "w": 2, "h": 2}
    assert circuit.evaluate(level, {"h-0-0": "wire", "h-1-0": "wire", "v-0-1": "wire"}, ())[0]


def test_taking_a_part_and_running_out(kit):
    game, rules, _ = kit
    game.handle('{"action": "reset"}')
    level = game.workshop.level
    free = [e for e in circuit.edges(level["w"], level["h"]) if e not in rules.fixed_edges(level)]
    board = rules.start(level)
    for edge in free[:level["tray"]["wire"]]:
        board, _ = rules.move(level, board, {"do": "place", "edge": edge, "part": "wire"})
    assert rules.move(level, board, {"do": "place", "edge": free[level["tray"]["wire"]], "part": "wire"})[0] is None
    back, _ = rules.move(level, board, {"do": "take", "edge": free[0]})
    assert free[0] not in back["placed"]
    for request in ({"do": "take", "edge": "zz"}, {"do": "place", "edge": free[0], "part": "gold"}, {"do": "place", "edge": [1]}, {"do": "place", "edge": free[0], "part": []}):
        assert rules.move(level, rules.start(level), request)[0] is None
