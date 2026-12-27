"""Playing the engine from a test: every helper goes through handle(), the way the page does."""

import json

import game


def h(action, **more):
    return json.loads(game.handle(json.dumps(dict(more, action=action))))


def fresh(level="normal"):
    h("difficulty", level=level)
    return h("reset")


def finish(vid, everything=False):
    """Walk a valley until it is catalogued (and, with `everything`, fully charted) using the walker's own moves as player moves."""
    import planner
    assert h("start", valley=vid)["ok"]
    for _ in range(600):
        run, valley = game.game.run, game.game.valley
        mark = planner.nearest(valley, run["found"])
        if mark:
            move = planner.toward(valley, run["lamps"], mark)
        else:
            move = planner.explore(valley, run["lamps"], game.game.seen()) if everything else None
        if move is None:
            break
        view = h(move[0], cell=move[1])
        assert view["ok"], (vid, view["message"])
    assert h("open")["valley"]["complete"], vid
    return h("open")
