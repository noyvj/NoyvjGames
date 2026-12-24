"""Housing Board -- the faceted drawings, as SVG strings: a floor plan for each home, a portrait for each household and the town map. Decoration only:
every fact a drawing shows is also written in words beside it."""

import people
import rounds

_TONES = (("#6fb7c9", "#4f8fa3"), ("#c9a26f", "#a37f4f"), ("#9fc96f", "#7fa34f"), ("#c98a9b", "#a3687a"), ("#a99bd4", "#8577b0"), ("#d4c06f", "#b09b4f"))


def _tone(key):
    return _TONES[sum(ord(c) for c in key) % len(_TONES)]


def floor_plan(home):
    """Bedrooms as faceted rooms, a door, and stairs or a level ramp."""
    light, dark = _tone(home["id"])
    out = ['<svg class="hb-plan" viewBox="0 0 120 80" aria-hidden="true" focusable="false">',
           '<polygon class="hb-wall" points="6,14 14,6 108,6 114,14 114,70 106,76 12,76 6,68"/>']
    width = 100 // max(1, home["beds"])
    for i in range(home["beds"]):
        x = 10 + i * width
        out.append('<polygon fill="%s" points="%d,10 %d,10 %d,42 %d,42"/>' % (light, x, x + width - 4, x + width - 6, x + 2))
        out.append('<polygon fill="%s" points="%d,10 %d,10 %d,24"/>' % (dark, x, x + width - 4, x + 2))
        out.append('<rect class="hb-bed" x="%d" y="24" width="12" height="14" rx="2"/>' % (x + width // 2 - 8))
    out.append('<polygon class="hb-floor" points="10,48 110,48 108,72 12,72"/>')
    out.append('<polygon class="hb-door" points="92,58 104,58 104,76 92,76"/>')
    if home["step"]:
        out.append('<polygon class="hb-ramp" points="70,76 92,76 92,68"/>')
    else:
        out.append('<polyline class="hb-stairs" points="20,70 28,70 28,63 36,63 36,56 44,56 44,50"/>')
    out.append("</svg>")
    return "".join(out)


def portrait(hid):
    """One faceted figure per person, shorter for the children of a large household; a wheel marks a step-free need."""
    person = people.PEOPLE[hid]
    light, dark = _tone(hid)
    n = person["people"]
    out = ['<svg class="hb-face" viewBox="0 0 80 48" aria-hidden="true" focusable="false">']
    gap = min(16, 72 // n)
    start = 40 - gap * n // 2
    for i in range(n):
        x = start + i * gap + gap // 2
        small = 6 if i >= 2 and n > 2 else 0
        out.append('<polygon fill="%s" points="%d,%d %d,46 %d,46"/>' % (light, x, 22 + small, x - 7, x + 7))
        out.append('<polygon fill="%s" points="%d,%d %d,46 %d,46"/>' % (dark, x, 22 + small, x, x + 7))
        out.append('<polygon fill="%s" points="%d,%d %d,%d %d,%d %d,%d"/>' % (light, x, 8 + small, x + 6, 15 + small, x, 22 + small, x - 6, 15 + small))
    if person["step"]:
        out.append('<circle class="hb-wheel" cx="70" cy="40" r="6"/>')
    out.append("</svg>")
    return "".join(out)


def town(stamps):
    """Linden Reach: one street for each chapter, one house for each round; settled houses light up and carry the stamp's mark."""
    marks = {1: "●", 2: "◆", 3: "★"}
    out = ['<svg class="hb-town" viewBox="0 0 360 %d" role="img" aria-label="Linden Reach: %d of %d rounds settled">' % (
        len(rounds.CHAPTERS) * 58 + 8, len([s for s in stamps.values() if s]), rounds.TOTAL)]
    for c, chapter in enumerate(rounds.CHAPTERS):
        y = 8 + c * 58
        out.append('<polygon class="hb-road" points="4,%d 356,%d 352,%d 8,%d"/>' % (y + 38, y + 38, y + 50, y + 50))
        out.append('<text class="hb-street" x="8" y="%d">%s</text>' % (y + 9, chapter["name"]))
        for i, r in enumerate(chapter["rounds"]):
            x = 12 + i * 58
            stamp = stamps.get(r["id"], 0)
            cls = "hb-house lit s%d" % stamp if stamp else "hb-house"
            out.append('<g class="%s"><polygon class="hb-body" points="%d,%d %d,%d %d,%d %d,%d"/>' % (
                cls, x, y + 24, x + 40, y + 24, x + 40, y + 42, x, y + 42))
            out.append('<polygon class="hb-roof" points="%d,%d %d,%d %d,%d"/>' % (x - 3, y + 25, x + 20, y + 11, x + 43, y + 25))
            out.append('<text class="hb-mark" x="%d" y="%d" text-anchor="middle">%s</text></g>' % (x + 20, y + 38, marks.get(stamp, "")))
    out.append("</svg>")
    return "".join(out)
