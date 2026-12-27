"""Assembly Line -- the engine's single entry point.

The page (app*.js) never reads engine objects: it sends one JSON string to `handle` and draws the JSON that comes back. `get_state()` /
`load_state()` are the shared save widget's contract (planning/SAVE-BUTTON-INTEGRATION.md). Nothing here reads a clock.

Actions (every request is {"action": ..., ...}; every reply is the whole view):
  open                    the current view
  difficulty {level}      easy | normal | hard (display only, never saved; the page remembers it)
  start {order}           put a floor on screen ("o1-1" ... "o6-6", or "free"); pieces left there before are still there
  leave                   back to the order board
  place {cell, tool, dir, follow}   dir 0..3, or "auto" (carry on from the last piece). Tapping a piece with its own tool turns it
  rotate {cell}           turn the piece covering a square
  erase {cell}            take up the piece covering a square
  clear                   empty the floor
  undo                    step back
  run                     run the line; a working design is shipped and kept
  book {order}            open one floor's designs in the Design Book
  load {order, index}     put a kept design back on its floor
  hint                    one step at a time: where to look, what to do, then done for you
  reset                   start the whole game over
"""

import json

import art
import floors
import hints
import info
import line
import parts
import state as states
import view as views

game = states.State()
level = "normal"             # told by the page; a per-browser choice that is never saved, so reset and load leave it alone
book_open = None             # which floor's designs the Design Book shows


def view(message="", ok=True, **extra):
    out = {"ok": ok, "message": message, "difficulty": level, "levels": views.levels(level), "chart": views.chart_view(game, level),
           "board": views.board(game), "shelf": views.shelf(game), "cabinet": views.cabinet(game), "book": views.book(game, book_open),
           "stats": views.stats(game), "info": info.view(), "report": game.report}
    out.update(views.achievement_rows(game))
    out.update(extra)
    return out


def set_level(chosen):
    global level
    if chosen not in views.LEVELS:
        return view("That is not a difficulty.", ok=False)
    level = chosen
    return view("%s." % chosen.title())


def start(fid):
    if not floors.known(fid):
        return view("There is no such order.", ok=False)
    game.enter(fid)
    if fid == floors.FREE_ID:
        return view("The Free Floor is open. Anything that reaches the dock goes in the Parts Cabinet.")
    return view("Order: %s. %s" % (floors.get(fid)["name"], "Your pieces are where you left them." if game.layout else ""))


def _whole(value, high):
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < high else None


def _cell(value):
    if game.current is None:
        return None
    o = floors.get(game.current)
    return _whole(value, o["w"] * o["h"])


def _turnable(floor, layout, anchor, d):
    """The piece at `anchor` facing `d`, or None when it does not fit that way."""
    tool = layout[anchor][0]
    if line.fits(floor, layout, anchor, tool, d):
        return None
    out = dict(layout)
    out[anchor] = (tool, d)
    return out


def _way(floor, a, b):
    """The direction from square a to square b in a straight line, and the number of squares (None, 0 when not in line)."""
    for d in range(4):
        for steps in range(1, 8):
            if line.move(floor, a, d, steps) == b:
                return d, steps
    return None, 0


def _follow(cell):
    """For "auto": (layout, direction) - the direction for a new piece on `cell`, turning the last piece towards it when that is free to."""
    floor, layout, last = floors.floor(game.current), dict(game.layout), game.last
    if last in layout:
        tool, d = layout[last]
        reach = parts.TOOLS[tool]["reach"]
        if line.move(floor, last, d, reach) == cell:
            return layout, d
        way, steps = _way(floor, last, cell)
        exit_square = line.move(floor, last, d, reach)
        exit_busy = exit_square is not None and exit_square in line.occupancy(floor, layout)
        if way is not None and steps == reach and parts.TOOLS[tool]["span"] == 1 and not exit_busy:
            turned = _turnable(floor, layout, last, way)
            if turned:
                return turned, way
    for feed, d, _raw in floor["feeders"]:
        if line.move(floor, feed, d) == cell:
            return layout, d
    for anchor, (tool, d) in sorted(layout.items()):
        if line.move(floor, anchor, d, parts.TOOLS[tool]["reach"]) == cell:
            return layout, d
    return layout, layout[last][1] if last in layout else 1


