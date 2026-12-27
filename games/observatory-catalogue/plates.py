"""The plates. No DOM. A plate is a 7 by 7 grid of dots [column, row, size]. The telescope never points quite the same way twice: a night's "off"
[across, down] is how far that plate must be slid to lie on night 1, so a dot at (x, y) on the plate sits at (x + across, y + down) in the sky."""

SIZE = 7
SHIFTS = (-1, 0, 1)


def inside(x, y):
    return 0 <= x < SIZE and 0 <= y < SIZE


def aligned(plate, off):
    """{sky position: dot size} for one plate slid by `off`."""
    return {(x + off[0], y + off[1]): size for x, y, size in plate}


def lined_up(plates, night, off):
    """How many of night 1's dots lie on a dot of `night` when it is slid by `off`."""
    there = aligned(plates[night], off)
    return sum(1 for x, y, _ in plates[0] if (x, y) in there)


def best_offs(plates, night):
    """The slides that line up the most dots."""
    scores = {(dx, dy): lined_up(plates, night, (dx, dy)) for dx in SHIFTS for dy in SHIFTS}
    top = max(scores.values())
    return [off for off, score in scores.items() if score == top]


def sort_things(plates, offs):
    """With every plate slid into place: (fixed sky positions, {night: loose sky positions}). A fixed thing is on every plate that can see its
    place (at least two of them); everything else is loose."""
    skies = [aligned(p, off) for p, off in zip(plates, offs)]
    fixed = set()
    for spot in set().union(*skies):
        seeing = [n for n, off in enumerate(offs) if inside(spot[0] - off[0], spot[1] - off[1])]
        if len(seeing) >= 2 and all(spot in skies[n] for n in seeing):
            fixed.add(spot)
    return fixed, [sorted(set(sky) - fixed) for sky in skies]


def tracks(plates, offs):
    """Every straight, steady path through one loose dot on every night."""
    loose = sort_things(plates, offs)[1]
    out = []
    for start in loose[0]:
        for second in loose[1]:
            vx, vy = second[0] - start[0], second[1] - start[1]
            if (vx, vy) == (0, 0):
                continue
            path = [(start[0] + n * vx, start[1] + n * vy) for n in range(len(plates))]
            if all(path[n] in loose[n] for n in range(len(plates))):
                out.append(path)
    return out


def flickering(plates, offs):
    """Fixed places whose dot changes size from night to night."""
    skies = [aligned(p, off) for p, off in zip(plates, offs)]
    fixed = sort_things(plates, offs)[0]
    return sorted(s for s in fixed if len({sky[s] for sky in skies if s in sky}) > 1)
