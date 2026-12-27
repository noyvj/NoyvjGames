"""The electrics of the Circuit Bench: what each part does for one setting of the sensors. Pure functions, no DOM.

The board is a grid of pegs. A part sits on the edge between two pegs; edges are named "h-r-c" (from peg r,c to the right) and "v-r-c" (from peg r,c down).
A closed wire or contact joins its two pegs into one net. A part works when one end is in the + net and the other in the - net."""

SENSORS = {"button": "pressed", "dark": "dark", "warm": "warm", "wet": "wet"}
LETTERS = {"button": "P", "dark": "D", "warm": "H", "wet": "W"}
DEVICES = ("lamp", "motor", "bell")


def pins(edge):
    """The two pegs an edge joins, or None if the name is not an edge name."""
    parts = edge.split("-") if isinstance(edge, str) else []
    if len(parts) != 3 or parts[0] not in ("h", "v") or not parts[1].isdigit() or not parts[2].isdigit():
        return None
    r, c = int(parts[1]), int(parts[2])
    return (r, c), ((r, c + 1) if parts[0] == "h" else (r + 1, c))


def edges(w, h):
    across = ["h-%d-%d" % (r, c) for r in range(h) for c in range(w - 1)]
    down = ["v-%d-%d" % (r, c) for r in range(h - 1) for c in range(w)]
    return across + down


def contact(part):
    """("make" or "break", sensor) for a contact part, None for wire."""
    if part == "wire":
        return None
    kind, _, sensor = part.partition("-")
    return (kind, sensor) if kind in ("make", "break") and sensor in SENSORS else None


def is_part(part):
    return part == "wire" or contact(part) is not None


def closed(part, on):
    """True when the part carries current while the sensors in `on` are on."""
    if part == "wire":
        return True
    kind, sensor = contact(part)
    return (sensor in on) == (kind == "make")


def combos(sensors):
    """Every setting of the sensors, as tuples of the ones that are on."""
    return [tuple(s for i, s in enumerate(sensors) if mask >> i & 1) for mask in range(1 << len(sensors))]


def _find(parent, x):
    while parent.setdefault(x, x) != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def evaluate(level, placed, on):
    """(short circuit?, [state of each device: "on", "off", "fwd" or "back"])."""
    parent = {}
    for edge, part in placed.items():
        if closed(part, on):
            a, b = pins(edge)
            parent[_find(parent, a)] = _find(parent, b)
    ends = pins(level["battery"]["edge"])
    plus = _find(parent, ends[level["battery"]["plus"]])
    minus = _find(parent, ends[1 - level["battery"]["plus"]])
    if plus == minus:
        return True, ["off"] * len(level["devices"])
    states = []
    for device in level["devices"]:
        a, b = pins(device["edge"])
        mark = device.get("mark", 0)
        first, second = _find(parent, (a, b)[mark]), _find(parent, (a, b)[1 - mark])
        if first == plus and second == minus:
            states.append("fwd" if device["kind"] == "motor" else "on")
        elif first == minus and second == plus:
            states.append("back" if device["kind"] == "motor" else "on")
        else:
            states.append("off")
    return False, states


def results(level, placed):
    """[(sensors on, short, states)] for every setting."""
    return [(on,) + evaluate(level, placed, on) for on in combos(level["sensors"])]


def meets(level, placed):
    return all(not short and states == [d["want"][i] for d in level["devices"]] for i, (_, short, states) in enumerate(results(level, placed)))
