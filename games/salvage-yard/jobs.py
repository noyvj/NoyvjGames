"""Salvage Yard -- the thirty hand-made jobs, in five crates of six. Everyone and everything here is invented.

A job is (id, kind, title, owner, part ids, "straight after" pairs, number of strays). The owner logs are in logs.py."""

CRATES = (
    {"id": 1, "title": "Small Things", "blurb": "Gentle mends to learn the bench."},
    {"id": 2, "title": "Night Shift", "blurb": "Six parts apiece, a few more strays."},
    {"id": 3, "title": "Long Haul", "blurb": "Some parts must follow straight after another."},
    {"id": 4, "title": "Deep Drawer", "blurb": "Bigger machines from the back of the yard."},
    {"id": 5, "title": "The Last Crate", "blurb": "Whole machines, two quick-setting joints each."},
)


def _job(jid, kind, title, owner, parts, strays, follow=""):
    pairs = tuple(tuple(pair.split(">")) for pair in follow.split())
    return {"id": jid, "crate": int(jid[1]), "kind": kind, "title": title, "owner": owner, "parts": tuple(parts.split()), "next": pairs, "strays": strays}


JOBS = (
    _job("c1-1", "lamp", "Desk lamp", "Odile, night baker", "foot stem collar wire drawer socket", 2),
    _job("c1-2", "robot", "Tea-carrier", "Barnaby, canteen", "frame cell brain treads", 2),
    _job("c1-3", "radio", "Pocket set", "Iver, dock porter", "case board coil cell speaker", 2),
    _job("c1-4", "probe", "Little listener", "Sefa, sky survey", "bus cell brain dish", 2),
    _job("c1-5", "lamp", "Reading lamp", "The library alcove", "foot stem collar drawer wire", 2),
    _job("c1-6", "robot", "Sweeper", "Deck crew C", "frame brain neck head treads", 2),

    _job("c2-1", "radio", "Kitchen wireless", "Ama, galley", "case board valve speaker grille handle", 3),
    _job("c2-2", "probe", "Dust counter", "Sefa, sky survey", "bus cell brain boom sniffer tank", 3),
    _job("c2-3", "lamp", "Cabin lantern", "Passenger, berth 9", "foot stem collar drawer wire socket", 3),
    _job("c2-4", "robot", "Seed tender", "Mirelle, hydroponics", "frame cell brain armL grip treads", 3),
    _job("c2-5", "radio", "Tower receiver", "Traffic watch", "case board coil dial needle aerial", 3),
    _job("c2-6", "probe", "Hull hopper", "Outer maintenance", "bus brain dish feed wingL wingR", 3),

    _job("c3-1", "robot", "Story reader", "Twins, deck four", "frame brain neck head eye mast cell", 3, "neck>head"),
    _job("c3-2", "lamp", "Watch lamp", "Night watch desk", "foot stem drawer wire collar socket bulb", 3, "socket>bulb"),
    _job("c3-3", "radio", "Signal box", "Old relay room", "case board cap cell bar knob speaker", 3, "bar>knob"),
    _job("c3-4", "probe", "Comet chaser", "Survey club", "bus cell brain hatch tracker tank nozzle", 3, "tank>nozzle"),
    _job("c3-5", "robot", "Pipe crawler", "Water works", "frame cell brain armL armR grip treads", 3, "armL>armR"),
    _job("c3-6", "lamp", "Chapel lamp", "Quiet room", "foot stem drawer pull wire collar reflector", 3, "drawer>pull"),

    _job("c4-1", "radio", "Porch radio", "Gwen, retired pilot", "case board coil valve dial speaker grille aerial", 4, "speaker>grille"),
    _job("c4-2", "probe", "Cold-side scout", "Sefa, sky survey", "bus cell brain tank nozzle wingL wingR dish feed", 4, "wingL>wingR"),
    _job("c4-3", "robot", "Clinic helper", "Ward two", "frame cell brain neck head eye plate heart", 4, "plate>heart"),
    _job("c4-4", "lamp", "Map table lamp", "Chart room", "foot stem drawer wire collar socket bulb glass shade", 4, "glass>shade"),
    _job("c4-5", "radio", "Festival set", "Harvest committee", "case board cap cell bar knob speaker grille handle", 4, "speaker>grille"),
    _job("c4-6", "probe", "Lantern buoy", "Approach lane", "bus cell brain hatch boom sniffer dish tracker", 4, "boom>sniffer"),

    _job("c5-1", "robot", "Old foreman", "The yard itself", "frame cell brain treads armL armR neck head eye mast", 5, "armL>armR head>eye"),
    _job("c5-2", "radio", "Long-wave set", "Lighthouse moon", "case board coil valve cap cell dial needle bar knob", 5, "dial>needle bar>knob"),
    _job("c5-3", "probe", "Wanderer", "Came home on its own", "bus cell brain tank nozzle wingL wingR hatch dish feed tracker", 5, "tank>nozzle dish>feed"),
    _job("c5-4", "lamp", "Captain's lamp", "Bridge, retired", "foot stem drawer pull wire collar socket bulb glass shade finial", 5, "drawer>pull glass>shade"),
    _job("c5-5", "robot", "Gardener", "Mirelle, hydroponics", "frame cell brain armL armR grip neck head eye plate heart", 5, "armL>armR plate>heart"),
    _job("c5-6", "radio", "First voice", "Founders' wall", "case board coil valve dial needle speaker grille aerial handle cell", 5, "speaker>grille dial>needle"),
)
BY_ID = {job["id"]: job for job in JOBS}
TOTAL = len(JOBS)
