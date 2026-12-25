"""Space Museum -- what a brief asks, as checks over the objects in a room. Pure functions: the same layout always gives the same answer.

A clause is a tuple; `placed` is a list of (kind, object) for the filled slots, in slot order. Kinds: p plinth, w wall, c case, s shelf.
    ("count", n, {attr: value}, kind)   at least n objects matching the filter (kind None = anywhere in the room)
    ("distinct", attr, n, kind)         at least n different values of attr
    ("same", attr, n, kind)             n objects sharing one value of attr
    ("only", kind, attr, values)        nothing in these slots has another value
    ("fill", kind, n)                   at least n slots of that kind hold something
    ("rising", kind, n)                 at least n filled, and sizes never get smaller from left to right
    ("match", kind, attr)               at least 2 filled, all with the same value of attr
`evaluate` returns (met, have, need)."""

from catalogue import SIZES

WHERE = {None: "in the room", "p": "on plinths", "w": "on the wall", "c": "in the case", "s": "on the shelf"}
PLACE = {None: "the room", "p": "on the plinths", "w": "on the wall", "c": "in the case", "s": "on the shelf"}
ATTR_WORD = {"theme": "themes", "source": "sources", "size": "sizes", "era": "eras"}


def _in(placed, kind):
    return [o for k, o in placed if kind is None or k == kind]


def _matches(obj, flt):
    return all(obj[a] in v if isinstance(v, (tuple, list)) else obj[a] == v for a, v in flt.items())


def evaluate(clause, placed):
    op = clause[0]
    if op == "count":
        _, need, flt, kind = clause
        have = sum(1 for o in _in(placed, kind) if _matches(o, flt))
    elif op == "distinct":
        _, attr, need, kind = clause
        have = len({o[attr] for o in _in(placed, kind)})
    elif op == "same":
        _, attr, need, kind = clause
        counts = {}
        for o in _in(placed, kind):
            counts[o[attr]] = counts.get(o[attr], 0) + 1
        have = max(counts.values(), default=0)
    elif op == "only":
        _, kind, attr, values = clause
        bad = sum(1 for o in _in(placed, kind) if o[attr] not in values)
        return bad == 0, int(bad == 0), 1
    elif op == "fill":
        _, kind, need = clause
        have = len(_in(placed, kind))
    elif op == "rising":
        _, kind, need = clause
        sizes = [SIZES.index(o["size"]) for o in _in(placed, kind)]
        ordered = all(a <= b for a, b in zip(sizes, sizes[1:]))
        have = len(sizes) if ordered else 0
    else:
        _, kind, attr = clause
        values = [o[attr] for o in _in(placed, kind)]
        need = 2
        have = len(values) if len(set(values)) <= 1 else 0
    return have >= need, min(have, need), need


def _words(flt):
    parts = []
    for attr in ("era", "size", "theme"):
        value = flt.get(attr)
        if value:
            parts.append(" or ".join(value) if isinstance(value, (tuple, list)) else value)
    return " ".join(parts)


def describe(clause):
    op = clause[0]
    if op == "count":
        _, need, flt, kind = clause
        return "At least %d %s object%s %s" % (need, _words(flt), "" if need == 1 else "s", WHERE[kind])
    if op == "distinct":
        _, attr, need, kind = clause
        return "At least %d different %s %s" % (need, ATTR_WORD[attr], WHERE[kind])
    if op == "same":
        _, attr, need, kind = clause
        return "%d objects sharing one %s %s" % (need, attr, PLACE[kind] if kind else "in the room")
    if op == "only":
        _, kind, attr, values = clause
        return "Everything %s is %s" % (PLACE[kind] if kind else "in the room", " or ".join(values))
    if op == "fill":
        _, kind, need = clause
        return "At least %d object%s %s" % (need, "" if need == 1 else "s", WHERE[kind])
    if op == "rising":
        _, kind, need = clause
        return "%d or more %s, sizes never getting smaller left to right" % (need, WHERE[kind])
    _, kind, attr = clause
    return "2 or more %s, all of one %s" % (WHERE[kind], attr)


def check(clauses, placed):
    """Every clause as {"text", "met", "have", "need"}."""
    out = []
    for clause in clauses:
        met, have, need = evaluate(clause, placed)
        out.append({"text": describe(clause), "met": met, "have": have, "need": need})
    return out


def met(clauses, placed):
    return bool(placed) and all(evaluate(c, placed)[0] for c in clauses)


def attributes(clauses):
    """Which attributes the clauses look at (the solver only needs to tell objects apart by these)."""
    used = set()
    for c in clauses:
        if c[0] == "count":
            used.update(c[2])
        elif c[0] in ("distinct", "same"):
            used.add(c[1])
        elif c[0] in ("only", "match"):
            used.add(c[2])
        elif c[0] == "rising":
            used.add("size")
    return used
