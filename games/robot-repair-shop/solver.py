"""Robot Repair Shop -- what the probes so far allow, and the fewest probes that always pin a wiring down.

Two tools, both pure:

  possibilities(robot, log)   per bay and port, every (command whose motion it drives, fault) still consistent with the probes, and whether the
                              wiring is now known. Used by the notes and the hints.

  par(n, faults)              the fewest single probes that are enough for EVERY hidden wiring of a bay with n ports and these faults, by an
                              exhaustive minimax. Ports and motions are all alike before they are probed, so a position is just the multiset of
                              what is known about each port, which keeps the search tiny.

A probe log is a list of entries {"c": [command, ...], "r": [[[port, part], ...], ...]}: for each command pressed, the port each bay's signal
went into and the part fitted there ("" for none). What the robot did is recomputed from the robot itself, so a saved log can never lie.
"""

import rules

NONE = "none"


def _fault_kinds(bay):
    return tuple(f for f in rules.FAULTS if f in bay.faults)


def results_of(robot, entry):
    """For one log entry: per command, per bay reached: (bay, port, part, result)."""
    out = []
    for steps in entry["r"]:
        out.append([(k, port, part or None, robot.bays[k].signal(port, part or None)) for k, (port, part) in enumerate(steps)])
    return out


def _allowed(bay, port_obs):
    """Every (command index, fault) one port could be, given the list of (part, result) seen there."""
    kinds = (None,) + _fault_kinds(bay)
    out = []
    for cmd in range(bay.n):
        for fault in kinds:
            trial = rules.Bay(bay.wanted, "0" * bay.n, {fault: 0} if fault else {})
            trial.hidden = (cmd,) * bay.n
            if all(trial.signal(0, part) == result for part, result in port_obs):
                out.append((cmd, fault))
    return out


def _survey_fast(bay, allowed):
    """(how many full assignments fit, per port the set of (command, fault) used by at least one), with no unordered observations: a dynamic
    program over (port, commands used, faults used), so a six-port bay with three faults is instant."""
    kinds = _fault_kinds(bay)
    bit = {f: 1 << i for i, f in enumerate(kinds)}
    every = (1 << len(kinds)) - 1
    memo = {}

    def count(port, cmds, faults):
        if port == bay.n:
            return 1 if faults == every else 0
        key = (port, cmds, faults)
        if key not in memo:
            total = 0
            for cmd, fault in allowed[port]:
                f = bit.get(fault, 0)
                if not cmds & (1 << cmd) and not faults & f:
                    total += count(port + 1, cmds | (1 << cmd), faults | f)
            memo[key] = total
        return memo[key]

    values = [set() for _ in range(bay.n)]
    frontier = {(0, 0)}
    for port in range(bay.n):
        nxt = set()
        for cmds, faults in frontier:
            for cmd, fault in allowed[port]:
                f = bit.get(fault, 0)
                if not cmds & (1 << cmd) and not faults & f and count(port + 1, cmds | (1 << cmd), faults | f):
                    values[port].add((cmd, fault))
                    nxt.add((cmds | (1 << cmd), faults | f))
        frontier = nxt
    return count(0, 0, 0), values


def _survey_grouped(bay, allowed, unordered):
    """The same, also honouring the twin presses (motions seen without knowing which port made which), by walking every assignment."""
    kinds = _fault_kinds(bay)
    hidden = [0] * bay.n
    faults = [None] * bay.n
    values = [set() for _ in range(bay.n)]
    total = 0

    def fits():
        trial = rules.Bay(bay.wanted, hidden, {f: p for p, f in enumerate(faults) if f})
        for ports_parts, seen in unordered:
            got = [trial.signal(port, part) for port, part in ports_parts]
            if sorted(got, key=repr) != sorted(seen, key=repr):
                return False
        return True

    def walk(port, used_cmds, used_faults):
        nonlocal total
        if port == bay.n:
            if len(used_faults) == len(kinds) and fits():
                total += 1
                for p in range(bay.n):
                    values[p].add((hidden[p], faults[p]))
            return
        for cmd, fault in allowed[port]:
            if cmd in used_cmds or (fault and fault in used_faults):
                continue
            hidden[port], faults[port] = cmd, fault
            walk(port + 1, used_cmds | {cmd}, used_faults | ({fault} if fault else set()))

    walk(0, set(), set())
    return total, values


def _observations(robot, log):
    """Per bay: single observations per port, and the unordered groups from twin presses."""
    single = [[[] for _ in range(b.n)] for b in robot.bays]
    unordered = [[] for _ in robot.bays]
    for entry in log:
        rows = results_of(robot, entry)
        if len(rows) == 1:
            for k, port, part, result in rows[0]:
                single[k][port].append((part, result))
            continue
        for k in range(len(robot.bays)):
            hit = [(port, part, result) for row in rows for (bk, port, part, result) in row if bk == k]
            if hit:
                unordered[k].append(([(port, part) for port, part, _r in hit], [r for _p, _x, r in hit]))
    return single, unordered


