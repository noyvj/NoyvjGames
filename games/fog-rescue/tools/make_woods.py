#!/usr/bin/env python3
"""Developer tool (never loaded by the page): draw woods and keep the best, then write them into woods_1.py .. woods_5.py.

    /usr/bin/python3 games/fog-rescue/tools/make_woods.py [chapter ...]

For each wood in SPECS it makes many random maps from a fixed seed (so a run gives the same woods), throws away every one that is unfair or too easy
and keeps the one with the most to think about. "Fair" and "too easy" are the checks in `judge` below; the tests check the finished data again, so
hand edits to woods_*.py are welcome as long as the tests stay green (run tools/solve.py to read a wood's par)."""

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import solver  # noqa: E402
import wood    # noqa: E402

HERE = Path(__file__).resolve().parent.parent
CHAPTERS = ("The Edge", "The Orchard", "The Bog", "The Old Road", "The Heart of the Wood")

NAMES = [
    ["The First Lantern", "The Tinker's Path", "Two Under the Birches", "Ditch and Stile", "The Split Oak", "Frost Hollow", "The Long Hedge",
     "Last Field Before Town"],
    ["The Owl's Gate", "Windfall Rows", "Cider Shed", "The Ladder Tree", "Bee Boles", "Pear Walk", "Scarecrow Corner", "The Old Press"],
    ["Black Water", "Reed Steps", "The Sunken Cart", "Peat Banks", "Heron Post", "The Narrow Plank", "Mist Pools", "The Drowned Gate"],
    ["Milestone Seven", "The Toll Arch", "Drovers' Rest", "The Broken Bridge", "Fox Bank", "The Wool Road", "Gibbet Oak", "Coach and Lamps"],
    ["Where the Roads Meet", "The Hollow Crown", "Moss Stair", "The Deep Ring", "Five Lights", "The Quiet Choir", "The Keeper's Round",
     "Home Before Dawn"],
]

# Per wood: creatures (a letter each, travellers by id), width, height, share of trees, lanterns besides the cabin, glow, reach, par from, par to.
F, T, O, X, L = "f", "t", "o", "x", "l"
SPECS = [
    [([F], 5, 4, .20, 3, 3, 3, 3, 3), (["t:bryn"], 5, 4, .22, 3, 3, 3, 3, 3), ([F, "t:odile"], 5, 5, .22, 4, 3, 3, 3, 4),
     ([F, "t:tam"], 5, 5, .25, 4, 3, 3, 3, 4), ([F, "t:mags"], 6, 5, .25, 5, 3, 3, 4, 5), ([F, "t:bryn"], 6, 5, .25, 5, 3, 3, 4, 5),
     (["t:odile", "t:tam"], 6, 5, .25, 5, 3, 3, 4, 6), ([F, "t:ivo", "t:mags"], 6, 6, .25, 5, 3, 3, 5, 6)],
    [([O], 5, 5, .35, 4, 2, 4, 3, 4), ([O, F], 5, 5, .30, 4, 2, 3, 3, 4), ([O, "t:nell"], 6, 5, .30, 5, 3, 3, 4, 5),
     ([O, F, "t:ivo"], 6, 5, .30, 5, 3, 3, 4, 5), ([O, "t:corin", F], 6, 6, .30, 6, 3, 3, 4, 6), ([O, O, "t:nell"], 6, 6, .30, 6, 3, 3, 4, 6),
     ([O, F, "t:sefa"], 6, 6, .30, 6, 3, 3, 5, 6), ([O, F, "t:corin", "t:nell"], 6, 6, .28, 6, 3, 3, 5, 7)],
    [([F, "t:pim"], 6, 6, .36, 6, 2, 2, 4, 6), ([O, "t:sefa"], 6, 6, .36, 6, 2, 2, 4, 6), ([F, "t:juno"], 6, 6, .38, 6, 3, 2, 5, 6),
     ([F, O, "t:pim"], 6, 6, .36, 6, 3, 2, 5, 7), (["t:juno", "t:hollis"], 7, 6, .36, 7, 2, 2, 5, 7), ([F, O, "t:sefa"], 7, 6, .36, 7, 3, 2, 5, 7),
     ([F, "t:hollis", "t:pim"], 7, 6, .34, 7, 3, 2, 6, 8), ([F, O, "t:juno", "t:corin"], 7, 6, .34, 7, 3, 3, 6, 8)],
    [([X], 6, 5, .25, 6, 3, 3, 3, 5), ([L, F], 6, 5, .28, 5, 3, 3, 3, 5), ([X, "t:agathe"], 6, 6, .25, 6, 3, 3, 4, 6),
     ([L, "t:pim", O], 6, 6, .30, 6, 3, 3, 4, 6), ([X, F, "t:agathe"], 7, 6, .28, 7, 3, 3, 5, 7), ([X, L, "t:hollis"], 7, 6, .28, 7, 3, 3, 5, 7),
     ([X, L, "t:pim", O], 7, 6, .28, 7, 3, 3, 5, 8), ([X, L, F, "t:agathe"], 7, 6, .28, 7, 3, 3, 6, 8)],
    [([F, O, X, L, "t:corin"], 7, 6, .26, 7, 3, 3, 4, 7), ([F, O, X, L, "t:bryn"], 7, 6, .28, 7, 3, 3, 5, 7),
     ([F, O, X, L, "t:odile"], 7, 6, .28, 8, 3, 3, 5, 8), ([F, O, X, L, "t:pim"], 7, 6, .30, 8, 3, 3, 6, 8),
     ([F, O, X, L, "t:corin"], 7, 7, .28, 8, 3, 3, 6, 9), ([F, O, X, L, "t:ivo", "t:mags"], 7, 7, .28, 8, 3, 3, 6, 9),
     ([F, O, X, L, "t:tam", "t:sefa"], 7, 7, .30, 8, 3, 3, 7, 10), ([F, O, X, L, "t:agathe", "t:corin"], 7, 7, .28, 9, 3, 3, 7, 11)],
]


