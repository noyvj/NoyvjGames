"""Rising Air: turn a sand mould, drill a pour hole and a few vents, and cast without trapping air. Rules module for shared/workshop_core.py; no DOM,
no clock, no luck.

The one law: air only rises or slides sideways, never sinks. A square of the casting fills only if air can get from it to a hole that way. A board is
{"turn": 0..3 quarter turns clockwise, "pour": [r, c] or null, "vents": [[r, c], ...] sorted, "cast": bool}; squares are counted on the turned mould.
A level's fields are in tools/make_levels.py."""

from itertools import combinations

import levels

CHAPTERS = levels.CHAPTERS
THING, THINGS = "casting", "castings"
REWARD_TITLE, REWARD_TITLE_ONE = "Casting shelf", "New casting on the shelf"
BEST_WORDS = "with the fewest holes"

LABELS = {
    "first_solve": "First Cast", "five_solves": "Warm Sand", "one_chapter": "A Full Flask Rack", "half_way": "Half the Patterns",
    "all_solved": "Keeper of the Sand", "own_hands": "Sound by Eye", "second_opinion": "Second Opinion", "best_one": "Clean Skin",
    "best_ten": "Sparing Drill", "best_all": "Not a Hole Extra", "every_chapter": "Every Sort of Sand", "turner": "Turned Right",
}
ABOUT = {
    "framing": "A casting comes out of sand. Pour the metal into one hole and the air must find its way out, or it stays behind as a gap. Turn the "
               "mould, choose where to drill, then cast and look.",
    "how": [
        "Air only rises or slides sideways. It never sinks. A square fills only if air can get from it to a hole that way.",
        "Holes are drilled from above, so only a square with sand (or the box edge) over it can take one. The first hole is the pour hole, the rest are vents.",
        "Turn the mould a quarter turn at a time; turning fills in every hole. You have only so many vent pins.",
        "Later sands add rules: metal must not fall too far from the pour hole, some squares are show faces that may not be drilled, and every 2 by 2 "
        "lump needs a hole straight above it.",
        "A best result drills as few holes as any way can. Keys: T turns, P casts, U undoes, C clears, N goes on, H asks for a suggestion.",
    ],
    "pledge": ["Nothing is timed: the metal waits in the ladle.", "Nothing is lost: a bad casting goes back in the pot.",
               "No luck: every mould is proved to cast clean.", "Every casting is open from the start."],
}


def _visited(workshop):
    return sum(1 for c in workshop.chapters if any(lv["id"] in workshop.solved_ids for lv in c["levels"]))


def _turned(workshop):
    return sum(1 for i in workshop.solved_ids if workshop.by_id[i]["turn"] != 0)


EXTRA = [("every_chapter", "Cast something in every chapter.", 4, _visited), ("turner", "Cast 6 pieces that are turned to come out clean.", 6, _turned)]


def turned(level, turn):
    """(rows, cols, metal squares, show-face squares) of the mould after `turn` quarter turns clockwise."""
    rows, cols = len(level["shape"]), len(level["shape"][0])
    metal = {(r, c) for r in range(rows) for c in range(cols) if level["shape"][r][c] == "#"}
    faces = {tuple(f) for f in level["faces"]}
    for _ in range(turn % 4):
        metal = {(c, rows - 1 - r) for r, c in metal}
        faces = {(c, rows - 1 - r) for r, c in faces}
        rows, cols = cols, rows
    return rows, cols, metal, faces


def ceiling(metal, cell):
    return cell in metal and (cell[0] - 1, cell[1]) not in metal


def drop(metal, cell):
    """How many squares the metal falls straight down from a hole here."""
    r, c, n = cell[0] + 1, cell[1], 0
    while (r, c) in metal:
        r, n = r + 1, n + 1
    return n


def splashes(level, metal, cell):
    return level["drop"] is not None and drop(metal, cell) > level["drop"]


def filled(metal, holes):
    """The squares whose air can rise or slide to a hole."""
    seen = set(holes) & metal
    todo = list(seen)
    while todo:
        r, c = todo.pop()
        for near in ((r + 1, c), (r, c - 1), (r, c + 1)):     # these can move up, right or left into (r, c)
            if near in metal and near not in seen:
                seen.add(near)
                todo.append(near)
    return seen


def lumps(metal):
    """The top-left square of every 2 by 2 block of metal."""
    return sorted((r, c) for r, c in metal if {(r + 1, c), (r, c + 1), (r + 1, c + 1)} <= metal)


