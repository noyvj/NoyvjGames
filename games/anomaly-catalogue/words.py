"""Anomaly Catalogue -- what each shape is called and how a variant is said aloud, for the list view and the catalogue.

The list view is the screen-reader way to play, so two different drawings must never read the same (tests check it)."""

# shape: (name, default width, default height)
SHAPES = {
    "clock": ("clock", 44, 44), "picture": ("framed picture", 50, 40), "window": ("window", 52, 50), "door": ("door", 52, 100),
    "sign": ("arrow sign", 50, 30), "vent": ("vent grille", 44, 28), "switches": ("switch panel", 46, 34), "shelf": ("book shelf", 56, 38),
    "mirror": ("mirror", 40, 52), "board": ("notice board", 56, 42), "keys": ("key board", 48, 40), "phone": ("wall telephone", 34, 44),
    "extinguisher": ("fire extinguisher", 34, 50), "coat": ("coat on a hook", 40, 56), "screen": ("screen", 52, 42), "gauge": ("pressure gauge", 40, 40),
    "valve": ("valve wheel", 42, 42), "pipe": ("pipe", 58, 30), "jars": ("row of jars", 54, 40), "ceilinglamp": ("hanging lamp", 44, 46),
    "bulb": ("bare bulb", 34, 46), "camera": ("ceiling camera", 46, 40), "hanging": ("hanging planter", 44, 52),
    "table": ("table", 130, 50), "counter": ("counter", 240, 56), "sink": ("sink unit", 100, 70), "chair": ("chair", 44, 60), "stool": ("stool", 40, 42),
    "bench": ("bench", 110, 54), "bed": ("bed", 112, 54), "sofa": ("sofa", 130, 58), "plant": ("potted plant", 44, 66), "planter": ("planting trough", 110, 52),
    "bin": ("waste bin", 38, 46), "bucket": ("bucket", 38, 40), "locker": ("locker", 46, 98), "cabinet": ("drawer cabinet", 46, 90),
    "fridge": ("fridge", 50, 96), "boiler": ("boiler", 100, 108), "stairs": ("stairs", 130, 96), "crate": ("crate", 46, 40), "barrel": ("barrel", 40, 52),
    "ladder": ("step ladder", 44, 76), "mop": ("mop", 32, 74), "shoes": ("shoes", 46, 22), "console": ("control console", 200, 56),
    "floorlamp": ("floor lamp", 40, 92), "pump": ("pump", 80, 56),
    "mug": ("mug", 26, 26), "bell": ("desk bell", 28, 22), "book": ("book", 34, 24), "radio": ("radio set", 38, 32), "headphones": ("headphones", 34, 26),
    "kettle": ("kettle", 36, 32), "bowl": ("bowl", 32, 20), "bottle": ("bottle", 24, 40), "tray": ("tray", 44, 26), "papers": ("stack of papers", 40, 22),
    "lantern": ("lantern", 30, 40), "can": ("watering can", 40, 34), "seedling": ("seedling pot", 30, 38), "cushion": ("cushion", 32, 28),
    "box": ("small box", 34, 28), "drip": ("dripping water", 28, 44), "noise": ("noise", 48, 40), "shadow": ("shadow", 56, 34),
}

