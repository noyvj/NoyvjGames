"""Anomaly Catalogue -- the scene model: a room is a list of objects, and its Now frame is that list with a few declared changes.

Pure functions, no clock and no random source. The room is a 360 by 270 drawing: the back wall down to y = 188, the floor below it. Objects sit in six
columns and in one of five rows: c (ceiling), w (wall), d (standing against the wall), f (on the floor), s (on a surface such as a table)."""

import draw
import shapes_floor
import shapes_small
import shapes_wall
import words

W, H = 360, 270
FLOOR_Y = 188
FLOOR_BOTTOM = 250
CEILING_TOP = 4
WALL_MID = 100
HIT_MIN = 54                      # 54 drawing units is at least 44 screen pixels down to a 294 px wide frame
COLS = 6
DRAWINGS = dict(shapes_wall.DRAWINGS)
DRAWINGS.update(shapes_floor.DRAWINGS)
DRAWINGS.update(shapes_small.DRAWINGS)
SURFACE_TOP = {"table": 0.0, "counter": 0.0, "bench": 0.44, "bed": 0.48, "sofa": 0.5, "planter": 0.2, "console": 0.0, "crate": 0.0,
               "cabinet": 0.0, "barrel": 0.0, "shelfless": 0.0}
KINDS = ("missing", "added", "moved", "changed", "light", "impossible", "sound")
KIND_NAMES = {"missing": "Missing", "added": "Added", "moved": "Moved", "changed": "Changed", "light": "Wrong light", "impossible": "Impossible",
              "sound": "Sound mark"}


# ---- writing a room ------------------------------------------------------------------------------------------------------------------------------
def o(oid, shape, col, row, variant=None, lit=False, flip=False, w=None, h=None, on=None):
    return {"id": oid, "shape": shape, "col": col, "row": row, "variant": variant, "lit": lit, "flip": flip, "w": w, "h": h, "on": on,
            "scale": 1.0, "lift": 0}


def _change(kind, oid, note, patch=None, add=None):
    return {"kind": kind, "id": oid, "note": note, "patch": patch or {}, "add": add}


def gone(oid, note):
    return _change("missing", oid, note)


def new(obj, note):
    return _change("added", obj["id"], note, add=obj)


def sound(obj, note):
    return _change("sound", obj["id"], note, add=obj)


def odd_new(obj, note):
    return _change("impossible", obj["id"], note, add=obj)


def moved(oid, note, **patch):
    return _change("moved", oid, note, patch=patch)


def changed(oid, note, **patch):
    return _change("changed", oid, note, patch=patch)


def light(oid, note, lit):
    return _change("light", oid, note, patch={"lit": lit})


def odd(oid, note, **patch):
    """Something that cannot be: an upward drip, a reflection of nothing, or (with lift) a thing standing on air."""
    return _change("impossible", oid, note, patch=patch)


def room(rid, name, floor, objects, changes):
    return {"id": rid, "name": name, "floor": floor, "objects": objects, "changes": changes}


# ---- laying out ----------------------------------------------------------------------------------------------------------------------------------
def _sized(spec):
    _name, w, h = words.SHAPES[spec["shape"]]
    w = spec["w"] or w
    h = spec["h"] or h
    return w * spec["scale"], h * spec["scale"]


def layout(specs):
    """Give every object its box. Surfaces first, so things on them can stand on their tops."""
    out = {}
    for spec in sorted(specs, key=lambda s: s["row"] == "s"):
        obj = dict(spec)
        w, h = _sized(spec)
        x = 30 + 60 * spec["col"] - w / 2
        row = spec["row"]
        if row == "c":
            y = CEILING_TOP
        elif row == "w":
            y = WALL_MID - h / 2
        elif row == "d":
            y = FLOOR_Y - h
        elif row == "f":
            y = FLOOR_BOTTOM - h
        else:
            surf = out[spec["on"]]
            y = surface_top(surf) - h
        obj.update(x=x, y=y + spec["lift"], w=w, h=h)
        out[obj["id"]] = obj
    return [out[s["id"]] for s in specs]


def surface_top(surf):
    return surf["y"] + surf["h"] * SURFACE_TOP.get(surf["shape"], 0.0)


def specs_now(rm):
    """The room's objects with its changes applied."""
    specs = [dict(s) for s in rm["objects"]]
    by_id = {s["id"]: s for s in specs}
    for change in rm["changes"]:
        if change["add"] is not None:
            specs.append(dict(change["add"]))
        elif change["kind"] == "missing":
            specs.remove(by_id[change["id"]])
        else:
            by_id[change["id"]].update(change["patch"])
    return specs


def frames(rm):
    """(Last Survey objects, Now objects), laid out."""
    return layout(rm["objects"]), layout(specs_now(rm))


# ---- geometry ------------------------------------------------------------------------------------------------------------------------------------
def supported(obj, objs):
    """Whether something holds the object up. Wall and ceiling things are fixed; floor and surface things must touch what they stand on."""
    if obj["row"] in ("c", "w", "d"):
        return obj["lift"] == 0
    if obj["row"] == "f":
        return obj["y"] + obj["h"] >= FLOOR_Y
    surf = next((s for s in objs if s["id"] == obj["on"]), None)
    if surf is None:
        return False
    return abs(obj["y"] + obj["h"] - surface_top(surf)) <= 2 and surf["x"] <= obj["x"] + obj["w"] / 2 <= surf["x"] + surf["w"]


