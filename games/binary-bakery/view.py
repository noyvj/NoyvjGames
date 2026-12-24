"""Binary Bakery -- turns the state into what the page draws. Nothing here changes anything."""

import achievements
import bakebook
import bits
import customers
import hints
import orders
import practice
import render
import render_bakes
import solver

ASCII_CARD = [[chr(c), c] for c in range(ord("A"), ord("Z") + 1)]
HEX_CARD = [["%X" % v, v] for v in range(16)]


def title(order):
    kind = order["kind"]
    if kind == "batch":
        return "Two bags: %d and %d" % order["bags"]
    if kind == "add":
        return "Make %d altogether" % order["total"]
    if kind == "letter":
        return "Spell %s" % order["word"]
    if kind == "hex":
        return "Icing code %s" % order["code"]
    return "Make %d" % order["target"]


HOW = {
    "exact": "Flip trays on until the row bakes exactly the number on the slip.",
    "batch": "Each row is one bag. Either bag may go on either row.",
    "add": "The top row is already baked and cannot change. Fill your row so both rows together make the number.",
    "broken": "Some switches are stuck. Work around them: there is exactly one way.",
    "letter": "One row per letter. Each row must bake that letter's code number.",
    "hex": "One row per digit. A digit from 0 to 9 is itself; A to F stand for 10 to 15.",
}


def carry_table(order, switches):
    """Column addition of the two rows of an Add slip, biggest column first, with one extra column for a last carry."""
    trays = order["rows"][0]["trays"]
    n = len(trays)
    columns, carry = [], 0
    for k in range(n):                     # smallest column first
        i = n - 1 - k
        a, b = switches[0][i], switches[1][i]
        total = a + b + carry
        columns.append({"size": trays[i], "carry": carry, "top": a, "yours": b, "sum": total & 1})
        carry = total >> 1
    columns.append({"size": trays[0] * 2, "carry": carry, "top": 0, "yours": 0, "sum": carry})
    return list(reversed(columns))


def _row_view(order, row, setting, done):
    trays = []
    for i, size in enumerate(row["trays"]):
        on = bool(setting[i])
        stuck = i in row["stuck"]
        word = "On" if on else "Off"
        if stuck:
            word = "Stuck on" if on else "Stuck off"
        elif row["fixed"] is not None:
            word = "Baked" if on else "Empty"
        trays.append({"size": size, "on": on, "stuck": stuck, "movable": orders.movable(row, i) and not done, "word": word,
                      "spare": bool(size & (size - 1)), "art": render.tray_svg(size, on)})
    made = bits.value(row["trays"], setting)
    spares = sum(1 for t in trays if t["spare"])
    binary = bits.string(setting) if not spares else "%s | %s" % (bits.string(setting[:-spares]), bits.string(setting[-spares:]))
    return {"label": row["label"], "trays": trays, "made": made, "binary": binary, "sum": bits.words(row["trays"], setting),
            "target": row["target"] if order["kind"] in ("letter", "hex") else None, "fixed": row["fixed"] is not None}


def counter(state):
    order = state.order
    work = state.work_of(order)
    person = customers.BY_ID[order["customer"]]
    done = work["done"]
    queue = bool(order.get("practice"))
    where = "Practice counter · slip %d · code %s" % (order["number"], state.practice["seed"]) if queue else (
        "Chapter %d · slip %d%s" % (order["chapter"] + 1, order["number"], " · served" if order["id"] in state.served else ""))
    out = {"id": "practice:%s:%d:%d" % (state.practice["seed"], state.practice["trays"], order["number"]) if queue else order["id"],
           "number": order["number"], "where": where, "practice": queue, "kind": order["kind"], "title": title(order),
           "how": HOW[order["kind"]], "customer": person["name"], "line": person["line"], "ask": order["ask"], "done": done,
           "served": order["id"] in state.served, "thanks": order["thanks"] if done else "", "flips": work["flips"],
           "best": None if queue else state.best.get(order["id"]), "fewest": solver.fewest(order),
           "rows": [_row_view(order, row, setting, done) for row, setting in zip(order["rows"], work["switches"])],
           "made": sum(orders.counts(order, work["switches"])), "total": order.get("total"), "carry": None, "card": None,
           "art": render.counter_svg(done, "The counter: the bell has rung and the drawer is full" if done else "The counter: the oven is waiting")}
    if order["kind"] == "add":
        out["carry"] = carry_table(order, work["switches"])
    if order["kind"] == "letter":
        out["card"] = {"title": "Letter codes (ASCII)", "cells": ASCII_CARD}
    if order["kind"] == "hex":
        out["card"] = {"title": "Hex digits", "cells": HEX_CARD}
    return out


def spike(state):
    chapter = orders.CHAPTERS[state.chapter]
    chapters = [{"number": c["number"], "title": c["title"], "done": sum(1 for oid in c["ids"] if oid in state.served), "total": len(c["ids"]),
                 "current": i == state.chapter} for i, c in enumerate(orders.CHAPTERS)]
    slips = [{"id": oid, "number": orders.BY_ID[oid]["number"], "title": title(orders.BY_ID[oid]),
              "customer": customers.BY_ID[orders.BY_ID[oid]["customer"]]["name"], "served": oid in state.served, "current": oid == state.current and not state.practising}
             for oid in chapter["ids"]]
    return {"chapters": chapters, "slips": slips, "blurb": chapter["blurb"], "title": chapter["title"]}


def hint_box(state, top=hints.RUNGS):
    order = state.order
    work = state.work_of(order)
    return hints.view(order, work["switches"], state.rung_of(order), work["done"], top)


def book(state):
    made = {b["id"] for b in state.bakes()}
    served = {orders.BY_ID[oid]["number"] for oid in state.served}
    cards = [{"id": b["id"], "made": b["id"] in made, "name": b["name"] if b["id"] in made else "", "note": b["note"] if b["id"] in made else "",
              "slip": b["slip"], "slip_id": orders.ALL[b["slip"] - 1]["id"], "art": render_bakes.bake_svg(b, b["id"] in made)}
             for b in bakebook.BAKES]
    label = "The shop window: %d of %d bakes on the shelves, %d of %d lamps lit" % (
        len(made), bakebook.TOTAL, render_bakes.lamps_lit(len(made), bakebook.TOTAL), render_bakes.LAMPS)
    return {"cards": cards, "made": len(made), "total": bakebook.TOTAL, "served": len(served),
            "shop": render_bakes.shop_svg(bakebook.BAKES, made, label), "shop_label": label}


def goals(state):
    return achievements.next_goals(state.facts())


def achievement_rows(state):
    values = state.facts()
    return {"achievements": achievements.view(values), "achievements_summary": achievements.summary(values)}


def practice_box(state):
    p = state.practice
    return {"on": state.practising, "seed": p["seed"] if p else "", "trays": p["trays"] if p else 4, "served": state.practice_count(),
            "choices": [{"trays": n, "label": "%d trays (up to %d)" % (n, practice.top(n))} for n in practice.TRAY_CHOICES], "recent": list(state.seeds)}
