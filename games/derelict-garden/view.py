"""Derelict Garden -- turn the state into the JSON the page draws. The page never reads engine objects and never judges a need itself."""

import achievements
import hints
import info
import plants
import render
import rules
import sections

STAGE_WORDS = ("Seed", "Sprout", "In leaf", "In bloom")


def plant_name(pid):
    return plants.BY_ID[pid]["name"]


def _need_rows(needs, met):
    out = []
    for need, ok in zip(needs, met):
        key = need[0]
        rule = plants.NEEDS[key][1]
        if key in "NY":
            rule += " " + plant_name(need[2:])
        out.append({"word": plants.need_word(need), "rule": rule, "met": ok, "kind": rules.NEED_FIXTURE.get(need, "neighbour")})
    return out


def beds(state, judged):
    board = sections.BY_ID[state.current]
    best = state.best_of(state.current)
    out = []
    for i, row in enumerate(judged):
        plant = plants.BY_ID[row["plant"]]
        cell = row["cell"]
        out.append({"index": i, "plant": row["plant"], "name": plant["name"], "cell": cell, "pot": row["plant"] in board["pots"],
                    "where": "in the tray" if cell is None else hints.square_words(board, cell), "stage": best[i], "now": row["stage"],
                    "stage_word": STAGE_WORDS[best[i]], "needs": _need_rows(row["needs"], row["met"]), "happy": all(row["met"])})
    return out


def grid(state, judged, ghosts, art):
    """One row per square; `art` collects each picture once under the key the square names."""
    board = sections.BY_ID[state.current]
    placed = state.layout()
    lit = rules.lit_cells(board, placed)
    best = state.best_of(state.current)
    at = {row["cell"]: i for i, row in enumerate(judged) if row["cell"] is not None}
    ghost_at = {cell: item for cell, item in ghosts}
    decor = state.decor.get(state.current, {})

    def picture(key, make):
        if key not in art:
            art[key] = make()
        return key

    def plant_art(pid, stage):
        plant = plants.BY_ID[pid]
        return picture("plant:%s:%d" % (pid, stage), lambda: render.plant(plant["shape"], plant["colour"], stage))

    def item_art(item):
        if item.startswith("pot:"):
            return plant_art(item[4:], best[list(board["plants"]).index(item[4:])])
        return picture(item, lambda: render.icon(item))

    out = []
    for cell in range(board["size"] ** 2):
        row, col = rules.row_col(board["size"], cell)
        kind = "hull" if cell in board["hull"] else "bed" if cell in board["beds"] else "plot" if cell in board["plots"] else "floor"
        square = {"i": cell, "row": row + 1, "col": col + 1, "kind": kind, "lit": cell in lit, "item": placed.get(cell, ""), "art": "",
                  "name": "", "stage": None, "ghost": "", "ghost_art": "", "decor": "", "label": ""}
        words = [{"hull": "Hull", "bed": "Bed", "plot": "Empty pot bed", "floor": "Floor"}[kind]]
        if cell in at:
            i = at[cell]
            pid = judged[i]["plant"]
            square.update(art=plant_art(pid, best[i]), name=plant_name(pid), stage=best[i], bed=i, happy=all(judged[i]["met"]))
            missing = [plants.need_word(n) for n, ok in zip(judged[i]["needs"], judged[i]["met"]) if not ok]
            words = ["%s, %s" % (plant_name(pid), STAGE_WORDS[best[i]].lower())]
            words.append("wants " + ", ".join(missing) if missing else "has all it wants")
        elif square["item"]:
            square.update(art=item_art(square["item"]), name=rules.FIXTURE_NAMES[square["item"]])
            words = [square["name"]]
        if cell in ghost_at and placed.get(cell) != ghost_at[cell]:
            item = ghost_at[cell]
            square["ghost"] = item
            square["ghost_art"] = item_art(item)
            words.append("hint: %s goes here" % hints.item_name(item).lower().replace("the ", "a ", 1))
        if cell in decor and not square["item"]:
            square["decor"] = decor[cell]
            picture(decor[cell], lambda: render.icon(decor[cell]))
            words.append("decorated with a " + dict(render.ORNAMENTS)[decor[cell]].lower())
        if square["lit"] and kind != "hull":
            words.append("lamplight")
        square["label"] = "Row %d, column %d: %s" % (row + 1, col + 1, ", ".join(words))
        out.append(square)
    return out


