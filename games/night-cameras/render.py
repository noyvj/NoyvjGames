"""Night Cameras -- code-drawn SVG: the low-poly stills, the floor plan, the annex map and the cast icons. No images, no animation, no sound.
Colours are CSS classes and variables, so the light theme and high contrast work. A pure function of its arguments."""

import areas
import cast

PANEL_W, PANEL_H = 220, 170
DOORS = ("frontdoor", "dockdoor", "yarddoor", "cdoor", "sdoor", "rwindow", "stairdoor", "fdoor", "loftdoor", "sheddoor", "skylight", "mhatch")
LAMPS = ("lamp", "rlamp", "landlamp", "ramplight", "tlight", "liftlamp")
BOXES = ("parcel", "crate", "abox", "pallet", "drawer", "ragbag", "bucket", "stool")


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _svg(width, height, label, body, cls):
    return ('<svg class="%s" viewBox="0 0 %d %d" role="img" aria-label="%s" preserveAspectRatio="xMidYMid meet">%s</svg>'
            % (cls, width, height, esc(label), body))


def _text(x, y, text, cls, anchor="middle"):
    return '<text x="%g" y="%g" class="%s" text-anchor="%s">%s</text>' % (x, y, cls, anchor, esc(text))


def figure_shape(who):
    """A small shape around (0, 0), feet at the bottom, about 30 wide and 46 tall. Each cast member has a shape, a colour and a name."""
    colour = cast.PEOPLE[who]["colour"]
    shape = cast.PEOPLE[who]["shape"]
    if shape == "cat":
        body = ('<polygon points="-14,0 -10,-16 8,-16 14,0"/><polygon points="4,-16 6,-30 10,-23 15,-30 17,-16"/>'
                '<polygon points="-14,0 -20,-20 -16,-21 -10,-10"/>')
    elif shape == "robot":
        body = ('<rect x="-12" y="-34" width="24" height="26"/><rect x="-7" y="-44" width="14" height="9"/>'
                '<circle cx="-7" cy="-4" r="4"/><circle cx="7" cy="-4" r="4"/>')
    elif shape == "drone":
        body = ('<rect x="-9" y="-30" width="18" height="10" rx="3"/><ellipse cx="-16" cy="-33" rx="9" ry="2.5"/>'
                '<ellipse cx="16" cy="-33" rx="9" ry="2.5"/><rect x="-5" y="-20" width="10" height="8"/>')
    elif shape == "bird":
        body = ('<ellipse cx="0" cy="-10" rx="11" ry="8"/><circle cx="9" cy="-19" r="5"/><polygon points="13,-20 19,-18 13,-16"/>'
                '<polygon points="-10,-12 -20,-6 -9,-6"/>')
    else:
        body = '<polygon points="-12,0 -8,-26 8,-26 12,0"/><circle cx="0" cy="-35" r="8"/>'
    return '<g class="figure-shape" style="fill:%s">%s</g>' % (colour, body)


def icon(who):
    return _svg(48, 52, cast.name(who), '<g transform="translate(24,50)">%s</g>' % figure_shape(who), "icon")


def thing_shape(obj_id, state):
    """A thing drawn around (0, 0) standing on the floor. The two states look different in shape, not only in colour."""
    new = state == "new"
    if obj_id in DOORS:
        out = ['<rect class="frame" x="-19" y="-62" width="38" height="62"/>']
        if new:
            out.append('<rect class="dark" x="-16" y="-59" width="32" height="59"/><polygon class="leaf" points="-16,-59 -2,-52 -2,6 -16,0"/>')
        else:
            out.append('<rect class="leaf" x="-16" y="-59" width="32" height="59"/><circle class="dark" cx="10" cy="-30" r="2.5"/>')
        return "".join(out)
    if obj_id in LAMPS:
        out = ['<rect class="frame" x="-2" y="-30" width="4" height="30"/><polygon class="leaf" points="-13,-30 -8,-46 8,-46 13,-30"/>']
        if new:
            out.append('<polygon class="lit" points="-13,-30 13,-30 24,0 -24,0"/>')
        return "".join(out)
    if obj_id in BOXES:
        body = '<polygon class="leaf" points="-14,-22 8,-22 8,0 -14,0"/><polygon class="frame" points="-14,-22 -6,-30 16,-30 8,-22"/>' \
               '<polygon class="dark" points="8,-22 16,-30 16,-8 8,0"/>'
        return ('<g transform="translate(9,0) rotate(-14)">%s</g><path class="stroke" d="M-28 2h12"/>' % body) if new else body
    if new:
        return ('<polygon class="leaf" points="-22,-2 -8,-12 -2,0"/><polygon class="frame" points="0,-4 14,-12 20,0"/>'
                '<polygon class="leaf" points="-6,4 6,-4 12,6"/>')
    return '<rect class="leaf" x="-11" y="-16" width="22" height="16"/><rect class="frame" x="-13" y="-19" width="26" height="4"/>'


