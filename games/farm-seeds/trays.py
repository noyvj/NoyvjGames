"""Seed Trays: which packet goes in which bed. The clue kinds and a small solver that counts every way. No DOM, no luck.

Beds are listed row by row across `cols` columns; each has a "light", "soil" and "season". A packet has a "name" and "wants" (some of those three).
A clue is {"t": kind, "a": packet, "b": packet or absent}."""

KINDS = ("beside", "apart", "left", "row", "end")


def place(level, bed):
    return divmod(bed, level["cols"])


def fits(level, seed, bed):
    """True when the bed gives the packet everything it wants."""
    return all(level["beds"][bed][key] == value for key, value in level["seeds"][seed]["wants"].items())


def holds(level, clue, at):
    """True or False for a clue, or None while a packet it speaks of is still in the tray. `at` is a bed (or None) per packet."""
    a = at[clue["a"]]
    if a is None:
        return None
    (ra, ca) = place(level, a)
    if clue["t"] == "end":
        return ca in (0, level["cols"] - 1)
    b = at[clue["b"]]
    if b is None:
        return None
    (rb, cb) = place(level, b)
    near = abs(ra - rb) + abs(ca - cb) == 1
    return {"beside": near, "apart": not near, "left": ca < cb, "row": ra == rb}[clue["t"]]


def words(level, clue):
    a = level["seeds"][clue["a"]]["name"]
    if clue["t"] == "end":
        return "%s goes in an end bed (the left or right edge)." % a
    b = level["seeds"][clue["b"]]["name"]
    return {"beside": "%s and %s are side by side.", "apart": "%s and %s are not side by side.",
            "left": "%s is in a column left of %s.", "row": "%s and %s share a row."}[clue["t"]] % (a, b)


def solutions(level, limit=2):
    """Up to `limit` full placements (a bed per packet) that meet every want and clue."""
    n = len(level["seeds"])
    options = [[bed for bed in range(len(level["beds"])) if fits(level, s, bed)] for s in range(n)]
    order = sorted(range(n), key=lambda s: len(options[s]))
    at, out = [None] * n, []

    def walk(k):
        if len(out) >= limit:
            return
        if k == n:
            out.append(list(at))
            return
        seed = order[k]
        for bed in options[seed]:
            if bed in at:
                continue
            at[seed] = bed
            if all(holds(level, clue, at) is not False for clue in level["clues"]):
                walk(k + 1)
            at[seed] = None

    walk(0)
    return out