def _to_dock(floor, cell, tool, d):
    """Face the loading dock when the piece's reach lands on it (never back the way the line came)."""
    for k in range(4):
        if k != (d + 2) % 4 and line.move(floor, cell, k, parts.TOOLS[tool]["reach"]) == floor["dock"]:
            return k
    return d


def place(cell, tool, d, follow):
    at = _cell(cell)
    if at is None or tool not in (floors.get(game.current)["tools"]):
        return view("", ok=False)
    floor = floors.floor(game.current)
    occ = line.occupancy(floor, game.layout)
    name = line.square_name(at, floor["w"])
    if at in occ and game.layout[occ[at]][0] == tool and d == "auto":
        return rotate(at)
    if at in line.fixed_cells(floor):
        return view("%s is fixed: nothing can be put there." % name, ok=False, refused=True)
    layout = dict(game.layout)
    replaced = occ.get(at)
    if replaced is not None:
        old = layout.pop(replaced)
    if d == "auto":
        if replaced == at:
            d = old[1]
        elif follow is False:
            d = 1
            for feed, fd, _raw in floor["feeders"]:
                if line.move(floor, feed, fd) == at:
                    d = fd
        else:
            turned, d = _follow(at)
            d = _to_dock(floor, at, tool, d)
            if replaced is None:
                layout = turned
    if d not in (0, 1, 2, 3):
        return view("", ok=False)
    why = line.fits(floor, layout, at, tool, d)
    if why:
        # try the other ways round before giving up
        other = next((k for k in range(4) if not line.fits(floor, layout, at, tool, k)), None)
        if other is None or parts.TOOLS[tool]["span"] == 1:
            return view("%s: %s" % (name, why), ok=False, refused=True)
        d = other
    layout[at] = (tool, d)
    game.change(layout, last=at)
    return view("%s: %s, facing %s." % (name, parts.TOOLS[tool]["name"].lower(), line.DIR_WORDS[d]), placed=at)


def _anchor(cell):
    at = _cell(cell)
    if at is None:
        return None, None
    occ = line.occupancy(floors.floor(game.current), game.layout)
    return at, occ.get(at)


def rotate(cell):
    at, anchor = _anchor(cell)
    if anchor is None:
        return view("", ok=False)
    floor = floors.floor(game.current)
    d = game.layout[anchor][1]
    for step in (1, 2, 3):
        turned = _turnable(floor, game.layout, anchor, (d + step) % 4)
        if turned:
            game.change(turned, last=anchor)
            return view("%s now faces %s." % (line.square_name(anchor, floor["w"]), line.DIR_WORDS[(d + step) % 4]), placed=anchor)
    return view("There is no room to turn that piece.", ok=False, refused=True)


def erase(cell):
    at, anchor = _anchor(cell)
    if anchor is None:
        return view("", ok=False)
    layout = dict(game.layout)
    del layout[anchor]
    game.change(layout)
    return view("%s is empty again." % line.square_name(at, floors.get(game.current)["w"]))


def clear():
    if not game.layout:
        return view("", ok=False)
    game.change({})
    return view("The floor is clear. Step back puts it all down again.")


def undo():
    if game.current is None or not game.undo():
        return view("There is nothing to step back to.", ok=False)
    return view("Stepped back.")


def _delivery_words(new, fid):
    words = []
    if new["medals"]:
        words.append("New medal%s: %s." % ("" if len(new["medals"]) == 1 else "s", ", ".join(floors.MEDALS[m] for m in new["medals"])))
    if new["design"]:
        words.append("Design kept in the book.")
    if new["shapes"]:
        words.append("New in the Parts Cabinet: %s." % ", ".join(parts.SHAPES[s] for s in new["shapes"]))
    return " ".join(words)


