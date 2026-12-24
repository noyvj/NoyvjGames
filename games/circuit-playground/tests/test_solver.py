"""Hand-solved reference circuits, the diode and capacitor models, singular cases, and Kirchhoff checks on many seeded boards."""

import random
from fractions import Fraction

import pytest

import board as boards
import parts
import readings
import solver


def build(text):
    return boards.from_text(text)


def amps(sol, slot):
    return float(sol.current[slot])


def test_ohms_law_one_resistor():
    sol = solver.solve(build("0:battery:9;1:resistor:330|0a-1a,1b-0b"))
    assert amps(sol, 1) == pytest.approx(9 / 330.01)
    assert amps(sol, 0) == pytest.approx(9 / 330.01)
    assert float(sol.drop[1]) == pytest.approx(9 * 330 / 330.01)


def test_the_two_minute_session_reads_nine_volts_thirty_milliamps():
    sol = solver.solve(build("0:battery:9;1:switch::c;2:lamp:9|0a-1a,1b-2a,2b-0b"))
    assert readings.volts(sol.drop[2]) == "9.00 V"
    assert readings.amps(sol.current[2]) == "30 mA"
    open_sol = solver.solve(build("0:battery:9;1:switch;2:lamp:9|0a-1a,1b-2a,2b-0b"))
    assert readings.amps(open_sol.current[2]) == "0 mA"


def test_series_and_parallel():
    s = solver.solve(build("0:battery:12;1:resistor:100;2:resistor:220|0a-1a,1b-2a,2b-0b"))
    assert amps(s, 1) == pytest.approx(12 / 320.01) == amps(s, 2)
    p = solver.solve(build("0:battery:12;1:resistor:100;2:resistor:220|0a-1a,0a-2a,1b-0b,2b-0b"))
    total = 12 / (0.01 + 1 / (1 / 100 + 1 / 220))
    assert amps(p, 0) == pytest.approx(total)
    assert amps(p, 1) / amps(p, 2) == pytest.approx(2.2)


def test_voltage_divider_measured_with_an_ideal_voltmeter():
    sol = solver.solve(build("0:battery:9;1:resistor:1000;2:resistor:2200;3:voltmeter|0a-1a,1b-2a,2b-0b,3a-1b,3b-0b"))
    assert float(sol.drop[3]) == pytest.approx(9 * 2200 / 3200.01)
    assert sol.current[3] == 0


def test_balanced_and_unbalanced_wheatstone_bridge():
    base = ("0:battery:9;1:resistor:1000;2:resistor:2200;3:resistor:100;4:resistor:%d;5:voltmeter|"
            "0a-1a,1b-2a,2b-0b,0a-3a,3b-4a,4b-0b,5a-1b,5b-3b")
    assert float(solver.solve(build(base % 220)).drop[5]) == pytest.approx(0, abs=1e-4)
    off = solver.solve(build(base % 330))
    assert float(off.drop[5]) == pytest.approx(9 * 2200 / 3200 - 9 * 330 / 430, abs=1e-3)


def test_potentiometer_divides_by_position():
    sol = solver.solve(build("0:battery:9;1:pot:10000/3;2:voltmeter|0a-1a,1b-0b,2a-1w,2b-0b"))
    assert float(sol.drop[2]) == pytest.approx(9 * 0.7, abs=1e-3)


def test_ammeter_reads_the_current_it_carries():
    sol = solver.solve(build("0:battery:9;1:ammeter;2:lamp:9|0a-1a,1b-2a,2b-0b"))
    assert amps(sol, 1) == pytest.approx(9 / 300.011)


DIODE_CASES = [
    ("0:battery:9;1:diode;2:resistor:1000|0a-1a,1b-2a,2b-0b", True, (9 - 0.7) / 1001.01),
    ("0:battery:9;1:diode::f;2:resistor:1000|0a-1b,1a-2a,2b-0b", False, 0),
    ("0:battery:1.5;1:led:red;2:resistor:100|0a-1a,1b-2a,2b-0b", False, 0),
    ("0:battery:9;1:led:red;2:resistor:330|0a-1a,1b-2a,2b-0b", True, (9 - 1.8) / 340.01),
    ("0:battery:5;1:led:blue;2:resistor:100|0a-1a,1b-2a,2b-0b", True, (5 - 3) / 110.01),
    ("0:battery:5;1:led:blue;2:resistor:100|0b-1a,1b-2a,2b-0a", False, 0),
]


@pytest.mark.parametrize("text,on,current", DIODE_CASES)
def test_diode_and_led_table(text, on, current):
    sol = solver.solve(build(text))
    assert sol.on[1] is on
    assert amps(sol, 1) == pytest.approx(current, abs=1e-6)


def test_two_diodes_in_a_row_both_turn_on_and_off_together():
    on = solver.solve(build("0:battery:9;1:diode;2:diode;3:resistor:1000|0a-1a,1b-2a,2b-3a,3b-0b"))
    assert on.on[1] and on.on[2] and float(on.current[3]) == pytest.approx((9 - 1.4) / 1002.01)
    off = solver.solve(build("0:battery:9;1:diode;2:diode::f;3:resistor:1000|0a-1a,1b-2b,2a-3a,3b-0b"))
    assert float(off.current[3]) == pytest.approx(0, abs=1e-6)


