"""Airlock Sorter -- everything the page draws, worked out from the state."""

import achievements
import art
import belt
import parcels
import shifts

NO_RUN = {"active": False}


def card_rows(shift, line=None, why=""):
    return [{"n": i + 1, "words": parcels.line_words(rule), "bin": rule[1], "lit": why if i == line else ""} for i, rule in enumerate(shift["rules"])]


def parcel_box(parcel, shift):
    shows = shifts.shows(shift)
    words = parcels.tags(parcel, shows)
    glyph = parcels.MARK_GLYPHS[parcel["mark"]]
    return {"tags": words, "glyph": glyph, "words": ", ".join(words), "art": art.parcel_svg(parcel, shows)}


def dock(state, speed):
    run = state.run
    if not run:
        return dict(NO_RUN, offer=offer(state))
    shift = state.shift
    rung = run["hint"]
    line = parcels.line_for(shift["rules"], state.parcel) if rung else None
    waiting = run["waiting"]
    return {"active": True, "shift": shift_head(shift), "index": run["index"], "number": run["index"] + 1, "total": belt.PER_SHIFT,
            "right": run["right"], "missed": len(run["misses"]), "waiting": waiting,
            "parcel": None if waiting else parcel_box(state.parcel, shift),
            "card": card_rows(shift, line, "hint"),
            "limit_ms": 0 if waiting or rung else belt.limit_ms(shift["id"], speed),
            "hint": hint_box(shift, state.parcel, rung, waiting)}


def shift_head(shift):
    watch = shifts.WATCH_BY_ID[shift["watch"]]
    return {"id": shift["id"], "number": shifts.number(shift["id"]), "title": shift["title"], "note": shift["note"], "watch": watch["title"]}


def hint_box(shift, parcel, rung, waiting):
    out = {"rung": rung, "can_ask": not waiting and rung < 2, "text": "", "bin": ""}
    if rung:
        line = parcels.line_for(shift["rules"], parcel)
        out["text"] = "Read from the top: line %d is the first that fits. The clock has stopped for this parcel." % (line + 1)
        if rung > 1:
            bin_id = shift["rules"][line][1]
            out["bin"] = bin_id
            out["text"] = "Line %d sends it to the %s." % (line + 1, parcels.BIN_WORDS[bin_id])
    return out


def offer(state):
    return shift_head(shifts.BY_ID[state.next_shift()])


def summary(state):
    s = state.summary
    if not s:
        return None
    shift = shifts.BY_ID[s["shift"]]
    misses = []
    for parcel, chosen in s["misses"]:
        line = parcels.line_for(shift["rules"], parcel)
        misses.append({"words": ", ".join(parcels.tags(parcel, shifts.shows(shift))), "line": line + 1, "rule": parcels.line_words(shift["rules"][line]),
                       "chosen": parcels.BIN_WORDS[chosen] if chosen else ""})
    title = "Shift done: %d of %d sent the right way." % (s["right"], s["total"])
    notes = []
    if s["first"]:
        notes.append("New mission patch: %s." % shift["title"])
    if s["star"]:
        notes.append("Nothing in the catch net: a star rim.")
    else:
        notes.append("The catch net holds them safely. A shift with no misses adds a star rim, and Practice has no clock.")
    return {"shift": shift_head(shift), "title": title, "notes": notes, "misses": misses, "card": card_rows(shift),
            "art": art.patch_svg(shift, shifts.number(shift["id"]), state.patches[shift["id"]]), "offer": offer(state)}


def board(state):
    current = state.run["shift"] if state.run else ""
    out = []
    for watch in shifts.WATCHES:
        rows = []
        for shift in shifts.SHIFTS:
            if shift["watch"] != watch["id"]:
                continue
            patch = state.patches.get(shift["id"])
            number = shifts.number(shift["id"])
            status = "Not yet finished"
            if patch:
                status = "Patch and star rim" if patch["star"] else "Patch earned"
                if patch["timed"]:
                    status += ", done on the clock"
            rows.append({"id": shift["id"], "number": number, "title": shift["title"], "lines": len(shift["rules"]), "note": shift["note"],
                         "earned": bool(patch), "star": bool(patch and patch["star"]), "status": status, "current": shift["id"] == current,
                         "art": art.patch_svg(shift, number, patch)})
        out.append({"id": watch["id"], "title": watch["title"], "blurb": watch["blurb"], "shifts": rows,
                    "done": sum(1 for r in rows if r["earned"]), "total": len(rows)})
    return out


def speeds(speed, state):
    shift_id = state.run["shift"] if state.run else state.next_shift()
    out = []
    for sid in belt.SPEEDS:
        ms = belt.limit_ms(shift_id, sid)
        clock = "%g seconds a parcel on this card" % (ms / 1000.0) if ms else "no time limit"
        out.append({"id": sid, "word": belt.SPEED_WORDS[sid], "note": "%s %s" % (belt.SPEED_NOTES[sid], clock.capitalize() + "."), "current": sid == speed})
    return out


def bins():
    return [{"id": b, "word": parcels.BIN_WORDS[b], "arrow": parcels.BIN_ARROWS[b], "note": parcels.BIN_NOTES[b]} for b in parcels.BINS]


def stats(state):
    return {"sorted": state.tally["sorted"], "practice": state.tally["practice"], "patches": len(state.patches), "patches_total": shifts.TOTAL,
            "streak": state.streak, "best_streak": state.best_streak}


def goals(state):
    return achievements.next_goals(state.facts())


def achievement_rows(state):
    values = state.facts()
    return {"achievements": achievements.view(values), "achievements_summary": achievements.summary(values)}
