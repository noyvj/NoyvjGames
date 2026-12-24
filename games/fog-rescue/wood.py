"""Fog Rescue -- the rules of one wood. Everything here is a pure function of the wood's data and the lanterns lit: no clock, no random, no DOM.

A wood's data is a dictionary (see woods_1.py): a `map` (list of equal-length strings), `glow` (how far a lit lantern can be seen), `reach` (how far
the flame can jump), `names` (one traveller id per `t`, in reading order) and `par` (the fewest lanterns that bring everyone home).

Map letters:  #  trees        .  path          H  the cabin (its porch lamp is a lantern)    *  lantern    @  the lantern your flame starts on
              f  Fawn         t  Traveller     o  Owl                                        x  Fox        l  Lamb
Everything that is not `#` is open path. Distances are counted in steps along open paths, except the Owl's, which are counted over the trees.

A state is a tuple: (number of the lit lantern, cell of creature 0, cell of creature 1, ...). A cell is row * width + column.
"""

from collections import deque

KINDS = ("fawn", "traveller", "owl", "fox", "lamb")
LETTERS = {"f": "fawn", "t": "traveller", "o": "owl", "x": "fox", "l": "lamb"}
STEPS = ((0, -1), (1, 0), (0, 1), (-1, 0))       # north, east, south, west: the order that settles every tie
TRAVELLER_STRIDE = 3
OWL_GLIDE = 2
FOX_GAP = 2
FAR = 999


