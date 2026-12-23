"""Zero-G Shift -- the Cargo Manifest: a cutaway of the freight hauler Marrow, one row per deck and one cell per bay, drawn by the engine as an SVG
string. A delivered bay is filled with a tick; a bay delivered at par also has a gold ring and the letter P; the bay you are in has a heavy
outline. The manifest has two columns of numbers (bays delivered, par medals) and says every state in words as well as on the picture.
Every bay is open, so nothing is dimmed or locked."""

import bays
import progress
import render

CELL = 38
GAP = 8
LEFT = 74
TOP = 16
STAMP = {"par": "P", "close": "+", "done": ""}


def _node(b, deck, col, best, current):
    x, y = LEFT + col * (CELL + GAP), TOP + deck * (CELL + GAP)
    medal = progress.medal(b, best)
    words = "Deck %d, bay %d, %s: %s" % (deck + 1, b.number, b.name,
                                         "delivered in %d moves, %s medal" % (best, progress.MEDAL_WORDS[medal]) if best is not None else "not delivered, par %d" % b.par)
    cls = "zg-node" + (" delivered" if best is not None else "") + (" par" if medal == "par" else "") + (" current" if current else "")
    out = ['<g class="%s" data-id="%s" tabindex="0" role="button" aria-label="%s" transform="translate(%d %d)">' % (cls, b.id, render.esc(words), x, y),
           '<rect class="zg-node-box" width="%d" height="%d" rx="6"/>' % (CELL, CELL)]
    if best is not None:
        out.append('<path class="zg-node-tick" d="M9 20 L16 28 L29 10"/>')
        if medal == "par":
            out.append('<rect class="zg-node-ring" x="-3" y="-3" width="%d" height="%d" rx="8"/>' % (CELL + 6, CELL + 6))
        if STAMP[medal]:
            out.append('<text class="zg-node-stamp" x="%d" y="%d" text-anchor="end">%s</text>' % (CELL - 3, CELL - 4, STAMP[medal]))
    else:
        out.append('<text class="zg-node-num" x="%d" y="%d" text-anchor="middle">%d</text>' % (CELL // 2, CELL // 2 + 5, b.number))
    out.append("</g>")
    return "".join(out)


def ship_svg(cleared, current):
    width = LEFT + 8 * (CELL + GAP) + 6
    height = TOP + len(bays.DECK_LIST) * (CELL + GAP) + 6
    out = ['<svg class="zg-ship" viewBox="0 0 %d %d" role="group" aria-label="Cargo manifest: the hauler Marrow, one row per deck" focusable="false">' % (width, height),
           '<path class="zg-hull" d="M6 6 H%d Q%d %d %d %d Q%d %d %d %d H6 Z"/>' % (width - 30, width - 2, 6, width - 2, height // 2, width - 2, height - 6, width - 30, height - 6)]
    for d, deck in enumerate(bays.DECK_LIST):
        y = TOP + d * (CELL + GAP)
        out.append('<text class="zg-deck-label" x="12" y="%d">Deck %d</text>' % (y + CELL // 2 + 5, d + 1))
        for col, bid in enumerate(deck["bays"]):
            out.append(_node(bays.BY_ID[bid], d, col, cleared.get(bid), bid == current))
    out.append("</svg>")
    return "".join(out)


def view(cleared, current):
    rows = []
    for d, deck in enumerate(bays.DECK_LIST):
        rows.append({"deck": d + 1, "name": deck["name"], "delivered": progress.deck_cleared(cleared, d), "par": progress.deck_par(cleared, d),
                     "of": len(deck["bays"])})
    delivered = sum(r["delivered"] for r in rows)
    par = sum(r["par"] for r in rows)
    total = len(bays.ALL_BAYS)
    return {"svg": ship_svg(cleared, current), "rows": rows, "delivered": delivered, "par": par, "of": total,
            "text": "%d of %d bays delivered, %d par medals." % (delivered, total, par)}
