"""Circuit Playground -- twenty named circuits the bench recognises whenever one is on the board, job or no job."""

import checks
import readings
import solver
import topology


def _loads(board, sol):
    return [p for p in board.of(*topology.LOADS) if topology.flows(sol, p)]


def _closed_loop(b, s):
    return any(float(s.current[p.slot]) >= 0.001 for p in b.of("battery")) and bool(_loads(b, s))


def _open(b, s):
    if _loads(b, s) or not b.of("battery") or not any(not p.closed for p in topology.switches(b)):
        return False
    copy = b.copy()
    for p in topology.switches(copy):
        p.closed = True
    return _closed_loop(copy, solver.solve(copy))


def _short(b, s):
    return any(float(s.current[p.slot]) > readings.SHORT_AMPS for p in b.of("battery")) and not b.of("capacitor")


def _divider(b, s):
    of = topology.merged(b)
    for group in topology.series_groups(b):
        rs = [p for p in group if p.kind == "resistor" and topology.flows(s, p, 0.0001)]
        if len(rs) < 2:
            continue
        for meter in b.of("voltmeter"):
            across = set(topology.ends(b, of, meter))
            if any(across == set(topology.ends(b, of, r)) for r in rs):
                return True
    return False


def _pull(b, s, high_side):
    """A resistor from a point to one rail and a switch from the same point to the other rail."""
    of = s.net
    for battery in b.of("battery"):
        plus, minus = of["%da" % battery.slot], of["%db" % battery.slot]
        rail, other = (plus, minus) if high_side else (minus, plus)
        for r in b.of("resistor"):
            ends = set(topology.ends(b, of, r))
            mids = ends - {rail}
            if rail not in ends or len(mids) != 1 or other in mids:
                continue
            mid = mids.pop()
            if any(set(topology.ends(b, of, w)) == {other, mid} for w in topology.switches(b)):
                return True
    return False


def _chain(b, s, n):
    return any(len([p for p in g if p.kind in topology.LOADS and topology.flows(s, p)]) >= n for g in topology.series_groups(b))


def _gate(b, table):
    return len(topology.switches(b)) == 2 and any(topology.truth(b, kind) == table for kind in topology.GLOWERS)


def _rc(b, s):
    if not b.of("resistor"):
        return False
    goal = solver.steady(b)
    for p in b.of("capacitor"):
        target = float(goal.drop[p.slot])
        if abs(target) >= 1 and 0.1 <= p.uv / 1e6 / target <= 0.9:
            return True
    return False


def _stored(b, s):
    quiet = all(abs(float(s.current[p.slot])) < 0.0001 for p in b.of("battery"))
    return (quiet and any(abs(p.uv) > 1000000 for p in b.of("capacitor"))
            and any(topology.lit(s, p) for p in b.of(*topology.GLOWERS)))


def _blocked(b, s):
    return any(not s.on[p.slot] and float(s.drop[p.slot]) < -1 for p in b.of("diode", "led"))


def _led_resistor(b, s):
    for group in topology.series_groups(b):
        if any(p.kind == "led" and topology.lit(s, p) for p in group) and any(p.kind == "resistor" for p in group):
            return True
    return False


def _battery_series(b, s):
    for group in topology.series_groups(b):
        cells = [p for p in group if p.kind == "battery"]
        if len(cells) >= 2:
            most = max(float(p.value) for p in cells)
            if any(abs(float(s.drop[p.slot])) > most + 0.5 for p in b.of("lamp", "resistor", "buzzer", "voltmeter")):
                return True
    return False


# id, name, clue (shown before it is found), what it is (shown after), test
ALL = (
    ("loop", "Closed loop", "Light something.", "Current goes out of the battery, through something and back.", _closed_loop),
    ("open", "Open circuit", "A switch in the way.", "A gap in the loop: nothing flows until it is closed.", _open),
    ("short", "Short circuit", "One wire, two ends of a battery. It is safe here.", "A path with almost no resistance takes a very large current.", _short),
    ("series", "Series", "One thing after another.", "Parts in one path share the same current.", lambda b, s: _chain(b, s, 2)),
    ("parallel", "Parallel", "Two paths side by side.", "Parts across the same two points share the same voltage.", lambda b, s: bool(topology.parallel_pairs(b, s))),
    ("divider", "Voltage divider", "Two resistors and a meter.", "Two resistors in series split the voltage in proportion.", _divider),
    ("pulldown", "Pull-down resistor", "A resistor that holds a point low until a switch says otherwise.", "The point reads 0 V until the switch lifts it.", lambda b, s: _pull(b, s, False)),
    ("pullup", "Pull-up resistor", "The same trick the other way up.", "The point reads high until the switch drops it.", lambda b, s: _pull(b, s, True)),
    ("and", "AND from two switches", "Light something only when both switches agree.", "Both switches must be closed.", lambda b, s: _gate(b, "0001")),
    ("or", "OR from two switches", "Light something with either switch.", "Either switch will do.", lambda b, s: _gate(b, "0111")),
    ("rc", "RC delay", "A resistor, a capacitor and a few Steps.", "A capacitor filling through a resistor takes its time.", _rc),
    ("stored", "Stored charge", "Glow with the battery out of it.", "A charged capacitor can light something on its own.", _stored),
    ("blocked", "One-way street", "Point a diode the wrong way.", "A diode or LED facing backwards lets nothing through.", _blocked),
    ("led", "LED with a resistor", "Light an LED politely.", "The resistor sets how much current the LED takes.", _led_resistor),
    ("cells-series", "Stacked batteries", "Batteries nose to tail.", "Batteries in series add their voltages.", _battery_series),
    ("cells-parallel", "Twin batteries", "Batteries shoulder to shoulder.", "Batteries in parallel share the work.", topology.both_supply),
    ("bridge", "Wheatstone bridge", "Two dividers and a meter between them.", "Equal ratios leave nothing across the meter.", topology.balanced_bridge),
    ("three", "Three in a row", "A longer chain.", "Three parts in one path, one current.", lambda b, s: _chain(b, s, 3)),
    ("dimmer", "Dimmer", "A dial and something that glows.", "A variable resistance turns a light down.", topology.dimmer),
    ("measured", "Measured", "Put a meter in the loop.", "An ammeter in the path tells you the current.", lambda b, s: any(topology.flows(s, p) for p in b.of("ammeter"))),
)
IDS = tuple(d[0] for d in ALL)


def find(board, sol, already=()):
    """The ids of discoveries on this board that are not in `already`."""
    if not board.wires:
        return set()
    return {d[0] for d in ALL if d[0] not in already and d[4](board, sol)}
