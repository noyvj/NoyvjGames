"""Tern Locker -- the names every module kind and the view share. Plain Python, no DOM.

Every shape is told apart by its name and outline, never by colour alone. Text that carries "{id}" is drawn by the view as the glyph plus its name."""

GLYPHS = {
    # stamp keys
    "anchor": "Anchor", "bell": "Bell", "comet": "Comet", "drop": "Drop", "eye": "Eye", "fork": "Fork", "gear": "Gear", "moon": "Moon",
    # deck plates
    "wave": "Wave", "star": "Star", "leaf": "Leaf", "ring": "Ring",
    # dial plates
    "shell": "Shell", "cross": "Cross", "diamond": "Diamond", "arch": "Arch",
    # line tags
    "circle": "Circle", "square": "Square", "triangle": "Triangle", "heart": "Heart",
}
KEY_IDS = ("anchor", "bell", "comet", "drop", "eye", "fork", "gear", "moon")
PLATE_MARKS = ("wave", "star", "leaf", "ring")
DIAL_PLATES = ("shell", "cross", "diamond", "arch")
TAGS = ("circle", "square", "triangle", "heart")
BRAIDS = ("plain", "twisted", "knotted", "beaded")
HOODS = ("round", "square", "pointed")


def name(gid):
    return GLYPHS.get(gid, gid)


def joined(words, last="and"):
    words = [str(w) for w in words]
    if len(words) < 2:
        return "".join(words)
    return "%s %s %s" % (", ".join(words[:-1]), last, words[-1])


def ordinal(n):
    return ("first", "second", "third", "fourth", "fifth", "sixth")[n]
