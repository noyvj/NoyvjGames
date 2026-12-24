"""Space Museum -- the pictures, drawn as SVG text: the room being arranged and the faceted object shapes. Shape and words carry everything;
colour (by theme) is only decoration."""

import math

import rooms

# Each shape: (body facet, lit facet) as polygon points in a 32x32 box centred on 0,0.
SHAPES = {
    "coin": ("-13,-5 -6,-13 6,-13 13,-5 13,5 6,13 -6,13 -13,5", "-13,-5 -6,-13 6,-13 0,0"),
    "lantern": ("-9,-7 9,-7 11,9 0,15 -11,9", "-9,-7 0,-15 9,-7 0,3"),
    "compass": ("0,-15 13,0 0,15 -13,0", "0,-15 5,0 0,15 -3,0"),
    "gem": ("-12,-4 -5,-12 5,-12 12,-4 0,14", "-12,-4 -5,-12 0,-4 0,14"),
    "orb": ("-12,-6 -4,-13 6,-12 13,-3 10,9 0,14 -10,9 -13,1", "-12,-6 -4,-13 3,-8 -5,-1"),
    "key": ("-13,-8 -5,-13 2,-6 -1,-2 13,11 9,15 4,10 1,13 -3,9 0,6 -6,1 -12,1", "-13,-8 -5,-13 -2,-5 -8,-3"),
    "shell": ("0,-14 12,-5 14,7 4,14 -8,12 -14,2 -10,-8", "0,-14 2,-2 -10,-8"),
    "gear": ("-4,-15 4,-15 5,-9 11,-11 15,-4 10,0 15,4 11,11 5,9 4,15 -4,15 -5,9 -11,11 -15,4 -10,0 -15,-4 -11,-11 -5,-9", "-5,-5 5,-5 5,5 -5,5"),
    "star": ("0,-15 4,-4 15,-4 6,3 9,14 0,7 -9,14 -6,3 -15,-4 -4,-4", "0,-15 4,-4 0,7 -4,-4"),
    "book": ("-12,-12 9,-14 12,11 -9,14", "-12,-12 -6,-12 -3,13 -9,14"),
    "bell": ("-3,-14 3,-14 9,-6 10,5 14,10 -14,10 -10,5 -9,-6", "-3,-14 0,-14 -3,10 -10,5 -9,-6"),
    "vial": ("-5,-15 5,-15 5,-6 11,7 7,15 -7,15 -11,7 -5,-6", "-5,-6 0,-4 -2,15 -7,15 -11,7"),
    "mask": ("-14,-9 0,-13 14,-9 10,8 0,14 -10,8", "-14,-9 0,-13 -3,0 -10,8"),
    "leaf": ("0,-15 11,-5 9,7 0,15 -9,7 -11,-5", "0,-15 11,-5 0,15"),
    "cup": ("-11,-11 8,-11 8,-5 13,-4 13,4 7,6 5,13 -8,13", "-11,-11 -4,-11 -3,13 -8,13"),
    "plaque": ("-14,-9 14,-9 14,9 -14,9", "-14,-9 14,-9 8,-3 -8,-3"),
}
SCALE = {"small": 0.95, "medium": 1.25, "large": 1.6}
ROWS = (("w",), ("s",), ("p", "c"))
ROW_Y = (62, 150, 238)
WIDTH, HEIGHT = 400, 300


def positions(slots):
    """Centre (x, y) of every slot, in slot order."""
    out = [None] * len(slots)
    for row, kinds in enumerate(ROWS):
        here = sorted((i for i, k in enumerate(slots) if k in kinds), key=lambda i: (kinds.index(slots[i]), i))
        if not here:
            continue
        gap = min(80, 368 / len(here))
        for n, i in enumerate(here):
            out[i] = (round(200 + (n - (len(here) - 1) / 2) * gap, 1), ROW_Y[row])
    return out


def icon(obj, x, y, extra=""):
    body, lit = SHAPES[obj["shape"]]
    return ('<g class="obj th-%s%s" transform="translate(%s %s) scale(%s)"><polygon class="obj-body" points="%s"/>'
            '<polygon class="obj-lit" points="%s"/></g>') % (obj["theme"].lower(), extra, x, y, SCALE[obj["size"]], body, lit)


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _furniture(kind, x, y):
    if kind == "w":
        return '<path class="m-hook" d="M%s %s l8 -9 l8 9"/>' % (x - 8, y - 28)
    if kind == "s":
        return '<path class="m-shelf" d="M%s %s h64 l-6 7 h-52 z"/>' % (x - 32, y + 21)
    if kind == "p":
        return '<path class="m-plinth" d="M%s %s h44 l-5 12 h-34 z"/><path class="m-plinth-top" d="M%s %s h44 l-4 4 h-36 z"/>' % (
            x - 22, y + 21, x - 22, y + 21)
    return '<rect class="m-case" x="%s" y="%s" width="60" height="62" rx="4"/>' % (x - 30, y - 34)