def within(ground, source, steps):
    """The open tiles no more than `steps` from source."""
    seen, edge = {source}, [source]
    for _ in range(steps):
        edge = [(c + dc, r + dr) for c, r in edge for dc, dr in wood.STEPS if (c + dc, r + dr) in ground and (c + dc, r + dr) not in seen]
        seen.update(edge)
    return seen


def draw(rng, spec):
    """One random map, or None if the draw does not make a fair wood."""
    creatures, w, h, trees, lamps, glow, reach, _lo, _hi = spec
    cells = [(c, r) for r in range(h) for c in range(w)]
    closed = set(rng.sample(cells, int(len(cells) * trees)))
    open_cells = [p for p in cells if p not in closed]
    edge = [(c, r) for c, r in open_cells if c in (0, w - 1) or r in (0, h - 1)]
    if not edge:
        return None
    cabin = rng.choice(edge)
    chosen = [cabin]
    spots = [p for p in open_cells if p != cabin]
    rng.shuffle(spots)
    ground = set(open_cells)
    while len(chosen) <= lamps:
        # Each new lantern is within the flame's reach of one already standing, so none is left out.
        near = set()
        for q in chosen:
            near |= within(ground, q, reach)
        free = [p for p in spots if p in near and all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 1 for q in chosen)]
        if not free:
            return None
        chosen.append(rng.choice(free))
    if len(chosen) <= lamps:
        return None
    rest = [p for p in spots if p not in chosen]
    if len(rest) < len(creatures):
        return None
    homes = rng.sample(rest, len(creatures))
    grid = [["#" if (c, r) in closed else "." for c in range(w)] for r in range(h)]
    grid[cabin[1]][cabin[0]] = "H"
    for c, r in chosen[1:]:
        grid[r][c] = "*"
    start = rng.choice(chosen[1:])
    grid[start[1]][start[0]] = "@"
    names = []
    order = sorted(zip(homes, creatures), key=lambda pair: (pair[0][1], pair[0][0]))
    for (c, r), kind in order:
        grid[r][c] = kind[0]
        if kind.startswith("t:"):
            names.append(kind[2:])
    return {"map": ["".join(row) for row in grid], "glow": glow, "reach": reach, "names": names}


def with_kind(data, kind, letter):
    out = dict(data)
    out["map"] = [row.replace(kind, letter) for row in data["map"]]
    return out


