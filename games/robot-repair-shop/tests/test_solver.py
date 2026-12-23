"""The quick solver agrees with brute force, and the par search says what a person would."""

import itertools

import consistent
import pytest
import robots
import rules
import solver
from robot_kit import make

FAULTY = make("f", "Fern", 4, 0, 0, "s", "c", (("Hello", "wave-L"), ("Look", "tilt-R"), ("Sing", "flap-L"), ("Wait", "turn-R")), "1302",
              {"mirror": 1, "stuck": 3})
TRIPLE = make("g", "Gale", 4, 0, 0, "s", "c", (("Hello", "wave-L"), ("Look", "tilt-R"), ("Sing", "flap-L"), ("Wait", "turn-R")), "2301",
              {"mirror": 0, "stuck": 1, "twice": 2})


def test_par_of_a_plain_bay_is_one_less_than_its_ports():
    for n in (3, 4, 5, 6):
        assert solver.par(n, ()) == n - 1
        assert solver.par(n, ("mirror",)) == n - 1


def test_par_of_a_stuck_port_costs_one_more():
    assert solver.par(4, ("stuck",)) == 4 and solver.par(5, ("mirror", "stuck")) == 5


def log_of(robot, commands, parts_list=None):
    cables, parts = robot.arrival()
    log = []
    for k, i in enumerate(commands):
        if parts_list:
            parts = parts_list[k]
        steps = robot.path(cables, parts, i)
        log.append({"c": [i], "r": [[[s["port"], s["part"] or ""] for s in steps]]})
    return log


def check_against_brute_force(robot, log):
    for k, bay in enumerate(robot.bays):
        brute = consistent.consistent(robot, log, k)
        got = solver.knowledge(robot, log)[k]
        assert got["count"] == len(brute)
        for p in range(bay.n):
            assert got["ports"][p]["motions"] == sorted({b.hidden[p] for b in brute})
            assert got["ports"][p]["faults"] == sorted({b.fault_at(p) or "none" for b in brute})


@pytest.mark.parametrize("robot", [FAULTY, TRIPLE, robots.ALL_ROBOTS[0]], ids=lambda r: r.id)
def test_knowledge_matches_brute_force(robot):
    for size in range(0, robot.n + 1):
        for commands in itertools.combinations(range(robot.n), size):
            check_against_brute_force(robot, log_of(robot, list(commands)))


def test_knowledge_matches_brute_force_with_parts_fitted():
    for part in ("inverter", "bypass", "buffer"):
        for port in range(4):
            parts = [{port: part}]
            check_against_brute_force(TRIPLE, log_of(TRIPLE, [0, 1, 3], [parts] * 3))


def test_a_twin_press_is_read_as_an_unordered_pair():
    cables, parts = FAULTY.arrival()
    a, b = FAULTY.path(cables, parts, 0), FAULTY.path(cables, parts, 2)
    log = [{"c": [0, 2], "r": [[[s["port"], ""] for s in a], [[s["port"], ""] for s in b]]}]
    check_against_brute_force(FAULTY, log)
    single = solver.knowledge(FAULTY, log_of(FAULTY, [0, 2]))[0]["count"]
    assert solver.knowledge(FAULTY, log)[0]["count"] >= single


def test_the_best_probe_is_none_once_everything_is_known():
    robot = robots.BY_ID["pip"]
    bay = robot.bays[0]
    seen = [(p, None, bay.signal(p, None)) for p in (0, 1)]
    assert solver.best_probe(bay, seen) is None
    assert solver.best_probe(bay, []) == (0, None)


def test_the_brute_force_tool_runs(capsys):
    assert consistent.main(["pip", "0"]) == 0 and "2 wiring(s) still fit" in capsys.readouterr().out
    assert consistent.main([]) == 2


def test_rules_and_solver_read_no_clock_or_random_source():
    import pathlib
    for path in pathlib.Path(rules.__file__).parent.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for word in ("import random", "import time", "datetime", "Math.random"):
            assert word not in text, (path.name, word)
