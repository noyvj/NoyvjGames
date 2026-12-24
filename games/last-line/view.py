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


def covered(maze, pad, paths, reach):
    """The cells of the coming routes a tower of this reach (hundredths of a cell) on this plinth could shoot at, in order of number."""
    reach += sim.HIGH_BONUS if pad in maze.high else 0
    at = xy(maze.size, pad)
    cells = {c for p in paths for c in p}
    return sorted(c for c in cells if dist2(at, xy(maze.size, c)) * 10000 <= reach * reach)


def cover(maze, pad, paths, reach):
    """How many steps of the coming routes that is."""
    return len(covered(maze, pad, paths, reach))


def reach_of(maze, pad, kind, level):
    """A tower's reach in cells on this plinth (a raised one reaches further), for drawing its range ring."""
    return (content.TOWERS[kind]["levels"][level - 1]["range"] + (sim.HIGH_BONUS if pad in maze.high else 0)) / 100


def peek(run, pad, kind):
    """One plinth looked at closely: its reach, the route steps it covers and the hits it would land on the coming wave, shooting alone.
    A built plinth is read as it stands; an empty one as a level 1 tower of `kind`. Nothing in the run changes."""
    maze = run.maze
    if pad not in maze.pads or run.over:
        return None
    level = 1
    if pad in run.towers:
        kind, level = run.towers[pad]
    if kind not in content.TOWERS:
        return None
    log = run.resolve(towers={pad: [kind, level]}, record=False, lives=10 ** 6)
    cells = covered(maze, pad, log["routes"], content.TOWERS[kind]["levels"][level - 1]["range"])
    return {"pad": pad, "kind": kind, "level": level, "name": content.TOWERS[kind]["name"], "reach": reach_of(maze, pad, kind, level),
            "cells": cells, "hits": log["totals"]["hits"]}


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
               "cover": {k: cover(maze, pad, paths, t["levels"][0]["range"]) for k, t in content.TOWERS.items()},
               "reach": {k: reach_of(maze, pad, k, 1) for k in content.TOWERS}}
        if pad in run.towers:
            kind, level = run.towers[pad]
            tower = tower_row(kind, level)
            tower["upgrade_cost"] = run.upgrade_cost(pad)
            if tower["upgrade_cost"] is not None:
                tower["next"] = tower_row(kind, level + 1)
            tower["sell"] = run.refund(pad)
            tower["cover"] = cover(maze, pad, paths, content.TOWERS[kind]["levels"][level - 1]["range"])
            tower["reach"] = reach_of(maze, pad, kind, level)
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


def notes(run, keep=30):
    """The wave notes, newest first: what each wave sent so far was made of, and what is coming (counts only where they are already known)."""
    out = []
    coming = wave_preview(run)
    if coming:
        out.append({"wave": run.wave, "coming": True, "kinds": [{"id": k["id"], "name": k["name"], "plural": k["plural"], "count": k["count"],
                                                               "blurb": k["blurb"]} for k in coming["kinds"]]})
    for wave in range(run.wave - 1, max(0, run.wave - 1 - keep), -1):
        kinds = []
        for kind, count in waves.contents(run.wave_spec(wave)):
            info = content.ENEMIES[kind]
            kinds.append({"id": kind, "name": info["name"], "plural": info.get("plural", info["name"]), "count": count, "blurb": info["blurb"]})
        out.append({"wave": wave, "coming": False, "kinds": kinds})
    return out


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
