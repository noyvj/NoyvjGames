"""Material Match -- the Materials Book, the points of view on a brief and the three goals. Read-only summaries."""

import briefs
import materials
import render

ALL_NOTES = tuple("%s:%d" % (b["id"], i) for b in briefs.ALL for i in range(len(briefs.views_of(b))))


def notes(game, brief):
    out = []
    for i, v in enumerate(briefs.views_of(brief)):
        read = "%s:%d" % (brief["id"], i) in game.notes
        src = materials.SOURCES[v["source"]]
        out.append({"who": v["who"], "read": read, "says": v["says"] if read else "",
                    "source": src["publisher"] + ": " + src["title"] if read else "", "url": src["url"] if read else ""})
    return out


def book(game):
    out = []
    for m in materials.ALL:
        known = m["id"] in game.known
        src = materials.SOURCES[m["fact_src"]]
        out.append({"id": m["id"], "name": m["name"], "known": known, "family": materials.FAMILIES[m["family"]][0],
                    "svg": render.swatch(m["family"]), "fact": m["fact"] if known else "",
                    "source": src["publisher"] + ": " + src["title"] if known else "", "url": src["url"] if known else ""})
    return out


def _step(have, steps):
    """The next milestone to aim at, or the last one when all are passed."""
    return next((s for s in steps if have < s), steps[-1])


def goals(game):
    chapter = next(c for c in briefs.CHAPTERS if c["id"] == briefs.CHAPTER_OF[game.brief])
    if all(b["id"] in game.cleared for b in chapter["briefs"]):
        chapter = next((c for c in briefs.CHAPTERS if any(b["id"] not in game.cleared for b in c["briefs"])), chapter)
    done = sum(1 for b in chapter["briefs"] if b["id"] in game.cleared)
    known, read = len(game.known), len(game.notes)
    book_target = _step(known, (5, 15, materials.TOTAL))
    note_target = _step(read, (3, 10, len(ALL_NOTES)))
    raw = [("Clear the %s briefs" % chapter["name"], done, len(chapter["briefs"])),
           ("Put %d materials in the Materials Book" % book_target, known, book_target),
           ("Hear %d points of view" % note_target, read, note_target)]
    return [{"text": text, "have": min(have, need), "need": need, "done": have >= need} for text, have, need in raw]