def hit_rect(obj):
    """The tappable box round an object: at least HIT_MIN square and inside the room."""
    w, h = max(obj["w"], HIT_MIN), max(obj["h"], HIT_MIN)
    x = min(max(obj["x"] + obj["w"] / 2 - w / 2, 0), W - w)
    y = min(max(obj["y"] + obj["h"] / 2 - h / 2, 0), H - h)
    return (round(x, 1), round(y, 1), round(w, 1), round(h, 1))


def inside(rect, x, y):
    return rect[0] <= x <= rect[0] + rect[2] and rect[1] <= y <= rect[1] + rect[3]


def overlap(a, b):
    return max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])) * max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))


def quadrant(rect):
    cx, cy = rect[0] + rect[2] / 2, rect[1] + rect[3] / 2
    return "%s %s" % ("upper" if cy < H / 2 else "lower", "left" if cx < W / 2 else "right")


def place_words(obj, objs):
    cx = obj["x"] + obj["w"] / 2
    across = ("far left", "left", "middle left", "middle right", "right", "far right")[min(COLS - 1, max(0, int(cx // 60)))]
    if not supported(obj, objs):
        up = "floating in the air"
    elif obj["row"] == "s":
        up = "on the " + words.name(next(s for s in objs if s["id"] == obj["on"])["shape"])
    else:
        up = {"c": "on the ceiling", "w": "on the wall", "d": "against the wall", "f": "on the floor"}[obj["row"]]
    return "%s, %s" % (across, up)


def describe(obj, objs):
    """The sentence the list view reads for one object."""
    shape = obj["shape"]
    bits = [words.name(shape).capitalize(), words.variant_words(shape, obj["variant"])]
    if shape in words.LIT:
        bits.append(words.light_words(shape, obj["lit"]))
    if shape in words.FLIPS:
        bits.append(words.facing_words(obj["flip"]))
    bits.append(place_words(obj, objs))
    bits.append("size %d by %d" % (round(obj["w"]), round(obj["h"])))
    return ", ".join(b for b in bits if b) + "."


# ---- drawing -------------------------------------------------------------------------------------------------------------------------------------
def obj_svg(obj):
    """One object as SVG, depending only on its own fields."""
    inner = DRAWINGS[obj["shape"]](obj["w"], obj["h"], obj)
    if obj["flip"]:
        inner = '<g transform="translate(%s 0) scale(-1 1)">%s</g>' % (draw.num(obj["w"]), inner)
    return '<g transform="translate(%s %s)">%s</g>' % (draw.num(obj["x"]), draw.num(obj["y"]), inner)


# wall, floor, trim for each floor of the building
PALETTES = {1: ("#1b2a33", "#141d22", "#35505a"), 2: ("#2a2420", "#1b1715", "#564a3f"), 3: ("#1c2430", "#121821", "#38465c"),
            4: ("#272132", "#1a1622", "#4a4060"), 5: ("#1c2a20", "#141c16", "#36523e"), 6: ("#241e1e", "#161313", "#4f3d3d")}


def background(floor):
    wall, ground, trim = PALETTES[floor]
    out = draw.rect(0, 0, W, FLOOR_Y, wall) + draw.rect(0, FLOOR_Y, W, H - FLOOR_Y, ground)
    out += '<g stroke="%s" stroke-width="1.5">' % trim
    out += draw.line(0, FLOOR_Y, W, FLOOR_Y) + draw.line(0, FLOOR_Y - 8, W, FLOOR_Y - 8)
    out += "".join(draw.line(x, FLOOR_Y, x + (x - W / 2) * .45, H) for x in range(30, W, 60))
    return out + draw.line(0, 232, W, 232) + "</g>"


def paint_order(objs):
    layer = {"c": 0, "w": 0, "d": 0, "f": 1, "s": 2}
    return sorted(objs, key=lambda obj: layer[obj["row"]])


def marks_group(body):
    return ('<g class="ink" stroke="%s" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</g>' % (draw.INK, body))


def room_svg(rm, objs, extra=""):
    return background(rm["floor"]) + marks_group("".join(obj_svg(obj) for obj in paint_order(objs))) + extra


def thumb(obj, ghost=False):
    """A square picture of one object for the catalogue; a missing one is drawn faint inside a dashed frame."""
    side = max(obj["w"], obj["h"]) + 14
    x, y = obj["x"] + obj["w"] / 2 - side / 2, obj["y"] + obj["h"] / 2 - side / 2
    body = obj_svg(obj)
    if ghost:
        body = '<g opacity="0.55">%s</g>%s' % (body, draw.rect(x + 3, y + 3, side - 6, side - 6, extra=' stroke-dasharray="6 5"'))
    return ('<svg viewBox="%s %s %s %s" aria-hidden="true" focusable="false">%s%s</svg>'
            % (draw.num(x), draw.num(y), draw.num(side), draw.num(side), draw.rect(x, y, side, side, "#1b2a33", 8), marks_group(body)))
