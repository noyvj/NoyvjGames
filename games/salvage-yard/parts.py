"""Salvage Yard -- the part library. Four kinds of machine, each made of named parts with a fixed shape and place on the drawing.

`needs` lists the parts that must already be in before this one can go in (they become "after" lines on the repair sheet). x, y, w, h are the
part's centre and size on a 200 x 200 drawing; `layer` is the drawing order (low first)."""

SHAPES = ("circle", "square", "hexagon", "triangle", "diamond", "capsule", "dome", "cross")
SHAPE_WORDS = {"circle": "round", "square": "square", "hexagon": "six-sided", "triangle": "triangle", "diamond": "diamond",
               "capsule": "long pill", "dome": "dome", "cross": "cross"}
BANDS = ("plain", "striped", "dotted")
PINS = (1, 2, 3, 4)


def _part(pid, name, shape, x, y, w, h, needs, note, layer=1):
    return {"id": pid, "name": name, "shape": shape, "x": x, "y": y, "w": w, "h": h, "needs": tuple(needs.split()), "note": note, "layer": layer}


KINDS = {
    "robot": {"word": "Robot", "parts": (
        _part("frame", "Chest frame", "square", 100, 112, 64, 62, "", "The ribs everything else hangs from.", 0),
        _part("cell", "Power cell", "capsule", 86, 122, 18, 34, "frame", "Warm to the touch for a week after charging.", 2),
        _part("brain", "Thinking board", "square", 100, 92, 34, 16, "frame", "Remembers where the mugs go.", 2),
        _part("treads", "Tread set", "capsule", 100, 164, 92, 24, "frame", "Quiet on metal deck plates."),
        _part("armL", "Left arm", "capsule", 52, 115, 18, 52, "frame", "The careful arm."),
        _part("armR", "Right arm", "capsule", 148, 115, 18, 52, "frame", "The arm that waves."),
        _part("grip", "Gripper claw", "cross", 46, 150, 22, 22, "armL", "Three fingers and one very good memory of a cup.", 2),
        _part("neck", "Neck joint", "hexagon", 100, 76, 22, 14, "brain", "Turns further than a neck should."),
        _part("head", "Head shell", "dome", 100, 54, 50, 34, "neck", "A round shell with a dent from a dropped tool.", 2),
        _part("eye", "Eye lens", "circle", 100, 56, 17, 17, "head", "Sees best in low light.", 3),
        _part("mast", "Antenna tip", "triangle", 100, 25, 14, 22, "head", "Listens for the yard bell."),
        _part("plate", "Chest plate", "diamond", 108, 118, 34, 38, "cell brain", "Closes the chest against dust.", 3),
        _part("heart", "Heart lamp", "circle", 108, 118, 12, 12, "plate", "A little light that says it is awake.", 4),
    )},
    "radio": {"word": "Radio", "parts": (
        _part("case", "Case base", "square", 100, 120, 148, 82, "", "Dented, but it still shuts flat.", 0),
        _part("board", "Tuner board", "square", 76, 114, 62, 44, "case", "A green board with hand-soldered corners.", 1),
        _part("coil", "Copper coil", "circle", 58, 108, 24, 24, "board", "Wound by hand, one turn at a time.", 2),
        _part("valve", "Glow valve", "dome", 88, 104, 16, 26, "board", "Takes a moment to warm before it hums.", 2),
        _part("cap", "Tone capacitor", "capsule", 104, 120, 11, 26, "board", "Takes the hiss out of far voices.", 2),
        _part("cell", "Battery block", "square", 150, 138, 28, 28, "case", "Stamped with a date nobody remembers.", 2),
        _part("speaker", "Speaker cone", "circle", 138, 104, 40, 40, "case", "Paper cone, mended once with tape.", 2),
        _part("dial", "Tuning dial", "hexagon", 62, 142, 24, 24, "coil", "Clicks softly between stations.", 3),
        _part("needle", "Dial needle", "triangle", 62, 139, 8, 15, "dial", "Points at a station that no longer exists.", 4),
        _part("grille", "Speaker grille", "diamond", 138, 104, 44, 44, "speaker", "Keeps curious fingers out.", 3),
        _part("bar", "Front bar", "capsule", 112, 153, 96, 12, "cell cap", "Holds the face together.", 3),
        _part("knob", "Volume knob", "circle", 108, 153, 15, 15, "bar", "Turned down low for night shifts.", 4),
        _part("aerial", "Aerial rod", "capsule", 164, 52, 7, 62, "case", "Pull it up and tilt it toward the window.", 1),
        _part("handle", "Carry handle", "capsule", 86, 74, 66, 11, "case", "Worn smooth in the middle.", 1),
    )},
    "probe": {"word": "Probe", "parts": (
        _part("bus", "Bus frame", "hexagon", 100, 104, 60, 60, "", "The small six-sided body that carries everything.", 0),
        _part("cell", "Cell stack", "square", 100, 118, 26, 20, "bus", "Sleeps through the long dark parts of an orbit.", 2),
        _part("brain", "Flight board", "square", 100, 90, 30, 14, "bus", "Keeps the count of every turn it made.", 2),
        _part("tank", "Gas tank", "circle", 100, 142, 28, 28, "bus", "A cold round tank, nearly empty.", 1),
        _part("nozzle", "Thruster nozzle", "triangle", 100, 171, 24, 22, "tank", "Scorched black at the lip."),
        _part("wingL", "Left solar wing", "square", 40, 104, 48, 30, "bus", "Catches what little sunlight there is."),
        _part("wingR", "Right solar wing", "square", 160, 104, 48, 30, "bus", "One cell cracked long ago."),
        _part("hatch", "Access hatch", "diamond", 100, 104, 32, 34, "cell brain", "Seals the inside against micro-dust.", 3),
        _part("boom", "Instrument boom", "capsule", 146, 144, 42, 9, "bus", "A long thin arm for reaching out."),
        _part("sniffer", "Dust sniffer", "cross", 174, 144, 18, 18, "boom", "Counts grains one by one.", 2),
        _part("dish", "Signal dish", "dome", 100, 58, 56, 28, "brain", "Points home, mostly.", 2),
        _part("feed", "Dish feed", "triangle", 100, 36, 10, 18, "dish", "The small horn that speaks into the dish.", 3),
        _part("tracker", "Star tracker", "circle", 74, 78, 16, 16, "hatch", "Knows the sky by heart.", 4),
    )},
    "lamp": {"word": "Lamp", "parts": (
        _part("foot", "Weighted foot", "capsule", 100, 176, 76, 16, "", "Heavy enough to stay put in a docking bump.", 0),
        _part("stem", "Brass stem", "capsule", 100, 132, 10, 78, "foot", "Polished in one patch where hands held it.", 1),
        _part("drawer", "Cell drawer", "square", 78, 164, 28, 14, "foot", "Holds one cell and, once, a pressed flower.", 2),
        _part("wire", "Braided wire", "cross", 100, 134, 16, 16, "stem drawer", "Cloth braid in faded red thread.", 2),
        _part("collar", "Brass collar", "hexagon", 100, 92, 28, 12, "stem", "Sits snug on top of the stem.", 2),
        _part("socket", "Bulb socket", "square", 100, 80, 16, 14, "collar wire", "Takes a quarter turn to seat.", 3),
        _part("bulb", "Warm bulb", "circle", 100, 63, 24, 24, "socket", "The colour of late evening.", 4),
        _part("glass", "Glass chimney", "capsule", 100, 62, 38, 52, "bulb", "Clear except for one smoky side.", 3),
        _part("shade", "Lamp shade", "dome", 100, 34, 82, 34, "glass", "Stitched by someone patient.", 5),
        _part("finial", "Finial", "triangle", 100, 11, 13, 14, "shade", "The little point on top, often lost.", 6),
        _part("pull", "Pull switch", "diamond", 130, 152, 14, 14, "drawer", "Click once for dim, twice for off.", 3),
        _part("reflector", "Reflector dish", "dome", 100, 82, 54, 12, "collar", "Sends the light down onto the page.", 2),
    )},
}

BY_ID = {kind: {p["id"]: p for p in data["parts"]} for kind, data in KINDS.items()}
ALL_KEYS = tuple("%s:%s" % (kind, p["id"]) for kind, data in KINDS.items() for p in data["parts"])
TOTAL_PARTS = len(ALL_KEYS)


def describe(shape, pins, band):
    return "%s, %d pin%s, %s" % (SHAPE_WORDS[shape], pins, "" if pins == 1 else "s", band)