def _room(panel, case):
    out = ['<rect class="wall" x="0" y="0" width="220" height="170"/>',
           '<polygon class="side" points="0,0 34,26 34,112 0,170"/><polygon class="side" points="220,0 186,26 186,112 220,170"/>',
           '<polygon class="back" points="34,26 186,26 186,112 34,112"/><polygon class="floor" points="34,112 186,112 220,170 0,170"/>']
    things = panel["things"]
    for i, (obj_id, state) in enumerate(things):
        x = 220 * (i + 1) / (len(things) + 1)
        spec = case.obj(obj_id)
        out.append('<g class="thing" data-thing="%s" transform="translate(%g,112)">%s</g>' % (obj_id, x, thing_shape(obj_id, state)))
        word = spec["new"] if state == "new" else spec["old"]
        out.append(_text(x, 36 + 12 * (i % 2), "%s: %s" % (spec["name"], word), "thing-word"))
    if not panel["filmed"]:
        out.append('<rect class="blind" x="0" y="118" width="220" height="52"/>')
        out.append(_text(110, 148, "floor out of view", "label"))
    people = panel["people"]
    for i, who in enumerate(people):
        x = 220 * (i + 1) / (len(people) + 1)
        y = 148 - 10 * (i % 2)
        out.append('<g class="person" data-who="%s" transform="translate(%g,%g)">%s</g>' % (who, x, y, figure_shape(who)))
        out.append(_text(x, y + 14, cast.name(who), "name-tag"))
    out.append('<rect class="caption-box" x="0" y="0" width="220" height="18"/>')
    out.append(_text(6, 13, panel["name"], "label", "start"))
    return "".join(out)


def still(case, shot, label, scanlines=True):
    """One picture per panel of the shot, side by side; a plain "no signal" card when the camera is down."""
    if shot["down"] or not shot["panels"]:
        body = '<rect class="nosignal" x="0" y="0" width="220" height="170"/>'
        body += _text(110, 82, "NO SIGNAL" if shot["down"] else "Nothing here tonight", "nosignal-text")
        body += _text(110, 104, "%s  %s" % (shot["name"], shot["time"]), "label")
        return ['<div class="panel-shot">%s</div>' % _svg(PANEL_W, PANEL_H, label, body, "still")]
    out = []
    for panel in shot["panels"]:
        body = _room(panel, case) + _text(214, 13, "REC " + shot["time"], "rec", "end")
        out.append('<div class="panel-shot" data-room="%s">%s</div>' % (panel["room"], _svg(PANEL_W, PANEL_H, label, body, "still")))
    return out


def plan(case, cam):
    """The floor plan: rooms, doors, which cameras film each room's people, and the rooms the chosen camera films."""
    rooms = case.area["rooms"]
    cell_w, cell_h = 96, 70
    cols = max(r[1] for r in rooms.values()) + 1
    rows = max(r[2] for r in rooms.values()) + 1

    def centre(room):
        return rooms[room][1] * cell_w + cell_w / 2, rooms[room][2] * cell_h + cell_h / 2

    out = []
    for a, b in case.area["doors"]:
        (x1, y1), (x2, y2) = centre(a), centre(b)
        out.append('<line class="door-line" x1="%g" y1="%g" x2="%g" y2="%g"/>' % (x1, y1, x2, y2))
    selected = case.camera(cam) if cam else None
    event_rooms = [case.event_room(i) for i in range(len(case.events))]
    for room, (name, col, row) in rooms.items():
        x, y = col * cell_w + 7, row * cell_h + 7
        filming = [str(c["n"]) for c in case.cameras if room in c["sees"]]
        cls = "plan-room" + (" filmed" if filming else " unfilmed")
        if selected and room in selected["sees"]:
            cls += " now"
        out.append('<rect class="%s" x="%g" y="%g" width="%d" height="%d" rx="6"/>' % (cls, x, y, cell_w - 14, cell_h - 14))
        cx = x + (cell_w - 14) / 2
        out.append(_text(cx, y + 18, name, "plan-name"))
        out.append(_text(cx, y + 34, ("cam " + ", ".join(filming)) if filming else "no camera", "plan-cam"))
        if room in event_rooms:
            things = [case.obj(e["obj"])["name"] for i, e in enumerate(case.events) if event_rooms[i] == room]
            out.append(_text(cx, y + 49, "\u2605 " + ", ".join(things), "plan-thing"))
    label = "Floor plan of the %s. %s" % (case.area["name"], " ".join(
        "%s joins %s." % (rooms[a][0], rooms[b][0]) for a, b in case.area["doors"]))
    return _svg(cols * cell_w, rows * cell_h, label, "".join(out), "plan")


def annex_map(lit):
    """The annex as six blocks; an area is lit once a case there is closed."""
    out = []
    for i, area_id in enumerate(areas.AREA_ORDER):
        x, y = (i % 3) * 110 + 5, (i // 3) * 70 + 5
        on = area_id in lit
        out.append('<rect class="map-area%s" x="%d" y="%d" width="100" height="60" rx="6"/>' % (" lit" if on else "", x, y))
        for k in range(4):
            out.append('<rect class="map-window%s" x="%d" y="%d" width="14" height="12"/>' % (" lit" if on else "", x + 11 + 21 * k, y + 10))
        out.append(_text(x + 50, y + 42, areas.AREAS[area_id]["name"], "map-name"))
        out.append(_text(x + 50, y + 54, "lit" if on else "dark", "plan-cam"))
    label = "The annex: %d of 6 areas lit." % len(lit)
    return _svg(330, 140, label, "".join(out), "annex-map")
