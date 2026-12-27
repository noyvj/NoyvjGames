"""The garden's squares, the remembering clues and the search for every way to set the stones and plants. No DOM.

A garden has `rows` x `cols` squares numbered row by row (row 0 is the top, by the north wall), `features` ({square as text: "pond" | "bench" |
"gate" | "stump"}), `items` ({"name": "Oren's stone", "kind": "stone" or "plant"}) and `clues`. `at` is a list with one square (or None) per item."""


def spot(garden, square):
    return divmod(square, garden["cols"])


def apart(garden, a, b):
    """How many steps (sideways or up and down) lie between two squares."""
    ar, ac = spot(garden, a)
    br, bc = spot(garden, b)
    return abs(ar - br) + abs(ac - bc)


def of_feature(garden, what):
    return [int(s) for s, f in garden["features"].items() if f == what]


def free_squares(garden):
    return [s for s in range(garden["rows"] * garden["cols"]) if str(s) not in garden["features"]]


def judge(garden, clue, at):
    """'kept', 'broken' or 'waiting' (an item the clue speaks of is not placed yet)."""
    kind = clue["t"]
    if kind == "no_touch":
        stones = [at[i] for i, x in enumerate(garden["items"]) if x["kind"] == "stone" and at[i] is not None]
        if any(apart(garden, a, b) == 1 for n, a in enumerate(stones) for b in stones[n + 1:]):
            return "broken"
        return "kept" if len(stones) == sum(x["kind"] == "stone" for x in garden["items"]) else "waiting"
    a = at[clue["a"]]
    b = at[clue["b"]] if "b" in clue else None
    if a is None or ("b" in clue and b is None):
        return "waiting"
    r, c = spot(garden, a)
    if kind in ("beside", "not_beside", "steps"):
        near = min(apart(garden, a, f) for f in of_feature(garden, clue["f"]))
        good = near == 1 if kind == "beside" else near > 1 if kind == "not_beside" else near == clue["k"]
    elif kind == "row":
        good = r == clue["k"]
    elif kind == "col":
        good = c == clue["k"]
    elif kind == "edge":
        good = r in (0, garden["rows"] - 1) or c in (0, garden["cols"] - 1)
    elif kind == "corner":
        good = r in (0, garden["rows"] - 1) and c in (0, garden["cols"] - 1)
    else:
        br, bc = spot(garden, b)
        good = {"touches": apart(garden, a, b) == 1, "far": max(abs(r - br), abs(c - bc)) > 1, "same_row": r == br, "same_col": c == bc,
                "north": r < br, "west": c < bc}[kind]
    return "kept" if good else "broken"


def all_kept(garden, at):
    return None not in at and len(set(at)) == len(at) and all(judge(garden, c, at) == "kept" for c in garden["clues"])


def _tables(garden):
    """Each item's possible squares, and for each pair of items which squares of the second go with each square of the first. Every clue speaks of one
    item or two, so this is the whole garden."""
    n = len(garden["items"])
    free = free_squares(garden)
    blank = [None] * n
    domains = []
    for i in range(n):
        own = [c for c in garden["clues"] if c.get("a") == i and "b" not in c]
        keep = []
        for s in free:
            blank[i] = s
            if all(judge(garden, c, blank) == "kept" for c in own):
                keep.append(s)
            blank[i] = None
        domains.append(keep)
    stone = [x["kind"] == "stone" for x in garden["items"]]
    apart_stones = any(c["t"] == "no_touch" for c in garden["clues"])
    allowed = {}
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            both = [c for c in garden["clues"] if "b" in c and {c["a"], c["b"]} == {i, j}]
            table = {}
            for s in free:
                blank[i] = s
                good = []
                for t in free:
                    if t == s or (apart_stones and stone[i] and stone[j] and apart(garden, s, t) == 1):
                        continue
                    blank[j] = t
                    if all(judge(garden, c, blank) == "kept" for c in both):
                        good.append(t)
                    blank[j] = None
                table[s] = frozenset(good)
                blank[i] = None
            allowed[i, j] = table
    return domains, allowed


def solutions(garden, cap=2):
    domains, allowed = _tables(garden)
    at, out = [None] * len(garden["items"]), []

    def step(open_):
        if len(out) >= cap:
            return
        if not open_:
            out.append(list(at))
            return
        i = min(open_, key=lambda k: len(open_[k]))
        for s in sorted(open_[i]):
            rest = {}
            for j, squares in open_.items():
                if j != i:
                    rest[j] = squares & allowed[i, j][s]
                    if not rest[j]:
                        break
            else:
                at[i] = s
                step(rest)
                at[i] = None

    first = {i: frozenset(d) for i, d in enumerate(domains)}
    if all(first.values()):
        step(first)
    return out


FEATURE_WORDS = {"pond": "the pond", "bench": "the bench", "gate": "the gate", "stump": "the old stump"}


def words(garden, clue):
    name = lambda i: garden["items"][i]["name"]
    kind = clue["t"]
    if kind == "no_touch":
        return "No two stones may stand side by side."
    a = name(clue["a"])
    if kind == "beside":
        return "%s belongs right beside %s." % (a, FEATURE_WORDS[clue["f"]])
    if kind == "not_beside":
        return "%s should not be next to %s." % (a, FEATURE_WORDS[clue["f"]])
    if kind == "steps":
        return "%s is exactly %d steps from %s." % (a, clue["k"], FEATURE_WORDS[clue["f"]])
    if kind == "row":
        return "%s is in row %d, counting from the north wall." % (a, clue["k"] + 1)
    if kind == "col":
        return "%s is in column %d, counting from the west wall." % (a, clue["k"] + 1)
    if kind == "edge":
        return "%s is along the garden wall." % a
    if kind == "corner":
        return "%s sits in a corner." % a
    b = name(clue["b"])
    return {"touches": "%s is right beside %s.", "far": "%s is nowhere near %s, not even corner to corner.", "same_row": "%s shares a row with %s.",
            "same_col": "%s shares a column with %s.", "north": "%s is further north than %s.", "west": "%s is further west than %s."}[kind] % (a, b)
