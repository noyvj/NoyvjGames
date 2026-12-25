"""Night Cameras -- the six parts of Hollis Cold Annex: rooms, doors, eight cameras each and the things that can change.

Rooms: id -> (name, column, row) on the floor plan. Doors join two rooms (one step per frame). Cameras: (name, rooms where it shows people, things it
shows). A camera that shows a room's people also shows its things. Objects: id -> (room, name, words before, words after, need in cast.NEEDS).
`bans`: rooms a cast member never goes into in that part of the building. All of it is invented."""

AREAS = {
    "lobby": {
        "name": "Front Lobby",
        "plaque": "The front desk, the mail hatch and the kitchenette.",
        "rooms": {
            "out": ("Street", 0, 1), "porch": ("Porch", 1, 1), "desk": ("Reception", 2, 1), "hall": ("Back hall", 3, 1),
            "kitchen": ("Kitchenette", 4, 1), "coat": ("Cloakroom", 1, 0), "mail": ("Mail room", 2, 0), "office": ("Side office", 3, 0),
            "stair": ("Stair foot", 2, 2),
        },
        "doors": (("out", "porch"), ("porch", "desk"), ("desk", "hall"), ("hall", "kitchen"), ("porch", "coat"), ("desk", "mail"),
                  ("hall", "office"), ("mail", "office"), ("desk", "stair"), ("coat", "mail")),
        "cameras": (
            ("Front step", ("porch",), ("frontdoor",)), ("Reception", ("desk",), ()), ("Back hall", ("hall",), ()),
            ("Mail hatch", ("mail",), ()), ("Cloak corner", ("coat",), ()), ("Office window", (), ("lamp",)),
            ("Kitchen", ("kitchen",), ()), ("Stair landing", ("stair", "desk"), ()),
        ),
        "objects": {
            "frontdoor": ("porch", "front door", "shut", "open", "key"),
            "parcel": ("mail", "parcel", "on the shelf", "by the hatch", "hands"),
            "lamp": ("office", "office lamp", "off", "on", "hands"),
            "mug": ("kitchen", "blue mug", "on the shelf", "on the table", "any"),
            "umbrella": ("coat", "umbrella", "on its peg", "on the floor", "any"),
            "papers": ("desk", "desk papers", "in a stack", "fanned out", "any"),
        },
        "bans": {"oskar": ("hall", "kitchen", "office", "stair"), "bea": ("office", "stair"), "tug": ("stair",)},
    },
    "dock": {
        "name": "Loading Dock",
        "plaque": "The gate, the bay and the parcel cage.",
        "rooms": {
            "out": ("Yard", 0, 1), "gate": ("Gate", 1, 1), "bay": ("Loading bay", 2, 1), "ramp": ("Ramp", 3, 1), "store": ("Back store", 4, 1),
            "locker": ("Lockers", 1, 0), "cage": ("Parcel cage", 2, 0), "office": ("Dock office", 3, 0), "charge": ("Battery corner", 2, 2),
        },
        "doors": (("out", "gate"), ("gate", "bay"), ("bay", "ramp"), ("ramp", "store"), ("gate", "locker"), ("locker", "cage"),
                  ("bay", "cage"), ("cage", "office"), ("office", "ramp"), ("bay", "charge")),
        "cameras": (
            ("Gate post", ("gate",), ("dockdoor",)), ("Bay wide", ("bay",), ()), ("Ramp", ("ramp",), ()), ("Cage mesh", (), ("crate",)),
            ("Office window", ("office",), ()), ("Back store", ("store",), ()), ("Locker row", ("locker",), ()),
            ("Overhead", ("bay", "charge"), ()),
        ),
        "objects": {
            "dockdoor": ("gate", "dock door", "shut", "open", "key"),
            "crate": ("cage", "crate", "at the back", "against the mesh", "hands"),
            "ramplight": ("ramp", "ramp light", "off", "on", "hands"),
            "clipboard": ("office", "clipboard", "on its hook", "on the floor", "any"),
            "pallet": ("store", "pallet", "square to the wall", "turned", "hands"),
            "tarp": ("bay", "tarp", "tied down", "loose", "light"),
        },
        "bans": {"oskar": ("locker", "office"), "quill": ("locker", "cage", "office", "store"), "bea": ("cage",)},
    },
    "lift": {
        "name": "Lift Tower",
        "plaque": "Three landings, a slow lift and the back stairs.",
        "rooms": {
            "recs": ("Records room", 0, 0), "two": ("Second landing", 1, 0), "motor": ("Motor room", 2, 0),
            "stair": ("Back stairs", 0, 1), "one": ("First landing", 1, 1), "lift": ("Lift car", 2, 1),
            "front": ("Front hall", 0, 2), "ground": ("Ground landing", 1, 2), "supply": ("Supply store", 2, 2),
        },
        "doors": (("ground", "lift"), ("one", "lift"), ("two", "lift"), ("ground", "stair"), ("one", "stair"), ("two", "stair"),
                  ("ground", "supply"), ("ground", "front"), ("two", "recs"), ("two", "motor")),
        "cameras": (
            ("Ground landing", ("ground",), ()), ("Lift car", ("lift",), ()), ("First landing", ("one",), ()),
            ("Second landing", ("two",), ()), ("Records slot", (), ("rwindow",)), ("Store corner", ("supply",), ()),
            ("Front hall", ("front",), ()), ("Stairwell", ("stair",), ()),
        ),
        "objects": {
            "liftlamp": ("lift", "lift floor light", "on ground", "on two", "hands"),
            "landlamp": ("two", "landing lamp", "off", "on", "hands"),
            "sdoor": ("supply", "store door", "shut", "open", "hands"),
            "rwindow": ("recs", "records window", "shut", "open", "hands"),
            "mhatch": ("motor", "motor hatch", "latched", "unlatched", "hands"),
            "stairdoor": ("stair", "stair door", "shut", "wedged open", "hands"),
        },
        "bans": {"soot": ("lift",), "tug": ("stair",)},
    },
    "stack": {
        "name": "Archive Stack",
        "plaque": "Three aisles of boxes and one good reading lamp.",
        "rooms": {
            "liftl": ("Lift lobby", 0, 0), "table": ("Reading table", 1, 0), "bind": ("Binding room", 2, 0), "cold": ("Cold cabinet", 3, 0),
            "entry": ("Stack door", 0, 1), "a": ("Aisle A", 1, 1), "b": ("Aisle B", 2, 1), "c": ("Aisle C", 3, 1), "back": ("Back passage", 2, 2),
        },
        "doors": (("liftl", "entry"), ("liftl", "table"), ("entry", "a"), ("a", "b"), ("b", "c"), ("a", "table"), ("table", "bind"),
                  ("bind", "cold"), ("b", "bind"), ("c", "cold"), ("a", "back"), ("b", "back"), ("c", "back")),
        "cameras": (
            ("Stack door", ("entry",), ()), ("Aisle A end", ("a", "back"), ()), ("Aisle B gap", (), ("abox",)), ("Aisle C", ("c",), ()),
            ("Reading lamp", ("table",), ()), ("Binding hatch", (), ("drawer",)), ("Cold cabinet", ("cold",), ()),
            ("Lift lobby", ("liftl", "entry"), ()),
        ),
        "objects": {
            "abox": ("b", "archive box", "on its shelf", "pulled out", "hands"),
            "rlamp": ("table", "reading lamp", "off", "on", "hands"),
            "ledger": ("table", "old ledger", "closed", "open", "hands"),
            "cdoor": ("cold", "cabinet door", "shut", "ajar", "hands"),
            "drawer": ("bind", "label drawer", "closed", "pulled out", "hands"),
            "cards": ("c", "index cards", "in their tray", "scattered", "any"),
        },
        "bans": {"femi": ("table",), "tug": ("bind",)},
    },
    "plant": {
        "name": "Plant Room",
        "plaque": "Warm pipes, a red valve and the yard door.",
        "rooms": {
            "shop": ("Workshop", 0, 1), "fuse": ("Fuse cupboard", 1, 0), "loft": ("Vent loft", 2, 0), "tank": ("Tank room", 3, 0),
            "corr": ("Corridor", 1, 1), "boiler": ("Boiler room", 2, 1), "pumps": ("Pump room", 3, 1),
            "out": ("Back yard", 0, 2), "ydoor": ("Yard door", 1, 2),
        },
        "doors": (("out", "ydoor"), ("ydoor", "corr"), ("corr", "boiler"), ("boiler", "pumps"), ("corr", "fuse"), ("pumps", "tank"),
                  ("corr", "shop"), ("boiler", "loft"), ("fuse", "loft"), ("tank", "loft")),
        "cameras": (
            ("Yard door", ("ydoor",), ()), ("Corridor", ("corr",), ()), ("Boiler gauge", ("boiler",), ()), ("Pump room", ("pumps",), ()),
            ("Fuse door", (), ("fdoor",)), ("Tank window", (), ("tlight",)), ("Workshop", ("shop",), ()), ("Vent loft", ("loft",), ()),
        ),
        "objects": {
            "fdoor": ("fuse", "fuse cupboard door", "shut", "open", "hands"),
            "valve": ("pumps", "red valve", "straight", "turned", "hands"),
            "yarddoor": ("ydoor", "yard door", "shut", "propped open", "key"),
            "stool": ("boiler", "stool", "by the wall", "beside the boiler", "hands"),
            "ragbag": ("loft", "rag bag", "upright", "tipped over", "any"),
            "tlight": ("tank", "tank light", "off", "on", "hands"),
        },
        "bans": {"tug": ("loft",), "soot": ("fuse",)},
    },
    "roof": {
        "name": "Roof",
        "plaque": "Seed trays, panels, the weather mast and the drone pad.",
        "rooms": {
            "shed": ("Tool shed", 1, 0), "garden": ("Garden trays", 2, 0), "loft": ("Pigeon loft", 3, 0),
            "hatch": ("Roof hatch", 1, 1), "walk": ("Walkway", 2, 1), "solar": ("Panel rows", 3, 1), "mast": ("Weather mast", 4, 1),
            "butt": ("Water butt", 1, 2), "pad": ("Drone pad", 2, 2), "sky": ("Open sky", 3, 2),
        },
        "doors": (("hatch", "walk"), ("walk", "garden"), ("walk", "solar"), ("hatch", "shed"), ("shed", "garden"), ("solar", "loft"),
                  ("solar", "mast"), ("walk", "pad"), ("pad", "sky"), ("hatch", "butt"), ("sky", "mast")),
        "cameras": (
            ("Hatch", ("hatch",), ()), ("Walkway", ("walk",), ()), ("Garden", ("garden",), ()), ("Panel corner", ("solar",), ()),
            ("Shed window", (), ("sheddoor",)), ("Loft wire", ("loft",), ()), ("Mast", ("mast",), ()), ("Pad and butt", ("pad", "butt"), ()),
        ),
        "objects": {
            "skylight": ("walk", "skylight", "shut", "open", "hands"),
            "packets": ("garden", "seed packets", "in their tin", "scattered", "light"),
            "shedkey": ("hatch", "shed key", "on its nail", "gone from the nail", "hands"),
            "sheddoor": ("shed", "shed door", "locked", "unlocked", "key"),
            "padcover": ("pad", "pad cover", "clipped down", "pulled back", "hands"),
            "raincup": ("mast", "rain cup", "upright", "tipped", "any"),
            "bucket": ("butt", "gutter bucket", "under the spout", "by the wall", "hands"),
            "tap": ("butt", "butt tap", "closed", "left running", "hands"),
            "flap": ("solar", "panel cover", "tied", "flapping", "light"),
            "loftdoor": ("loft", "loft door", "shut", "open", "hands"),
        },
        "bans": {"quill": ("shed", "garden", "hatch", "loft"), "dot": ("shed", "hatch", "walk", "pad", "butt"), "soot": ("sky",),
                 "lennart": ("sky",), "sunniva": ("sky",), "haru": ("sky",)},
    },
}

AREA_ORDER = ("lobby", "dock", "lift", "stack", "plant", "roof")


def neighbours(area_id):
    out = {room: [] for room in AREAS[area_id]["rooms"]}
    for a, b in AREAS[area_id]["doors"]:
        out[a].append(b)
        out[b].append(a)
    return out
