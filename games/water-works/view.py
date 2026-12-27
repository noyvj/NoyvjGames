"""Water Works -- turns the state into everything the page draws (plain dictionaries of words, numbers and SVG)."""

import achievements
import goals
import hints
import info
import layout
import model
import render
import state
import valleys
import voices

YEAR_NAMES = {"normal": "Normal year", "dry": "Dry year"}


def facts(s):
    return achievements.facts(s.stamps, s.with_kind("met"), s.with_kind("cheap"), s.with_kind("both"), s.water)


def _items(valley, plan, taken, ghosts):
    spent = model.cost(valley, plan["buy"])
    top = model.limit(valley["budget"])
    used = {}
    for cid, start, _to, _cap, _price in valley["channels"]:
        used[start] = used.get(start, 0) + plan["dials"].get(cid, 0)
    out = []
    for cid, start, to, cap, price in valley["channels"]:
        bought = cid in plan["buy"]
        dial = plan["dials"].get(cid, 0)
        out.append({"id": cid, "kind": "channel", "label": "%s to %s" % (layout.name_of(valley, start), layout.name_of(valley, to)),
                    "detail": "Channel, holds %s." % voices.units(cap), "cost": price, "bought": bought, "can_buy": bought or spent + price <= top,
                    "dial": dial, "max": min(100, dial + 100 - used.get(start, 0)), "water": taken.get(cid, 0), "full": bought and taken.get(cid, 0) == cap,
                    "ghost": cid in ghosts})
    for part in valley["parts"]:
        pid, kind, price = part[0], part[1], part[-1]
        if kind == "filter":
            label, detail = "Filter works", "Cleans the river water that reaches the town."
        elif kind == "well":
            label = "Town well" if part[2] == "town" else "Farm well"
            detail = "Adds %s%s, every year." % (voices.units(part[3]), " of clean water" if part[2] == "town" else "")
            if "wild" in valley["needs"]:
                detail += " Draws %s away from the marsh." % voices.units(part[4])
        else:
            label = "Reservoir at the %s" % layout.name_of(valley, part[2])
            detail = "Holds back %s in a normal year, adds %s in a dry year." % (voices.units(part[3]), voices.units(part[4]))
        out.append({"id": pid, "kind": kind, "label": label, "detail": detail, "cost": price, "bought": pid in plan["buy"],
                    "can_buy": pid in plan["buy"] or spent + price <= top, "ghost": pid in ghosts})
    return out


def _voices(valley, plan, result, year):
    flows = {y: model.flow(valley, plan["buy"], plan["dials"], y)[0] for y in model.YEARS}
    out = []
    for voice, entry in result["voices"].items():
        head = model.badge(entry)
        years = [{"year": y, "name": YEAR_NAMES[y], "level": entry[y], "word": voices.WORDS[entry[y]], "mark": voices.MARKS[entry[y]],
                  "reason": voices.reason(valley, voice, plan, entry, y, flows[y]), "shown": y == year} for y in model.YEARS]
        out.append({"id": voice, "name": voices.NAMES[voice], "level": head, "word": voices.WORDS[head], "mark": voices.MARKS[head], "years": years,
                    "rule": voices.rule(valley, voice)})
    return out


def _chapters(s):
    done = s.done()
    out = []
    for number, chapter in enumerate(valleys.CHAPTERS):
        opened = valleys.is_open(number, done)
        rows = [{"id": v["id"], "number": i + 1, "name": v["name"], "stamp": s.stamps.get(v["id"], 0),
                 "stamp_name": model.STAMP_NAMES[s.stamps.get(v["id"], 0)], "current": v["id"] == s.current} for i, v in enumerate(chapter["valleys"])]
        lock = "" if opened else "Opens when %d valleys of %s are settled (%d so far)." % (
            valleys.NEED_TO_OPEN, valleys.CHAPTERS[number - 1]["name"], valleys.settled_in(number - 1, done))
        out.append({"number": number + 1, "name": chapter["name"], "intro": chapter["intro"], "open": opened, "lock": lock, "valleys": rows,
                    "done": valleys.settled_in(number, done), "total": len(rows)})
    return out


def _wanted(valley, voice):
    if voice == "clerk":
        budget = valley["budget"]
        return "I wanted the works to cost %d or less, of a budget of %d." % (budget - model.spare(budget), budget)
    need = valley["needs"][voice]
    return {"town": "I wanted %d units of clean water at home.", "farm": "I wanted %d units on the fields.",
            "wild": "I wanted %d units running through the marsh.", "down": "I wanted our old share, %d units."}[voice] % need


