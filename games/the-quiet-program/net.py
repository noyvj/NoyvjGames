"""The Quiet Program -- the Harrow Net: fourteen small stations, where they sit on the map and which pairs have ever been wired.

Every Evening uses a connected piece of this wiring, so the stations are always in the same places. All of it is invented."""

# id: (name, column 0-6, row 0-4)
NODES = {
    "hm": ("Harrow Mast", 0, 2),
    "sd": ("Sedge", 1, 1),
    "ct": ("Cotter", 1, 3),
    "yw": ("Yarrow", 2, 0),
    "pl": ("Pollard", 2, 2),
    "br": ("Brine Gate", 2, 4),
    "ql": ("Quill", 3, 1),
    "ts": ("Tansy", 3, 3),
    "ml": ("Marl", 4, 0),
    "fw": ("Fallow", 4, 2),
    "os": ("Ousel", 4, 4),
    "cb": ("Copperbell", 5, 1),
    "hl": ("Hollin", 5, 3),
    "lp": ("Last Post", 6, 2),
}
ORDER = tuple(NODES)

WIRING = (
    ("hm", "sd"), ("hm", "ct"), ("sd", "yw"), ("sd", "pl"), ("sd", "ct"), ("ct", "pl"), ("ct", "br"), ("yw", "ql"), ("yw", "ml"),
    ("pl", "ql"), ("pl", "ts"), ("br", "ts"), ("br", "os"), ("ql", "ml"), ("ql", "ts"), ("ql", "fw"), ("ts", "fw"), ("ts", "os"),
    ("ml", "cb"), ("fw", "cb"), ("fw", "hl"), ("os", "hl"), ("cb", "hl"), ("cb", "lp"), ("hl", "lp"),
)


def name(node):
    return NODES[node][0]


def link_id(a, b):
    """The one spelling of the line between two stations, whichever way round they are named."""
    return "%s-%s" % ((a, b) if ORDER.index(a) < ORDER.index(b) else (b, a))


def link_name(link):
    a, b = link.split("-")
    return "%s–%s" % (name(a), name(b))
