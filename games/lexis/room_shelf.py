"""Lexis side room -- the specimen shelf (R4-PX-10): one of each object the scenes have shown.

Nothing is stored: what is on the shelf is worked out from the transmissions received, what has been sent and
what stands in each world now.
"""

from compound import COMPONENTS, ROOTS, SIZES, GlyphError, read_glyph

ID, TITLE, NEEDS = "shelf", "Specimen shelf", None
BLURB = "One of each object you have seen in a transmission or put into a world yourself."

SHAPES = {"water": "M12 3 C16 10 18 13 18 16 A6 6 0 0 1 6 16 C6 13 8 10 12 3 Z",
          "grain": "M12 21 L12 5 M12 9 L7 5 M12 9 L17 5 M12 14 L7 10 M12 14 L17 10",
          "fire": "M12 3 C13 9 19 10 18 16 A6 6 0 0 1 6 16 C6 12 9 12 9 8 C11 9 12 7 12 3 Z"}


def _items():
    out = [("lamp", "Station lamp", "Planet 1 transmissions", "M9 18 L15 18 M10 21 L14 21 M12 3 A6 6 0 0 1 15 14 L9 14 A6 6 0 0 1 12 3"),
           ("door", "Station door", "Planet 1, later transmissions", "M6 21 L6 3 L18 3 L18 21 M4 21 L20 21 M15 12 L15 13"),
           ("tray", "Market tray", "Planet 2 transmissions", "M3 14 L6 19 L18 19 L21 14 Z M3 14 L21 14")]
    for root in ROOTS:
        for size in SIZES:
            thing, big = COMPONENTS[root][0], COMPONENTS[size][0]
            out.append(("%s-%s" % (big, thing), "%s %s" % (big.capitalize(), thing), "Planet 2, on the tray",
                        SHAPES[thing]))
    out += [("counter", "Station counter", "Planet 3 transmissions", "M3 9 L21 9 M5 9 L5 20 M19 9 L19 20 M8 5 L16 5"),
            ("tile", "Wall tile", "Planet 4 transmissions", "M5 5 L19 5 L19 19 L5 19 Z M9 9 L15 15"),
            ("bin", "Store bin", "Planet 5 transmissions", "M6 8 L18 8 L16 20 L8 20 Z M9 8 C9 3 15 3 15 8")]
    return out


ITEMS = _items()


def _seen(ctx):
    state = ctx.state
    seen = set()
    scenes = ctx.scenes["pulse"][:state.scenes_seen]
    if scenes or ctx.station.lamps:
        seen.add("lamp")
    if any(s.after.door == "open" for s in scenes) or ctx.station.door == "open":
        seen.add("door")
    labels = {item.label() for item in ctx.tray.items}
    for scene in ctx.scenes["compound"][:state.compound_scenes_seen]:
        labels.update(item.label() for item in scene.after.items)
    for glyph in state.compound_spoken:
        try:
            labels.add(read_glyph(glyph).label())
        except GlyphError:
            pass
    if labels:
        seen.add("tray")
    seen.update(label.replace(" ", "-") for label in labels)
    if state.bridge_scenes_seen or ctx.stock.items:
        seen.add("counter")
    if state.tally_scenes_seen:
        seen.add("tile")
    if state.turning_scenes_seen:
        seen.add("bin")
    return seen


def progress(ctx):
    return len(_seen(ctx) & {i[0] for i in ITEMS}), len(ITEMS)


def view(ctx):
    seen = _seen(ctx)
    return {"items": [{"name": name, "where": where, "seen": True, "d": d} if key in seen
                      else {"name": "Empty spot", "where": where, "seen": False, "d": ""}
                      for key, name, where, d in ITEMS]}


def act(ctx, op, request):
    return None
