"""Dry Furrows: how water runs through dug channels, and the shortest set of channels that reaches every bed. No DOM, no luck.

A plot is rows of characters: "S" the spring, "B" a bed, "#" rock, "." ground. `heights` is rows of digits or None; when given, water only runs
level or downhill."""

import heapq


def neighbours(plot, cell):
    r, c = cell
    for dr, dc in ((-1, 0), (0, 1), (1, 0), (0, -1)):
        if 0 <= r + dr < len(plot) and 0 <= c + dc < len(plot[0]):
            yield r + dr, c + dc


def find(plot, char):
    return [(r, c) for r, row in enumerate(plot) for c, ch in enumerate(row) if ch == char]


def runs(heights, a, b):
    """True when water can run from square a to square b."""
    return heights is None or int(heights[b[0]][b[1]]) <= int(heights[a[0]][a[1]])


def flow(plot, heights, dug):
    """The wet channel squares, in the order the water reaches them."""
    spring = find(plot, "S")[0]
    seen, queue = [], [spring]
    for cell in queue:
        for other in neighbours(plot, cell):
            if other in dug and other not in seen and runs(heights, cell, other):
                seen.append(other)
                queue.append(other)
    return seen


def watered(plot, heights, dug):
    wet = set(flow(plot, heights, dug)) | set(find(plot, "S"))
    return {bed for bed in find(plot, "B") if any(n in wet for n in neighbours(plot, bed))}


def shortest(plot, heights=None):
    """The fewest channel squares that water every bed (a set of cells), or None. Exact: a tree from the spring, built bed set by bed set."""
    spring, beds = find(plot, "S")[0], find(plot, "B")
    nodes = [spring] + find(plot, ".")
    touch = {v: sum(1 << i for i, b in enumerate(beds) if b in set(neighbours(plot, v))) for v in nodes}
    children = {v: [u for u in neighbours(plot, v) if u in touch and u != spring and runs(heights, v, u)] for v in nodes}
    parents = {v: [] for v in nodes}
    for v in nodes:
        for u in children[v]:
            parents[u].append(v)
    full = (1 << len(beds)) - 1
    cost = [{} for _ in range(full + 1)]       # cost[set][v]: squares in the smallest tree rooted at v reaching that set of beds
    how = [{} for _ in range(full + 1)]
    for want in range(1, full + 1):
        here, back = cost[want], how[want]
        for v in nodes:
            if want & touch[v] == want:
                here[v], back[v] = 1, ("touch",)
            part = (want - 1) & want
            while part:
                rest = want ^ part
                if part > rest and v in cost[part] and v in cost[rest]:
                    total = cost[part][v] + cost[rest][v] - 1
                    if total < here.get(v, 10 ** 6):
                        here[v], back[v] = total, ("join", part, rest)
                part = (part - 1) & want
        heap = [(n, v) for v, n in here.items()]
        heapq.heapify(heap)
        while heap:
            n, u = heapq.heappop(heap)
            if n > here[u]:
                continue
            for v in parents[u]:
                if n + 1 < here.get(v, 10 ** 6):
                    here[v], back[v] = n + 1, ("down", u)
                    heapq.heappush(heap, (n + 1, v))
    if spring not in cost[full]:
        return None
    used, todo = set(), [(full, spring)]
    while todo:
        want, v = todo.pop()
        used.add(v)
        step = how[want][v]
        if step[0] == "down":
            todo.append((want, step[1]))
        elif step[0] == "join":
            todo += [(step[1], v), (step[2], v)]
    used.discard(spring)
    return used
