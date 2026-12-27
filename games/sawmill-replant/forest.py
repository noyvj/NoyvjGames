"""Replanting Map's land and solver. Pure Python, no DOM, no clock, no luck.

A map is a list of rows: "." open ground, "s" stump (a sapling may go here), "t" old tree, "r" rock, "C" the cabin, "E" a trail marker on the
forest edge, "0" to "8" a post stone that counts the saplings in the eight squares around it. Saplings never stand side by side, the cabin keeps a
walking path (up, down, left, right over open ground and bare stumps) to every trail marker, and every post stone's number is met."""

from collections import deque

WALKABLE = ".sCE"


def cells(grid, chars):
    return [(r, c) for r, row in enumerate(grid) for c, ch in enumerate(row) if ch in chars]


def posts(grid):
    return [((r, c), int(grid[r][c])) for r, c in cells(grid, "012345678")]


def near(cell):
    r, c = cell
    return ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))


def around(cell):
    r, c = cell
    return [(r + dr, c + dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc]


def walk(grid, planted):
    """{cell reachable from the cabin: the cell it was reached from}."""
    start = cells(grid, "C")[0]
    back = {start: None}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        for r, c in near(here):
            if (r, c) not in back and 0 <= r < len(grid) and 0 <= c < len(grid[0]) and grid[r][c] in WALKABLE and (r, c) not in planted:
                back[(r, c)] = here
                queue.append((r, c))
    return back


def trails(grid, planted):
    """(squares on a shortest path to each reachable marker, markers cut off)."""
    back = walk(grid, planted)
    path, cut = set(), []
    for marker in cells(grid, "E"):
        if marker not in back:
            cut.append(marker)
            continue
        here = marker
        while here:
            path.add(here)
            here = back[here]
    return path, cut


def crowded(planted):
    return sorted(cell for cell in planted if any(n in planted for n in near(cell)))


def counts(grid, planted):
    """[(post cell, number wanted, saplings around it now)]."""
    return [(cell, want, sum(1 for n in around(cell) if n in planted)) for cell, want in posts(grid)]


def fits(grid, planted):
    return not crowded(planted) and not trails(grid, planted)[1] and all(want == have for _, want, have in counts(grid, planted))


def solve(grid, fixed=(), need=0):
    """A planting of at least `need` saplings that includes `fixed` and breaks no rule, or None. The most saplings found first wins."""
    fixed = set(fixed)
    stumps = cells(grid, "s")
    stones = posts(grid)
    if not fixed <= set(stumps) or crowded(fixed) or trails(grid, fixed)[1]:
        return None
    free = [s for s in stumps if s not in fixed and not any(n in fixed for n in near(s))]

    def search(at, planted):
        for cell, want in stones:
            have = sum(1 for n in around(cell) if n in planted)
            if have > want or have + sum(1 for n in free[at:] if n in around(cell)) < want:
                return None
        if at == len(free):
            return set(planted) if len(planted) >= need else None
        if len(planted) + len(free) - at < need:
            return None
        cell = free[at]
        if not any(n in planted for n in near(cell)):
            planted.add(cell)
            found = None if trails(grid, planted)[1] else search(at + 1, planted)
            planted.discard(cell)
            if found:
                return found
        return search(at + 1, planted)

    return search(0, set(fixed))


def most(grid):
    """The largest number of saplings the land can take, or -1 when no planting fits at all."""
    best = -1
    while True:
        found = solve(grid, need=best + 1)
        if found is None:
            return best
        best = len(found)