def knowledge(robot, log):
    """Per bay: {"ports": [{"motions": [commands still possible], "faults": [faults still possible]}], "known": bool, "count": n}."""
    single, unordered = _observations(robot, log)
    out = []
    for k, bay in enumerate(robot.bays):
        allowed = [_allowed(bay, single[k][p]) for p in range(bay.n)]
        count, values = _survey_grouped(bay, allowed, unordered[k]) if unordered[k] else _survey_fast(bay, allowed)
        ports = [{"motions": sorted({c for c, _f in v}), "faults": sorted({f or NONE for _c, f in v})} for v in values]
        out.append({"ports": ports, "known": count == 1, "count": count})
    return out


def identified(robot, log):
    return all(k["known"] for k in knowledge(robot, log))


# ---- the minimax ------------------------------------------------------------------------------------------------------------------------------
# A port record is (seen_motion, frozenset of faults it may still have). "none" stands for a sound port.

def fresh_record(faults):
    return (False, frozenset((NONE,) + tuple(faults)))


def _assignments(records, faults):
    """How many ways the faults can be placed on the ports (distinct ports), given each record's allowed set."""
    count = 0

    def walk(port, left):
        nonlocal count
        if port == len(records):
            count += not left
            return
        allowed = records[port][1]
        if NONE in allowed:
            walk(port + 1, left)
        for f in left:
            if f in allowed:
                walk(port + 1, left - {f})

    walk(0, frozenset(faults))
    return count


def _can_be(records, faults, port, fault):
    trial = list(records)
    trial[port] = (records[port][0], frozenset((fault,)))
    return _assignments(trial, faults) > 0


def _done(records, faults):
    return sum(1 for seen, _a in records if not seen) <= 1 and _assignments(records, faults) == 1


def _observe(record, part, fault):
    """The new record after probing a port (with `part`) whose real fault is `fault`."""
    seen, allowed = record
    if fault == "stuck" and part != "bypass":
        return (seen, allowed & {"stuck"})
    mirrored = (fault == "mirror") != (part == "inverter")
    twice = fault == "twice" and part != "buffer"
    keep = set()
    for f in allowed:
        if f == "stuck" and part != "bypass":
            continue                                           # it moved, so it is not stuck
        if ((f == "mirror") != (part == "inverter")) == mirrored and (f == "twice" and part != "buffer") == twice:
            keep.add(f)
    return (True, frozenset(keep))


def _moves(records, faults):
    """Every useful probe from here as (port record, part, [resulting records lists])."""
    parts = [None] + [rules.PART_FOR[f] for f in faults]
    tried = set()
    for port, record in enumerate(records):
        for part in parts:
            key = (record, part)
            if key in tried:
                continue
            tried.add(key)
            results = []
            for fault in (NONE,) + tuple(faults):
                if fault not in record[1] or not _can_be(records, faults, port, fault):
                    continue
                new = _observe(record, part, fault)
                nxt = list(records)
                nxt[port] = new
                results.append(nxt)
            if any(sorted(n, key=_key) != sorted(records, key=_key) for n in results):
                yield port, part, results


def _key(record):
    return (record[0], tuple(sorted(record[1])))


_memo = {}


def _value(records, faults):
    """The most probes still needed from here when the probes are chosen as well as possible."""
    if _done(records, faults):
        return 0
    key = (faults, tuple(sorted(_key(r) for r in records)))
    if key in _memo:
        return _memo[key]
    _memo[key] = 99                                            # a position already being searched cannot help itself
    best = 99
    for _port, _part, results in _moves(records, faults):
        worst = 0
        for nxt in results:
            worst = max(worst, 1 + _value(nxt, faults))
            if worst >= best:
                break
        best = min(best, worst)
    _memo[key] = best
    return best


def par(n, faults):
    faults = tuple(f for f in rules.FAULTS if f in faults)
    return _value([fresh_record(faults)] * n, faults)


def records_from(bay, log_ports):
    """Port records from a list of (port, part, result) single observations."""
    faults = _fault_kinds(bay)
    records = [fresh_record(faults)] * bay.n
    for port, part, result in log_ports:
        allowed = {f or NONE for _c, f in _allowed(bay, [(part, result)])}
        seen, old = records[port]
        records[port] = (seen or result is not None, old & allowed)
    return records, faults


def best_probe(bay, log_ports):
    """(port, part or None) of the probe that keeps the worst case smallest from what the single probes so far show; None when done."""
    records, faults = records_from(bay, log_ports)
    if _done(records, faults):
        return None
    best, choice = 99, None
    for port, part, results in _moves(records, faults):
        worst = max(1 + _value(nxt, faults) for nxt in results)
        if worst < best:
            best, choice = worst, (port, part)
    return choice
