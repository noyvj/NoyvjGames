"""Assembly Line -- turns the state into the plain dictionaries the page draws."""

import achievements
import art
import floors
import line
import orders
import parts

LEVELS = ("easy", "normal", "hard")
LEVEL_NOTES = {
    "easy": "Easy: while you build you see which part is on each square and where the line would stop.",
    "normal": "Normal: while you build you see where the line would stop.",
    "hard": "Hard: nothing is previewed. Run the line to find out, and medal targets stay covered until you have delivered the toy.",
}


def levels(level):
    return [{"id": l, "word": l.title(), "current": l == level, "note": LEVEL_NOTES[l]} for l in LEVELS]


def _figure_words(figures):
    return ["%d %s" % (n, floors.UNITS[m]) for m, n in zip(floors.METRICS, figures)]


def _square(fid, floor, layout, occ, cell):
    name = line.square_name(cell, floor["w"])
    out = {"cell": cell, "name": name}
    feed = next((f for f in floor["feeders"] if f[0] == cell), None)
    if feed:
        out.update(kind="feeder", art=art.feeder(feed[1], feed[2]),
                   label="%s: feeder of %s, sends %s" % (name, parts.SHAPES[feed[2]], line.DIR_WORDS[feed[1]]))
    elif cell == floor["dock"]:
        out.update(kind="dock", art=art.dock(), label="%s: loading dock" % name)
    elif cell in floor["pillars"]:
        out.update(kind="pillar", art=art.pillar(), label="%s: pillar" % name)
    elif cell in occ:
        anchor = occ[cell]
        tool, d = layout[anchor]
        part = next(k for k, c in enumerate(line.covered(floor, anchor, tool, d)) if c == cell)
        out.update(kind="piece", tool=tool, dir=d, anchor=anchor, part=part, art=art.piece(tool, d, part),
                   label="%s: %s facing %s%s" % (name, parts.TOOLS[tool]["name"].lower(), line.DIR_WORDS[d],
                                                 "" if part == 0 else ", second part" if part == 1 else ", third part"))
    else:
        out.update(kind="floor", art="", label="%s: empty floor" % name)
    return out


def chart_view(state, level):
    """The floor on screen, or None."""
    fid = state.current
    if fid is None:
        return None
    o, floor, layout = floors.get(fid), floors.floor(fid), state.layout
    occ = line.occupancy(floor, layout)
    squares = [_square(fid, floor, layout, occ, c) for c in range(o["w"] * o["h"])]
    preview = None
    if layout and level != "hard":
        result = floors.run(fid, layout)
        if level == "easy":
            for path in result["paths"]:
                for cell, item in path:
                    if squares[cell]["kind"] in ("piece", "floor"):
                        squares[cell]["item"] = {"art": art.item(item), "name": parts.item_name(item)}
        preview = {"ok": result["ok"], "cell": result["cell"],
                   "words": "The line is ready to run." if result["ok"] else result["why"]}
    figures = line.figures(layout)
    medals = state.medals.get(fid, set())
    show = o["targets"] is not None and (level != "hard" or fid in state.medals)
    goals = []
    for i, metric in enumerate(floors.METRICS):
        goal = {"id": metric, "name": floors.MEDALS[metric], "unit": floors.UNITS[metric], "have": figures[i], "held": metric in medals,
                "target": o["targets"][i] if show else None}
        goals.append(goal)
    return {
        "id": fid, "title": o["name"], "chapter": floors.chapter_of(fid), "free": fid == floors.FREE_ID, "w": o["w"], "h": o["h"],
        "squares": squares, "preview": preview, "figures": figures, "figure_words": _figure_words(figures), "pieces": len(layout),
        "goals": goals if o["targets"] else [], "delivered": fid in state.medals, "unaided": fid in state.own,
        "target": {"name": parts.item_name(o["target"]), "art": art.item(o["target"])} if o["target"] else None,
        "raws": [{"name": parts.SHAPES[r], "art": art.item(r)} for _c, _d, r in floor["feeders"]],
        "tools": [{"id": t, "name": parts.TOOLS[t]["name"], "cost": parts.TOOLS[t]["cost"], "span": parts.TOOLS[t]["span"],
                   "about": parts.describe(t), "art": art.piece(t, 1)} for t in o["tools"]],
        "can_undo": bool(state.history), "designs": len(state.book.get(fid, ())),
    }


def board(state):
    out = []
    for number, (title, blurb) in enumerate(orders.CHAPTERS, 1):
        rows = []
        for fid in floors.chapter_ids(number):
            o = floors.ORDERS[fid]
            got = state.medals.get(fid)
            status = "Not delivered" if got is None else "Delivered, %d of 3 medals" % len(got)
            if got is None and fid in state.floors:
                status = "Half built"
            rows.append({"id": fid, "title": o["name"], "status": status, "delivered": got is not None,
                         "medals": [floors.MEDALS[m] for m in floors.METRICS if m in (got or ())], "current": state.current == fid,
                         "size": "%d by %d, %d feeder%s" % (o["w"], o["h"], len(o["feeders"]), "" if len(o["feeders"]) == 1 else "s")})
        out.append({"title": title, "blurb": blurb, "done": sum(1 for r in rows if r["delivered"]), "total": len(rows), "orders": rows})
    return out


def shelf(state):
    return [{"id": fid, "name": floors.ORDERS[fid]["name"], "made": fid in state.medals, "medals": len(state.medals.get(fid, ())),
             "art": art.item(floors.ORDERS[fid]["target"])} for fid in floors.IDS]


def cabinet(state):
    return [{"id": s, "name": parts.SHAPES[s], "seen": s in state.cabinet, "art": art.item(s)} for s in parts.SHAPE_IDS]


def book(state, chosen):
    """The list of floors with designs, and the designs of the chosen one (the current floor when none is chosen)."""
    rows = [{"id": fid, "name": floors.get(fid)["name"], "count": len(state.book[fid])}
            for fid in floors.IDS + (floors.FREE_ID,) if state.book.get(fid)]
    fid = chosen if state.book.get(chosen) else (state.current if state.book.get(state.current) else (rows[0]["id"] if rows else None))
    designs = []
    if fid:
        floor = floors.floor(fid)
        on_floor = line.encode(state.floors.get(fid, {}))
        for index, code in enumerate(state.book[fid]):
            layout = floors.decode(fid, code)
            figures = line.figures(layout)
            designs.append({"index": index, "number": index + 1, "words": _figure_words(figures), "figures": figures,
                            "medals": [floors.MEDALS[m] for m in floors.medals_of(fid, layout)], "on_floor": code == on_floor,
                            "art": art.design(floor, layout)})
    return {"floors": rows, "open": fid, "name": floors.get(fid)["name"] if fid else "", "designs": designs,
            "total": sum(len(v) for v in state.book.values())}


def stats(state):
    values = state.facts()
    return {"toys": values["toys"], "orders": floors.TOTAL, "medals": values["medals"], "medals_total": 3 * floors.TOTAL,
            "designs": values["designs"], "shapes": values["shapes"], "shapes_total": len(parts.SHAPE_IDS), "next": state.next_order()}


def achievement_rows(state):
    values = state.facts()
    return {"achievements": achievements.view(values), "achievements_summary": achievements.summary(values),
            "goals": achievements.next_goals(values)}
