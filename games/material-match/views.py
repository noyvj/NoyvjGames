"""Material Match -- turns the game's state into the plain data the page draws. Nothing here changes anything."""

import achievements
import briefs
import check
import extras
import hints
import materials
import render
import rules
import shelf


def _rows(mid, props, relevant):
    return [{"prop": p, "label": materials.PROPS[p][0], "text": materials.shown(mid, p), "frac": shelf.fraction(mid, p),
             "relevant": p in relevant} for p in props]


def brief_props(brief):
    """The properties this brief's rules, rankings and pair rules look at, in shelf order."""
    used = set()
    for part in brief["parts"]:
        used |= {r[1] for r in part["need"] if r[0] in ("min", "max")}
        if part.get("best"):
            used.add(part["best"][0])
    used |= {r[1] for r in brief.get("pair", ()) if r[0] == "differ"}
    return [p for p in materials.PROP_IDS if p in used]


def catalog():
    """What never changes, sent once: every figure with where it was read."""
    out = {}
    for m in materials.ALL:
        figures = []
        for p in materials.PROP_IDS:
            v = m["values"].get(p)
            if v:
                src = materials.SOURCES[v["src"]]
                figures.append({"label": materials.PROPS[p][0], "text": materials.shown(m["id"], p), "note": v.get("note", ""),
                                "source": src["publisher"] + ": " + src["title"], "url": src["url"], "read": v["read"]})
        for name, f in m["flags"].items():
            src = materials.SOURCES[f["src"]]
            figures.append({"label": "See-through" if name == "clear" else "Electrical insulator", "text": "yes", "note": f.get("note", ""),
                            "source": src["publisher"] + ": " + src["title"], "url": src["url"], "read": f["read"]})
        fact = materials.SOURCES[m["fact_src"]]
        out[m["id"]] = {"name": m["name"], "figures": figures, "fact": m["fact"], "fact_source": fact["publisher"] + ": " + fact["title"],
                        "fact_url": fact["url"], "svg": render.swatch(m["family"])}
    return {"materials": out, "typical": materials.TYPICAL_NOTE, "price_note": materials.PRICE_NOTE, "read": materials.READ_DATE,
            "props": [{"id": p, "name": materials.PROPS[p][0], "unit": materials.PROPS[p][1], "help": materials.PROP_HELP[p]}
                      for p in materials.PROP_IDS],
            "families": [{"id": f, "name": materials.FAMILIES[f][0], "shape": materials.FAMILIES[f][1], "svg": render.swatch(f)}
                         for f in materials.FAMILY_IDS]}


def cards(game, brief):
    relevant = brief_props(brief)
    front = [p for p in materials.PROP_IDS if p in relevant or p == game.sort] or ["density"]
    picks = game.picks_of(brief["id"])
    dim = hints.greyed(brief, game.part, game.hints.get(brief["id"], 0))
    out = []
    for mid in shelf.ordered(game.sort, game.descending, game.filter):
        m = materials.BY_ID[mid]
        flags = [w for k, w in (("clear", "See-through"), ("insulator", "Insulator")) if materials.flag(mid, k)]
        out.append({"id": mid, "name": m["name"], "family": m["family"], "family_name": materials.FAMILIES[m["family"]][0],
                    "price": m["price"], "flags": flags, "rows": _rows(mid, front, relevant), "known": mid in game.known, "greyed": mid in dim,
                    "on": [p["name"] for p in brief["parts"] if picks.get(p["id"]) == mid]})
    return out


def brief_view(game, brief, top=hints.RUNGS):
    bid = brief["id"]
    picks = game.picks_of(bid)
    parts = []
    for part in brief["parts"]:
        mid = picks.get(part["id"])
        need = [rules.words(r) for r in part["need"]]
        if part.get("best"):
            need.append("Of those, the %s" % check.best_words(part["best"]))
        parts.append({"id": part["id"], "name": part["name"], "need": need, "active": part["id"] == game.part,
                      "mid": mid, "material": materials.name(mid) if mid else "",
                      "svg": render.part_art(part["art"], materials.BY_ID[mid]["family"] if mid else "")})
    chapter = next(c for c in briefs.CHAPTERS if c["id"] == briefs.CHAPTER_OF[bid])
    return {"id": bid, "title": brief["title"], "story": brief["story"], "chapter": chapter["id"],
            "number": [b["id"] for b in chapter["briefs"]].index(bid) + 1, "pair": [check.pair_words(r, brief["parts"]) for r in brief.get("pair", ())],
            "parts": parts, "cleared": bid in game.cleared, "tries": game.tries.get(bid, 0), "ready": len(picks) == len(brief["parts"]),
            "made": [materials.name(game.best[bid][p["id"]]) for p in brief["parts"]] if bid in game.cleared else [],
            "notes": extras.notes(game, brief), "hints": hints.shown(brief, game.part, min(game.hints.get(bid, 0), top)),
            "hint_level": min(game.hints.get(bid, 0), top), "hint_top": top}


def chapters(game):
    return [{"id": c["id"], "name": c["name"], "blurb": c["blurb"], "done": sum(1 for b in c["briefs"] if b["id"] in game.cleared),
             "total": len(c["briefs"]),
             "briefs": [{"id": b["id"], "title": b["title"], "cleared": b["id"] in game.cleared, "current": b["id"] == game.brief,
                         "pair": briefs.is_pair(b)} for b in c["briefs"]]} for c in briefs.CHAPTERS]


def floor(game):
    """One slot for every brief: the made part, or an empty outline."""
    out = []
    for c in briefs.CHAPTERS:
        slots = []
        for b in c["briefs"]:
            done = b["id"] in game.cleared
            made = [game.best[b["id"]][p["id"]] for p in b["parts"]] if done else []
            label = "%s: %s" % (b["title"], "made of " + " and ".join(materials.name(m) for m in made) if done else "not made yet")
            family = materials.BY_ID[made[0]]["family"] if made else ""
            slots.append({"id": b["id"], "label": label, "done": done, "svg": render.part_art(b["parts"][0]["art"], family)})
        out.append({"name": c["name"], "slots": slots})
    return out


def totals(game):
    parts = sum(len(briefs.BY_ID[b]["parts"]) for b in game.cleared)
    return {"cleared": len(game.cleared), "briefs": briefs.TOTAL, "parts": parts, "parts_total": sum(len(b["parts"]) for b in briefs.ALL),
            "known": len(game.known), "materials": materials.TOTAL,
            "notes": len(game.notes), "notes_total": len(extras.ALL_NOTES), "percent": int(round(100.0 * len(game.cleared) / briefs.TOTAL))}


def build(game, top=hints.RUNGS):
    brief = briefs.BY_ID[game.brief]
    shelf_cards = cards(game, brief)
    return {"brief": brief_view(game, brief, top), "shelf": shelf_cards, "hidden": materials.TOTAL - len(shelf_cards),
            "sort": game.sort, "descending": game.descending, "filter": dict(game.filter), "verdict": game.verdict,
            "chapters": chapters(game), "floor": floor(game), "totals": totals(game),
            "book": extras.book(game), "goals": extras.goals(game), "achievements": achievements.progress(game)}
