"""The ship map: nine decks as a faceted cutaway, each brighter as more of its directory is read. Every deck also says its name and count in words."""

from fs import DIRS


def ship_svg(counts):
    """`counts`: directory id -> (read, total)."""
    out = ['<svg class="tl-ship" viewBox="0 0 320 %d" role="img" aria-label="Ship map: %s">' % (
        30 + 28 * len(DIRS), ", ".join("%s %d of %d read" % (name, counts[d][0], counts[d][1]) for d, name in DIRS))]
    out.append('<polygon class="tl-hull" points="160,2 214,22 106,22"/>')
    for i, (folder, name) in enumerate(DIRS):
        read, total = counts[folder]
        y = 24 + 28 * i
        wide = 54 + 8 * min(i, 4) - 6 * max(0, i - 5)
        points = "%d,%d %d,%d %d,%d %d,%d" % (160 - wide, y, 160 + wide, y, 160 + wide + 6, y + 26, 160 - wide - 6, y + 26)
        out.append('<polygon class="tl-deck%s" points="%s"/>' % (" done" if read == total else "", points))
        out.append('<polygon class="tl-light" style="opacity:%.2f" points="%s"/>' % (0.75 * read / total, points))
        out.append('<polygon class="tl-facet" points="%d,%d %d,%d %d,%d"/>' % (160 - wide, y, 160, y, 160 - wide - 6, y + 26))
        out.append('<text class="tl-deck-name" x="160" y="%d" text-anchor="middle">/%s %d/%d%s</text>' % (
            y + 18, folder, read, total, " ✓" if read == total else ""))
    base = 24 + 28 * len(DIRS)
    out.append('<polygon class="tl-hull" points="134,%d 186,%d 172,%d 148,%d"/>' % (base, base, base + 6, base + 6))
    out.append("</svg>")
    return "".join(out)
