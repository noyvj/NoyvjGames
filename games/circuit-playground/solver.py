"""Circuit Playground -- the circuit solver: nodal analysis with exact fractions.

Terminals joined by wires are one net (all Ground pins are one net too). Every conducting part is a branch with a conductance and
perhaps a source; batteries, closed switches and meters have a tiny resistance, so there is never a contradictory circuit: a short
is simply a very large current. Diodes and LEDs are off (a billion ohms of leakage) or on (a fixed drop and a small resistance);
the on/off states are found by flipping the first wrong one, which always settles for this kind of network. A capacitor holds its
stored voltage; `step` moves it forward by one fixed Step of circuit time (backward Euler). Nothing here reads a clock."""

from fractions import Fraction

import parts

R_BATTERY = Fraction(1, 100)
R_CONTACT = Fraction(1, 1000)              # a closed switch, button or ammeter
R_CAP = Fraction(1, 2)                     # the little resistance of a charged capacitor
R_DIODE = Fraction(1)
R_LED = Fraction(10)
G_LEAK = Fraction(1, 1000000000)           # an "off" diode
DIODE_DROP = Fraction(7, 10)
STEP_SECONDS = Fraction(1, 2)
MICRO = 1000000


class Branch:
    """Current `i` from net x to net y through the part is g * (V(x) - V(y) - emf)."""

    def __init__(self, slot, tag, x, y, g, emf=0):
        self.slot, self.tag, self.x, self.y, self.g, self.emf = slot, tag, x, y, Fraction(g), Fraction(emf)


def _find(roots, x):
    while roots[x] != x:
        roots[x] = roots[roots[x]]
        x = roots[x]
    return x


def _union(roots, a, b):
    roots[_find(roots, a)] = _find(roots, b)


def nets(board):
    """terminal name -> net number, and the ground net (or None)."""
    names = ["%d%s" % (p.slot, t) for p in board.sorted_parts() for t in p.terminals()]
    roots = {n: n for n in names}
    for a, b in board.wires:
        _union(roots, a, b)
    grounds = ["%da" % p.slot for p in board.of("ground")]
    for g in grounds[1:]:
        _union(roots, grounds[0], g)
    numbers, of = {}, {}
    for n in names:
        r = _find(roots, n)
        of[n] = numbers.setdefault(r, len(numbers))
    return of, (of[grounds[0]] if grounds else None)


def resistance(part):
    if part.kind == "resistor":
        return Fraction(part.value)
    if part.kind == "lamp":
        return Fraction(part.value * 1000, 30)
    if part.kind == "buzzer":
        return Fraction(300)
    return None


def diode_model(part):
    """(forward drop, series resistance) of a diode or an LED."""
    if part.kind == "diode":
        return DIODE_DROP, R_DIODE
    return Fraction(parts.LED_DROP[part.value]), R_LED


def _branches(board, of, on, caps):
    """`caps` is "hold" (stored voltage), "open" (steady state) or "step" (one backward-Euler Step)."""
    out = []
    for p in board.sorted_parts():
        if p.kind in ("ground", "voltmeter"):
            continue
        a = of["%da" % p.slot]
        if p.kind == "pot":
            w, b = of["%dw" % p.slot], of["%db" % p.slot]
            total = Fraction(p.value)
            out.append(Branch(p.slot, "aw", a, w, 1 / (total * p.pos / 10 + R_CONTACT)))
            out.append(Branch(p.slot, "wb", w, b, 1 / (total * (10 - p.pos) / 10 + R_CONTACT)))
            continue
        b = of["%db" % p.slot]
        if p.kind == "battery":
            out.append(Branch(p.slot, "", a, b, 1 / R_BATTERY, Fraction(p.value)))
        elif p.kind in parts.SWITCHES:
            if p.closed:
                out.append(Branch(p.slot, "", a, b, 1 / R_CONTACT))
        elif p.kind == "ammeter":
            out.append(Branch(p.slot, "", a, b, 1 / R_CONTACT))
        elif p.kind in ("diode", "led"):
            drop, r = diode_model(p)
            if on.get(p.slot):
                out.append(Branch(p.slot, "", a, b, 1 / r, drop))
            else:
                out.append(Branch(p.slot, "", a, b, G_LEAK))
        elif p.kind == "capacitor":
            held = Fraction(p.uv, MICRO)
            if caps == "hold":
                out.append(Branch(p.slot, "", a, b, 1 / R_CAP, held))
            elif caps == "step":
                out.append(Branch(p.slot, "", a, b, Fraction(p.value, MICRO) / STEP_SECONDS, held))
        else:
            out.append(Branch(p.slot, "", a, b, 1 / resistance(p)))
    return out


