"""The bandage as a path over squares, its rules and the search for every whole wrap. No DOM.

A limb has `rows`, `cols`, `cells` (the squares to cover, numbered row by row), `start` (where the bandage is pinned), `end` (where it must be
tucked in, or None), `straight` (splints: the bandage goes straight through), `turn` (joints: the bandage must bend) and `knots` (squares to
pass in this order). A path is a list of squares."""


def adjacent(limb, a, b):
    ar, ac = divmod(a, limb["cols"])
    br, bc = divmod(b, limb["cols"])
    return abs(ar - br) + abs(ac - bc) == 1


def neighbours(limb):
    cells = set(limb["cells"])
    cols = limb["cols"]
    out = {}
    for s in limb["cells"]:
        r, c = divmod(s, cols)
        out[s] = [t for dr, dc, t in ((-1, 0, s - cols), (1, 0, s + cols), (0, -1, s - 1), (0, 1, s + 1))
                  if t in cells and 0 <= c + dc < cols and 0 <= r + dr < limb["rows"]]
    return out


def turns(path):
    return sum(1 for a, b, c in zip(path, path[1:], path[2:]) if b - a != c - b)


def breaks(limb, path):
    """What is wrong with the wrap so far, as short sentences (empty when nothing is broken yet)."""
    out = []
    for a, b, c in zip(path, path[1:], path[2:]):
        straight = b - a == c - b
        if b in limb["straight"] and not straight:
            out.append("the bandage bends on a splint")
        if b in limb["turn"] and straight:
            out.append("the bandage runs straight over a joint")
    seen = [s for s in path if s in limb["knots"]]
    if seen != limb["knots"][:len(seen)]:
        out.append("the knots are out of order")
    end = limb["end"]
    if end is not None and end in path and (path[-1] != end or len(path) < len(limb["cells"])):
        out.append("the tuck square must be the very last one")
    return list(dict.fromkeys(out))


def whole(limb, path):
    """True for a finished wrap: every square once, and every rule kept, the last square included."""
    if len(path) != len(limb["cells"]) or set(path) != set(limb["cells"]) or path[0] != limb["start"]:
        return False
    if any(not adjacent(limb, a, b) for a, b in zip(path, path[1:])):
        return False
    if limb["end"] is not None and path[-1] != limb["end"]:
        return False
    if path[-1] in limb["straight"] or path[-1] in limb["turn"]:
        return False
    return not breaks(limb, path)


def solutions(limb, cap=1000):
    """Every whole wrap, up to `cap` of them."""
    near = neighbours(limb)
    out = []
    path = [limb["start"]]
    left = set(limb["cells"]) - {limb["start"]}
    end = limb["end"]

    def stuck(head):
        """True when the uncovered squares can no longer be covered from `head`: cut off, or two or more dead ends."""
        seen, todo = set(), [head]
        while todo:
            for t in near[todo.pop()]:
                if t in left and t not in seen:
                    seen.add(t)
                    todo.append(t)
        if len(seen) != len(left):
            return True
        dead = 0
        for s in left:
            ways = sum(1 for t in near[s] if t in left or t == head)
            if ways <= 1 and s != end:
                dead += 1
                if dead > (0 if end is not None else 1):
                    return True
        return False

    def step():
        if len(out) >= cap:
            return
        if not left:
            if whole(limb, path):
                out.append(list(path))
            return
        head = path[-1]
        if stuck(head):
            return
        for t in near[head]:
            if t not in left or (t == end and len(left) > 1):
                continue
            path.append(t)
            left.remove(t)
            if not breaks(limb, path):
                step()
            left.add(t)
            path.pop()

    step()
    return out