def judge(data, spec):
    """(score, par) for a wood worth keeping, or None."""
    lo, hi = spec[7], spec[8]
    wd = wood.Wood(data)
    if len(wd.dist[wd.cabin]) != len(wd.open):
        return None                                               # some ground is cut off
    reached, todo = {wd.start}, [wd.start]
    while todo:
        for j in wd.links[todo.pop()]:
            if j not in reached:
                reached.add(j)
                todo.append(j)
    if len(reached) != len(wd.lanterns):
        return None                                               # a lantern the flame can never reach
    if any(wd.dist[p][wd.cabin] < 2 for p in wd.starts):
        return None
    route = solver.solve(wd, limit=30000)
    if route is None or not lo <= len(route) <= hi:
        return None
    creatures = spec[0]
    score = 0.0
    if len(creatures) > 1:
        # The lost ones must get in each other's way: together they need more lanterns than any one of them would alone.
        alone = []
        for i, kind in enumerate(wd.kinds):
            if kind == "lamb":
                continue
            state = wd.first_state()
            parked = tuple(p if j == i else wd.cabin for j, p in enumerate(state[1:]))
            solo_route = solver.solve(wd, (state[0],) + parked, limit=4000)
            solo = len(solo_route) if solo_route is not None else len(route)
            alone.append(solo)
        if alone and len(route) <= max(alone):
            if len(creatures) > 2 or spec[1] > 5:
                return None
        else:
            score += len(route) - max(alone or [0])
    if "o" in creatures:
        walker = solver.solve(wood.Wood(with_kind(data, "o", "f")), limit=30000)
        if walker is None or len(walker) != len(route):
            score += 2.5                                          # the glide over the trees matters here
    if spec[6] <= 2 or spec[3] >= .34:
        far = dict(data, reach=40)
        free = solver.solve(wood.Wood(far), limit=30000)
        if free is None or len(free) < len(route):
            score += 2.0                                          # the short reach matters here
        else:
            score -= 2.0
    if "x" in creatures and "x" in "".join(data["map"]):
        kept = solver.solve(wood.Wood(with_kind(data, "x", "f")), limit=30000)
        if kept is None or len(kept) != len(route):
            score += 1.5
    graph = solver.reachable(wd, limit=30000)
    if len(graph) > 25000:
        return None
    if solver.dead_states(wd):
        score += 0.5
    score += math.log(len(graph) + 1) * 0.6 + len(route) * 0.8
    return score, len(route)


INTRO = {(0, 0), (0, 1), (1, 0), (3, 0), (3, 1)}     # (chapter, wood): the first lantern of the route must move someone


def teaches(data):
    wd = wood.Wood(data)
    first = wd.first_state()
    return wd.light(first, solver.solve(wd)[0])[0][1:] != first[1:]


def make(chapter, index, tries=4000, keep=60):
    spec = SPECS[chapter][index]
    rng = random.Random(1000 * (chapter + 1) + index)
    best, found = None, 0
    for attempt in range(tries * 10):
        if found >= keep or (found and attempt >= tries):
            break
        data = draw(rng, spec)
        result = None if data is None else judge(data, spec)
        if result is None or ((chapter, index) in INTRO and not teaches(data)):
            continue
        found += 1
        if best is None or result[0] > best[0]:
            best = (result[0], result[1], data)
    if best is None:
        raise SystemExit("no wood for chapter %d number %d" % (chapter + 1, index + 1))
    _score, par, data = best
    return dict(data, id="c%dw%d" % (chapter + 1, index + 1), name=NAMES[chapter][index], par=par)


def write(chapter, woods):
    lines = ['"""Fog Rescue chapter %d, %s: eight woods (drawn by tools/make_woods.py, hand edits welcome while the tests stay green).' %
             (chapter + 1, CHAPTERS[chapter]), "",
             "Map letters are listed at the top of wood.py. `par` is the fewest lanterns that bring everyone home (proved by the tests).", '"""', "", "WOODS = ("]
    for data in woods:
        lines.append('    {"id": "%s", "name": "%s", "par": %d, "glow": %d, "reach": %d,' %
                     (data["id"], data["name"].replace('"', "'"), data["par"], data["glow"], data["reach"]))
        lines.append('     "names": (%s),' % ("".join('"%s", ' % n for n in data["names"]).rstrip(" ")))
        rows = ", ".join('"%s"' % row for row in data["map"])
        lines.append('     "map": (%s)},' % rows)
    lines.append(")")
    (HERE / ("woods_%d.py" % (chapter + 1))).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    wanted = [int(a) - 1 for a in sys.argv[1:]] or range(5)
    for chapter in wanted:
        woods = []
        for index in range(len(SPECS[chapter])):
            data = make(chapter, index)
            woods.append(data)
            print(data["id"], data["par"], data["names"], flush=True)
        write(chapter, woods)


if __name__ == "__main__":
    main()