@pytest.mark.parametrize("text", [
    "0:battery:9|0a-0b",                                    # shorted battery
    "0:battery:9;1:battery:1.5|0a-1a,0b-1b",                # parallel ideal-ish sources that disagree
    "0:battery:9;1:battery:9|0a-1a,0b-1b",                  # parallel equal sources
    "0:switch::c;1:switch::c;2:battery:9;3:lamp:9|2a-0a,2a-1a,0b-3a,1b-3a,3b-2b",
    "0:lamp:9;1:resistor:100|0a-1a",                        # floating, no source at all
    "0:ground;1:ground;2:battery:9|2a-0a,2b-1a",            # two grounds across a battery
    "0:capacitor:100/0;1:battery:9|1a-0a,1b-0b",
    "0:voltmeter;1:diode;2:diode|0a-1a,1b-2a",
    "",
])
def test_odd_boards_never_raise(text):
    board = build(text)
    sol = solver.solve(board)
    solver.step(board)
    solver.steady(board)
    assert all(abs(float(v)) < 1e6 for v in sol.volt.values())


def test_a_short_is_words_not_an_error():
    board = build("0:battery:9|0a-0b")
    sol = solver.solve(board)
    assert amps(sol, 0) == pytest.approx(900)
    assert "carrying a lot" in readings.warnings(board, sol)[0]["text"]


def test_a_part_with_nothing_attached_is_floating():
    sol = solver.solve(build("0:battery:9;1:lamp:9|"))
    assert "1a" in sol.floating and "0a" not in sol.floating


def test_capacitor_charges_in_fixed_steps_and_holds_its_charge():
    board = build("0:battery:9;1:resistor:1000;2:capacitor:1000/0|0a-1a,1b-2a,2b-0b")
    seen = [0.0]
    for _ in range(12):
        solver.step(board)
        seen.append(board.parts[2].uv / 1e6)
    assert seen == sorted(seen) and seen[1] == pytest.approx(9 / 3, abs=0.02)   # backward Euler: a third of the way each step
    assert seen[6] > 8.1 and seen[-1] == pytest.approx(9, abs=0.1)
    board.remove_wire("0a", "1a")
    before = board.parts[2].uv
    solver.step(board)
    assert board.parts[2].uv == before                                           # nowhere to go: it holds
    assert float(solver.solve(board).drop[2]) == pytest.approx(before / 1e6, abs=1e-3)


def test_a_charged_capacitor_lights_a_led_on_its_own():
    board = build("0:capacitor:1000/9000000;1:led:red;2:resistor:1000|0a-1a,1b-2a,2b-0b")
    assert amps(solver.solve(board), 1) > 0.005
    for _ in range(30):
        solver.step(board)
    assert amps(solver.solve(board), 1) < 0.001


# ---- Kirchhoff on thousands of seeded random boards ----
def random_board(rng):
    board = boards.Board()
    count = rng.randint(2, 9)
    for slot in rng.sample(range(parts.SLOTS), count):
        kind = rng.choice(parts.PLACEABLE)
        allowed = parts.values(kind)
        part = board.place(kind, slot, rng.choice(allowed) if allowed else None)
        part.closed = kind in parts.SWITCHES and rng.random() < 0.6
        part.pos = rng.randint(0, 10)
        if kind == "capacitor":
            part.uv = rng.choice((0, 3000000, -2000000))
    ends = ["%d%s" % (p.slot, t) for p in board.sorted_parts() for t in p.terminals()]
    for _ in range(rng.randint(1, 2 * count)):
        board.add_wire(rng.choice(ends), rng.choice(ends))
    return board


def check_kirchhoff(board, sol):
    """Current into every net adds to zero; every branch current fits the node voltages (so loop voltages close by construction)."""
    into = {}
    for br in sol.branch:
        x = next(t for t, n in sol.net.items() if n == br.x)
        y = next(t for t, n in sol.net.items() if n == br.y)
        i = br.g * (sol.volt[x] - sol.volt[y] - br.emf)
        into[br.x] = into.get(br.x, 0) - i
        into[br.y] = into.get(br.y, 0) + i
    assert all(total == 0 for total in into.values()), board.to_text()
    for a, b in board.wires:
        assert sol.volt[a] == sol.volt[b]
    for p in board.of("diode", "led"):
        drop, _r = solver.diode_model(p)
        assert (sol.drop[p.slot] >= drop) if sol.on[p.slot] else (sol.drop[p.slot] <= drop), board.to_text()


def test_kirchhoff_on_two_thousand_random_boards():
    rng = random.Random(1234)
    for _ in range(2000):
        board = random_board(rng)
        check_kirchhoff(board, solver.solve(board))


def test_readouts_do_not_depend_on_the_order_parts_and_wires_were_added():
    rng = random.Random(77)
    for _ in range(150):
        board = random_board(rng)
        other = boards.Board()
        order = list(board.parts)
        rng.shuffle(order)
        for slot in order:
            other.parts[slot] = board.parts[slot].copy()
        other.wires = rng.sample(board.wires, len(board.wires))
        one, two = solver.solve(board), solver.solve(other)
        assert one.current == two.current and one.drop == two.drop


def test_the_same_board_gives_the_same_fractions():
    text = "0:battery:9;1:resistor:470;2:led:green|0a-1a,1b-2a,2b-0b"
    assert solver.solve(build(text)).current == solver.solve(build(text)).current
    assert isinstance(solver.solve(build(text)).current[1], Fraction)
