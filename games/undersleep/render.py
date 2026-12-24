"""The 24-hour ring, drawn in SVG. Midnight is at the top and time runs clockwise. Nothing is told by colour alone: every block
carries its icon and a fill pattern, and the body-clock wave has its high and low points written on it."""

import math

import curve
from blocks import BLOCKS, clock

C = 170.0
BLOCK_IN, BLOCK_OUT = 112.0, 142.0
WAVE_LOW, WAVE_SPAN = 56.0, 48.0


def point(minutes, radius):
    angle = 2 * math.pi * minutes / curve.DAY - math.pi / 2
    return (round(C + radius * math.cos(angle), 2), round(C + radius * math.sin(angle), 2))


def sector(start, length, inner, outer):
    end = start + min(length, curve.DAY - 1)
    big = 1 if length > curve.DAY / 2 else 0
    a, b = point(start, outer), point(end, outer)
    c, d = point(end, inner), point(start, inner)
    return "M%s %s A%s %s 0 %d 1 %s %s L%s %s A%s %s 0 %d 0 %s %s Z" % (
        a[0], a[1], outer, outer, big, b[0], b[1], c[0], c[1], inner, inner, big, d[0], d[1])


PATTERNS = (
    '<pattern id="us-stripes" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="3" height="7" class="us-ink"/></pattern>'
    '<pattern id="us-dots" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.6" class="us-ink"/></pattern>'
    '<pattern id="us-cross" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M0 4H8M4 0V8" class="us-line"/></pattern>'
    '<pattern id="us-waves" width="12" height="7" patternUnits="userSpaceOnUse"><path d="M0 4Q3 1 6 4T12 4" class="us-line" fill="none"/></pattern>'
)


STRIP_W, STRIP_TOP, STRIP_BOTTOM = 480.0, 8.0, 96.0


def _strip_x(minutes):
    return round(STRIP_W * minutes / curve.DAY, 2)


def _strip_y(value):
    return round(STRIP_BOTTOM - (STRIP_BOTTOM - STRIP_TOP) * value / 100.0, 2)


