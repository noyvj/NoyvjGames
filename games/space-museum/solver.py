"""Space Museum -- finds a layout that meets a brief (used by the suggestion ladder and by the proof in tools/brief_solver.py).

A depth-first search over the room's slots. Objects that the clauses cannot tell apart are one group, so the search stays small however big the
collection is. Deterministic: the same collection gives the same answer."""

import briefs

LIMIT = 30000


def _score(clauses, placed):
    total = 0.0
    for c in clauses:
        ok, have, need = briefs.evaluate(c, placed)
        total += 1.0 if ok else have / need
    return total


def _hopeless(clauses, placed, left):
    """True if no way of filling the slots that are left can meet every clause."""
    for c in clauses:
        ok, have, need = briefs.evaluate(c, placed)
        op = c[0]
        if op == "only":
            if not ok:
                return True
            continue
        if op in ("rising", "match"):
            kind = c[1]
            here = [o for k, o in placed if k == kind]
            if here and have == 0:
                return True
        if op == "fill":
            kind = c[1]
        elif op == "rising":
            kind = c[1]
        elif op == "match":
            kind = c[1]
        else:
            kind = c[3]
        room = len(left) if kind is None else sum(1 for k in left if k == kind)
        if not ok and have + room < need:
            return True
    return False


def solve(slots, clauses, objects, limit=LIMIT):
    """`slots`: kinds in order ("ppw"); `objects`: dicts, preferred ones first. Returns a list of object ids (None = empty), or None."""
    attrs = sorted(briefs.attributes(clauses))
    groups = {}
    for obj in objects:
        groups.setdefault(tuple(obj[a] for a in attrs), []).append(obj)
    used = dict.fromkeys(groups, 0)
    chosen = []
    placed = []
    budget = [limit]

    def search(at):
        if briefs.met(clauses, placed):
            return True
        if at >= len(slots) or budget[0] <= 0:
            return False
        kind = slots[at]
        options = []
        for order, (sig, group) in enumerate(groups.items()):
            if used[sig] < len(group):
                obj = group[used[sig]]
                options.append((-_score(clauses, placed + [(kind, obj)]), order, sig, obj))
        options.sort(key=lambda o: (o[0], o[1]))
        for _gain, _order, sig, obj in options + [(0, 0, None, None)]:
            budget[0] -= 1
            if budget[0] <= 0:
                return False
            chosen.append(obj["id"] if obj else None)
            if obj:
                used[sig] += 1
                placed.append((kind, obj))
            if not _hopeless(clauses, placed, slots[at + 1:]) and search(at + 1):
                return True
            chosen.pop()
            if obj:
                used[sig] -= 1
                placed.pop()
        return False

    if not search(0):
        return None
    answer = chosen + [None] * (len(slots) - len(chosen))
    by_id = {o["id"]: o for o in objects}
    for at in reversed(range(len(slots))):          # take out anything the brief does not need
        if answer[at] is None:
            continue
        trial = answer[:at] + [None] + answer[at + 1:]
        if briefs.met(clauses, [(k, by_id[i]) for k, i in zip(slots, trial) if i]):
            answer = trial
    return answer
