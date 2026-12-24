"""Circuit Playground -- the board: up to 24 parts, one per space, and wires between their terminals.

A terminal is written "7a" (space 7, end a). The whole board has a compact text form, which is what the save keeps and what the
jobs' reference boards are written in:

    "0:battery:9;1:switch::c;2:lamp:9|0a-1a,1b-2a,2b-0b"

Each part is "space:type:value:flags" (flags: c = closed, f = turned round); pot value is "total/position"; a capacitor's stored
charge is "farads/microvolts". Reading is defensive: anything that does not make sense is dropped, never raised."""

import parts

MAX_WIRES = 80


class Part:
    def __init__(self, slot, kind, value=None, number=1, closed=False, flip=False, pos=5, uv=0):
        self.slot, self.kind, self.number = slot, kind, number
        self.value = parts.default(kind) if value is None else value
        self.closed, self.flip, self.pos, self.uv = closed, flip, pos, uv

    def label(self):
        return "%s %d" % (parts.name(self.kind), self.number)

    def terminals(self):
        return parts.terminals(self.kind)

    def copy(self):
        return Part(self.slot, self.kind, self.value, self.number, self.closed, self.flip, self.pos, self.uv)


def tid(slot, t):
    return "%d%s" % (slot, t)


def split(terminal):
    """ "12a" -> (12, "a"); None when it is not a terminal name."""
    if not isinstance(terminal, str) or len(terminal) < 2 or not terminal[:-1].isdigit() or terminal[-1] not in "abw" or len(terminal) > 3:
        return None
    return int(terminal[:-1]), terminal[-1]


def key(a, b):
    """A wire as an ordered pair of terminal names."""
    return tuple(sorted((a, b), key=lambda t: (split(t)[0], split(t)[1])))


class Board:
    def __init__(self):
        self.parts = {}                  # slot -> Part
        self.wires = []                  # [(terminal, terminal)], oldest first

    def copy(self):
        other = Board()
        other.parts = {s: p.copy() for s, p in self.parts.items()}
        other.wires = list(self.wires)
        return other

    def sorted_parts(self):
        return [self.parts[s] for s in sorted(self.parts)]

    def of(self, *kinds):
        return [p for p in self.sorted_parts() if p.kind in kinds]

    def next_number(self, kind):
        used = {p.number for p in self.parts.values() if p.kind == kind}
        n = 1
        while n in used:
            n += 1
        return n

    def free_slot(self):
        for s in range(parts.SLOTS):
            if s not in self.parts:
                return s
        return None

    def place(self, kind, slot=None, value=None):
        if kind not in parts.PLACEABLE:
            return None
        if slot is None:
            slot = self.free_slot()
        if slot is None or not 0 <= slot < parts.SLOTS or slot in self.parts:
            return None
        part = Part(slot, kind, value, self.next_number(kind))
        self.parts[slot] = part
        return part

    def has_terminal(self, terminal):
        found = split(terminal)
        return bool(found) and found[0] in self.parts and found[1] in self.parts[found[0]].terminals()

    def wired(self, a, b):
        return key(a, b) in self.wires

    def add_wire(self, a, b):
        if a == b or not self.has_terminal(a) or not self.has_terminal(b) or len(self.wires) >= MAX_WIRES or self.wired(a, b):
            return False
        self.wires.append(key(a, b))
        return True

    def remove_wire(self, a, b):
        if not self.has_terminal(a) or not self.has_terminal(b) or not self.wired(a, b):
            return False
        self.wires.remove(key(a, b))
        return True

    def remove(self, slot):
        if slot not in self.parts:
            return False
        del self.parts[slot]
        self.wires = [w for w in self.wires if split(w[0])[0] != slot and split(w[1])[0] != slot]
        return True

    def move(self, slot, to):
        if slot not in self.parts or not 0 <= to < parts.SLOTS or slot == to:
            return False
        other = self.parts.pop(to, None)
        part = self.parts.pop(slot)
        part.slot = to
        self.parts[to] = part
        if other:
            other.slot = slot
            self.parts[slot] = other

        def moved(t):
            s, end = split(t)
            return tid(to if s == slot else (slot if s == to and other else s), end)

        self.wires = [key(moved(a), moved(b)) for a, b in self.wires]
        return True

    # ---- the compact text ----
    def to_text(self):
        out = []
        for p in self.sorted_parts():
            value = "" if parts.values(p.kind) is None else str(p.value)
            if p.kind == "pot":
                value = "%s/%d" % (p.value, p.pos)
            elif p.kind == "capacitor":
                value = "%s/%d" % (p.value, p.uv)
            flags = ("c" if p.closed else "") + ("f" if p.flip else "")
            out.append("%d:%s:%s:%s:%d" % (p.slot, p.kind, value, flags, p.number))
        return ";".join(out) + "|" + ",".join("%s-%s" % w for w in self.wires)


def _value(kind, text):
    allowed = parts.values(kind)
    if allowed is None:
        return None
    for v in allowed:
        if str(v) == text:
            return v
    return parts.default(kind)


def _int(text, low, high, fallback):
    try:
        n = int(text)
    except (TypeError, ValueError):
        return fallback
    return n if low <= n <= high else fallback


def from_text(text):
    board = Board()
    if not isinstance(text, str) or len(text) > 4000:
        return board
    body, _sep, wires = text.partition("|")
    for chunk in body.split(";"):
        bits = chunk.strip().split(":")
        if len(bits) < 2:
            continue
        slot = _int(bits[0], 0, parts.SLOTS - 1, None)
        kind = bits[1]
        if slot is None or kind not in parts.PLACEABLE or slot in board.parts:
            continue
        raw = bits[2] if len(bits) > 2 else ""
        first, _s, second = raw.partition("/")
        part = board.place(kind, slot, _value(kind, first) if raw else None)
        flags = bits[3] if len(bits) > 3 else ""
        part.closed, part.flip = "c" in flags and kind in parts.SWITCHES, "f" in flags
        if kind == "pot":
            part.pos = _int(second, 0, 10, 5)
        elif kind == "capacitor":
            part.uv = _int(second, -100000000, 100000000, 0)
        number = _int(bits[4], 1, 99, None) if len(bits) > 4 else None
        if number and all(p.number != number for p in board.parts.values() if p.kind == kind and p is not part):
            part.number = number
    for chunk in wires.split(","):
        a, sep, b = chunk.strip().partition("-")
        if sep:
            board.add_wire(a, b)
    return board
