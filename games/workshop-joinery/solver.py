"""Workshop Joinery: an exact-cover solver. Pieces may be turned (not flipped); every square of the frame is filled exactly once. No DOM."""


def normal(cells):
    """Cells moved so the first one in reading order sits at (0, 0)."""
    cells = sorted(cells)
    r0, c0 = cells[0]
    return tuple((r - r0, c - c0) for r, c in cells)


def turn(cells, turns):
    """Cells turned a quarter clockwise `turns` times."""
    for _ in range(turns % 4):
        cells = [(c, -r) for r, c in cells]
    return normal(cells)


def rotations(cells):
    return [turn(cells, t) for t in range(4)]


def parse(picture):
    """A level picture (one letter per square, "." outside) -> (frame squares, {letter: its squares})."""
    pieces = {}
    for r, row in enumerate(picture):
        for c, letter in enumerate(row):
            if letter != ".":
                pieces.setdefault(letter, []).append((r, c))
    return frozenset(s for cells in pieces.values() for s in cells), pieces


def solve(frame, pieces, placed=None, limit=1):
    """Up to `limit` ways to finish the frame. `pieces` is {letter: squares (any orientation)}; `placed` {letter: squares} stay where they
    are. Each result is {letter: (row, col, turns)}-free: just {letter: tuple of squares}."""
    placed = {k: tuple(v) for k, v in (placed or {}).items()}
    filled = {s for cells in placed.values() for s in cells}
    free = set(frame) - filled
    shapes = {k: list(dict.fromkeys(rotations(v))) for k, v in pieces.items() if k not in placed}
    out = []

    def fill(free, left, done):
        if not free:
            out.append(dict(done))
            return len(out) >= limit
        r, c = min(free)
        seen = set()
        for letter in left:
            for shape in shapes[letter]:
                if shape in seen:           # two identical pieces give one answer, not two
                    continue
                seen.add(shape)
                squares = [(r + dr, c + dc) for dr, dc in shape]
                if all(s in free for s in squares):
                    done[letter] = tuple(squares)
                    if fill(free - set(squares), [x for x in left if x != letter], done):
                        return True
                    del done[letter]
        return False

    fill(frozenset(free), sorted(shapes), placed)
    return out
