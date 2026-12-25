"""The Quiet Program -- the solver: the fewest advice lines that deliver everything from a given moment (A* over beats).

It plays every candidate beat through plan.play, so it can never disagree with the rules. Used for the "can this still deliver?" check, the
suggestions, and by the tests to prove every Evening solvable."""

import heapq

import plan

LIMIT = 40000


def bound(ev, state):
    """(fewest lines still needed, possible at all?). Each message needs at least the hops to its farthest open address."""
    places, got, beat, _mem, _echo = state
    need = 0
    for mid, here in zip(ev.ids, places):
        far = 0
        for dst in ev.msgs[mid]["to"]:
            if (mid, dst) not in got:
                hops = min(ev.distance(p, dst) for p in here)
                if hops > ev.by(mid) - beat + 1:
                    return need, False
                far = max(far, hops)
        need += far
    return need, True


def moves(ev, state):
    """Every send or copy that could be said this beat: (token, message, from, link, cost)."""
    places, got, beat, _mem, _echo = state
    out = []
    for mid, here in zip(ev.ids, places):
        open_to = [d for d in ev.msgs[mid]["to"] if (mid, d) not in got]
        if not open_to and "shy" not in ev.faults:
            continue
        for src in here:
            for dst, link in ev.near[src]:
                if not ev.works(link, beat):
                    continue
                pair = "%s>%s" % (src, dst)
                out.append(("s:%s:%s" % (mid, pair), mid, src, link, 1))
                if len(ev.msgs[mid]["to"]) == 2 and len(here) == 1 and len(open_to) == 2:
                    out.append(("c:%s:%s" % (mid, pair), mid, src, link, 2))
    return out


def beats(ev, state):
    """Every sensible set of lines for this beat, cheapest shape first."""
    room = plan.capacity(ev, state)
    all_moves = moves(ev, state)
    chosen = []

    def pick(start, used_links, used_copies, spent):
        yield list(chosen), spent
        for i in range(start, len(all_moves)):
            token, mid, src, link, price = all_moves[i]
            extra = price + (1 if "ignores" in ev.faults and link == ev.ignored else 0)
            if spent + extra > room or link in used_links or (mid, src) in used_copies:
                continue
            chosen.append((token, link))
            yield from pick(i + 1, used_links | {link}, used_copies | {(mid, src)}, spent + extra)
            chosen.pop()

    forgets = "forgets" in ev.faults
    for picked, spent in pick(0, frozenset(), frozenset(), 0):
        lines = []
        for token, link in picked:
            if "ignores" in ev.faults and link == ev.ignored:
                lines.append("n:" + link)
            lines.append(token)
        if not forgets:
            yield lines
            continue
        if state[3] or not picked:
            yield lines
        if spent + 1 <= room:
            yield ["r"] + lines


def solve(ev, state=None, limit=LIMIT):
    """The beats (a list of line lists) with the fewest lines from `state` to everything delivered, or None."""
    state = plan.start(ev) if state is None else state
    goal = len(ev.wanted)
    need, ok = bound(ev, state)
    if not ok:
        return None
    if len(state[1]) == goal:
        return []
    count = 0
    heap = [(need, need, state[2], 0, 0, state, None)]
    best = {state: 0}
    while heap:
        _f, _need, _beat, spent, _n, now, trail = heapq.heappop(heap)
        if len(now[1]) == goal:
            out = []
            while trail:
                out.append(trail[0])
                trail = trail[1]
            return out[::-1]
        if spent > best.get(now, spent) or plan.finished(ev, now):
            continue
        limit -= 1
        if limit < 0:
            return None
        for lines in beats(ev, now):
            after, _events = plan.play(ev, now, lines)
            price = spent + sum(plan.cost(t) for t in lines)
            if price >= best.get(after, 10 ** 9):
                continue
            need, ok = bound(ev, after)
            if not ok:
                continue
            best[after] = price
            count += 1
            heapq.heappush(heap, (price + need, need, after[2], price, count, after, (lines, trail)))
    return None