def fed(metal, holes, lump):
    """True when some hole is straight above one of the lump's squares, with metal all the way up."""
    for col in (lump[1], lump[1] + 1):
        r = lump[0]
        while (r, col) in metal:
            if (r, col) in holes:
                return True
            r -= 1
    return False


def trouble(level, turn, holes):
    """(squares left as gaps, starved lumps)."""
    _, _, metal, _ = turned(level, turn)
    gaps = metal - filled(metal, holes)
    hungry = [p for p in lumps(metal) if not fed(metal, holes, p)] if level["feed"] else []
    return gaps, hungry


def holes_of(work):
    out = {tuple(v) for v in work["vents"]}
    if work["pour"] is not None:
        out.add(tuple(work["pour"]))
    return out


def best_at(level, turn, limit):
    """The holes (pour first) of a clean casting at this turn using the fewest, up to `limit` holes, or None."""
    _, _, metal, faces = turned(level, turn)
    drill = sorted(p for p in metal if ceiling(metal, p) and p not in faces)
    pours = [p for p in drill if not splashes(level, metal, p)]
    for n in range(1, limit + 1):
        for pour in pours:
            for rest in combinations([p for p in drill if p != pour], n - 1):
                gaps, hungry = trouble(level, turn, {pour, *rest})
                if not gaps and not hungry:
                    return [pour, *rest]
    return None


def best(level, limit=7):
    """(turn, holes) with the fewest holes over all four turns, or None."""
    found = None
    for turn in range(4):
        holes = best_at(level, turn, limit if found is None else len(found[1]) - 1)
        if holes is not None:
            found = (turn, holes)
    return found


def start(level):
    return {"turn": 0, "pour": None, "vents": [], "cast": False}


def solved(level, work):
    if not work["cast"] or work["pour"] is None:
        return False
    gaps, hungry = trouble(level, work["turn"], holes_of(work))
    return not gaps and not hungry


def move(level, work, request):
    do = request.get("do")
    if do == "turn":
        return dict(start(level), turn=(work["turn"] + 1) % 4), "The mould turns a quarter turn. The holes fill with sand."
    if do == "cast":
        if work["pour"] is None:
            return None, "Drill a pour hole first."
        if work["cast"]:
            return None, "This mould has been cast. Change a hole to try again."
        new = dict(work, cast=True)
        gaps, hungry = trouble(level, work["turn"], holes_of(work))
        if gaps:
            return new, "Poured. Air is trapped in %d square%s." % (len(gaps), "" if len(gaps) == 1 else "s")
        if hungry:
            return new, "Poured. %d lump%s shrank for want of a hole above." % (len(hungry), "" if len(hungry) == 1 else "s")
        return new, "Poured. It comes out clean."
    r, c = request.get("r"), request.get("c")
    if do != "drill" or type(r) is not int or type(c) is not int:
        return None, "That is not something the mould can do."
    _, _, metal, faces = turned(level, work["turn"])
    cell, pour, vents = (r, c), work["pour"], [list(v) for v in work["vents"]]
    if cell not in metal:
        return None, "That is only sand."
    if pour == [r, c]:
        return dict(work, pour=None, cast=False), "The pour hole is filled in."
    if [r, c] in vents:
        vents.remove([r, c])
        return dict(work, vents=vents, cast=False), "The vent is filled in."
    if cell in faces:
        return None, "That is a show face. No hole may be drilled there."
    if not ceiling(metal, cell):
        return None, "There is metal above that square, so a drill cannot reach it."
    if pour is None:
        if splashes(level, metal, cell):
            return None, "Too far to fall from there: the metal would splash."
        return dict(work, pour=[r, c], cast=False), "Pour hole drilled."
    if len(vents) >= level["vents"]:
        return None, "Every vent pin is in use. Fill one in first."
    return dict(work, vents=sorted(vents + [[r, c]]), cast=False), "Vent drilled."


