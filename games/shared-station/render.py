"""Shared Station -- the station drawn as SVG: a central lantern and six ring modules of ten faceted rooms each.

The markup is built only from the deed table and lists of room ids, never from typed text. Lit and dark differ in more
than colour: a lit room has a solid edge and a lamp, a dark one a dashed edge. Both carry their number."""

import math

import deeds

SIZE = 600
CENTRE = (300.0, 300.0)
SPOKE = 200.0             # hub centre to module centre
OUTER = 88.0
INNER = 42.0
LABEL = 66.0
LAMP = 79.0


def module_centre(ring):
    angle = math.radians(-90 + 60 * ring)
    return (CENTRE[0] + SPOKE * math.cos(angle), CENTRE[1] + SPOKE * math.sin(angle))


def _at(centre, radius, degrees):
    angle = math.radians(degrees - 90)
    return (centre[0] + radius * math.cos(angle), centre[1] + radius * math.sin(angle))


def room_points(room_id):
    """The four corners of one room: a flat-sided wedge of its ring, with a small gap to its neighbours."""
    i = deeds.index(room_id)
    centre = module_centre(i // deeds.RING_SIZE)
    mid = 36 * (i % deeds.RING_SIZE)
    return [_at(centre, OUTER, mid - 16.5), _at(centre, OUTER, mid + 16.5), _at(centre, INNER, mid + 15), _at(centre, INNER, mid - 15)]


def room_spot(room_id, radius=LABEL):
    i = deeds.index(room_id)
    return _at(module_centre(i // deeds.RING_SIZE), radius, 36 * (i % deeds.RING_SIZE))


def camera(ring):
    """The viewBox for one ring, or for the whole station when `ring` is None."""
    if ring is None:
        return [0, 0, SIZE, SIZE]
    x, y = module_centre(ring)
    half = OUTER + 8
    return [round(x - half, 1), round(y - half, 1), round(2 * half, 1), round(2 * half, 1)]


def _fmt(points):
    return " ".join("%.1f,%.1f" % p for p in points)


def station_svg(lit, selected=None, fresh=()):
    out = ['<svg class="ss-station" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" role="img" aria-label="%s">'
           % (SIZE, SIZE, "Lantern Ring: %d of %d rooms lit" % (len(lit), deeds.ROOMS))]
    for r in range(len(deeds.RINGS)):
        x, y = module_centre(r)
        out.append('<line class="ss-spoke" x1="%.0f" y1="%.0f" x2="%.1f" y2="%.1f"/>' % (CENTRE[0], CENTRE[1], x, y))
    hub = [_at(CENTRE, 48, 60 * k + 30) for k in range(6)]
    out.append('<polygon class="ss-hub" points="%s"/>' % _fmt(hub))
    core = [_at(CENTRE, 20, 90 * k) for k in range(4)]
    out.append('<polygon class="ss-lantern%s" points="%s"/>' % (" lit" if lit else "", _fmt(core)))
    for r, ring in enumerate(deeds.RINGS):
        rooms = deeds.ring_rooms(r)
        count = sum(1 for i in rooms if i in lit)
        x, y = module_centre(r)
        out.append('<g class="ss-module%s" data-ring="%d">' % (" complete" if count == len(rooms) else "", r))
        out.append('<circle class="ss-core" cx="%.1f" cy="%.1f" r="%.0f"/>' % (x, y, INNER - 5))
        for room_id in rooms:
            number = deeds.number(room_id)
            classes = "ss-room" + (" lit" if room_id in lit else " dark")
            if room_id == selected:
                classes += " selected"
            if room_id in fresh:
                classes += " fresh"
            out.append('<g class="%s" data-room="%s">' % (classes, room_id))
            out.append('<polygon points="%s"/>' % _fmt(room_points(room_id)))
            lx, ly = room_spot(room_id)
            out.append('<text x="%.1f" y="%.1f">%d</text>' % (lx, ly, number))
            if room_id in lit:
                px, py = room_spot(room_id, LAMP)
                out.append('<circle class="ss-lamp" cx="%.1f" cy="%.1f" r="2.6"/>' % (px, py))
            out.append("</g>")
        out.append('<text class="ss-ring-name" x="%.1f" y="%.1f">%s</text>' % (x, y - 7, ring["short"]))
        out.append('<text class="ss-ring-count" x="%.1f" y="%.1f">%d/%d</text>' % (x, y + 10, count, len(rooms)))
        out.append("</g>")
    out.append("</svg>")
    return "".join(out)
