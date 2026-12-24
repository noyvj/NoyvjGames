"""Anomaly Catalogue -- turn the state into the JSON the page draws. The page never works out what differs: the engine does."""

import achievements
import draw
import hints
import info
import rooms
import scene

LEFT_WORDS = {0: "none", 1: "1", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6"}


def kind_choices(anomaly, level):
    """Every kind, or on Easy three: the right one and two others picked by the entry number, never by chance."""
    kinds = list(scene.KINDS)
    if level == "easy":
        k, n = kinds.index(anomaly["kind"]), anomaly["number"]
        picked = {k, (k + 1 + n % 3) % 7, (k + 4 + n % 2) % 7}
        kinds = [kinds[i] for i in sorted(picked)]
    return [{"id": kind, "name": scene.KIND_NAMES[kind], "meaning": hints.MEANINGS[kind]} for kind in kinds]


def marks(state, rid, ring_rects):
    """Ticked boxes round what has been filed, and the Answer circle."""
    out = []
    for a in rooms.anomalies(rid):
        if not state.is_filed(rid, a["id"]):
            continue
        for x, y, w, h in a["rects"]:
            out.append(draw.rect(x + 1, y + 1, w - 2, h - 2, rx=8, extra=' class="mark-box" stroke="#8fe8a8" stroke-width="1.6" stroke-dasharray="7 4"'))
            out.append(draw.circle(x + 9, y + 9, 8, "#123a26", ' class="mark-dot" stroke="#8fe8a8" stroke-width="1.5"'))
            out.append(draw.path("M%s %sl3 3l5 -6" % (draw.num(x + 5), draw.num(y + 9)), extra=' stroke="#8fe8a8" stroke-width="2"'))
    for x, y, w, h in ring_rects:
        out.append(draw.ellipse(x + w / 2, y + h / 2, w / 2 + 4, h / 2 + 4, extra=' class="answer-ring" stroke="#ffd666" stroke-width="4" stroke-dasharray="10 5"'))
    return "".join(out)


def frame_view(state, rid, ring_rects):
    rm = rooms.BY_ID[rid]
    last, now = scene.frames(rm)
    extra = marks(state, rid, ring_rects)
    frames, lists = {}, {}
    for key, objs in (("last", last), ("now", now)):
        frames[key] = scene.room_svg(rm, objs, extra)
        ordered = sorted(objs, key=lambda o: (o["x"] + o["w"] / 2, o["y"]))
        lists[key] = [{"key": o["id"], "text": scene.describe(o, objs), "filed": state.is_filed(rid, o["id"])} for o in ordered]
    return frames, lists


def entry(a):
    return {"number": a["number"], "kind": a["kind"], "kind_name": scene.KIND_NAMES[a["kind"]], "name": a["name"], "note": a["note"]}


def room_view(state, level, pending, rid):
    rm = rooms.BY_ID[rid]
    total = len(rooms.anomalies(rid))
    found = state.found(rid)
    surveyed = state.surveyed(rid)
    hint = hints.view(state.next_unfiled(rid), state.rungs.get(rid, 0), level)
    frames, lists = frame_view(state, rid, hint["rects"])
    if surveyed:
        left = "Surveyed: all %d filed." % total
    elif level == "hard":
        left = "%d filed. Something is still different." % found
    elif level == "easy":
        halves = [0, 0]
        for a in rooms.anomalies(rid):
            if not state.is_filed(rid, a["id"]):
                halves[0 if a["rects"][-1][0] + a["rects"][-1][2] / 2 < scene.W / 2 else 1] += 1
        left = "%d of %d filed. Still to find: %s on the left half, %s on the right." % (found, total, LEFT_WORDS[halves[0]], LEFT_WORDS[halves[1]])
    else:
        left = "%d of %d filed." % (found, total)
    waiting = None
    if pending is not None:
        waiting = {"id": pending["id"], "note": pending["note"], "name": pending["name"], "kinds": kind_choices(pending, level)}
    by_id = {a["id"]: a for a in rooms.anomalies(rid)}
    return {"id": rid, "number": rooms.NUMBER[rid], "name": rm["name"], "floor": rm["floor"], "floor_name": rooms.FLOOR_NAMES[rm["floor"]],
            "found": found, "total": total if (surveyed or level != "hard") else None, "left": left, "surveyed": surveyed, "frames": frames,
            "lists": lists, "pending": waiting, "hint": hint, "notes": [entry(by_id[i]) for i in state.filed.get(rid, [])]}


def floors_view(state):
    out = []
    for floor, name in rooms.FLOOR_NAMES.items():
        is_open = state.floor_open(floor)
        items = [{"id": rid, "number": rooms.NUMBER[rid], "name": rooms.BY_ID[rid]["name"], "found": state.found(rid),
                  "total": len(rooms.anomalies(rid)), "surveyed": state.surveyed(rid), "current": rid == state.current}
                 for rid in rooms.on_floor(floor)]
        out.append({"number": floor, "name": name, "open": is_open, "done": state.floor_done(floor), "rooms": items,
                    "why": "" if is_open else "Opens when %d rooms of the %s are surveyed." % (rooms.OPEN_AT, rooms.FLOOR_NAMES[floor - 1])})
    return out


def catalogue(state):
    """The ring binder: every entry grouped by kind, filled ones with a picture, a note and an earlier sighting of the same thing."""
    groups = {k: [] for k in scene.KINDS}
    first_seen = {}
    for a in rooms.everything():
        found = state.is_filed(a["room"], a["id"])
        item = {"number": a["number"], "found": found}
        if found:
            earlier = first_seen.get(a["shape"])
            item.update(name=a["name"], note=a["note"], room=rooms.BY_ID[a["room"]]["name"], room_number=rooms.NUMBER[a["room"]],
                        thumb=scene.thumb(a["now"] or a["last"], ghost=a["now"] is None))
            item["seen"] = ""
            if earlier is None:
                first_seen[a["shape"]] = a
            else:
                item["seen"] = "Seen before: entry %d, %s, in %s." % (
                    earlier["number"], scene.KIND_NAMES[earlier["kind"]].lower(), rooms.BY_ID[earlier["room"]]["name"])
        groups[a["kind"]].append(item)
    return [{"kind": k, "name": scene.KIND_NAMES[k], "meaning": hints.MEANINGS[k], "entries": v,
             "found": sum(1 for e in v if e["found"]), "total": len(v)} for k, v in groups.items()]


def build(state, level, pending, message="", ok=True):
    facts = state.facts()
    return {
        "ok": ok, "message": message, "difficulty": level,
        "room": room_view(state, level, pending, state.current),
        "floors": floors_view(state),
        "totals": {"surveyed": facts["surveyed"], "rooms": len(rooms.ORDER), "entries": facts["entries"], "entries_total": rooms.TOTAL,
                   "kinds": facts["kinds"], "kinds_total": len(scene.KINDS), "floors_done": sum(1 for f in rooms.FLOOR_NAMES if facts["floor%d" % f] >= 4),
                   "floors_total": len(rooms.FLOOR_NAMES), "taps": state.taps, "compares": state.compares, "lens": state.lens},
        "goals": achievements.next_goals(facts),
        "achievements": achievements.view(facts),
        "achievements_summary": achievements.summary(facts),
        "info": info.view(),
    }
