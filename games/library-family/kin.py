"""Kinship with no DOM. A tree is a list of places, parents before children and elder children first: [born to, married to].
[null, null] is the founder; [null, p] married the person in place p; [p, null] is a child of the couple whose family member is in place p.
A record is [kind, name, name or number]; names are indexes into a level's "names". Nobody's gender matters anywhere."""

TWO_NAMES = ("married", "child", "older", "sibling", "grandchild", "cousin", "pibling")
ONE_NAME = ("founder", "married_in", "childless", "children")


def parents(tree, place):
    born, married = tree[place]
    if married is not None or born is None:
        return set()
    return {born} | {i for i, (_, m) in enumerate(tree) if m == born}


def siblings(tree, a, b):
    return a != b and tree[a][0] is not None and tree[a][0] == tree[b][0]


def family_member(tree, place):
    """The person of a couple who was born to the family."""
    married = tree[place][1]
    return place if married is None else married


def child_count(tree, place):
    head = family_member(tree, place)
    return sum(1 for born, _ in tree if born == head)


def relation(tree, kind, a, b=None):
    """Is the record true of the people in places a and b? (b is a number for "children".)"""
    if kind == "founder":
        return a == 0
    if kind == "married_in":
        return tree[a][1] is not None
    if kind == "childless":
        return child_count(tree, a) == 0
    if kind == "children":
        return child_count(tree, a) == b
    if kind == "married":
        return tree[a][1] == b or tree[b][1] == a
    if kind == "child":
        return b in parents(tree, a)
    if kind == "sibling":
        return siblings(tree, a, b)
    if kind == "older":
        return siblings(tree, a, b) and a < b
    if kind == "grandchild":
        return any(b in parents(tree, p) for p in parents(tree, a))
    born = tree[b][0]                                   # cousin and pibling both look at b's family parent
    if born is None:
        return False
    if kind == "pibling":
        return siblings(tree, a, born)
    other = tree[a][0]
    return other is not None and siblings(tree, other, born)


def named(record):
    return [record[1]] if record[0] in ONE_NAME else [record[1], record[2]]


def holds(tree, record, where):
    """True or False once every person named has a place (where: name -> place), else None."""
    people = named(record)
    if any(p not in where for p in people):
        return None
    kind = record[0]
    if kind in TWO_NAMES:
        return relation(tree, kind, where[record[1]], where[record[2]])
    return relation(tree, kind, where[record[1]], record[2] if kind == "children" else None)


def solutions(tree, records, limit=2):
    """Every way of putting the names in the places that agrees with all the records, at most `limit`."""
    count = len(tree)
    order = sorted(range(count), key=lambda n: -sum((3 if r[0] in ONE_NAME else 1) for r in records if n in named(r)))
    checks, placed = [], set()
    for name in order:
        placed.add(name)
        checks.append([r for r in records if name in named(r) and set(named(r)) <= placed])
    out, where, used = [], {}, set()

    def place(depth):
        if len(out) >= limit:
            return
        if depth == count:
            slots = [None] * count
            for name, p in where.items():
                slots[p] = name
            out.append(slots)
            return
        name = order[depth]
        for p in range(count):
            if p in used:
                continue
            where[name] = p
            if all(holds(tree, r, where) for r in checks[depth]):
                used.add(p)
                place(depth + 1)
                used.remove(p)
            del where[name]

    place(0)
    return out


ORDINALS = ("eldest", "second", "third", "fourth")


def role(tree, place):
    """A place in words, without any names."""
    born, married = tree[place]
    if born is None and married is None:
        return "founder"
    if married is not None:
        return "married the " + role(tree, married)
    eldest = [i for i, (p, _) in enumerate(tree) if p == born]
    word = ORDINALS[eldest.index(place)] + " child" if len(eldest) > 1 else "only child"
    return word if born == 0 else word + " of the " + role(tree, born)


def words(record, names):
    kind, a = record[0], names[record[1]]
    b = names[record[2]] if kind in TWO_NAMES else None
    if kind == "founder":
        return "%s built the first house of this line." % a
    if kind == "married_in":
        return "%s came into the family by marriage." % a
    if kind == "childless":
        return "%s had no children." % a
    if kind == "children":
        return "%s had %s." % (a, "one child" if record[2] == 1 else "%s children" % ("", "", "two", "three", "four")[record[2]])
    return {"married": "%s and %s were married.", "child": "%s is a child of %s.", "older": "%s is an older sibling of %s.",
            "sibling": "%s and %s are siblings.", "grandchild": "%s is a grandchild of %s.", "cousin": "%s and %s are cousins.",
            "pibling": "%s is a sibling of one of %s's parents."}[kind] % (a, b)