def run():
    if game.current is None:
        return view("There is no floor on screen.", ok=False)
    if not game.layout:
        return view("Put some pieces on the floor first.", ok=False)
    fid = game.current
    result = floors.run(fid, game.layout)
    paths = [[[c, i] for c, i in path] for path in result["paths"]]
    items = sorted({i for path in paths for _c, i in path})
    report = {"ok": result["ok"], "cell": result["cell"], "why": result["why"], "paths": paths,
              "art": {i: art.item(i) for i in items}, "names": {i: parts.item_name(i) for i in items},
              "unused": result["unused"], "new": None}
    if not result["ok"]:
        game.report = report
        return view(result["why"], ran=True)
    new = game.ship(result)
    report["new"] = new
    figures = line.figures(game.layout)
    if fid == floors.FREE_ID:
        head = "Delivered: %s." % ", ".join(parts.item_name(i) for i in result["delivered"])
        if result["why"]:
            head += " " + result["why"]
    else:
        head = "Delivered: one %s. %d pieces, %d squares, %d coins." % ((floors.get(fid)["name"].lower(),) + figures)
    if result["unused"]:
        head += " %d piece%s not used: taking %s up would improve the figures." % (
            len(result["unused"]), " was" if len(result["unused"]) == 1 else "s were", "it" if len(result["unused"]) == 1 else "them")
    words = (head + " " + _delivery_words(new, fid)).strip()
    report["words"] = words
    game.report = report
    return view(words, ran=True, shipped=True)


def open_book(fid):
    global book_open
    if not floors.known(fid):
        return view("", ok=False)
    book_open = fid
    return view("")


def load_design(fid, index):
    designs = game.book.get(fid) if floors.known(fid) else None
    if not designs or _whole(index, len(designs)) is None:
        return view("", ok=False)
    if game.current != fid:
        game.enter(fid)
    game.change(floors.decode(fid, designs[index]))
    return view("Design %d is on the floor." % (index + 1))


def hint():
    if game.current is None:
        return view("There is no floor on screen.", ok=False)
    tip = hints.suggestion(game)
    if tip is None:
        if game.current == floors.FREE_ID:
            return view("The Free Floor has no target: try anything and see what comes out.")
        return view("All three medals on this order are yours.")
    game.hinted.add(game.current)
    if game.rung < 2:
        game.rung += 1
        return view(tip["look"] if game.rung == 1 else tip["say"], hint_cells=tip["cells"])
    move = tip["move"]
    if move is None:
        return view(tip["say"])
    layout = hints.place_over(game.current, game.layout, move["anchor"], move["tool"], move["dir"])
    game.change(layout, last=move["anchor"] if move["tool"] else None)
    if game.layout:
        game.hinted.add(game.current)
    return view("Done for you: " + tip["say"], placed=move["anchor"])


def _dispatch(action, request):
    global book_open
    if action == "open":
        return view()
    if action == "difficulty":
        return set_level(request.get("level"))
    if action == "start":
        return start(request.get("order"))
    if action == "leave":
        if game.current is None:
            return view("", ok=False)
        game.leave()
        return view("Back to the order board.")
    if action == "place":
        return place(request.get("cell"), request.get("tool"), request.get("dir", "auto"), request.get("follow", True))
    if action == "rotate":
        return rotate(request.get("cell"))
    if action == "erase":
        return erase(request.get("cell"))
    if action == "clear":
        return clear()
    if action == "undo":
        return undo()
    if action == "run":
        return run()
    if action == "book":
        return open_book(request.get("order"))
    if action == "load":
        return load_design(request.get("order"), request.get("index"))
    if action == "hint":
        return hint()
    if action == "reset":
        game.__init__()
        book_open = None
        return view("A fresh works. Every order is open.")
    return {"error": "unknown action " + repr(action)}


def handle(request_json):
    try:
        request = json.loads(request_json)
        action = request.get("action")
    except (ValueError, AttributeError):
        return json.dumps({"error": "bad request"})
    return json.dumps(_dispatch(action, request))


def get_state():
    return game.to_dict()


def load_state(data):
    game.load(data)
    _refresh_view()


def _refresh_view():
    """Ask the page to redraw after a save is loaded (the save widget calls load_state directly). Under plain CPython there is no page: a no-op."""
    try:
        import js
        refresh = getattr(js.window, "assemblyLineRefresh", None)
        if refresh is not None:
            refresh()
    except Exception:
        pass


__all__ = ["handle", "get_state", "load_state"]
