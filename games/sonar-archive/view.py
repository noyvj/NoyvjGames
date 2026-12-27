"""Sonar Archive -- everything the page draws, as plain data."""

import achievements
import art
import hints
import logic
import shapes
import species
import waters

LEVELS = ("easy", "normal", "hard")
LEVEL_NOTES = {
    "easy": "Water ruled out by your sounders is hatched, and each contact shows how many places it still has.",
    "normal": "Only the last sounder you heard hatches the water it rules out.",
    "hard": "Numbers only. Work the rest out yourself.",
}


def levels(level):
    return [{"id": i, "word": i.title(), "current": i == level, "note": LEVEL_NOTES[i]} for i in LEVELS]


def _heard(chart, run):
    """[(instrument, reading)] for everything heard so far, own pings included."""
    out = [chart["readings"][i] for i in sorted(run["sent"])]
    out += [(("s", c), logic.reading(("s", c), chart["solution"], chart["n"])) for c in sorted(run["own"])]
    return out


def _ruled(chart, run, level):
    n, mask = chart["n"], 0
    if level == "easy":
        heard = _heard(chart, run)
    elif level == "normal" and run["last"]:
        kind, at = run["last"]
        heard = [chart["readings"][at]] if kind == "given" else [(("s", at), logic.reading(("s", at), chart["solution"], n))]
    else:
        heard = []
    for inst, number in heard:
        if inst[0] == "s":
            mask |= logic.rings(inst[1], number, n)[0]
    return mask


def _unit(inst, number):
    if inst[0] == "s":
        return "nearest contact %d step%s away" % (number, "" if number == 1 else "s")
    return "%d contact square%s" % (number, "" if number == 1 else "s")


def chart_view(game, level):
    run = game.run
    if not run:
        return None
    chart, n = game.chart, game.chart["n"]
    seen = game.entries()
    buoys = {inst[1]: i for i, inst in enumerate(chart["instruments"]) if inst[0] in ("s", "d")}
    ruled = _ruled(chart, run, level)
    hint_cells, hint_inst = [], None
    look = say = ""
    if run["rung"]:
        tip = hints.suggestion(game)
        look, say, hint_cells, hint_inst = tip["look"], tip["say"] if run["rung"] > 1 else "", tip["cells"] if run["rung"] > 1 else [], tip["inst"]
    cells = []
    for c in range(n * n):
        bit = 1 << c
        mark = "echo" if run["echo"] & bit else ("water" if run["water"] & bit else "")
        at = waters.square_name(c, n)
        cell = {"c": c, "at": at, "mark": mark, "inst": buoys.get(c), "kind": "", "own": None, "ruled": bool(ruled & bit and not mark),
                "wrong": bool(run["flag"] & bit), "hint": c in hint_cells}
        words = [at]
        if c in buoys:
            index = buoys[c]
            inst, number = chart["readings"][index]
            cell["kind"] = inst[0]
            cell["reading"] = number if index in run["sent"] else None
            words.append("sounder" if inst[0] == "s" else "listening dish")
            words.append(_unit(inst, number) if index in run["sent"] else "not sent yet")
        elif c in run["own"]:
            cell["own"] = logic.reading(("s", c), chart["solution"], n)
            words.append("your ping, " + ("contact" if mark == "echo" else _unit(("s", c), cell["own"])))
        else:
            words.append({"echo": "marked contact", "water": "marked water", "": "unmarked"}[mark])
        if cell["ruled"]:
            words.append("ruled out")
        if cell["wrong"]:
            words.append("this mark is wrong")
        if cell["hint"]:
            words.append("suggested")
        cell["label"] = ", ".join(words)
        cells.append(cell)
    lines = {"r": [None] * n, "c": [None] * n}
    instruments = []
    for i, (inst, number) in enumerate(chart["readings"]):
        sent = i in run["sent"]
        name = waters.instrument_name(inst, n)
        row = {"i": i, "kind": inst[0], "name": name, "sent": sent, "reading": number if sent else None, "hint": i == hint_inst,
               "label": name[0].upper() + name[1:] + ": " + (_unit(inst, number) if sent else "not sent yet")}
        instruments.append(row)
        if inst[0] in lines:
            lines[inst[0]][inst[1]] = row
    left = None
    if level == "easy":
        left = logic.places_left(n, chart["shapes"], _heard(chart, run), run["echo"], run["water"])
    contacts = []
    for k, (sp, _mask) in enumerate(chart["contacts"]):
        letter = hints.LETTERS[k]
        known = sp["id"] in seen
        squares = shape_cells(sp)
        contacts.append({"letter": letter, "name": sp["name"] if known else "Unknown contact", "known": known, "size": len(squares),
                         "art": art.outline(squares, "Outline of contact %s, %d squares" % (letter, len(squares))),
                         "places": left[k] if left else None})
    total = logic.count(chart["solution"])
    marked = logic.count(run["echo"])
    return {"id": run["id"], "title": chart["title"], "n": n, "zone": species.ZONES[chart["zone"] - 1]["name"], "cells": cells,
            "rows": lines["r"], "cols": lines["c"], "instruments": instruments, "contacts": contacts, "marked": marked, "total": total,
            "unsent": sum(1 for r in instruments if not r["sent"]), "rung": run["rung"], "look": look, "say": say,
            "silent": not run["own"], "unaided": not (run["hinted"] or run["checked"]), "fresh": not game.touched()}


