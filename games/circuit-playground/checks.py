"""Circuit Playground -- the job checks. A check is a small tuple; `run` says whether a board passes it. Pure functions of the board:
time checks start from empty capacitors on a copy, so what is stored right now does not matter to them."""

import readings
import solver
import topology

GLOW_WORDS = ("off", "lit", "dim or better", "glowing or better", "bright")


def _plural(kind, n):
    names = {"led": "LED", "pot": "potentiometer", "button": "push button", "buzzer": "buzzer-lamp", "battery": "battery"}
    name = names.get(kind, kind)
    if n == 1:
        return "a " + name if name[0] not in "aeiouAEIOU" else "an " + name
    number = {2: "two", 3: "three", 4: "four"}.get(n, str(n))
    return "%s %s" % (number, "batteries" if kind == "battery" else name + ("es" if kind == "switch" else "s"))


def label(check):
    k = check[0]
    if k == "count":
        return "Use %s" % _plural(check[1], check[2])
    if k == "value":
        return "Use the %s" % check[3]
    if k == "lit":
        words = "%s %s" % (_plural(check[1], check[2]), GLOW_WORDS[check[3]])
        return words[0].upper() + words[1:]
    if k in ("series", "parallel", "label"):
        return check[-1]
    if k == "calm":
        return "Nothing overloaded or shorted"
    return check[-1]


def _from_empty(board, close_all=False):
    copy = board.copy()
    for p in copy.of("capacitor"):
        p.uv = 0
    if close_all:
        for p in topology.switches(copy):
            p.closed = True
    return copy


def _any_lit(board, kind):
    return topology.lit_count(board, solver.solve(board), kind) > 0


def charge_steps(board, limit=40):
    """Steps from empty until a capacitor is at 90% of where it is going (None: never, or nowhere to go)."""
    copy = _from_empty(board)
    caps = copy.of("capacitor")
    if not caps:
        return None
    goal = solver.steady(copy)
    wanted = [(p, float(goal.drop[p.slot])) for p in caps]
    wanted = [(p, g) for p, g in wanted if abs(g) >= 1]
    if not wanted:
        return None
    for n in range(1, limit + 1):
        solver.step(copy)
        if all(p.uv / 1e6 / g >= 0.9 for p, g in wanted):
            return n
    return None


def at_step(board, steps, kind):
    copy = _from_empty(board)
    for _ in range(steps):
        solver.step(copy)
    return _any_lit(copy, kind)


def after_open(board, steps, kind):
    """Close every switch, let the capacitors fill, open every switch, take `steps` Steps: is something of this kind still lit?"""
    if not topology.switches(board):
        return None
    copy = _from_empty(board, close_all=True)
    for _ in range(20):
        solver.step(copy)
    for p in topology.switches(copy):
        p.closed = False
    for _ in range(steps):
        solver.step(copy)
    return _any_lit(copy, kind)


def _truth_any_order(board, kind, want):
    """The wanted table under some ordering of the switches."""
    have = topology.truth(board, kind)
    n = len(topology.switches(board))
    if have is None or len(have) != len(want):
        return False
    orders = [()]
    for _ in range(n):
        orders = [o + (i,) for o in orders for i in range(n) if i not in o]
    for order in orders:
        turned = []
        for r in range(1 << n):
            bits = [r >> (n - 1 - i) & 1 for i in range(n)]
            swapped = sum(bits[order[i]] << (n - 1 - i) for i in range(n))
            turned.append(have[swapped])
        if "".join(turned) == want:
            return True
    return False


def run(check, board, sol):
    k = check[0]
    if k == "count":
        return len(board.of(check[1])) >= check[2]
    if k == "value":
        return any(p.value == check[2] for p in board.of(check[1]))
    if k == "lit":
        return sum(1 for p in board.of(check[1]) if check[3] <= readings.level(p, sol) <= 4) >= check[2]
    if k == "level":
        return any(check[2] <= readings.level(p, sol) <= check[3] for p in board.of(check[1]))
    if k == "calm":
        return not readings.warnings(board, sol)
    if k == "series":
        return topology.in_series(board, sol, list(check[1]))
    if k == "parallel":
        return topology.parallel_group(board, sol, check[1]) >= check[2]
    if k == "across":
        return any(abs(abs(float(sol.drop[p.slot])) - check[2]) <= check[3] for p in board.of(check[1]))
    if k == "amps":
        return any(abs(abs(float(sol.current[p.slot])) * 1000 - check[2]) <= check[3] for p in board.of(check[1]))
    if k == "truth":
        return _truth_any_order(board, check[1], check[2])
    if k == "lit_count":
        if len(topology.switches(board)) != 2 or not board.of(check[1]):
            return False
        counts = tuple(topology.lit_count(c, solver.solve(c), check[1]) for _r, c in topology.rows(board))
        return counts == check[2]
    if k == "brighter":
        if len(topology.switches(board)) != 1:
            return False
        amps = []
        for _r, copy in topology.rows(board):
            s = solver.solve(copy)
            if not topology.lit_count(copy, s, "lamp") or readings.warnings(copy, s):
                return False
            amps.append(max(abs(float(s.current[p.slot])) for p in copy.of("lamp")))
        return amps[1] > amps[0] * 1.15
    if k == "calm_all":
        return all(not readings.warnings(c, solver.solve(c)) for _r, c in topology.rows(board)) if len(topology.switches(board)) <= 4 else False
    if k == "bridge":
        return topology.balanced_bridge(board, sol)
    if k == "dimmer":
        return topology.dimmer(board, sol)
    if k == "both_supply":
        return topology.both_supply(board, sol)
    if k == "charge_steps":
        n = charge_steps(board)
        return n is not None and check[1] <= n <= check[2]
    if k == "at_step":
        return bool(board.of(check[2])) and at_step(board, check[1], check[2]) is check[3]
    if k == "after_open":
        return bool(board.of("capacitor")) and after_open(board, check[1], check[2]) is check[3]
    raise ValueError("unknown check " + k)