def _got(valley, voice, plan):
    result = model.judge(valley, plan)
    entry = result["voices"][voice]
    if voice == "clerk":
        return "The works cost %d." % entry["have"]
    return "I got %d in a normal year and %d in a dry one." % (entry["have"], entry["dry_have"])


def _book(s):
    out = []
    for valley in valleys.ALL:
        name, does, voice = state.person_of(valley)
        record = s.records.get(valley["id"], {})
        if "met" not in record:
            out.append({"id": valley["id"], "valley": valley["name"], "met": False})
            continue
        best = record.get("stamp") or record["met"]
        out.append({"id": valley["id"], "valley": valley["name"], "met": True, "name": name, "does": does, "voice": voices.NAMES[voice],
                    "wanted": _wanted(valley, voice), "got": _got(valley, voice, best)})
    return out


def _places(valley, plan, arrived, year):
    """The words the map writes beside each place, for the text view."""
    return [render.node_words(valley, plan, node, arrived, year) for node in valley["order"]]


def _river(valley, taken):
    """The water in each stretch of river (and each stretch coming back to it), for the text view."""
    line = layout.river(valley)
    out = ["River from the %s to the %s: %d units" % (layout.name_of(valley, a), layout.name_of(valley, b), taken.get("river:" + a, 0))
           for a, b in zip(line, line[1:])]
    out += ["Water going back from the %s to the %s: %d units" % (layout.name_of(valley, node), layout.name_of(valley, valley["next"][node]),
            taken.get("river:" + node, 0)) for node in valley["order"] if node not in line]
    return out


def build(s, year, level, message="", ok=True):
    valley = valleys.BY_ID[s.current]
    plan = s.plan()
    result = model.judge(valley, plan)
    arrived, taken = model.flow(valley, plan["buy"], plan["dials"], year)
    best = s.stamps.get(valley["id"], 0)
    ladder = hints.view(valley, plan, result, best, min(s.rungs.get(valley["id"], 0), hints.TOP_RUNG[level]), level)
    index = valleys.ORDER.index(valley["id"])
    spoken = "Map of %s, %s. %s" % (valley["name"], YEAR_NAMES[year].lower(), " ".join(
        "%s: %d%% of the water, %s." % (hints.item_name(valley, c), plan["dials"].get(c, 0), voices.units(taken.get(c, 0)))
        for c in plan["buy"] if c in model.channel_ids(valley)) or "No channels are bought yet.")
    chapters = _chapters(s)
    value = facts(s)
    person = state.person_of(valley)
    done = s.done()
    totals = {"settled": len(done), "total": valleys.TOTAL, "common": value["common"], "fair": value["fair"], "met": value["met"],
              "percent": int(100 * len(done) / valleys.TOTAL), "tally": s.tally}
    return {
        "ok": ok, "message": message,
        "valley": {"id": valley["id"], "name": valley["name"], "chapter": valley["chapter"] + 1, "number": chapters[valley["chapter"]]["valleys"][
            [v["id"] for v in valleys.CHAPTERS[valley["chapter"]]["valleys"]].index(valley["id"])]["number"],
            "chapter_name": valleys.CHAPTERS[valley["chapter"]]["name"], "supply": valley["supply"], "dry": valley["dry"], "year": year,
            "budget": valley["budget"], "spare": model.spare(valley["budget"]), "cost": result["cost"], "limit": model.limit(valley["budget"]),
            "person": person[0] if "met" in s.records.get(valley["id"], {}) else "", "bought": len(plan["buy"]),
            "items": _items(valley, plan, taken, ladder["ghosts"]), "voices": _voices(valley, plan, result, year), "stamp": result["stamp"],
            "stamp_name": model.STAMP_NAMES[result["stamp"]], "best": best, "best_name": model.STAMP_NAMES[best]},
        "map": render.map_svg(valley, plan, taken, arrived, year, ladder["ghosts"], index, spoken), "spoken": spoken,
        "places": _places(valley, plan, arrived, year), "river": _river(valley, taken),
        "hint": ladder, "chapters": chapters, "totals": totals,
        "atlas": render.atlas_svg(valleys.CHAPTERS, s.stamps, [i for i, c in enumerate(chapters) if c["open"]],
                                  "Wall map: %d of %d valleys settled, %d Common ground, %d Fair share." % (
                                      len(done), valleys.TOTAL, value["common"], value["fair"])),
        "book": _book(s), "goals": goals.next_goals(value), "info": info.view(), "achievements": achievements.view(value),
        "achievements_summary": achievements.summary(value), "difficulty": level}
