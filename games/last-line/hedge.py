"""Last Line -- the living hedge. Which connectors are hedge on wave `w` is a pure function of (seed, params, w): random access, so wave 200 costs
the same as wave 2 and a save only needs the seed and the wave.

  raw_closed   each connector re-rolls once per `period` waves (staggered), mostly staying as the base maze has it, so the map does not flicker
  repair       every gate keeps a way to the tower: the cheapest set of hedge cells is opened
  settle       repair, then keep route lengths inside sensible bounds
  state        settle, plus the novelty rule: an odd wave's routes always differ from both neighbouring waves, so no two waves in a row match

A "state" is the frozenset of closed (hedge) connectors."""

from collections import deque

import seed as noyvj_seed

from grid import INF, MASK, mix64

CELL_KEY = 0x9E3779B97F4A7C15
EPOCH_KEY = 0xD1B54A32D192ED03
MAX_FIT_STEPS = 40
NOVELTY_TRIES = 60


def raw_closed(maze, wave):
    base = noyvj_seed.fnv1a64(maze.seed + "/hedge")
    period, growth = maze.params["period"], maze.params["growth"]
    pads = set(maze.pads)
    closed = set()
    for cell in maze.hedgeable:
        if cell in pads:
            continue
        key = (base ^ (cell * CELL_KEY)) & MASK
        epoch = (wave + mix64(key) % period) // period
        roll = mix64((key ^ ((epoch + 1) * EPOCH_KEY)) & MASK) % 1000
        if (roll < growth) if cell in maze.base_open else (roll >= growth):
            closed.add(cell)
    return closed


def distances(maze, closed):
    """Walking distance from the tower to every open cell (breadth first)."""
    dist = {maze.centre: 0}
    queue = deque((maze.centre,))
    adj = maze.adj
    while queue:
        here = queue.popleft()
        d = dist[here] + 1
        for n in adj[here]:
            if n not in dist and n not in closed:
                dist[n] = d
                queue.append(n)
    return dist


def route(maze, dist, closed, gate):
    """The shortest way from a gate to the tower, always taking the first neighbour (N, E, S, W) that is one step nearer."""
    if gate not in dist:
        return ()
    out = [gate]
    here = gate
    while dist[here]:
        want = dist[here] - 1
        for n in maze.adj[here]:
            if dist.get(n) == want:
                here = n
                break
        out.append(here)
    return tuple(out)


def routes(maze, closed):
    dist = distances(maze, closed)
    return tuple(route(maze, dist, closed, gate) for gate in maze.gates)


def _open_path(maze, closed, gate, reached, banned):
    """0-1 breadth first from a cut-off gate: moving into hedge costs 1, into open ground 0. Returns the hedge cells on the cheapest path."""
    best = {gate: 0}
    prev = {gate: None}
    queue = deque((gate,))
    done = set()
    while queue:
        here = queue.popleft()
        if here in done:
            continue
        done.add(here)
        if here in reached:
            cells = []
            while here is not None:
                if here in closed:
                    cells.append(here)
                here = prev[here]
            return cells
        for n in maze.adj[here]:
            if n in banned:
                continue
            step = 1 if n in closed else 0
            cost = best[here] + step
            if cost < best.get(n, INF):
                best[n] = cost
                prev[n] = here
                if step:
                    queue.append(n)
                else:
                    queue.appendleft(n)
    return None


def repair(maze, closed, banned=frozenset()):
    """Open the fewest hedge cells needed for every gate to reach the tower. Returns None if `banned` cells make that impossible."""
    closed = set(closed) | set(banned)
    for gate in maze.gates:
        dist = distances(maze, closed)
        if gate in dist:
            continue
        cells = _open_path(maze, closed, gate, dist, banned)
        if cells is None:
            return None
        closed.difference_update(cells)
    return closed


def bounds(maze):
    """The shortest and longest route (in steps) a wave may have."""
    return maze.size // 2, maze.size * 4


def _fit(maze, closed, wave):
    """Keep every route inside the bounds, opening short cuts or closing corridors one at a time in a seeded order."""
    low, high = bounds(maze)
    order = None
    for _ in range(MAX_FIT_STEPS):
        lengths = [len(r) - 1 for r in routes(maze, closed)]
        worst = max(lengths)
        if low <= min(lengths) and worst <= high:
            break
        if order is None:
            order = noyvj_seed.Rng("%s/fit/%d" % (maze.seed, wave)).shuffled([c for c in maze.hedgeable if c not in maze.pads])
        changed = False
        for cell in order:
            if worst > high and cell in closed:
                trial = closed - {cell}
                if max(len(r) - 1 for r in routes(maze, trial)) < worst:
                    closed, changed = trial, True
                    break
            elif worst <= high and cell not in closed:
                if any(cell in r for r in routes(maze, closed)):
                    trial = repair(maze, closed, frozenset((cell,)))
                    if trial is not None and sum(len(r) for r in routes(maze, trial)) > sum(lengths) + len(lengths):
                        closed, changed = trial, True
                        break
        if not changed:
            break
    return closed


def settle(maze, wave):
    return frozenset(_fit(maze, repair(maze, raw_closed(maze, wave)), wave))


def _within(maze, closed):
    low, high = bounds(maze)
    return all(low <= len(r) - 1 <= high for r in routes(maze, closed))


def _force_change(maze, wave, closed, avoid):
    """A state close to `closed` whose routes are none of the ones in `avoid`: first grow hedge across a route, then open a short cut."""
    rng = noyvj_seed.Rng("%s/novel/%d" % (maze.seed, wave))
    on_route = sorted({c for r in routes(maze, closed) for c in r if c in set(maze.hedgeable)})
    tries = 0
    for cell in rng.shuffled(on_route):
        tries += 1
        trial = repair(maze, closed, frozenset((cell,)))
        if trial is not None and routes(maze, trial) not in avoid and _within(maze, trial):
            return frozenset(trial)
        if tries >= NOVELTY_TRIES:
            break
    for cell in rng.shuffled(sorted(closed))[:NOVELTY_TRIES]:
        trial = closed - {cell}
        if routes(maze, trial) not in avoid and _within(maze, trial):
            return frozenset(trial)
    return closed


def state(maze, wave):
    """The hedge on wave `wave` (0 is what the board shows before the first wave). Even waves are just settled; an odd wave is also made to differ
    from both its neighbours, which keeps random access (at most three waves are ever worked out)."""
    wave = max(0, int(wave))
    got = maze.cache.get(wave)
    if got is None:
        if wave % 2 == 0:
            got = settle(maze, wave)
        else:
            got = settle(maze, wave)
            avoid = (routes(maze, state(maze, wave - 1)), routes(maze, state(maze, wave + 1)))
            if routes(maze, got) in avoid:
                got = _force_change(maze, wave, got, avoid)
        if len(maze.cache) > 64:
            maze.cache.clear()
        maze.cache[wave] = got
    return got


def forecast(maze, wave):
    """What the player plans against before wave `wave`: the hedge as it stands (wave - 1), what will grow (budding) or die back (withering) when
    the wave is sent, and the way the enemies will then walk."""
    now = state(maze, wave - 1)
    then = state(maze, wave)
    return {"now": now, "then": then, "budding": then - now, "withering": now - then, "routes": routes(maze, then)}
