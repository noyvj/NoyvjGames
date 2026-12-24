"""Last Line -- the board and the build panel as plain data for the page. The page draws only what is here; it works out no rules and no routes."""

import content
import hedge
import sim
import waves
from grid import dist2, xy

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def cell_codes(maze, now, budding=frozenset(), withering=frozenset()):
    """One letter per cell: # hedge, . open, b budding (will grow over), w withering (will die back), P plinth, G gate, T the tower."""
    walk = maze.adj
    out = []
    for i in range(maze.size * maze.size):
        if i == maze.centre:
            out.append("T")
        elif i in maze.pads:
            out.append("P")
        elif i in maze.gates:
            out.append("G")
        elif i in withering:
            out.append("w")
        elif i in budding:
            out.append("b")
        elif i in walk and i not in now:
            out.append(".")
        else:
            out.append("#")
    return "".join(out)


def cover(maze, pad, paths, reach):
    """How many steps of the coming routes a tower of this reach (hundredths of a cell) on this plinth could shoot at."""
    reach += sim.HIGH_BONUS if pad in maze.high else 0
    at = xy(maze.size, pad)
    cells = {c for p in paths for c in p}
    return sum(1 for c in cells if dist2(at, xy(maze.size, c)) * 10000 <= reach * reach)


def tower_row(kind, level):
    info = content.TOWERS[kind]
    stats = info["levels"][level - 1]
    out = {"id": kind, "name": info["name"], "letter": info["letter"], "level": level, "max": len(info["levels"]),
           "damage": stats["damage"], "per_second": round(10 / stats["cooldown"], 1), "range": stats["range"] / 100}
    if stats.get("splash"):
        out["splash"] = stats["splash"] / 100
    if stats.get("slow"):
        out["slow"] = stats["slow"]
    return out


def pad_rows(run, paths):
    maze = run.maze
    out = []
    for n, pad in enumerate(maze.pads):
        x, y = xy(maze.size, pad)
        row = {"cell": pad, "letter": LETTERS[n], "x": x, "y": y, "high": pad in maze.high, "tower": None,
               "cover": {k: cover(maze, pad, paths, t["levels"][0]["range"]) for k, t in content.TOWERS.items()}}
        if pad in run.towers:
            kind, level = run.towers[pad]
            tower = tower_row(kind, level)
            tower["upgrade_cost"] = run.upgrade_cost(pad)
            if tower["upgrade_cost"] is not None:
                tower["next"] = tower_row(kind, level + 1)
            tower["sell"] = run.refund(pad)
            tower["cover"] = cover(maze, pad, paths, content.TOWERS[kind]["levels"][level - 1]["range"])
            row["tower"] = tower
        out.append(row)
    return out


def shop(run):
    out = []
    for kind in content.TOWERS:
        row = tower_row(kind, 1)
        row["cost"] = content.TOWERS[kind]["levels"][0]["cost"]
        row["blurb"] = content.TOWERS[kind]["blurb"]
        row["affordable"] = row["cost"] <= run.gold and not run.over
        out.append(row)
    return out


def wave_preview(run):
    """What is coming. A campaign level says how many; endless only says which creatures."""
    if run.over:
        return None
    spec = run.wave_spec()
    kinds = []
    for kind, count in waves.contents(spec):
        info = content.ENEMIES[kind]
        kinds.append({"id": kind, "name": info["name"], "plural": info.get("plural", info["name"]), "letter": info["letter"], "shape": info["shape"],
                      "blurb": info["blurb"], "count": count if run.plan is not None else None})
    return {"number": run.wave, "of": len(run.plan) if run.plan is not None else None, "kinds": kinds}


def board(run):
    """The board as it stands before the next wave: the hedge now, what will change, and the way the enemies will take."""
    maze = run.maze
    if run.over:
        now = hedge.state(maze, run.wave - 1)
        budding, withering, paths = frozenset(), frozenset(), ()
    else:
        fore = run.forecast()
        now, budding, withering, paths = fore["now"], fore["budding"], fore["withering"], fore["routes"]
    cells = cell_codes(maze, now, budding, withering)
    gates = [{"cell": g, "n": i + 1, "x": xy(maze.size, g)[0], "y": xy(maze.size, g)[1], "length": (len(paths[i]) - 1) if paths else None}
             for i, g in enumerate(maze.gates)]
    return {"size": maze.size, "cells": cells, "gates": gates, "tower": maze.centre, "routes": [list(p) for p in paths],
            "budding": len(budding), "withering": len(withering)}, paths


def words(run, board_data, rows):
    """The board said in words, for a screen reader or anyone who would rather read it."""
    size = board_data["size"]
    out = ["The garden is %d by %d cells with the tower in the middle." % (size, size)]
    for gate in board_data["gates"]:
        side = "north" if gate["y"] == 0 else "south" if gate["y"] == size - 1 else "west" if gate["x"] == 0 else "east"
        way = "" if gate["length"] is None else " The next wave walks %d steps from it to the tower." % gate["length"]
        out.append("Gate %d is on the %s side.%s" % (gate["n"], side, way))
    if not run.over:
        out.append("When the wave is sent, %d hedge cells will grow and %d will die back." % (board_data["budding"], board_data["withering"]))
    for row in rows:
        place = "Plinth %s, column %d, row %d" % (row["letter"], row["x"] + 1, row["y"] + 1)
        if row["high"]:
            place += ", raised"
        tower = row["tower"]
        out.append("%s: %s." % (place, "%s level %d, reaches %d steps of the route" % (tower["name"], tower["level"], tower["cover"]) if tower else "empty"))
    return out