def clean(level, data):
    if not isinstance(data, dict) or set(data) != {"turn", "pour", "vents", "cast"}:
        return None
    turn, pour, vents, cast = data["turn"], data["pour"], data["vents"], data["cast"]
    if type(turn) is not int or not 0 <= turn <= 3 or type(cast) is not bool or not isinstance(vents, list) or len(vents) > level["vents"]:
        return None
    _, _, metal, faces = turned(level, turn)

    def fine(p):
        return isinstance(p, list) and len(p) == 2 and all(type(n) is int for n in p) and tuple(p) not in faces and ceiling(metal, tuple(p))

    if not all(fine(v) for v in vents) or vents != sorted(vents) or len({tuple(v) for v in vents}) != len(vents):
        return None
    if pour is not None and (not fine(pour) or pour in vents or splashes(level, metal, tuple(pour))):
        return None
    if cast and pour is None:
        return None
    return {"turn": turn, "pour": None if pour is None else list(pour), "vents": [list(v) for v in vents], "cast": cast}


def answer(level, work):
    pour, *vents = level["answer"]
    return {"turn": level["turn"], "pour": list(pour), "vents": sorted(list(v) for v in vents), "cast": True}


def score(level, work):
    return len(holes_of(work))


def par(level):
    return len(level["answer"])


def score_words(level, work):
    n = score(level, work)
    return "%d hole%s drilled. The sparest way drills %d." % (n, "" if n == 1 else "s", par(level))


def _where(cell):
    return "row %d, square %d" % (cell[0] + 1, cell[1] + 1)


def status(level, work):
    pins = "%d of %d vent pins in use." % (len(work["vents"]), level["vents"])
    if work["cast"]:
        gaps, hungry = trouble(level, work["turn"], holes_of(work))
        if not gaps and not hungry:
            return "A clean casting."
        parts = []
        if gaps:
            parts.append("%d gap%s from trapped air" % (len(gaps), "" if len(gaps) == 1 else "s"))
        if hungry:
            parts.append("%d shrunken lump%s" % (len(hungry), "" if len(hungry) == 1 else "s"))
        return "Spoiled: %s. %s" % (" and ".join(parts), pins)
    return "%s %s" % ("Ready to cast." if work["pour"] is not None else "No pour hole yet.", pins)


def hint(level, work):
    turn, (pour, *vents) = level["turn"], [tuple(p) for p in level["answer"]]
    nudge = "Find every high spot in the casting: each pocket of air that cannot slide to another way up needs a hole of its own."
    plan = "%s Pour at %s%s." % ("Leave the mould as it first sat." if turn == 0 else "Turn the mould %d time%s from how it first sat." %
                                 (turn, "" if turn == 1 else "s"), _where(pour), "".join(", vent at %s" % _where(v) for v in vents))
    mine = holes_of(work)
    wrong = sorted(mine - {pour, *vents})
    missing = [p for p in [pour, *vents] if p not in mine]
    marks = {}
    if work["turn"] != turn:
        more = (turn - work["turn"]) % 4
        words = "Try the mould another way up: turn it %d more quarter turn%s." % (more, "" if more == 1 else "s")
        marks = {"turn": True}
    elif wrong:
        words, marks = "Fill in the hole at %s." % _where(wrong[0]), {"cell": list(wrong[0])}
    elif work["pour"] is None and pour in mine:
        words, marks = "Fill in the vent at %s and drill the pour hole there." % _where(pour), {"cell": list(pour)}
    elif work["pour"] is None:
        words, marks = "Drill the pour hole at %s." % _where(pour), {"cell": list(pour)}
    elif missing:                     # once there is a pour hole, any further hole lets air out the same way
        words, marks = "Vent at %s." % _where(missing[0]), {"cell": list(missing[0])}
    else:
        words = "The holes are right. Cast it."
    return {"nudge": nudge, "hint": words, "answer": plan, "marks": marks}


def board(level, work, marks):
    rows, cols, metal, faces = turned(level, work["turn"])
    gaps, hungry = trouble(level, work["turn"], holes_of(work)) if work["cast"] else (set(), [])
    starved = {(r + i, c + j) for r, c in hungry for i in (0, 1) for j in (0, 1)}
    holes = {tuple(v): "vent" for v in work["vents"]}
    if work["pour"] is not None:
        holes[tuple(work["pour"])] = "pour"
    cells = [[{"metal": (r, c) in metal, "face": (r, c) in faces, "drill": ceiling(metal, (r, c)) and (r, c) not in faces,
               "hole": holes.get((r, c), ""), "gap": (r, c) in gaps, "lump": (r, c) in starved} for c in range(cols)] for r in range(rows)]
    return {"rows": rows, "cols": cols, "cells": cells, "turn": work["turn"], "cast": work["cast"], "pins": level["vents"],
            "used": len(work["vents"]), "drop": level["drop"], "feed": level["feed"], "faces": bool(faces), "marks": marks}