def _gauss(matrix, rhs):
    """Solve a symmetric positive definite system (the reference rows are already removed)."""
    n = len(rhs)
    for col in range(n):
        pivot = matrix[col][col]
        row = matrix[col]
        for r in range(col + 1, n):
            f = matrix[r][col]
            if f:
                f = f / pivot
                target = matrix[r]
                for c in range(col, n):
                    if row[c]:
                        target[c] -= f * row[c]
                rhs[r] -= f * rhs[col]
    out = [Fraction(0)] * n
    for r in range(n - 1, -1, -1):
        total = rhs[r]
        for c in range(r + 1, n):
            if matrix[r][c]:
                total -= matrix[r][c] * out[c]
        out[r] = total / matrix[r][r]
    return out


def _components(count, branches):
    roots = list(range(count))
    for br in branches:
        _union(roots, br.x, br.y)
    return [_find(roots, i) for i in range(count)]


def _voltages(board, of, ground, count, branches):
    comp = _components(count, branches)
    refs = {}
    if ground is not None:
        refs[comp[ground]] = ground
    for p in board.of("battery"):
        refs.setdefault(comp[of["%db" % p.slot]], of["%db" % p.slot])
    for i in range(count):
        refs.setdefault(comp[i], i)
    unknown = [i for i in range(count) if refs[comp[i]] != i]
    index = {net: k for k, net in enumerate(unknown)}
    matrix = [[Fraction(0)] * len(unknown) for _ in unknown]
    rhs = [Fraction(0)] * len(unknown)
    for br in branches:
        if br.x == br.y:
            continue
        for net, other, sign in ((br.x, br.y, 1), (br.y, br.x, -1)):
            k = index.get(net)
            if k is None:
                continue
            matrix[k][k] += br.g
            if other in index:
                matrix[k][index[other]] -= br.g
            rhs[k] += sign * br.g * br.emf
    solved = _gauss(matrix, rhs)
    volts = [Fraction(0)] * count
    for net, k in index.items():
        volts[net] = solved[k]
    powered = {comp[of["%da" % p.slot]] for p in board.of("battery")}
    powered |= {comp[of["%da" % p.slot]] for p in board.of("capacitor") if p.uv}
    if ground is not None:
        powered.add(comp[ground])
    return volts, [comp[i] in powered for i in range(count)]


class Solution:
    """`volt[terminal]`, `floating` (terminals on a piece with no source), `current[slot]` (from end a to end b through the part;
    for a battery the current it pushes out of its plus end), `drop[slot]` = V(a) - V(b), `on[slot]` for diodes and LEDs."""

    def __init__(self):
        self.volt, self.floating, self.current, self.drop, self.on, self.branch = {}, set(), {}, {}, {}, []
        self.net, self.ground = {}, None

    def v(self, slot, t="a"):
        return self.volt["%d%s" % (slot, t)]


def _wrong(board, of, volts, on):
    """The diodes whose state does not fit the voltages."""
    out = []
    for p in board.of("diode", "led"):
        drop, _r = diode_model(p)
        across = volts[of["%da" % p.slot]] - volts[of["%db" % p.slot]]
        if (on.get(p.slot) and across < drop) or (not on.get(p.slot) and across > drop):
            out.append(p.slot)
    return out


def solve(board, caps="hold"):
    of, ground = nets(board)
    count = max(of.values()) + 1 if of else 0
    diodes = [p.slot for p in board.of("diode", "led")]

    def attempt(on):
        branches = _branches(board, of, on, caps)
        volts, powered = _voltages(board, of, ground, count, branches)
        return branches, volts, powered

    on = {s: False for s in diodes}
    result = attempt(on)
    for _i in range(200):
        wrong = _wrong(board, of, result[1], on)
        if not wrong:
            break
        on[wrong[0]] = not on[wrong[0]]
        result = attempt(on)
    else:                                       # never met in testing; try every combination rather than give a wrong answer
        for bits in range(1 << min(len(diodes), 14)):
            on = {s: bool(bits >> k & 1) for k, s in enumerate(diodes)}
            result = attempt(on)
            if not _wrong(board, of, result[1], on):
                break
    branches, volts, powered = result
    sol = Solution()
    sol.net, sol.ground, sol.on, sol.branch = of, ground, on, branches
    for name, net in of.items():
        sol.volt[name] = volts[net]
        if not powered[net]:
            sol.floating.add(name)
    for p in board.sorted_parts():
        if p.kind == "ground":
            continue
        sol.drop[p.slot] = sol.volt["%da" % p.slot] - sol.volt["%db" % p.slot]
        sol.current[p.slot] = Fraction(0)
    for br in branches:
        i = br.g * (volts[br.x] - volts[br.y] - br.emf)
        part = board.parts[br.slot]
        if part.kind == "battery":
            i = -i
        if br.tag != "wb":                      # a pot reports its end-1 current
            sol.current[br.slot] = i
    return sol


def step(board):
    """Move every capacitor forward by one Step. Returns True when any stored voltage changed."""
    caps = board.of("capacitor")
    if not caps:
        return False
    sol = solve(board, "step")
    changed = False
    for p in caps:
        new = int(round(float(sol.drop[p.slot]) * MICRO))
        changed = changed or new != p.uv
        p.uv = new
    return changed


def steady(board):
    """The voltages the capacitors are heading for: the circuit with every capacitor left open."""
    return solve(board, "open")
