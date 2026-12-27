"""Fogwalk -- turns the state into what the page draws. No DOM and no clock; every word a player reads about a square or a landmark is made here."""

import achievements
import art
import landmarks
import terrain
import world

LEVELS = (
    ("easy", "Easy", "Glimmers show through the fog where something unfiled waits, and each landmark says which way it lies."),
    ("normal", "Normal", "Each unfiled landmark says which way it lies from the gate."),
    ("hard", "Hard", "Nothing is told until you have lit it."),
)
LEVEL_IDS = tuple(x[0] for x in LEVELS)


def levels(current):
    return [{"id": i, "word": w, "note": n, "current": i == current} for i, w, n in LEVELS]


def _percent(vid, mapped):
    could = world.can_map(vid)
    return 100 * bin(mapped & could).count("1") // bin(could).count("1")


def _where(valley, mark):
    way, steps = terrain.compass(valley, mark["cells"][0])
    return "%s of the gate, about %d steps" % (way, steps)


def _mark_row(game, valley, mark, level, seen):
    run = game.run
    row = landmarks.BY_ID[mark["id"]]
    found = mark["id"] in run["found"]
    charted = any(seen >> c & 1 for c in mark["cells"])
    known = found or mark["id"] in game.catalogue
    out = {"id": mark["id"], "found": found, "name": row["name"] if known else "Something unfiled", "note": row["note"] if found else "",
           "rule": "", "rule_word": "", "glyph": "?", "where": "", "art": art.portrait(mark["id"], known) if (known or charted) else ""}
    if known or charted or level != "hard":
        rule = mark["rule"]
        out.update(rule=landmarks.RULE_TEXT[rule], rule_word=landmarks.RULE_WORD[rule], glyph=landmarks.RULE_GLYPH[rule])
    if not found and (charted or level != "hard"):
        out["where"] = _where(valley, mark)
    return out


def _cells(game, valley, level, seen):
    run = game.run
    n = valley["n"]
    light = terrain.lit(valley, run["lamps"])
    where = {c: m for m in valley["marks"] for c in m["cells"]}
    free = terrain.standable(valley)
    out = []
    for i, letter in enumerate(valley["ground"]):
        mark = where.get(i)
        state = "lit" if light >> i & 1 else "memory" if seen >> i & 1 else "fog"
        lamp = ("kept" if i in run["pins"] else "lamp") if i in run["lamps"] else ""
        glimmer = level == "easy" and state == "fog" and mark is not None and mark["id"] not in run["found"]
        shown = mark["id"] if mark and state != "fog" else None
        named = bool(shown) and (shown in run["found"] or shown in game.catalogue)
        words = [terrain.square_name(i, n)]
        if state == "fog":
            words.append("fog" + (", a glimmer" if glimmer else ""))
        else:
            if mark:
                words.append(landmarks.BY_ID[mark["id"]]["name"] if named else "something unfiled")
            else:
                words.append(terrain.GROUND[letter])
            words.append("lit" if state == "lit" else "dark, on your map")
        if lamp:
            words.append("kept lantern" if lamp == "kept" else "lantern")
        out.append({"c": i, "state": state, "lamp": lamp, "open": bool(free >> i & 1), "mark": shown or "", "glimmer": glimmer,
                    "label": ", ".join(words), "svg": art.tile(letter, i, state, shown, lamp or None, glimmer, named)})
    return out


def valley_view(game, level):
    if game.run is None:
        return None
    vid, valley, run = game.current, game.valley, game.run
    seen = game.seen()
    total = len(valley["marks"])
    campaign = vid in world.CAMPAIGN
    stars = game.stars.get(vid)
    return {
        "id": vid, "name": valley["name"], "blurb": valley["blurb"], "n": valley["n"], "walk": not campaign,
        "lanterns": valley["lanterns"], "spare": game.spare(), "moves": run["moves"], "par": valley["par"],
        "found": len(run["found"]), "total": total, "complete": len(run["found"]) == total, "mapped": _percent(vid, seen),
        "cells": _cells(game, valley, level, seen), "marks": [_mark_row(game, valley, m, level, seen) for m in valley["marks"]],
        "stars": [] if not campaign else _star_words(game, vid, stars),
        "next": world.following(vid) if campaign else "n-%d" % game.next_walk(),
        "fresh": not run["lamps"] and not run["moves"], "rung": game.rung, "hint": game.said,
    }


def _star_words(game, vid, stars):
    charted = vid in game.charted()
    return [{"id": "catalogued", "word": "Catalogued", "on": stars is not None},
            {"id": "charted", "word": "Charted", "on": charted},
            {"id": "light", "word": "Light step (%d lanterns set)" % world.CAMPAIGN[vid]["par"], "on": bool(stars and stars["light"])},
            {"id": "unaided", "word": "Unaided", "on": bool(stars and stars["unaided"])}]


def board(game):
    out = []
    charted = game.charted()
    for vid in world.IDS:
        valley = world.CAMPAIGN[vid]
        found = sum(1 for m in valley["marks"] if m["id"] in game.catalogue)
        stars = game.stars.get(vid)
        words = ["%d/%d landmarks" % (found, len(valley["marks"])), "%d%% charted" % _percent(vid, game.mapped.get(vid, 0))]
        marks = sum((stars is not None, vid in charted, bool(stars and stars["light"]), bool(stars and stars["unaided"])))
        words.append("%d/4 marks" % marks)
        out.append({"id": vid, "title": valley["name"], "size": "%dx%d" % (valley["n"], valley["n"]), "blurb": valley["blurb"],
                    "status": " · ".join(words), "done": stars is not None, "charted": vid in charted, "current": game.current == vid,
                    "started": vid in game.runs})
    return out


def great_map(game):
    return [{"id": v, "title": world.CAMPAIGN[v]["name"], "percent": _percent(v, game.mapped.get(v, 0)),
             "svg": art.thumb(world.CAMPAIGN[v], game.mapped.get(v, 0), game.catalogue)} for v in world.IDS]


def catalogue(game):
    out = []
    for vid in world.IDS:
        valley = world.CAMPAIGN[vid]
        rows = []
        for mark in valley["marks"]:
            row = landmarks.BY_ID[mark["id"]]
            seen = mark["id"] in game.catalogue
            rows.append({"id": mark["id"], "seen": seen, "name": row["name"] if seen else "Unfiled", "note": row["note"] if seen else "",
                         "rule": landmarks.RULE_WORD[mark["rule"]], "glyph": landmarks.RULE_GLYPH[mark["rule"]], "art": art.portrait(mark["id"], seen)})
        out.append({"valley": valley["name"], "have": sum(1 for r in rows if r["seen"]), "total": len(rows), "rows": rows})
    return out


def stats(game):
    charted = game.charted()
    stars = sum(1 + s["light"] + s["unaided"] for s in game.stars.values()) + len(charted)
    return {"entries": len(game.catalogue), "entries_total": landmarks.TOTAL, "valleys": len(game.stars), "valleys_total": world.TOTAL,
            "charted": len(charted), "marks": stars, "marks_total": 4 * world.TOTAL, "walks": game.walk_count,
            "next_walk": game.next_walk(), "walk_in_hand": ("n-%d" % game.walk[0]) if game.walk and (game.walk[1]["lamps"] or game.walk[1]["moves"]) else "", "next_valley": game.next_valley()}


def achievement_rows(game):
    values = game.facts()
    return {"achievements": achievements.view(values), "achievements_summary": achievements.summary(values), "goals": achievements.next_goals(values)}