def room_svg(room, held, names, lit, look, ghost=None):
    """`held` and `ghost`: {slot index: object}."""
    ghost = ghost or {}
    parts = ['<svg class="m-room look-%d%s" viewBox="0 0 %d %d" role="group" aria-label="%s">' % (
        look, " lit" if lit else "", WIDTH, HEIGHT, esc(room["name"])),
        '<rect class="m-wall" x="0" y="0" width="400" height="300" rx="12"/>',
        '<path class="m-floor" d="M0 262 L400 262 L400 300 L0 300 Z"/>',
        '<path class="m-rib" d="M18 0 Q2 131 18 262 M382 0 Q398 131 382 262"/>',
        '<g class="m-lamp"><polygon class="m-lamp-glass" points="200,6 212,16 207,28 193,28 188,16"/><path class="m-lamp-arm" d="M200 0 v6"/></g>']
    if lit:            # dust in the lamp light (a setting can hide it)
        parts += ['<circle class="m-mote" cx="%d" cy="%d" r="1.6"/>' % ((n * 73 + 40) % 340 + 30, (n * 47 + 26) % 90 + 20) for n in range(9)]
    for i, (x, y) in enumerate(positions(room["slots"])):
        kind = room["slots"][i]
        obj = held.get(i)
        label = "%s: %s" % (names[i], "%s, %s, %s" % (obj["name"], obj["theme"], obj["size"]) if obj else "empty")
        parts.append('<g class="m-slot%s" tabindex="0" role="button" data-slot="%d" aria-label="%s">' % (
            " full" if obj else "", i + 1, esc(label)))
        parts.append(_furniture(kind, x, y))
        parts.append('<rect class="m-hit" x="%s" y="%s" width="60" height="80" rx="8"/>' % (x - 30, y - 34))
        if obj:
            parts.append(icon(obj, x, y - 3))
            parts.append('<text class="m-tag" x="%s" y="%s">%s</text><text class="m-size" x="%s" y="%s">%s</text>' % (
                x, y + 43, obj["theme"], x, y + 52, obj["size"]))
        else:
            parts.append('<text class="m-num" x="%s" y="%s">%d</text>' % (x, y + 4, i + 1))
            if i in ghost:
                parts.append(icon(ghost[i], x, y - 3, " ghost"))
        parts.append("</g>")
    parts.append("</svg>")
    return "".join(parts)


def slot_count_text(room):
    return "%d slots: %s" % (len(room["slots"]), ", ".join(
        "%d %s" % (room["slots"].count(k), rooms.SLOT_NAMES[k].lower() + ("s" if room["slots"].count(k) > 1 else ""))
        for k in "pwcs" if k in room["slots"]))


def floor_svg(state_rooms, current, percent):
    """The ring: twelve rooms round a circle. `state_rooms`: [{"id", "name", "lit", "done"}]."""
    parts = ['<svg class="m-floorplan" viewBox="0 0 300 300" role="group" aria-label="Floor plan of the ring">',
             '<circle class="m-ring" cx="150" cy="150" r="112"/>']
    for i, room in enumerate(state_rooms):
        angle = math.radians(-90 + i * 360 / len(state_rooms))
        x, y = round(150 + 112 * math.cos(angle), 1), round(150 + 112 * math.sin(angle), 1)
        state = "lit" if room["lit"] else "dark"
        label = "%s: %s, %d of 3 done" % (room["name"], "lamp lit" if room["lit"] else "dark", room["done"])
        parts.append('<g class="m-node %s%s" tabindex="0" role="button" data-go="%s" aria-label="%s">' % (
            state, " current" if room["id"] == current else "", room["id"], esc(label)))
        parts.append('<circle cx="%s" cy="%s" r="22"/><text x="%s" y="%s">%s</text></g>' % (
            x, y, x, y + 5, "%d%s" % (i + 1, "✦" if room["lit"] else "")))
    parts.append('<text class="m-percent" x="150" y="148">%d%%</text><text class="m-percent-label" x="150" y="170">of the museum</text></svg>' % percent)
    return "".join(parts)
