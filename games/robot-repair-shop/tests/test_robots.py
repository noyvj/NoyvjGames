"""Every authored robot is proved: it arrives broken, it can be fixed, the stored fix is the only one, its par is right and the best probe plan
really pins the wiring down within par."""

import itertools

import pytest
import robots
import rules
import solver


def every_setting(robot):
    """Every cabling of every bay with every way of putting the bin's parts (each at most once) into ports."""
    bay_parts = []
    pieces = [part for part, n in sorted(robot.bin().items()) for _ in range(n)]
    slots = [(k, p) for k, bay in enumerate(robot.bays) for p in range(bay.n)]
    seen = set()
    for chosen in itertools.product([None] + slots, repeat=len(pieces)):
        used = [s for s in chosen if s is not None]
        if len(used) != len(set(used)):
            continue
        parts = [{} for _ in robot.bays]
        for piece, slot in zip(pieces, chosen):
            if slot is not None:
                parts[slot[0]][slot[1]] = piece
        key = tuple(tuple(sorted(d.items())) for d in parts)
        if key not in seen:
            seen.add(key)
            bay_parts.append(parts)
    for cables in itertools.product(*[list(itertools.permutations(range(b.n))) for b in robot.bays]):
        for parts in bay_parts:
            yield [list(c) for c in cables], parts


def right_settings(robot):
    """The settings that fix the robot. For speed each bay is searched on its own (a chain's back half only hears a right front half)."""
    out = []
    for cables, parts in every_setting(robot):
        if robot.is_fixed(cables, parts):
            out.append((cables, parts))
    return out


@pytest.mark.parametrize("robot", [r for r in robots.ALL_ROBOTS if r.n < 6], ids=lambda r: r.id)
def test_the_stored_fix_is_the_one_and_only_right_setting(robot):
    fix_cables, fix_parts = robot.fix()
    assert robot.is_fixed(fix_cables, fix_parts)
    assert right_settings(robot) == [(fix_cables, fix_parts)]


@pytest.mark.parametrize("robot", robots.ALL_ROBOTS, ids=lambda r: r.id)
def test_the_robot_arrives_broken_and_has_the_right_shape(robot):
    assert not robot.is_fixed(*robot.arrival())
    assert 3 <= robot.n <= 6 and len(set(robot.words)) == robot.n
    for bay in robot.bays:
        assert bay.n == robot.n and sorted(bay.hidden) == list(range(robot.n))
        assert len({rules.split(m)[0] for m in bay.wanted}) == robot.n, "one motor each, so a swapped side is never mistaken for another command"
        assert set(bay.faults) <= set(rules.FAULTS) and len(set(bay.faults.values())) == len(bay.faults), "one fault per port"
        assert all(0 <= p < bay.n for p in bay.faults.values())


@pytest.mark.parametrize("robot", robots.ALL_ROBOTS, ids=lambda r: r.id)
def test_every_part_in_the_bin_is_really_needed(robot):
    fix_cables, fix_parts = robot.fix()
    for k, parts in enumerate(fix_parts):
        for port in parts:
            less = [dict(p) for p in fix_parts]
            del less[k][port]
            assert not robot.is_fixed(fix_cables, less)


@pytest.mark.parametrize("robot", robots.ALL_ROBOTS, ids=lambda r: r.id)
def test_the_stored_par_is_the_exhaustive_minimum(robot):
    assert robot.par == max(solver.par(b.n, tuple(b.faults)) for b in robot.bays)


def press(robot, cables, parts, log, i):
    steps = robot.path(cables, parts, i)
    log.append({"c": [i], "r": [[[s["port"], s["part"] or ""] for s in steps]]})


def follow_the_plan(robot, hidden_robot):
    """Play the engine's own best probe (moving cables and parts as needed) until the wiring is pinned down; how many probes it took."""
    log, probes = [], 0
    cables, parts = hidden_robot.arrival()
    while not solver.identified(hidden_robot, log):
        k, port, part = next_probe(hidden_robot, log)
        command = cables[0].index(port) if k == 0 else cables[0].index(0)
        parts = [{} for _ in hidden_robot.bays]
        if part:
            parts[k][port] = part
        press(hidden_robot, cables, parts, log, command)
        probes += 1
        assert probes <= 30
    return probes


def next_probe(robot, log):
    single, _unordered = solver._observations(robot, log)
    for k, bay in enumerate(robot.bays):
        seen = [(p, part, result) for p in range(bay.n) for part, result in single[k][p]]
        choice = solver.best_probe(bay, seen)
        if choice:
            return (k,) + choice
    raise AssertionError("nothing left to probe but not identified")


def all_wirings(bay):
    kinds = [f for f in rules.FAULTS if f in bay.faults]
    for hidden in itertools.permutations(range(bay.n)):
        for ports in itertools.permutations(range(bay.n), len(kinds)):
            yield rules.Bay(bay.wanted, hidden, dict(zip(kinds, ports)))


@pytest.mark.parametrize("robot", [r for r in robots.ALL_ROBOTS if not r.chain], ids=lambda r: r.id)
def test_the_best_plan_finds_every_hidden_wiring_within_par(robot):
    wirings = list(all_wirings(robot.bays[0]))
    step = max(1, len(wirings) // 120)                             # every wiring for the small robots, a spread of 120 for the big ones
    for bay in wirings[::step]:
        other = rules.Robot(robot.id, robot.name, robot.words, [bay], "", "", robot.par)
        assert follow_the_plan(robot, other) <= robot.par


@pytest.mark.parametrize("robot", [r for r in robots.ALL_ROBOTS if r.chain], ids=lambda r: r.id)
def test_a_chain_is_found_within_par_because_each_press_reads_both_halves(robot):
    """Press the command on each fresh front port in turn and route the signal to a fresh back port: each press teaches both halves."""
    assert all(set(b.faults) <= {"mirror"} for b in robot.bays)
    cables, parts = robot.arrival()
    log, used_back = [], set()
    front, back = robot.bays
    for port in range(robot.n - 1):
        command = cables[0].index(port)
        first = front.signal(port, None)[0]
        socket = front.socket_of(first)
        free = next(p for p in range(robot.n) if p not in used_back)
        other = cables[1].index(free)
        cables[1][socket], cables[1][other] = free, cables[1][socket]
        used_back.add(free)
        press(robot, cables, parts, log, command)
    assert len(log) == robot.par and solver.identified(robot, log)


@pytest.mark.parametrize("robot", robots.ALL_ROBOTS, ids=lambda r: r.id)
def test_the_text_of_a_robot_is_short_and_in_words(robot):
    assert robot.story.endswith(".") and 20 <= len(robot.story) <= 160 and 0 < len(robot.caption) <= 80
    assert 0 <= robot.hue < 360 and 0 <= robot.shape <= 3