class Wood:
    def __init__(self, data):
        self.data = data
        rows = data["map"]
        self.h, self.w = len(rows), len(rows[0])
        assert all(len(r) == self.w for r in rows), data.get("id")
        self.glow, self.reach = data["glow"], data["reach"]
        self.open, self.lanterns, self.starts, self.kinds = set(), [], [], []
        self.cabin = self.start = None
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                cell = r * self.w + c
                if ch == "#":
                    continue
                self.open.add(cell)
                if ch in "H*@":
                    if ch == "H":
                        self.cabin = cell
                    if ch == "@":
                        self.start = len(self.lanterns)
                    self.lanterns.append(cell)
                elif ch in LETTERS:
                    self.kinds.append(LETTERS[ch])
                    self.starts.append(cell)
        self.names = list(data.get("names", []))
        self.near = {cell: self._neighbours(cell) for cell in self.open}
        self.dist = {cell: self._distances(cell) for cell in self.open}
        self.links = [[j for j, b in enumerate(self.lanterns) if j != i and self.dist[a].get(b, FAR) <= self.reach]
                      for i, a in enumerate(self.lanterns)]
        self._walks = {}

    # ---- the ground ----------------------------------------------------------------------------------------------------
    def rc(self, cell):
        return divmod(cell, self.w)

    def name_of(self, cell):
        """A cell in words, such as B3: the column letter and the row number."""
        r, c = self.rc(cell)
        return "%s%d" % ("ABCDEFGHIJ"[c], r + 1)

    def over_trees(self, a, b):
        ar, ac = self.rc(a)
        br, bc = self.rc(b)
        return abs(ar - br) + abs(ac - bc)

    def _neighbours(self, cell):
        r, c = self.rc(cell)
        out = []
        for dc, dr in STEPS:
            x, y = c + dc, r + dr
            if 0 <= x < self.w and 0 <= y < self.h and y * self.w + x in self.open:
                out.append(y * self.w + x)
        return out

    def _distances(self, source):
        seen = {source: 0}
        todo = deque([source])
        while todo:
            a = todo.popleft()
            for b in self.near[a]:
                if b not in seen:
                    seen[b] = seen[a] + 1
                    todo.append(b)
        return seen

    def lit_cells(self, lantern):
        """The tiles the lit lantern's glow covers (what a lost one can see it from)."""
        here = self.lanterns[lantern]
        return sorted(cell for cell, d in self.dist[here].items() if d <= self.glow)

    def sees(self, kind, pos, lantern):
        here = self.lanterns[lantern]
        if kind == "owl":
            return self.over_trees(pos, here) <= OWL_GLIDE
        return self.dist[pos].get(here, FAR) <= self.glow

    # ---- walking -------------------------------------------------------------------------------------------------------
    def toward(self, pos, goal, steps, gap=0):
        """The tiles walked from pos toward goal: at most `steps`, stopping `gap` steps short and stopping for good at the cabin."""
        trail = []
        away = self.dist[goal]
        while len(trail) < steps and away.get(pos, FAR) > gap:
            pos = next(n for n in self.near[pos] if away.get(n, FAR) == away[pos] - 1)
            trail.append(pos)
            if pos == self.cabin:
                break
        return trail

    def back_off(self, pos, goal):
        """The Fox stepping away from a lamp that is closer than FOX_GAP, as far as there is room."""
        trail = []
        away = self.dist[goal]
        while away[pos] < FOX_GAP:
            further = [n for n in self.near[pos] if away.get(n, FAR) == away[pos] + 1]
            if not further:
                break
            pos = further[0]
            trail.append(pos)
            if pos == self.cabin:
                break
        return trail

    def walk(self, kind, pos, lantern):
        """The tiles a creature of this kind walks when this lantern is lit (the Lamb is not here: it follows others). [] = stays."""
        key = (kind, pos, lantern)
        if key not in self._walks:
            trail = []
            here = self.lanterns[lantern]
            if pos != self.cabin and kind != "lamb" and self.sees(kind, pos, lantern):
                if kind == "owl":
                    trail = [] if pos == here else [here]       # it glides straight there, over everything
                elif kind == "fawn":
                    trail = self.toward(pos, here, FAR)
                elif kind == "traveller":
                    trail = self.toward(pos, here, TRAVELLER_STRIDE)
                elif self.dist[pos][here] > FOX_GAP:
                    trail = self.toward(pos, here, FAR, FOX_GAP)
                else:
                    trail = self.back_off(pos, here)
            self._walks[key] = tuple(trail)
        return self._walks[key]

    def followed(self, index, positions):
        """Which creature the Lamb at `index` goes after: the nearest other one it can hear (within the glow distance), or None."""
        pos = positions[index]
        best = None
        for j, other in enumerate(positions):
            if j == index or self.kinds[j] == "lamb":
                continue
            d = self.dist[pos].get(other, FAR)
            if d <= self.glow and (best is None or d < best[0]):
                best = (d, j)
        return None if best is None else best[1]

    # ---- states --------------------------------------------------------------------------------------------------------
    def first_state(self):
        return (self.start,) + tuple(self.starts)

    def home(self, state):
        return all(p == self.cabin for p in state[1:])

    def light(self, state, lantern):
        """(new state, trails) after moving the flame to `lantern`, or None when it is out of reach or already lit."""
        if not isinstance(lantern, int) or not 0 <= lantern < len(self.lanterns) or lantern not in self.links[state[0]]:
            return None
        positions = list(state[1:])
        trails = []
        for i, kind in enumerate(self.kinds):
            trail = self.walk(kind, positions[i], lantern)
            trails.append(trail)
            if trail:
                positions[i] = trail[-1]
        for i, kind in enumerate(self.kinds):
            if kind == "lamb" and positions[i] != self.cabin:
                j = self.followed(i, positions)
                if j is not None:
                    trails[i] = tuple(self.toward(positions[i], positions[j], FAR))
                    if trails[i]:
                        positions[i] = trails[i][-1]
        return (lantern,) + tuple(positions), trails

    def play(self, lanterns):
        """The state after lighting these lanterns in turn from the start, or None if one of them is not allowed."""
        state = self.first_state()
        for lantern in lanterns:
            step = self.light(state, lantern)
            if step is None:
                return None
            state = step[0]
        return state