def shape_cells(sp):
    return shapes.cells(sp["shape"])


def done(game):
    info = game.done
    if not info:
        return None
    chart = waters.chart(info["id"])
    notes = []
    notes.append("★ Silent: no ping of your own." if info["silent"] else "No Silent star this time: you pinged on your own.")
    notes.append("★ Unaided: no suggestion, no check." if info["unaided"] else "No Unaided star this time.")
    if not info["first"]:
        notes.append("Already on file. Stars are kept.")
    found = []
    for sp, _mask in chart["contacts"]:
        found.append({"name": sp["name"], "kind": sp["kind"], "note": sp["note"], "log": sp["log"], "new": sp["id"] in info["new"],
                      "art": art.portrait(sp, shape_cells(sp), sp["name"])})
    cid = info["id"]
    if cid in waters.CAMPAIGN:
        at = waters.IDS.index(cid)
        after = [c for c in waters.IDS[at + 1:] + waters.IDS[:at] if c not in game.filed]
        next_id = after[0] if after else game.next_chart()
    else:
        next_id = "drift-%d" % game.next_drift()
    return {"id": cid, "title": chart["title"], "notes": notes, "found": found, "next": next_id,
            "map": art.sea_map(chart["n"], chart["contacts"], "The filed chart, with every contact where it lay")}


def board(game):
    out = []
    current = game.run["id"] if game.run else None
    for zone in species.ZONES:
        rows = []
        for cid in waters.IDS:
            if int(cid[1]) != zone["id"]:
                continue
            chart = waters.chart(cid)
            stars = game.filed.get(cid)
            status = "Not filed"
            if stars is not None:
                status = "Filed" + (" · ★ Silent" if stars["silent"] else "") + (" · ★ Unaided" if stars["unaided"] else "")
            rows.append({"id": cid, "title": chart["title"], "status": status, "filed": stars is not None, "current": cid == current,
                         "size": "%d×%d, %d contacts" % (chart["n"], chart["n"], len(chart["contacts"]))})
        out.append({"id": zone["id"], "title": zone["name"], "blurb": zone["blurb"], "charts": rows,
                    "done": sum(1 for r in rows if r["filed"]), "total": len(rows)})
    return out


def catalogue(game):
    seen = game.entries()
    out = []
    for zone in species.ZONES:
        rows = []
        for sp in species.SPECIES:
            if sp["zone"] != zone["id"]:
                continue
            have = sp["id"] in seen
            squares = shape_cells(sp)
            rows.append({"id": sp["id"], "seen": have, "kind": sp["kind"], "name": sp["name"] if have else "Unfiled %s" % sp["kind"],
                         "note": sp["note"] if have else "", "log": sp["log"] if have else "", "size": len(squares),
                         "art": art.portrait(sp, squares, sp["name"]) if have else art.outline(squares, "Outline only, %d squares" % len(squares))})
        out.append({"zone": zone["name"], "rows": rows, "have": sum(1 for r in rows if r["seen"]), "total": len(rows)})
    return out


def stats(game):
    seen = game.entries()
    values = game.facts()
    return {"filed": values["charts"], "charts": waters.TOTAL, "entries": len(seen), "entries_total": species.TOTAL,
            "creatures": values["creatures"], "wrecks": values["wrecks"], "drift": game.drift_count, "silent": values["silent"],
            "unaided": values["unaided"], "next_chart": game.next_chart(), "next_drift": game.next_drift()}


def achievement_rows(game):
    values = game.facts()
    return {"achievements": achievements.view(values), "achievements_summary": achievements.summary(values),
            "goals": achievements.next_goals(values)}
