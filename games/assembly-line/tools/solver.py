"""The exact search behind every medal target: the fewest parts, the least space and the lowest cost that make an order's toy.

Two ideas, both exact:
  * a cheapest-tree search over (which feeders, square, heading, item), which is the best line if pieces were allowed to overlap
    (it can only be too cheap, never too dear);
  * whenever that line puts two pieces on one square, or sends two parts over one piece, the search splits in two, each half forbidding one of
    the clashing uses, and the cheapest half is opened first. The first line with no clash is therefore the true best.
Only used by tools/build_orders.py and the tests; the game never runs it."""

import heapq
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import line  # noqa: E402
import parts  # noqa: E402

METRICS = ("parts", "space", "cost")


def weight(metric, tool_id):
    """One piece's weight: the metric first, then the other figures as tie-breaks so the stored design is tidy."""
    t = parts.TOOLS[tool_id]
    space, cost = t["span"], t["cost"]
    if metric == "parts":
        return 1000000 + cost * 100 + space
    if metric == "space":
        return space * 1000000 + cost * 100 + 1
    return cost * 1000000 + 10000 + space


class Search:
    def __init__(self, floor, tools, target, metric):
        self.floor, self.target = floor, target
        fixed = line.fixed_cells(floor)
        self.weights = {t: weight(metric, t) for t in tools}
        self.joiner = "joiner" in tools
        # every legal placement on each square: (tool, out, covered cells, next square)
        self.places = {}
        for cell in range(floor["w"] * floor["h"]):
            if cell in fixed:
                continue
            here = []
            for tool in tools:
                for out in range(4):
                    cells = line.covered(floor, cell, tool, out)
                    if cells is None or any(c in fixed for c in cells):
                        continue
                    here.append((tool, out, tuple(cells), line.move(floor, cell, out, parts.TOOLS[tool]["reach"])))
            self.places[cell] = here
        self.results = {}
        self.feeds = [(line.move(floor, c, d), d, raw) for c, d, raw in floor["feeders"]]

    def result(self, tool, item):
        key = (tool, item)
        if key not in self.results:
            out = item
            for op in parts.TOOLS[tool]["ops"]:
                out = parts.apply_op(op, out) if out else None
            self.results[key] = out
        return self.results[key]

    def cheapest(self, banned):
        """(cost, placements) of the cheapest overlapping-allowed line, or None. A placement is (anchor, tool, out, feeders, item)."""
        full = (1 << len(self.feeds)) - 1
        tables = {}
        for mask in sorted(range(1, full + 1), key=lambda m: bin(m).count("1")):
            best, back, queue = {}, {}, []

            def offer(state, cost, source):
                if state[0] is not None and cost < best.get(state, 1 << 60):
                    best[state] = cost
                    back[state] = source
                    heapq.heappush(queue, (cost, state))

            if mask & (mask - 1) == 0:
                cell, d, raw = self.feeds[mask.bit_length() - 1]
                offer((cell, d, raw), 0, None)
            elif self.joiner:
                self._merge(mask, tables, banned, offer)
            while queue:
                cost, state = heapq.heappop(queue)
                if cost > best[state]:
                    continue
                cell, d, item = state
                if cell == self.floor["dock"]:
                    continue
                for tool, out, _cells, nxt in self.places.get(cell, ()):
                    if tool == "joiner" or (d + 2) % 4 == out or nxt is None:
                        continue
                    made = self.result(tool, item)
                    if made is None or self._banned(banned, cell, tool, out, mask, item):
                        continue
                    offer((nxt, out, made), cost + self.weights[tool], ("step", state, tool, out))
            tables[mask] = (best, back)
        best = tables[full][0]
        ends = [(c, s) for s, c in best.items() if s[0] == self.floor["dock"] and s[2] == self.target]
        if not ends:
            return None
        cost, state = min(ends)
        placements = []
        self._trace(tables, full, state, placements)
        return cost, placements

    def _merge(self, mask, tables, banned, offer):
        sub = (mask - 1) & mask
        while sub:
            other = mask ^ sub
            if sub < other:
                sub = (sub - 1) & mask
                continue
            arrivals = {}
            for state, cost in tables[other][0].items():
                arrivals.setdefault(state[0], []).append((state, cost))
            for first, cost_a in tables[sub][0].items():
                cell, d1, a = first
                for second, cost_b in arrivals.get(cell, ()):
                    _c, d2, b = second
                    toy = parts.join(a, b)
                    if toy is None:
                        continue
                    for tool, out, _cells, nxt in self.places.get(cell, ()):
                        if tool != "joiner" or (d1 + 2) % 4 == out or (d2 + 2) % 4 == out or nxt is None:
                            continue
                        if self._banned(banned, cell, tool, out, mask, toy):
                            continue
                        offer((nxt, out, toy), cost_a + cost_b + self.weights[tool], ("join", sub, first, other, second, out))
            sub = (sub - 1) & mask

    @staticmethod
    def _banned(banned, cell, tool, out, mask, item):
        rules = banned.get((cell, tool, out))
        if not rules:
            return False
        for kind, value in rules:
            if kind == "all" or (kind == "mask" and mask == value) or (kind == "item" and item == value):
                return True
        return False

    def _trace(self, tables, mask, state, out_list):
        source = tables[mask][1][state]
        while source is not None:
            if source[0] == "step":
                _k, previous, tool, out = source
                out_list.append((previous[0], tool, out, mask, previous[2]))
                state = previous
                source = tables[mask][1][state]
            else:
                _k, sub, first, other, second, out = source
                out_list.append((first[0], "joiner", out, mask, state[2]))
                self._trace(tables, sub, first, out_list)
                self._trace(tables, other, second, out_list)
                return

    def clash(self, placements):
        """The first two uses of one square, or None."""
        seen = {}
        for p in placements:
            for c in line.covered(self.floor, p[0], p[1], p[2]):
                if c in seen:
                    return seen[c], p
                seen[c] = p
        return None


def _splits(a, b):
    """The two (placement key, rule) restrictions that between them keep every line without this clash."""
    ka, kb = a[:3], b[:3]
    if ka != kb:
        return ((ka, ("all", None)), (kb, ("all", None)))
    if a[3] != b[3]:                                                         # one piece for two different sets of feeders
        return ((ka, ("mask", a[3])), (kb, ("mask", b[3])))
    if a[4] != b[4]:                                                         # one part coming round again, changed
        return ((ka, ("item", a[4])), (kb, ("item", b[4])))
    return ((ka, ("all", None)),)


def solve(floor, tools, target, metric, limit=4000):
    """(layout, search branches) with the smallest `metric`, or (None, branches) when the order cannot be made."""
    search = Search(floor, tools, target, metric)
    order = itertools.count()
    first = search.cheapest({})
    if first is None:
        return None, 0
    heap = [(first[0], 0, next(order), {}, first[1])]
    tried = set()
    opened = 0
    while heap:
        _cost, _depth, _n, banned, placements = heapq.heappop(heap)
        opened += 1
        found = search.clash(placements)
        if found is None:
            return {p[0]: (p[1], p[2]) for p in placements}, opened
        if opened > limit:
            raise RuntimeError("search limit reached")
        for key, rule in _splits(*found):
            more = dict(banned)
            more[key] = banned.get(key, frozenset()) | {rule}
            seal = frozenset(more.items())
            if seal in tried:
                continue
            tried.add(seal)
            got = search.cheapest(more)
            if got is not None:
                heapq.heappush(heap, (got[0], -len(more), next(order), more, got[1]))
    return None, opened
