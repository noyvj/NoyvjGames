"""Last Line -- the fixed half of a map: a braided hedge maze with a centre chamber and gates, a pure function of (seed, params).

`skeleton(seed, params)` builds everything except the tower pads (pads.py places those, because it looks at where the routes go).
The living part, which connectors are hedge on a given wave, is hedge.py."""

import seed as noyvj_seed

from grid import DIRS, idx, is_connector, is_room, neighbours, xy

DEFAULT_PARAMS = {"size": 21, "gates": 1, "braid": 55, "pads": 14, "high": 0, "growth": 180, "period": 3}
MIN_SIZE, MAX_SIZE = 11, 25


def clean_params(params=None):
    """The defaults with any valid overrides. `braid` is the percent of dead ends opened, `growth` the per-mille chance that a connector differs
    from the base maze in a given epoch and `period` the waves an epoch lasts."""
    out = dict(DEFAULT_PARAMS)
    for key, value in (params or {}).items():
        if key in out and isinstance(value, int) and not isinstance(value, bool):
            out[key] = value
    out["size"] = max(MIN_SIZE, min(MAX_SIZE, out["size"])) | 1
    out["gates"] = max(1, min(3, out["gates"]))
    out["period"] = max(1, out["period"])
    out["growth"] = max(0, min(500, out["growth"]))
    return out


class Maze:
    """One generated map. `base_open` holds the connectors that are open in the untouched maze; `hedgeable` every connector the hedge may move."""

    def __init__(self, seed_text, params):
        self.seed = seed_text
        self.params = params
        self.size = params["size"]
        self.centre = idx(self.size, self.size // 2, self.size // 2)
        self.chamber = frozenset()
        self.rooms = []
        self.gates = []
        self.base_open = set()
        self.hedgeable = []
        self.pads = []
        self.high = frozenset()
        self.cache = {}                  # wave -> closed connectors (hedge.py fills it)
        self.adj = {}

    def fixed_open(self):
        return set(self.rooms) | set(self.chamber) | set(self.gates)

    def finish(self):
        """Work out which cells can ever be walked and their neighbours. Call again after pads change."""
        pads = set(self.pads)
        walkable = self.fixed_open() | {c for c in self.hedgeable if c not in pads}
        self.adj = {i: tuple(n for n in neighbours(self.size, i) if n in walkable) for i in walkable}
        self.cache = {}


def _carve(maze, rng):
    """Recursive backtracker over the room lattice (iterative, so no recursion limit matters)."""
    size = maze.size
    start = idx(size, 1, 1)
    seen = {start}
    stack = [start]
    while stack:
        here = stack[-1]
        x, y = xy(size, here)
        options = []
        for dx, dy in DIRS:
            nx, ny = x + 2 * dx, y + 2 * dy
            if 0 < nx < size - 1 and 0 < ny < size - 1 and idx(size, nx, ny) not in seen:
                options.append((idx(size, x + dx, y + dy), idx(size, nx, ny)))
        if not options:
            stack.pop()
            continue
        wall, room = options[rng.below(len(options))]
        maze.base_open.add(wall)
        seen.add(room)
        stack.append(room)


def _braid(maze, rng):
    """Open a share of the dead ends so there are loops, and so more than one way round."""
    size = maze.size

    def links(room):
        return [n for n in neighbours(size, room) if is_connector(size, n)]

    dead = [r for r in maze.rooms if sum(n in maze.base_open for n in links(r)) == 1]
    rng.shuffle(dead)
    for room in dead[: len(dead) * maze.params["braid"] // 100]:
        closed = [n for n in links(room) if n not in maze.base_open]
        if closed and sum(n in maze.base_open for n in links(room)) == 1:
            maze.base_open.add(closed[rng.below(len(closed))])


def _gates(maze, rng):
    """One gate per side at most, never next to a corner."""
    size = maze.size
    sides = rng.shuffled([0, 1, 2, 3])[: maze.params["gates"]]
    spots = list(range(3, size - 3, 2))
    out = []
    for side in sides:
        p = spots[rng.below(len(spots))]
        out.append(idx(size, *((p, 0), (size - 1, p), (p, size - 1), (0, p))[side]))
    return out


def skeleton(seed_text, params=None):
    params = clean_params(params)
    maze = Maze(str(seed_text), params)
    rng = noyvj_seed.Rng(maze.seed).fork("maze")
    size = maze.size
    cx, cy = xy(size, maze.centre)
    maze.chamber = frozenset(idx(size, cx + dx, cy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
    maze.rooms = [i for i in range(size * size) if is_room(size, i)]
    _carve(maze, rng)
    _braid(maze, rng)
    maze.gates = _gates(maze, rng)
    maze.hedgeable = [i for i in range(size * size) if is_connector(size, i) and i not in maze.chamber]
    maze.finish()
    return maze