def tray(state, art):
    board = sections.BY_ID[state.current]
    left = rules.left_in_tray(board, state.layout())
    out = []
    for item, total in rules.stock(board).items():
        if item.startswith("pot:"):
            plant = plants.BY_ID[item[4:]]
            name = plant["name"] + " pot"
            key = "plant:%s:%d" % (plant["id"], 1)
            art.setdefault(key, render.plant(plant["shape"], plant["colour"], 1))
            rule = "Set it in an empty pot bed."
        else:
            name = rules.FIXTURE_NAMES[item]
            key = item
            art.setdefault(key, render.icon(item))
            rule = plants.NEEDS[[n for n, f in rules.NEED_FIXTURE.items() if f == item][0]][1]
        out.append({"item": item, "name": name, "left": left.get(item, 0), "total": total, "art": key, "rule": rule, "pot": item.startswith("pot:")})
    return out


def sections_list(state):
    out = []
    for board in sections.ALL:
        sid = board["id"]
        best = state.best_of(sid)
        out.append({"id": sid, "number": board["number"], "name": board["name"], "size": board["size"], "beds": len(board["plants"]),
                    "bloom": sum(1 for s in best if s >= rules.BLOOM), "restored": sid in state.restored, "tidy": sid in state.tidy,
                    "current": sid == state.current})
    return out


def card(pid, found):
    plant = plants.BY_ID[pid]
    out = {"id": pid, "found": found, "shelf": plant["shelf"], "name": plant["name"] if found else "Not yet seen", "real": plant["real"]}
    homes = [b["number"] for b in sections.ALL if pid in b["plants"]]
    out["homes"] = "Grows in section %s." % ", ".join(str(n) for n in homes)
    out["needs"] = [plants.need_word(n) for n in plant["needs"]]
    if found:
        out.update(latin=plant["latin"], fact=plant["fact"], nasa=plant["nasa"], gbif=plant["gbif"],
                   art=render.plant(plant["shape"], plant["colour"], rules.BLOOM))
    else:
        out["hint_name"] = plant["name"]
    return out


def book(state):
    found = set(state.found())
    out = []
    for shelf, title in plants.SHELVES:
        cards = [card(pid, pid in found) for pid in plants.of_shelf(shelf)]
        out.append({"id": shelf, "name": title, "cards": cards, "found": sum(1 for c in cards if c["found"]), "total": len(cards)})
    return out


def build(state, level, message="", ok=True, moss_lean=0.0, said=""):
    board = sections.BY_ID[state.current]
    judged = state.judged()
    hint = hints.view(board, state.layout(), judged, state.rungs.get(state.current, 0), level)
    art = {}
    squares = grid(state, judged, hint["ghosts"], art)
    found = state.found()
    facts = state.facts()
    best = state.best_of(state.current)
    out = {
        "ok": ok, "message": message, "said": said, "difficulty": level,
        "section": {"id": state.current, "number": board["number"], "name": board["name"], "size": board["size"], "cells": squares,
                    "tray": tray(state, art), "beds": beds(state, judged), "restored": state.current in state.restored,
                    "full_now": rules.is_full_bloom(judged), "bloom": sum(1 for s in best if s >= rules.BLOOM), "total": len(best),
                    "par": sections.par(board, level), "tries": state.tries.get(state.current, 0), "helped": state.current in state.helped,
                    "tidy": state.current in state.tidy, "helpful": hints.helpful(board, state.layout(), judged) if level == "easy" else {},
                    "hint": hint},
        "art": art,
        "ornaments": [{"id": i, "name": n, "art": render.icon(i)} for i, n in render.ORNAMENTS],
        "moss": render.moss(moss_lean),
        "sections": sections_list(state),
        "totals": {"restored": len(state.restored), "sections": sections.TOTAL, "bloom": facts["bloom"],
                   "bloom_total": sum(len(b["plants"]) for b in sections.ALL), "cards": len(found), "cards_total": plants.TOTAL,
                   "placed": state.placements},
        "goals": achievements.next_goals(facts),
        "achievements": achievements.view(facts),
        "achievements_summary": achievements.summary(facts),
        "info": info.view(),
    }
    return out