def strip(day, phase, rhythm, selected=None):
    """The same day laid out flat, midnight to midnight, with the body-clock curve behind the blocks. A block that runs past
    midnight is drawn as two pieces that share one data-i."""
    pts = ["0,%s" % STRIP_BOTTOM]
    pts += ["%s,%s" % (_strip_x(i * 15), _strip_y(curve.alertness((i / 4.0) % 24, phase, rhythm))) for i in range(97)]
    pts.append("%s,%s" % (STRIP_W, STRIP_BOTTOM))
    out = ['<svg class="us-strip" viewBox="0 0 480 116" role="img" aria-label="The same day as a flat 24-hour strip, with the '
           'body-clock wave behind your blocks">', "<defs>", PATTERNS.replace('id="us-', 'id="st-'), "</defs>",
           '<rect class="us-face us-strip-back" x="0" y="%s" width="%s" height="%s"/>' % (STRIP_TOP, STRIP_W, STRIP_BOTTOM - STRIP_TOP),
           '<polygon class="us-wave" points="%s"/>' % " ".join(pts)]
    for hour in range(0, 25, 3):
        x = _strip_x(hour * 60)
        out.append('<line class="us-tick" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (x, STRIP_BOTTOM, x, STRIP_BOTTOM + 4))
        out.append('<text class="us-hour" x="%s" y="112">%02d</text>' % (min(max(x, 8), STRIP_W - 8), hour % 24))
    for block in day:
        info = BLOCKS[block["kind"]]
        classes = "us-block" + (" us-locked" if block["i"] < 0 else "") + (" us-selected" if block["i"] == selected else "")
        end = block["start"] + block["length"]
        pieces = [(block["start"], min(end, curve.DAY))] + ([(0, end - curve.DAY)] if end > curve.DAY else [])
        title = "%s %s to %s" % (info["label"], clock(block["start"]), clock(end))
        out.append('<g class="%s" data-i="%d" data-start="%d"><title>%s</title>' % (classes, block["i"], block["start"], title))
        for low, high in pieces:
            x = _strip_x(low)
            width = round(max(1.0, _strip_x(high) - x), 2)
            out.append('<rect x="%s" y="48" width="%s" height="34" rx="3" fill="%s"/>' % (x, width, info["colour"]))
            if info["pattern"] != "plain":
                out.append('<rect x="%s" y="48" width="%s" height="34" fill="url(#st-%s)" class="us-pattern"/>' % (x, width, info["pattern"]))
        low, high = max(pieces, key=lambda p: p[1] - p[0])
        if _strip_x(high) - _strip_x(low) >= 14:
            glyph = "\U0001f512" if block["i"] < 0 else "\U0001f4cc" if block.get("pinned") else info["icon"]
            out.append('<text class="us-icon" x="%s" y="70">%s</text>' % (_strip_x((low + high) / 2.0), glyph))
        out.append("</g>")
    wake = _strip_x(curve.wrap(curve.REFERENCE_WAKE + phase * 60))
    out.append('<line class="us-wake" x1="%s" y1="%s" x2="%s" y2="%s"><title>The clock expects to wake here</title></line>'
               % (wake, STRIP_TOP, wake, STRIP_TOP + 14))
    out.append("</svg>")
    return "".join(out)


def wave(phase, rhythm):
    pts = []
    for i in range(97):
        value = curve.alertness(i / 4.0, phase, rhythm)
        pts.append("%s,%s" % point(i * 15, WAVE_LOW + WAVE_SPAN * value / 100.0))
    return '<polygon class="us-wave" points="%s"/>' % " ".join(pts)


def extremes(phase, rhythm):
    values = [(curve.alertness(i / 4.0, phase, rhythm), i * 15) for i in range(96)]
    return max(values), min(values)


def mini(day, phase, rhythm):
    """A small ring for the week view: the wave and the blocks, no labels."""
    out = ['<svg class="us-mini" viewBox="0 0 340 340" aria-hidden="true">',
           '<circle class="us-face" cx="170" cy="170" r="%s"/>' % (BLOCK_IN - 3), wave(phase, rhythm),
           '<circle class="us-track" cx="170" cy="170" r="%s"/>' % ((BLOCK_IN + BLOCK_OUT) / 2)]
    for hour in (0, 6, 12, 18):
        x, y = point(hour * 60, BLOCK_OUT + 17)
        out.append('<text class="us-mini-hour" x="%s" y="%s">%02d</text>' % (x, y + 9, hour))
    for block in day:
        info = BLOCKS[block["kind"]]
        x, y = point(block["start"] + block["length"] / 2.0, (BLOCK_IN + BLOCK_OUT) / 2)
        out.append('<path d="%s" fill="%s" class="us-mini-block"/>' % (sector(block["start"], block["length"], BLOCK_IN - 14, BLOCK_OUT),
                                                                      info["colour"]))
        if block["length"] >= 60:
            out.append('<text class="us-mini-icon" x="%s" y="%s">%s</text>' % (x, y + 9, info["icon"]))
    out.append("</svg>")
    return "".join(out)


def ring(day, phase, rhythm, selected=None, locked_label=True):
    out = ['<svg class="us-ring" viewBox="0 0 340 340" role="img" aria-label="The day as a 24-hour ring, with your blocks around a wave '
           'that shows when the body clock is brightest">', "<defs>", PATTERNS, "</defs>",
           '<circle class="us-face" cx="170" cy="170" r="%s"/>' % (BLOCK_IN - 3), wave(phase, rhythm),
           '<circle class="us-track" cx="170" cy="170" r="%s"/>' % ((BLOCK_IN + BLOCK_OUT) / 2)]
    for hour in range(24):
        inner, outer = point(hour * 60, BLOCK_OUT + 1), point(hour * 60, BLOCK_OUT + (7 if hour % 3 == 0 else 4))
        out.append('<line class="us-tick" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (inner + outer))
        if hour % 3 == 0:
            x, y = point(hour * 60, BLOCK_OUT + 17)
            out.append('<text class="us-hour" x="%s" y="%s">%02d</text>' % (x, y + 4, hour))
    for block in day:
        info = BLOCKS[block["kind"]]
        attrs = 'data-i="%d" data-start="%d"' % (block["i"], block["start"])
        classes = "us-block" + (" us-locked" if block["i"] < 0 else "") + (" us-selected" if block["i"] == selected else "")
        classes += " us-pinned" if block.get("pinned") else ""
        path = sector(block["start"], block["length"], BLOCK_IN, BLOCK_OUT)
        title = "%s %s to %s" % (info["label"], clock(block["start"]), clock(block["start"] + block["length"]))
        out.append('<g class="%s" %s><title>%s</title><path d="%s" fill="%s"/>' % (classes, attrs, title, path, info["colour"]))
        if info["pattern"] != "plain":
            out.append('<path d="%s" fill="url(#us-%s)" class="us-pattern"/>' % (path, info["pattern"]))
        x, y = point(block["start"] + block["length"] / 2.0, (BLOCK_IN + BLOCK_OUT) / 2)
        glyph = "\U0001f512" if block["i"] < 0 and locked_label else "\U0001f4cc" if block.get("pinned") else info["icon"]
        out.append('<text class="us-icon" x="%s" y="%s">%s</text>' % (x, y + 5, glyph))
        if block["i"] >= 0:         # a big grip at the outer edge; only the phone layout shows it
            x, y = point(block["start"] + block["length"] / 2.0, BLOCK_OUT)
            out.append('<circle class="us-grip-hit" cx="%s" cy="%s" r="22"/><circle class="us-grip" cx="%s" cy="%s" r="10"/>' % (x, y, x, y))
        out.append("</g>")
    high, low = extremes(phase, rhythm)
    for (value, minutes), word in ((high, "peak"), (low, "low")):
        x, y = point(minutes, WAVE_LOW + WAVE_SPAN * value / 100.0)
        out.append('<circle class="us-mark" cx="%s" cy="%s" r="3"/>' % (x, y))
        tx, ty = point(minutes, 46 if word == "peak" else 34)
        out.append('<text class="us-word" x="%s" y="%s">%s %02d</text>' % (tx, ty + 4, word, minutes // 60))
    wake = curve.wrap(curve.REFERENCE_WAKE + phase * 60)
    a, b = point(wake, BLOCK_IN - 10), point(wake, BLOCK_IN - 2)
    out.append('<line class="us-wake" x1="%s" y1="%s" x2="%s" y2="%s"><title>The clock expects to wake at %s</title></line>' % (a + b + (clock(wake),)))
    out.append("</svg>")
    return "".join(out)
