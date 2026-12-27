"""A long table with no DOM. Seats 0..k-1 are the window side and k..2k-1 the wall side, both counted from the hearth end; a table with heads adds
seat 2k (at the hearth) and seat 2k+1 (at the door). A clue is [kind, guest] or [kind, guest, guest]. `seating` holds the guest in each seat, or None."""

import itertools

PLACES = ("hearth", "not_hearth", "door", "not_door", "window", "wall", "head")
PAIRS = ("beside", "across", "apart", "near")


def seat_count(level):
    return 2 * level["per_side"] + (2 if level.get("heads") else 0)


def where(level, seat):
    """(side, column): side 0 window, 1 wall, 2 a head of the table."""
    k = level["per_side"]
    if seat < 2 * k:
        return seat // k, seat % k
    return 2, -1 if seat == 2 * k else k


def beside(level, a, b):
    (sa, ca), (sb, cb) = where(level, a), where(level, b)
    if sa == 2 or sb == 2:
        return abs(ca - cb) == 1
    return sa == sb and abs(ca - cb) == 1


def across(level, a, b):
    (sa, ca), (sb, cb) = where(level, a), where(level, b)
    return 2 not in (sa, sb) and sa != sb and ca == cb


def at_place(level, seat, place):
    side, col = where(level, seat)
    k = level["per_side"]
    hearth = col == 0 or col == -1
    door = col == k - 1 or col == k
    if place == "hearth":
        return hearth
    if place == "not_hearth":
        return not hearth
    if place == "door":
        return door
    if place == "not_door":
        return not door
    if place == "head":
        return side == 2
    return side == (0 if place == "window" else 1)


def holds(level, seating, clue):
    """True or False once the guests the clue needs are seated, None while it is still open."""
    kind = clue[0]
    at = seating.index(clue[1]) if clue[1] in seating else None
    if kind in PLACES:
        return None if at is None else at_place(level, at, kind)
    other = seating.index(clue[2]) if clue[2] in seating else None
    if at is None or other is None:
        return None
    if kind == "beside":
        return beside(level, at, other)
    if kind == "across":
        return across(level, at, other)
    near = beside(level, at, other) or across(level, at, other)
    return near if kind == "near" else not near


def unmet(level, seating, clues):
    return sum(holds(level, seating, c) is not True for c in clues)


def all_seatings(level, musts=None):
    """Every full seating that keeps every must."""
    musts = level["musts"] if musts is None else musts
    for seating in itertools.permutations(range(seat_count(level))):
        if all(holds(level, seating, c) for c in musts):
            yield list(seating)


def best_unmet(level):
    """The fewest wishes left out by any seating that keeps every must, or None if none does."""
    best = None
    for seating in all_seatings(level):
        n = unmet(level, seating, level["wishes"])
        if best is None or n < best:
            best = n
            if n == 0:
                break
    return best


def words(level, clue):
    a = level["guests"][clue[1]]["name"]
    b = level["guests"][clue[2]]["name"] if len(clue) > 2 else ""
    return {
        "beside": "%s and %s are old friends: side by side.",
        "across": "%s likes to argue with %s face to face: opposite each other.",
        "apart": "%s is not speaking to %s: not beside, not opposite.",
        "near": "%s has news for %s: beside or opposite.",
    }[clue[0]] % (a, b) if clue[0] in PAIRS else {
        "hearth": "%s is chilled through: a seat at the hearth end.",
        "not_hearth": "%s finds the fire too hot: away from the hearth end.",
        "door": "%s must slip out early: a seat at the door end.",
        "not_door": "%s hates a draught: away from the door end.",
        "window": "%s wants to watch the lane: the window side.",
        "wall": "%s likes a wall at their back: the wall side.",
        "head": "%s is owed the place of honour: a head of the table.",
    }[clue[0]] % a


def seat_name(level, seat):
    side, col = where(level, seat)
    if side == 2:
        return "the head by the %s" % ("hearth" if col < 0 else "door")
    end = " at the hearth end" if col == 0 else " at the door end" if col == level["per_side"] - 1 else ", %s from the hearth" % (col + 1)
    return "the %s side%s" % ("window" if side == 0 else "wall", end)
