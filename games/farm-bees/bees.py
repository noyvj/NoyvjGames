"""Bee Rounds: where a bee may fly, and the shortest way for the bees to reach every flower. No DOM, no luck.

A garden is rows of characters: "F" a flower, "H" a hive (a bee starts there), "#" hedge, "." grass. Bees are numbered by their hives, read row by row.
A level gives "reach" (longest flight), optionally "hops" (flights each bee has) and "pairs" [[first square, second square], ...]: the second flower
of a pair only opens once the first has been pollinated."""

BAD = 10 ** 6


def find(garden, char):
    return [(r, c) for r, row in enumerate(garden) for c, ch in enumerate(row) if ch == char]


def lane(garden, a, b, reach):
    """The length of a straight flight from a to b, or 0 when a bee cannot make it."""
    if a == b or (a[0] != b[0] and a[1] != b[1]):
        return 0
    far = abs(a[0] - b[0]) + abs(a[1] - b[1])
    if far > reach:
        return 0
    dr, dc = (b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1])
    for i in range(1, far):
        if garden[a[0] + dr * i][a[1] + dc * i] == "#":
            return 0
    return far


class Garden:
    def __init__(self, level):
        self.level = level
        garden = level["map"]
        self.flowers = find(garden, "F")
        self.hives = find(garden, "H")
        self.index = {cell: i for i, cell in enumerate(self.flowers)}
        points = self.flowers + self.hives
        self.moves = [[(i, lane(garden, a, self.flowers[i], level["reach"])) for i in range(len(self.flowers))
                       if lane(garden, a, self.flowers[i], level["reach"])] for a in points]
        self.after = {self.index[tuple(b)]: self.index[tuple(a)] for a, b in level.get("pairs", [])}
        self.hops = level.get("hops")
        self.full = (1 << len(self.flowers)) - 1
        self.memo = {}

    def start(self):
        n = len(self.flowers)
        return 0, tuple(n + i for i in range(len(self.hives))), tuple(self.hops or ())

    def state(self, flights):
        """(flowers done, where each bee is, flights each has left) after a legal list of [bee, r, c], or None."""
        done, at, left = self.start()
        at, left = list(at), list(left)
        for bee, r, c in flights:
            target = self.index.get((r, c))
            if (target is None or not 0 <= bee < len(at) or done >> target & 1 or (left and left[bee] < 1)
                    or all(i != target for i, _ in self.moves[at[bee]]) or (target in self.after and not done >> self.after[target] & 1)):
                return None
            done |= 1 << target
            at[bee] = target
            if left:
                left[bee] -= 1
        return done, tuple(at), tuple(left)

    def rest(self, state):
        """(fewest squares still to fly, next (bee, flower)), or (BAD, None) when some flower can no longer be reached."""
        done, at, left = state
        if done == self.full:
            return 0, None
        found = self.memo.get(state)
        if found is not None:
            return found
        best = (BAD, None)
        for bee, here in enumerate(at):
            if left and left[bee] < 1:
                continue
            for target, far in self.moves[here]:
                if done >> target & 1 or far >= best[0] or (target in self.after and not done >> self.after[target] & 1):
                    continue
                after = (done | 1 << target, at[:bee] + (target,) + at[bee + 1:], left[:bee] + (left[bee] - 1,) + left[bee + 1:] if left else left)
                total = far + self.rest(after)[0]
                if total < best[0]:
                    best = (total, (bee, target))
        self.memo[state] = best
        return best

    def round(self, flights=()):
        """A shortest full list of flights beginning with `flights`, or None."""
        state = self.state(flights)
        if state is None or self.rest(state)[0] >= BAD:
            return None
        out = [list(f) for f in flights]
        while state[0] != self.full:
            bee, target = self.rest(state)[1]
            out.append([bee, *self.flowers[target]])
            state = self.state(out)
        return out

    def length(self, flights):
        at = list(self.hives)
        total = 0
        for bee, r, c in flights:
            total += abs(at[bee][0] - r) + abs(at[bee][1] - c)
            at[bee] = (r, c)
        return total
