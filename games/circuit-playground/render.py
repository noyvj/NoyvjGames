"""Circuit Playground -- the board as one SVG: spaces in a grid, parts, wires routed along the gaps and every end's voltage.

`cols` is how many spaces across (3 on a phone, 4 or 6 when wider); the 24 spaces are the same on every screen. A ghost drawing
(for hints) shows parts and wires only, faint and not clickable."""

import html

import parts
import readings
import symbols

W, H = 120, 126
ENDS = {"a": (16, 55), "b": (104, 55), "w": (60, 88)}


def cell(slot, cols):
    return (slot % cols) * W, (slot // cols) * H


def end_pos(part, t, cols):
    x, y = cell(part.slot, cols)
    if part.kind == "ground":
        return x + 60, y + 35
    if part.flip and t in "ab":
        t = "b" if t == "a" else "a"
    dx, dy = ENDS[t]
    return x + dx, y + dy


def _side(part, t):
    if part.kind == "ground" or t == "w":
        return 0
    left = (t == "a") != bool(part.flip)
    return -1 if left else 1


def wire_path(board, a, b, index, cols):
    """A right-angled route through the gaps between spaces; straight when the two ends face each other."""
    ends = []
    for name in (a, b):
        slot, t = int(name[:-1]), name[-1]
        part = board.parts[slot]
        ends.append((part, t, end_pos(part, t, cols), _side(part, t)))
    (p1, t1, (x1, y1), s1), (p2, t2, (x2, y2), s2) = ends
    row1, row2 = p1.slot // cols, p2.slot // cols
    if row1 == row2 and y1 == y2 and s1 * s2 == -1 and abs(p1.slot - p2.slot) == 1 and (x2 - x1) * s1 > 0:
        return "M%g,%g L%g,%g" % (x1, y1, x2, y2)
    shift = (index % 5) * 2.4

    def gutter(x, part, side):
        cx = cell(part.slot, cols)[0]
        if side < 0:
            return cx + 2 + shift
        if side > 0:
            return cx + W - 2 - shift
        return x

    g1, g2 = gutter(x1, p1, s1), gutter(x2, p2, s2)
    channel = (min(row1, row2) + 1) * H - 2 - shift
    points = [(x1, y1), (g1, y1), (g1, channel), (g2, channel), (g2, y2), (x2, y2)]
    out = [points[0]]
    for p in points[1:]:
        if p != out[-1]:
            out.append(p)
    return "M" + " L".join("%g,%g" % p for p in out)


def end_label(board, name):
    slot, t = int(name[:-1]), name[-1]
    part = board.parts[slot]
    return "%s %s" % (part.label(), parts.terminal_name(part.kind, t))


def linked(board, name):
    return [b if a == name else a for a, b in board.wires if name in (a, b)]


def part_words(part, sol):
    """What a screen reader hears for a part."""
    bits = [part.label()]
    value = parts.value_text(part.kind, part.value)
    if value:
        bits.append(value)
    bits.append(readings.word(part, sol))
    if part.kind != "ground":
        bits.append("%s across, %s through" % (readings.volts(abs(sol.drop[part.slot])), readings.amps(sol.current[part.slot])))
    return ", ".join(bits)


def _end(board, sol, part, t, cols):
    name = "%d%s" % (part.slot, t)
    x, y = end_pos(part, t, cols)
    floating = name in sol.floating
    shown = "\u2013" if floating else readings.volts(sol.volt[name])
    spoken = "not connected to a source" if floating else readings.volts(sol.volt[name])
    links = linked(board, name)
    label = "%s, %s, %s" % (end_label(board, name), spoken,
                            "wired to " + " and ".join(end_label(board, o) for o in links) if links else "not wired")
    if part.kind == "ground":
        tx, ty, anchor = x + 14, y - 4, "start"
    elif t == "w":
        tx, ty, anchor = x + 14, y + 5, "start"
    else:
        side = _side(part, t)
        tx, ty, anchor = x - 10 if side < 0 else x + 10, y + 24, "start" if side < 0 else "end"
    return ('<g class="cp-end%s" data-t="%s" data-net="%d" tabindex="0" role="button" aria-label="%s">'
            '<circle class="cp-hit" cx="%g" cy="%g" r="20"/><circle class="cp-pin" cx="%g" cy="%g" r="%g"/>%s</g>') % (
        " wired" if links else "", name, sol.net[name], html.escape(label, quote=True), x, y, x, y, 8 if len(links) > 1 else 6.5,
        symbols.text(tx, ty, shown, "cp-volt", anchor))


def shown_rows(board, cols):
    """Empty rows far below the last part are left off: at least three, and one spare under the lowest part."""
    lowest = max((s // cols for s in board.parts), default=0)
    return min(parts.SLOTS // cols, max(3, lowest + 2))


def board_svg(board, sol, cols, warned=()):
    rows = shown_rows(board, cols)
    out = ['<svg class="cp-board" viewBox="0 0 %d %d" role="group" aria-label="The board: %d spaces, %d in use">' % (
        cols * W, rows * H, parts.SLOTS, len(board.parts))]
    for slot in range(rows * cols):
        x, y = cell(slot, cols)
        if slot not in board.parts:
            out.append('<g class="cp-slot" data-slot="%d" tabindex="-1" role="button" aria-label="Empty space %d">'
                       '<rect x="%g" y="%g" width="%g" height="%g" rx="10"/>%s</g>' % (
                           slot, slot + 1, x + 8, y + 8, W - 16, H - 16, symbols.text(x + 60, y + 65, "+", "cp-plus")))
    for index, (a, b) in enumerate(board.wires):
        out.append('<path class="cp-wire" data-w="%s-%s" data-net="%d" d="%s"><title>Wire: %s to %s. Click to remove it.</title></path>' % (
            a, b, sol.net[a], wire_path(board, a, b, index, cols), end_label(board, a), end_label(board, b)))
    for part in board.sorted_parts():
        x, y = cell(part.slot, cols)
        lv = readings.level(part, sol) if part.kind in ("lamp", "led", "buzzer") else 0
        out.append('<g class="cp-part cp-k-%s" data-slot="%d" tabindex="0" role="button" aria-label="%s">'
                   '<rect class="cp-hitbox" x="%g" y="%g" width="68" height="104" rx="10"/><g transform="translate(%g,%g)">%s</g>%s%s</g>' % (
                       part.kind, part.slot, html.escape(part_words(part, sol), quote=True), x + 26, y + 4, x, y,
                       symbols.body(part, lv), symbols.text(x + 60, y + 17, part.label(), "cp-name"),
                       "" if part.kind in ("pot", "ground") else symbols.text(x + 60, y + 103, readings.headline(part, sol), "cp-read")))
        if part.kind == "pot":
            out.append(symbols.text(x + 60, y + 110, readings.headline(part, sol), "cp-read"))
        if part.slot in warned:                  # a shape and a mark, not colour alone
            out.append('<g class="cp-warn" aria-hidden="true">' + symbols.poly([(x + 100, y + 6), (x + 111, y + 26), (x + 89, y + 26)], "cp-danger")
                       + symbols.text(x + 100, y + 24, "!", "cp-bang cp-bang-small") + "</g>")
        for t in part.terminals():
            out.append(_end(board, sol, part, t, cols))
    out.append("</svg>")
    return "".join(out)


def ghost_svg(board, cols):
    """A faint drawing of a board (a hint): parts and wires only."""
    rows = max((s // cols for s in board.parts), default=0) + 1
    out = ['<svg class="cp-board cp-ghost" viewBox="0 0 %d %d" role="img" aria-label="A ghost drawing of the suggested board">' % (cols * W, rows * H)]
    for index, (a, b) in enumerate(board.wires):
        out.append('<path class="cp-wire" d="%s"/>' % wire_path(board, a, b, index, cols))
    for part in board.sorted_parts():
        x, y = cell(part.slot, cols)
        out.append('<g transform="translate(%g,%g)">%s</g>%s' % (x, y, symbols.body(part, 0), symbols.text(x + 60, y + 17, part.label(), "cp-name")))
        out.append(symbols.text(x + 60, y + 103, parts.value_text(part.kind, part.value), "cp-read"))
        for t in part.terminals():
            out.append('<circle class="cp-pin" cx="%g" cy="%g" r="6"/>' % end_pos(part, t, cols))
    out.append("</svg>")
    return "".join(out)


def describe(board):
    """The same board as plain lines, for screen readers."""
    lines = []
    for p in board.sorted_parts():
        value = parts.value_text(p.kind, p.value)
        kind = "LED" if p.kind == "led" else parts.name(p.kind).lower()
        article = "an" if kind[0] in "aeio" or kind == "LED" else "a"
        lines.append("Place %s %s%s in space %d (%s)." % (article, kind, " (%s)" % value if value else "", p.slot + 1, p.label()))
    for a, b in board.wires:
        lines.append("Wire %s to %s." % (end_label(board, a), end_label(board, b)))
    return lines
