"""Last Line -- build orders: a favourite opening kept from one run and set up again on any garden.

Plinths differ from garden to garden, so an order does not remember places. Each step is [tower, level, rank]: rank is where the plinth stood
among all plinths, sorted by how much of the coming way that tower could reach from it (0 is the best)."""

import content
import view


def ranked(run, kind):
    """Plinth cells for this tower, best reach over the coming way first."""
    _, paths = view.board(run)
    reach = content.TOWERS[kind]["levels"][0]["range"]
    return sorted(run.maze.pads, key=lambda p: (-view.cover(run.maze, p, paths, reach), p))


def snapshot(run):
    """The towers standing now as an order, the best placed first."""
    cache = {}
    steps = []
    for pad, (kind, level) in run.towers.items():
        if kind not in cache:
            cache[kind] = ranked(run, kind)
        steps.append([kind, level, cache[kind].index(pad)])
    return sorted(steps, key=lambda s: (s[2], s[0], s[1]))


def replay(run, steps):
    """Build the order into this run as far as the gold goes. Returns (towers placed, upgrades bought)."""
    placed = upgrades = 0
    for kind, level, rank in steps:
        pads = ranked(run, kind)
        rank = min(rank, len(pads) - 1)
        free = [p for p in pads[rank:] + pads[:rank] if p not in run.towers]
        if not free or not run.build(free[0], kind)[0]:
            break                                          # keep the order's priority: stop rather than skip to a cheaper step
        placed += 1
        while run.towers[free[0]][1] < level and run.upgrade(free[0])[0]:
            upgrades += 1
    return placed, upgrades


def words(steps):
    names = [content.TOWERS[k]["name"] + (" " + str(level) if level > 1 else "") for k, level, _ in steps]
    return ", ".join(names)
