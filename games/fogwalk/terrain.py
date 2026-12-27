"""Fogwalk -- the valley's ground and its light. Plain functions: cells are numbered y * n + x, sets of cells are Python ints (bit masks).

Ground letters: "." meadow and "," heath take a lantern; "T" woods, "^" rock, "~" water and "G" the gate do not. A landmark's square takes none."""

OPEN = ".,"
GROUND = {".": "meadow", ",": "heath", "T": "woods", "^": "rock", "~": "water", "G": "the gate"}
RULES = ("plain", "tall", "wide", "twin", "faint")


def bits(mask):
    i = 0
    while mask:
        if mask & 1:
            yield i
        mask >>= 1
        i += 1


def mask_of(cells):
    out = 0
    for c in cells:
        out |= 1 << c
    return out


def block(cell, n):
    """The 3 by 3 around a square (cut off at the edges), as a mask."""
    x, y = cell % n, cell // n
    out = 0
    for yy in range(max(0, y - 1), min(n, y + 2)):
        for xx in range(max(0, x - 1), min(n, x + 2)):
            out |= 1 << (yy * n + xx)
    return out


def sides(cell, n):
    """(left, right, up, down): each a square number or None."""
    x, y = cell % n, cell // n
    return (cell - 1 if x else None, cell + 1 if x < n - 1 else None, cell - n if y else None, cell + n if y < n - 1 else None)


def around(cell, n):
    return [c for c in bits(block(cell, n)) if c != cell]


def lit(valley, lamps):
    """The squares lit by the gate and the lanterns."""
    n = valley["n"]
    out = block(valley["gate"], n)
    for c in lamps:
        out |= block(c, n)
    return out


def lights_on(valley, lamps, cell):
    """How many lights (the gate counts) reach a square."""
    n = valley["n"]
    return sum(1 for c in [valley["gate"], *lamps] if block(c, n) >> cell & 1)


def standable(valley):
    """The squares a lantern can stand on, as a mask."""
    taken = {c for mark in valley["marks"] for c in mark["cells"]}
    return mask_of(i for i, g in enumerate(valley["ground"]) if g in OPEN and i not in taken)


def reach(valley):
    """The standable squares a chain of lanterns can walk to from the gate (each step to any of the eight neighbours)."""
    n, free = valley["n"], standable(valley)
    seen = 1 << valley["gate"]
    edge = [valley["gate"]]
    while edge:
        nxt = []
        for c in edge:
            for d in around(c, n):
                if free >> d & 1 and not seen >> d & 1:
                    seen |= 1 << d
                    nxt.append(d)
        edge = nxt
    return seen & ~(1 << valley["gate"])


def mappable(valley):
    """Every square that can ever be lit."""
    out = block(valley["gate"], valley["n"])
    for c in bits(reach(valley)):
        out |= block(c, valley["n"])
    return out


def path(valley, goal):
    """The shortest walk from the gate to a standable square (gate first, goal last), or [] when there is none."""
    n, free = valley["n"], standable(valley)
    start = valley["gate"]
    back = {start: None}
    edge = [start]
    while edge and goal not in back:
        nxt = []
        for c in edge:
            for d in around(c, n):
                if d not in back and free >> d & 1:
                    back[d] = c
                    nxt.append(d)
        edge = nxt
    if goal not in back:
        return []
    out = [goal]
    while back[out[-1]] is not None:
        out.append(back[out[-1]])
    return out[::-1]


def seen_by_rule(valley, lamps, mark, light=None):
    """Is this landmark showing itself right now, by its rule?"""
    n, rule, cells = valley["n"], mark["rule"], mark["cells"]
    light = lit(valley, lamps) if light is None else light
    if rule == "plain":
        return bool(light >> cells[0] & 1)
    if rule == "tall":
        return lights_on(valley, lamps, cells[0]) >= 2
    if rule == "wide":
        return block(cells[0], n) & ~light == 0
    if rule == "twin":
        return all(light >> c & 1 for c in cells)
    if rule == "faint":
        if light >> cells[0] & 1:
            return False
        left, right, up, down = sides(cells[0], n)
        return any(a is not None and b is not None and light >> a & 1 and light >> b & 1 for a, b in ((left, right), (up, down)))
    return False


def compass(valley, cell):
    """("north-east", 5): where a square lies from the gate, and how many steps."""
    n, gate = valley["n"], valley["gate"]
    dx, dy = cell % n - gate % n, cell // n - gate // n
    ns = "north" if dy < 0 else "south" if dy > 0 else ""
    ew = "east" if dx > 0 else "west" if dx < 0 else ""
    if abs(dx) > 2 * abs(dy):
        ns = ""
    if abs(dy) > 2 * abs(dx):
        ew = ""
    return ("-".join(p for p in (ns, ew) if p) or "here", max(abs(dx), abs(dy)))


def square_name(cell, n):
    return "ABCDEFGHIJ"[cell % n] + str(cell // n + 1)
