"""Floor Plan: rooms, what each needs, and a search for ways to fit them all. No DOM.

A level: {"plan": [str], "windows": [[r, c, side]], "rooms": [[name, height, width, needs]], "wish": [need]}.
In the plan "." is outside the house, "#" is floor to build on and "=" is the passage from the front door.
A room's needs: ["door"] (a side on the passage), ["light"] (a side with a window), ["near", j], ["away", j] (touch, or never
touch, room j), ["corner"] (a square with two outside walls). The wish is [room, need...], e.g. [0, "corner"].
A placement is {room index: tuple of squares}."""

SIDES = {"n": (-1, 0), "s": (1, 0), "w": (0, -1), "e": (0, 1)}


def cell(level, r, c):
    plan = level["plan"]
    return plan[r][c] if 0 <= r < len(plan) and 0 <= c < len(plan[0]) else "."


def rectangle(level, index, turned, r, c):
    _, height, width, _ = level["rooms"][index]
    if turned:
        height, width = width, height
    return tuple((r + dr, c + dc) for dr in range(height) for dc in range(width))


def spots(level, index):
    """Every way to lay one room on the floor: tuples of squares."""
    out = []
    for turned in (0, 1):
        for r in range(len(level["plan"])):
            for c in range(len(level["plan"][0])):
                squares = rectangle(level, index, turned, r, c)
                if squares not in out and all(cell(level, y, x) == "#" for y, x in squares):
                    out.append(squares)
    return out


def touching(a, b):
    other = set(b)
    return any((r + dr, c + dc) in other for r, c in a for dr, dc in SIDES.values())


def has_door(level, squares):
    return any(cell(level, r + dr, c + dc) == "=" for r, c in squares for dr, dc in SIDES.values())


def has_light(level, squares):
    mine = set(squares)
    return any((r, c) in mine for r, c, _ in level["windows"])


def in_corner(level, squares):
    def outside(r, c, sides):
        return all(cell(level, r + SIDES[s][0], c + SIDES[s][1]) == "." for s in sides)

    return any(outside(r, c, pair) for r, c in squares for pair in ("nw", "ne", "sw", "se"))


def alone_met(level, need, squares):
    """A need one room can be judged on by itself."""
    if need[0] == "door":
        return has_door(level, squares)
    if need[0] == "light":
        return has_light(level, squares)
    if need[0] == "corner":
        return in_corner(level, squares)
    return True


def need_met(level, index, need, placed):
    """True, False, or None while the other room is not yet laid."""
    if index not in placed:
        return None
    if need[0] in ("near", "away"):
        if need[1] not in placed:
            return None
        return touching(placed[index], placed[need[1]]) == (need[0] == "near")
    return alone_met(level, need, placed[index])


def all_needs(level, wish=False):
    """[(room, need)] for every need, plus the wish when asked."""
    out = [(i, need) for i, room in enumerate(level["rooms"]) for need in room[3]]
    if wish:
        out.append((level["wish"][0], level["wish"][1:]))
    return out


def solve(level, placed=None, wish=False, limit=1):
    """Up to `limit` ways to lay every room with its needs met, keeping `placed` where it is."""
    placed = {k: tuple(v) for k, v in (placed or {}).items()}
    needs = all_needs(level, wish)
    if any(need_met(level, i, need, placed) is False for i, need in needs):
        return []
    rooms = range(len(level["rooms"]))
    options = {i: [s for s in spots(level, i) if all(alone_met(level, need, s) for j, need in needs if j == i)]
               for i in rooms if i not in placed}
    pairs = {i: [] for i in rooms}
    for i, need in needs:
        if need[0] in ("near", "away"):
            pairs[i].append((need[1], need[0] == "near"))
            pairs[need[1]].append((i, need[0] == "near"))
    order = sorted(options, key=lambda i: (len(options[i]), i))
    out = []

    def lay(k, taken):
        if k == len(order):
            out.append(dict(placed))
            return len(out) >= limit
        i = order[k]
        for squares in options[i]:
            if any(s in taken for s in squares):
                continue
            if any(j in placed and touching(squares, placed[j]) != want for j, want in pairs[i]):
                continue
            placed[i] = squares
            stop = lay(k + 1, taken | set(squares))
            del placed[i]
            if stop:
                return True
        return False

    lay(0, {s for squares in placed.values() for s in squares})
    return out
