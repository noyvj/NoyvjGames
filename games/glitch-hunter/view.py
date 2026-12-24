"""Glitch Hunter -- turns the kept state into the JSON the page draws. The page never judges a rule itself."""

import achievements
import hints
import info
import quirks
import render
import rooms
import rules


def card(room, state_found, difficulty):
    """The room's rule card: every rule about something that is in the room."""
    here = []

    def rule(*events):
        here.extend(events)

    gap = any(i not in room.walls and (i % room.width in (0, room.width - 1) or i // room.width in (0, room.height - 1))
              for i in range(room.width * room.height))
    rule("in_wall")
    boxes, keys = len(room.start.boxes), len(room.start.keys)
    if boxes:
        rule("box_in_wall", "box_leap", "box_copy", "share_tile")
    if boxes > 1:
        rule("box_stack")
    if room.doors:
        rule("door_no_key", "key_spare")
        if boxes:
            rule("box_in_door")
    if keys:
        rule("carry_two", "item_copy")
    if room.gates:
        rule("gate_closed")
        if boxes:
            rule("box_in_gate")
    if room.belts:
        rule("belt_leap")
    if room.start.coins:
        rule("double_coin")
    if room.drains:
        rule("meter_wrap")
    if room.tolls:
        rule("short_toll")
    if gap:
        rule("wrapped")
        if boxes:
            rule("box_wrapped")
    entry = hints.target(room, state_found)
    out = []
    for event in here:
        text = rules.EVENTS[event][0]
        if event == "short_toll":
            text = "The toll gate wants %d coin%s on the meter." % (room.price, "" if room.price == 1 else "s")
        out.append({"event": event, "text": text, "broken": event in state_found,
                    "thin": difficulty == "easy" and entry is not None and entry["id"] == event})
    return out


def page_title(room, event):
    return rules.EVENTS[event][0]


def log(state, difficulty):
    """The Glitch Log: one page per glitch, chapter by chapter. A blank page names the rule, never the trick."""
    out = []
    for c, (name, _blurb) in enumerate(rooms.CHAPTERS):
        pages = []
        for room in rooms.in_chapter(c):
            for entry in room.data["glitches"]:
                event = entry["id"]
                moves = state.found.get(room.id, {}).get(event)
                page = {"found": moves is not None, "event": event}
                if moves is not None:
                    page.update({"room": room.id, "number": rooms.number(room), "room_name": room.data["name"],
                                 "rule": page_title(room, event), "name": rules.EVENTS[event][1], "note": entry["note"],
                                 "moves": hints.words(moves), "count": len(moves), "par": len(entry["route"]),
                                 "quirk": quirks.FAMILY_NAME[rooms.family(entry)], "cause": quirks.FLAGS[entry["flag"]][1]})
                else:
                    page["rule"] = "Not yet." if difficulty == "hard" else page_title(room, event)
                    if difficulty == "easy":
                        page.update({"room": room.id, "number": rooms.number(room)})
                pages.append(page)
        pages.sort(key=lambda p: (not p["found"], p.get("number", 0) if (p["found"] or difficulty == "easy") else 0, p["rule"]))
        out.append({"name": name, "pages": pages, "found": sum(1 for p in pages if p["found"]), "total": len(pages)})
    decoys = [{"number": rooms.number(rooms.BY_ID[r]), "name": rooms.BY_ID[r].data["name"]} for r in rooms.DECOYS if r in state.checked]
    return {"chapters": out, "checked": decoys}


def wall(state):
    out = []
    for family, name, text in quirks.FAMILIES:
        where = {rid for rid, pages in state.found.items() for event in pages if rooms.family(rooms.glitch(rid, event)) == family}
        out.append({"id": family, "name": name, "known": bool(where), "rooms": len(where), "text": text if where else "Not met yet."})
    return out


def chapters(state):
    out = []
    for c, (name, blurb) in enumerate(rooms.CHAPTERS):
        cells = []
        for room in rooms.in_chapter(c):
            found = len(state.found.get(room.id, {}))
            signed, out_clean = room.id in state.checked, room.id in state.left
            mark = "checked, clean" if signed else ("%d logged" % found if found else ("left cleanly" if out_clean else "not tried"))
            cells.append({"id": room.id, "number": rooms.number(room), "name": room.data["name"], "found": found, "left": out_clean,
                          "checked": signed, "mark": mark, "current": room.id == state.current})
        out.append({"name": name, "blurb": blurb, "rooms": cells})
    return out


def stats(state):
    tried = set(state.found) | set(state.left) | state.checked
    return {"rooms": "%d/%d" % (len(tried), rooms.TOTAL),
            "found": "%d/%d" % (sum(len(p) for p in state.found.values()), rooms.TOTAL_GLITCHES),
            "quirks": "%d/%d" % (len(achievements.quirks_known(state.found)), len(quirks.FAMILIES)),
            "decoys": "%d/%d" % (len(state.checked), len(rooms.DECOYS))}


def room_view(state, difficulty, room, live, flash):
    found = state.found.get(room.id, {})
    ended = not state.poke and bool(state.moves) and live.you == room.exit
    clean = ended and not flash["attempt"]
    marks = hints.highlighted(state, difficulty, room)
    title = "Room %d, %s" % (rooms.number(room), room.data["name"])
    return {"id": room.id, "number": rooms.number(room), "name": room.data["name"], "chapter": rooms.chapter_of(room),
            "chapter_name": rooms.CHAPTERS[rooms.chapter_of(room)][0],
            "svg": render.room_svg(room, live, hint=marks, glitch=flash["squares"], title=title),
            "describe": render.describe(room, live), "width": room.width, "height": room.height, "you": live.you,
            "rules": card(room, found, difficulty), "moves": len(state.moves), "path": hints.words(state.moves),
            "hands": ("Empty hands" if not live.hands else "Carrying %d key%s" % (live.hands, "" if live.hands == 1 else "s")),
            "meter": live.meter if (room.start.coins or room.drains or room.tolls) else None, "price": room.price or None,
            "has_keys": bool(room.start.keys), "ended": ended, "clean": clean,
            "can_signoff": clean and not found and room.id not in state.checked and room.id in state.left,
            "signed_off": room.id in state.checked, "found_here": len(found),
            "attempt": [rules.EVENTS[e][1] for e in flash["attempt"]]}


def build(state, difficulty, live, flash, message="", ok=True):
    room = rooms.BY_ID[state.current]
    values = achievements.facts(state)
    return {"ok": ok, "message": message, "difficulty": difficulty, "poke": state.poke, "stamp": flash["stamp"],
            "room": room_view(state, difficulty, room, live, flash), "hints": hints.view(state, difficulty, room),
            "chapters": chapters(state), "stats": stats(state), "wall": wall(state), "goals": achievements.next_goals(values),
            "achievements": achievements.view(values), "achievements_summary": achievements.summary(values), "info": info.view()}


def frames(room, moves, title):
    """The replay clip: the picture before the first move and after each one, with the glitch squares marked where a rule gave way."""
    state = room.start
    out = [{"svg": render.room_svg(room, state, title=title), "text": "Start of the room.", "glitch": []}]
    for n, action in enumerate(moves, 1):
        state, events = rules.step(room, state, action)
        names = sorted(rules.EVENTS[e][1] for e in events)
        text = "Move %d of %d: %s." % (n, len(moves), hints.WORDS[action])
        if names:
            text += " GLITCH: %s." % ", ".join(names)
        out.append({"svg": render.room_svg(room, state, glitch=(state.you,) if names else (), title=title), "text": text, "glitch": names})
    return out
