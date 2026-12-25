"""Space Museum -- builds the one reply the page draws. Pure: it reads the state and the catalogue and changes nothing."""

import achievements
import briefs
import hints
import info
import layout
import progress
import render
import rooms


def objects_of(state, cat, helpful=()):
    """Every held object the catalogue knows, with where it is and whether it is new."""
    where = {}
    for room_id, slots in state.layout.items():
        names = rooms.slot_names(rooms.BY_ID[room_id])
        for slot, oid in slots.items():
            where[oid] = (room_id, "%s, %s" % (rooms.BY_ID[room_id]["name"], names[int(slot) - 1]))
    out = []
    fresh = set(state.new)
    for oid in state.held_ids():
        obj = cat.get(oid)
        if not obj:
            continue
        room_id, at = where.get(oid, ("", ""))
        out.append(dict(obj, room=room_id, at=at, new=oid in fresh, day=state.seen.get(oid, ""), helps=oid in helpful))
    return out


def room_view(state, cat, ghost=None):
    room = rooms.BY_ID[state.room]
    names = rooms.slot_names(room)
    held = state.layout.get(room["id"], {})
    by_index = {int(s) - 1: cat.get(o) for s, o in held.items() if cat.get(o)}
    slots = [{"slot": str(i + 1), "kind": room["slots"][i], "name": names[i], "object": held.get(str(i + 1), "") if i in by_index else ""}
             for i in range(len(room["slots"]))]
    placed = layout.placed(state.layout, room["id"], cat)
    jobs = []
    for kind, (text, clauses, note) in zip(rooms.KINDS, room["jobs"]):
        job_id = "%s.%s" % (room["id"], kind)
        done = job_id in state.done
        jobs.append({"id": job_id, "kind": kind, "title": rooms.KIND_NAMES[kind], "text": text, "done": done,
                     "now": briefs.met(clauses, placed), "note": note if done else "", "parts": briefs.check(clauses, placed)})
    lit = "%s.b" % room["id"] in state.done
    look = state.looks.get(room["id"], 0)
    cases = [{"slot": str(n + 1), "name": names[n], "word": state.cards.get("%s.%d" % (room["id"], n + 1), "")}
             for n, k in enumerate(room["slots"]) if k == "c"]
    return {"id": room["id"], "name": room["name"], "wing": room["wing"], "blurb": room["blurb"], "lit": lit, "slots": slots, "jobs": jobs,
            "size": render.slot_count_text(room), "svg": render.room_svg(room, by_index, names, lit, look, ghost),
            "sign": state.signs.get(room["id"], []), "cases": cases, "look": look}


def build(state, cat, difficulty, message="", ok=True):
    hint, ghost = hints.view(state, cat)
    helpful = hints.helpers(state, cat, hint["job"]) if difficulty == "easy" and hint["job"] else set()
    room_list = [{"id": i, "name": rooms.BY_ID[i]["name"], "lit": "%s.b" % i in state.done,
                  "done": sum(1 for k in rooms.KINDS if "%s.%s" % (i, k) in state.done)} for i in rooms.ORDER]
    totals = progress.totals(state)
    values = achievements.facts(state)
    by_game = {}
    for oid in state.seen:
        obj = cat.get(oid)
        if obj:
            by_game[obj["source"]] = by_game.get(obj["source"], 0) + 1
    return {
        "ok": ok,
        "message": message,
        "spoken": message,
        "difficulty": difficulty,
        "room": room_view(state, cat, ghost),
        "rooms": room_list,
        "floor": render.floor_svg(room_list, state.room, totals["percent"]),
        "totals": totals,
        "goals": progress.goals(state, cat),
        "hint": hint,
        "donations": {"count": totals["donations"], "by_game": sorted(by_game.items())},
        "words": {"sign_first": rooms.SIGN_FIRST, "sign_second": rooms.SIGN_SECOND, "card": rooms.CARD_WORDS, "looks": rooms.LOOKS},
        "objects": objects_of(state, cat, helpful),
        "shapes": render.SHAPES,
        "info": info.INFO,
        "achievements": achievements.view(values),
        "achievements_summary": achievements.summary(values),
    }
