"""Threads across a dream and the search for every way to join its signs. No DOM.

A dream has `signs` (one word per place, top to bottom), `knots` ([side, gap]: on that side no thread may pass between place gap and place gap + 1)
and `depth` (the most threads that may lie one inside another on one side, or None). A thread is [a, b, side] with a < b; side 0 is the waking side
and side 1 the deep side. Two threads on the same side cross when exactly one end of one lies between the ends of the other."""

SIDES = ("waking side", "deep side")


def crosses(one, two):
    a, b, s = one
    c, d, t = two
    return s == t and (a < c < b < d or c < a < d < b)


def covers(thread, gap):
    return thread[0] <= gap < thread[1]


def knotted(dream, thread):
    return any(side == thread[2] and covers(thread, gap) for side, gap in dream["knots"])


def too_deep(dream, threads):
    """True when more than `depth` threads of one side pass over the same gap."""
    if dream["depth"] is None:
        return False
    return any(sum(t[2] == side and covers(t, gap) for t in threads) > dream["depth"]
               for side in (0, 1) for gap in range(len(dream["signs"]) - 1))


def troubles(dream, threads):
    """What is wrong with the threads so far: (set of thread numbers in trouble, list of short sentences)."""
    bad, why = set(), []
    for i, one in enumerate(threads):
        for j in range(i + 1, len(threads)):
            if crosses(one, threads[j]):
                bad |= {i, j}
                why.append("two threads cross on the %s" % SIDES[one[2]])
        if knotted(dream, one):
            bad.add(i)
            why.append("a thread runs through a knot on the %s" % SIDES[one[2]])
    if too_deep(dream, threads):
        why.append("threads lie more than %d deep" % dream["depth"])
    return bad, list(dict.fromkeys(why))


def fits(dream, threads, new):
    """True when `new` can join `threads` without breaking anything."""
    return not knotted(dream, new) and not any(crosses(new, t) for t in threads) and not too_deep(dream, threads + [new])


def settled(dream, threads):
    signs = dream["signs"]
    ends = [p for t in threads for p in t[:2]]
    if sorted(ends) != list(range(len(signs))) or any(signs[t[0]] != signs[t[1]] for t in threads):
        return False
    return not troubles(dream, threads)[1]


def solutions(dream, cap=2):
    signs, out, threads = dream["signs"], [], []

    def step(used):
        if len(out) >= cap:
            return
        a = next((p for p in range(len(signs)) if p not in used), None)
        if a is None:
            out.append(sorted(list(t) for t in threads))
            return
        for b in range(a + 1, len(signs)):
            if b not in used and signs[a] == signs[b]:
                for side in (0, 1):
                    if fits(dream, threads, [a, b, side]):
                        threads.append([a, b, side])
                        step(used | {a, b})
                        threads.pop()

    step(frozenset())
    return out
