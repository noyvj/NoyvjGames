"""Last Line -- where the tower pads (stone plinths) go, and `base_maze`, the whole fixed map.

A pad replaces a connector that is hedge in the base maze, so it always stands between two corridors and never takes a passage away. Pads are
chosen against the routes of the first dozen waves (worked out before any pad exists), so they cover the places enemies really walk; a few are
kept for the ring round the tower, where every route ends."""

import hedge
import maze as maze_mod
from grid import dist2, is_connector, xy

PAD_RANGE2 = 2.6 ** 2
SAMPLE_WAVES = 12
RING_PADS = 4
CHECK_WAVES = 24


def _near(size, pad, cells):
    at = xy(size, pad)
    return [c for c in cells if dist2(at, xy(size, c)) <= PAD_RANGE2]


def _sample_weights(maze, waves):
    weight = {}
    for wave in range(1, waves + 1):
        for path in hedge.routes(maze, hedge.state(maze, wave)):
            for cell in path:
                weight[cell] = weight.get(cell, 0) + 1
    return weight


def _pick(maze, candidates, cover, weight, count, chosen, hits):
    """Greedy: each pick is the candidate that adds the most route time, counting a second or third cover for less."""
    size = maze.size
    for min_gap in (3, 2, 1):
        while len(chosen) < count:
            best, best_score = None, 0
            for pad in candidates:
                at = xy(size, pad)
                if pad in chosen or any(abs(at[0] - xy(size, o)[0]) + abs(at[1] - xy(size, o)[1]) < min_gap for o in chosen):
                    continue
                score = sum(weight[c] * 6 // (1 + 2 * hits.get(c, 0)) for c in cover[pad])
                if score > best_score:
                    best, best_score = pad, score
            if best is None:
                break
            chosen.append(best)
            for c in cover[best]:
                hits[c] = hits.get(c, 0) + 1


def _useless(maze):
    seen = set()
    for wave in range(1, CHECK_WAVES + 1):
        for path in hedge.routes(maze, hedge.state(maze, wave)):
            seen.update(path)
    return [p for p in maze.pads if not _near(maze.size, p, seen)]


def place_pads(maze):
    size = maze.size
    weight = _sample_weights(maze, SAMPLE_WAVES)
    candidates = [c for c in maze.hedgeable if c not in maze.base_open and is_connector(size, c)]
    cover = {pad: _near(size, pad, weight) for pad in candidates}
    cx, cy = xy(size, maze.centre)
    ring = [p for p in candidates if max(abs(xy(size, p)[0] - cx), abs(xy(size, p)[1] - cy)) <= 4]
    chosen, hits = [], {}
    want = maze.params["pads"]
    _pick(maze, ring, cover, weight, min(RING_PADS, want), chosen, hits)
    _pick(maze, candidates, cover, weight, want, chosen, hits)
    if len(chosen) < want:                                    # a small map whose routes crowd one side: fill from the other corridors
        everywhere = dict.fromkeys(maze.rooms + sorted(maze.base_open), 1)
        for c, n in weight.items():
            everywhere[c] = everywhere.get(c, 0) + n * 4
        _pick(maze, candidates, {pad: _near(size, pad, everywhere) for pad in candidates}, everywhere, want, chosen, hits)
    maze.pads = sorted(chosen)
    maze.finish()
    for _ in range(3):
        bad = _useless(maze)
        if not bad:
            break
        keep = [p for p in maze.pads if p not in bad]
        weight = _sample_weights(maze, CHECK_WAVES)
        cover = {pad: _near(size, pad, weight) for pad in candidates}
        hits = {}
        for pad in keep:
            for c in cover.get(pad, ()):
                hits[c] = hits.get(c, 0) + 1
        _pick(maze, [c for c in candidates if c not in bad], cover, weight, want, keep, hits)
        if len(keep) < want:
            break                                             # nothing better exists: keep the pads as they were
        maze.pads = sorted(keep)
        maze.finish()
    cx_cy = xy(size, maze.centre)
    by_far = sorted(maze.pads, key=lambda p: (-dist2(xy(size, p), cx_cy), p))
    maze.high = frozenset(by_far[1::2][: maze.params["high"]])


def base_maze(seed_text, params=None):
    """The fixed map for a seed: maze, chamber, gates and pads."""
    maze = maze_mod.skeleton(seed_text, params)
    place_pads(maze)
    return maze


def ascii_map(maze, closed=None, wave=1):
    """A text picture of the map for the tools and tests: # hedge, . open, digits gates, T tower, P pad (H high), * the route."""
    closed = hedge.state(maze, wave) if closed is None else closed
    walk = {c for c in maze.adj if c not in closed}
    path = {c for r in hedge.routes(maze, closed) for c in r}
    lines = []
    for y in range(maze.size):
        row = []
        for x in range(maze.size):
            i = y * maze.size + x
            if i == maze.centre:
                ch = "T"
            elif i in maze.gates:
                ch = str(maze.gates.index(i) + 1)
            elif i in maze.pads:
                ch = "H" if i in maze.high else "P"
            elif i in path:
                ch = "*"
            else:
                ch = "." if i in walk else "#"
            row.append(ch)
        lines.append("".join(row))
    return "\n".join(lines)