# (shape, variant) -> how it is said. Variant None is the plain look.
VARIANTS = {
    ("clock", None): "reading ten past ten", ("clock", "nohands"): "with no hands", ("clock", "three"): "reading three o'clock",
    ("clock", "threehands"): "with three hands",
    ("picture", None): "of two hills and a sun", ("picture", "boat"): "of a sailing boat", ("picture", "circle"): "of one round shape",
    ("picture", "moon"): "of a crescent moon", ("picture", "hill-tilted"): "of two hills and a sun, hanging crooked",
    ("picture", "boat-tilted"): "of a sailing boat, hanging crooked", ("picture", "circle-tilted"): "of one round shape, hanging crooked",
    ("window", None): "with a cross-shaped frame", ("window", "bars"): "with three upright bars",
    ("door", None): "shut, with a handle", ("door", "open"): "standing open", ("door", "nohandle"): "shut, with no handle",
    ("door", "numbered"): "shut, with a handle and the number 9",
    ("sign", None): "pointing right", ("sign", "left"): "pointing left",
    ("vent", None): "with flat slats", ("vent", "upright"): "with upright slats",
    ("switches", None): "with all three switches up", ("switches", "onedown"): "with the middle switch down",
    ("shelf", None): "with six books standing straight", ("shelf", "gap"): "with five books and a gap", ("shelf", "lean"): "with its books leaning over",
    ("mirror", None): "showing only a glint", ("mirror", "other"): "showing a chair that is not in the room",
    ("board", None): "with five pinned notes", ("board", "fewer"): "with four pinned notes",
    ("keys", None): "with six keys", ("keys", "onegone"): "with five keys and one bare hook",
    ("phone", None): "with the handset in place", ("phone", "offhook"): "with the handset off the hook",
    ("coat", None): "with no scarf", ("coat", "scarf"): "with a scarf",
    ("screen", None): "showing a wavy line", ("screen", "graph"): "showing rising bars",
    ("gauge", None): "with the needle low on the left", ("gauge", "high"): "with the needle high on the right",
    ("valve", None): "with four spokes", ("valve", "three"): "with three spokes",
    ("pipe", None): "in one plain length", ("pipe", "joint"): "with a collar in the middle", ("pipe", "gap"): "with its middle missing and water still crossing",
    ("jars", None): "with three jars", ("jars", "two"): "with two jars", ("jars", "upside"): "with the middle jar upside down, still full",
    ("camera", None): "looking right", ("camera", "away"): "turned the other way",
    ("hanging", None): "hung on two cords", ("hanging", "nocord"): "hanging with no cords at all", ("hanging", "trailing"): "with a long trailing stem",
    ("table", None): "with a plain top", ("table", "drawer"): "with a drawer",
    ("chair", None): "with a back", ("chair", "arms"): "with a back and an arm rest", ("chair", "oneleg"): "standing on one leg",
    ("stool", None): "with a foot rail", ("stool", "plain"): "with no foot rail",
    ("bench", None): "with one back board", ("bench", "slat"): "with two back boards",
    ("bed", None): "neatly made", ("bed", "rumpled"): "rumpled",
    ("plant", None): "in leaf", ("plant", "leafy"): "in leaf", ("plant", "bare"): "with bare stems", ("plant", "fruit"): "in leaf with three fruit",
    ("bin", None): "with its lid on", ("bin", "nolid"): "with no lid",
    ("locker", None): "shut", ("locker", "open"): "standing open",
    ("cabinet", None): "with drawers shut", ("cabinet", "open"): "with the middle drawer out",
    ("fridge", None): "shut", ("fridge", "open"): "standing open",
    ("boiler", None): "with its hatch shut", ("boiler", "open"): "with its hatch open",
    ("stairs", None): "with a hand rail", ("stairs", "norail"): "with no hand rail",
    ("crate", None): "with crossed braces", ("crate", "straps"): "with two straps",
    ("barrel", None): "with two bands", ("barrel", "three"): "with three bands",
    ("ladder", None): "with five rungs", ("ladder", "three"): "with three rungs",
    ("shoes", None): "as a pair", ("shoes", "one"): "with only one shoe",
    ("pump", None): "with its outlet pipe", ("pump", "nopipe"): "with no outlet pipe",
    ("mug", None): "of plain drink", ("mug", "steam"): "steaming",
    ("bell", None): "with a button", ("bell", "nobutton"): "with no button",
    ("book", None): "closed", ("book", "open"): "lying open",
    ("radio", None): "with its aerial up", ("radio", "noaerial"): "with no aerial",
    ("bowl", None): "with nothing in it", ("bowl", "spoon"): "with a spoon",
    ("bottle", None): "more than half full", ("bottle", "low"): "nearly empty",
    ("tray", None): "with a box and a round bun", ("tray", "half"): "with only a box",
    ("papers", None): "squared up", ("papers", "scattered"): "scattered",
    ("can", None): "with its spout rose", ("can", "norose"): "with no rose on the spout",
    ("seedling", None): "with two leaves", ("seedling", "flower"): "with a flower",
    ("cushion", None): "with one button", ("cushion", "stitched"): "with crossed stitching",
    ("box", None): "with its lid on", ("box", "open"): "open",
    ("drip", None): "falling down", ("drip", "up"): "falling upward",
    ("noise", None): "that says tap", ("noise", "tap"): "that says tap", ("noise", "hum"): "that says hum", ("noise", "ring"): "that says ring", ("noise", "plip"): "that says plip",
    ("noise", "tick"): "that says tick",
    ("shadow", None): "on the floor", ("shadow", "lone"): "on the floor with nothing to cast it",
}

LIT = {"ceilinglamp", "bulb", "window", "sign", "screen", "console", "floorlamp", "lantern", "radio"}
LIGHT_WORDS = {"window": ("bright as day", "dark as night")}     # default ("lit", "dark")
FLIPS = {"chair", "mug", "kettle", "coat", "extinguisher", "ladder", "can", "shoes", "bed", "pump", "phone", "stairs", "mop"}


def variant_words(shape, variant):
    return VARIANTS.get((shape, variant), "")


def name(shape):
    return SHAPES[shape][0]


def light_words(shape, lit):
    on, off = LIGHT_WORDS.get(shape, ("lit", "dark"))
    return on if lit else off


def facing_words(flip):
    return "facing left" if flip else "facing right"
