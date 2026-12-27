"""Strip Down's mechanics: which parts can come out, and the cheapest way to the wanted ones. Pure functions, no DOM.

A part is held while any part lying over it is still in, or while a catch group (any one of which frees it) is still whole. Each pull costs 1, and changing
tool costs 1 more. You start with the screwdriver."""

import heapq

TOOLS = ("screwdriver", "spanner", "pliers", "pry bar")
FIRST_TOOL = TOOLS[0]


def overlaps(a, b):
    ar, ac, ah, aw = a
    br, bc, bh, bw = b
    return ar < br + bh and br < ar + ah and ac < bc + bw and bc < ac + aw


def part(level, pid):
    return next(p for p in level["parts"] if p["id"] == pid)


def covering(level, pid):
    """Parts that lie over this one (listed later means higher up)."""
    ids = [p["id"] for p in level["parts"]]
    at = ids.index(pid)
    return [p["id"] for p in level["parts"][at + 1:] if overlaps(p["rect"], level["parts"][at]["rect"])]


def held_by(level, pid, out):
    """(covers still in, catch groups not yet freed)."""
    covers = [q for q in covering(level, pid) if q not in out]
    catches = [group for group in part(level, pid).get("catches", []) if not any(q in out for q in group)]
    return covers, catches


def out_of_turn(level, pid, out):
    """An earlier wanted part that must come out before this one, or None."""
    if not level["ordered"] or pid not in level["wanted"]:
        return None
    for other in level["wanted"][:level["wanted"].index(pid)]:
        if other not in out:
            return other
    return None


def free(level, pid, out):
    covers, catches = held_by(level, pid, out)
    return pid not in out and not covers and not catches and out_of_turn(level, pid, out) is None


def done(level, out):
    return all(pid in out for pid in level["wanted"])


def cost(level, out):
    """Pulls plus tool changes for this order of pulls."""
    total, tool = 0, FIRST_TOOL
    for pid in out:
        need = part(level, pid)["tool"]
        total += 1 + (need != tool)
        tool = need
    return total


def cheapest(level, out=()):
    """The cheapest list of further pulls that gets every wanted part out, or None. Searches every order (at most 12 parts)."""
    ids = [p["id"] for p in level["parts"]]
    start_tool = part(level, out[-1])["tool"] if out else FIRST_TOOL
    start = (sum(1 << ids.index(i) for i in out), start_tool)
    best, came = {start: 0}, {start: None}
    queue, tick = [(0, 0, start)], 0
    while queue:
        spent, _, key = heapq.heappop(queue)
        if spent > best[key]:
            continue
        have = {ids[i] for i in range(len(ids)) if key[0] >> i & 1}
        if done(level, have):
            steps = []
            while came[key] is not None:
                key, pid = came[key]
                steps.append(pid)
            return steps[::-1]
        for i, pid in enumerate(ids):
            if not free(level, pid, have):
                continue
            tool = part(level, pid)["tool"]
            nxt = (key[0] | 1 << i, tool)
            price = spent + 1 + (tool != key[1])
            if price < best.get(nxt, 10 ** 9):
                best[nxt], came[nxt] = price, (key, pid)
                tick += 1
                heapq.heappush(queue, (price, tick, nxt))
    return None
