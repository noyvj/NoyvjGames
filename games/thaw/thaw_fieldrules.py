"""R4-PT: fixed tables and pure rules for the More to do extras (drone wiring, field missions, the station log). No
browser calls and no state."""

# R4-PT-1: the drone fleet. Each upgrade is a wiring puzzle: rotate the tiles until power runs from the left edge of
# the top row to the right edge of the bottom row. Level 1 is 3x3, level 2 is 4x3, level 3 is 4x4.
DRONE_MAX = 6
DRONE_LEVELS = 3
NAME_MAX = 16
BOARDS = {1: (3, 3), 2: (4, 3), 3: (4, 4)}
# A tile's open sides as (up, right, down, left) bits, before rotation.
_SHAPES = {"straight": 0b1010, "bend": 0b0011, "tee": 0b0111}
_UP, _RIGHT, _DOWN, _LEFT = 0, 1, 2, 3


def _mix(seed):
    return (seed * 2654435761 + 12345) % 4294967296


def tile_sides(kind, rotation):
    """The set of open sides of a tile turned `rotation` quarter turns."""
    bits = _SHAPES[kind]
    return {(side + rotation) % 4 for side in range(4) if bits & (1 << side)}


def wiring_board(seed, width, height):
    """(kinds, start rotations): a path is laid from the top left to the bottom right, spare tiles fill the rest and
    every tile is turned at random, so the board can always be solved and never starts solved."""
    seed = _mix(seed + 3)
    path, x, y = [(0, 0)], 0, 0
    while (x, y) != (width - 1, height - 1):
        seed = _mix(seed)
        if x < width - 1 and (y == height - 1 or (seed >> 16) % 2):
            x += 1
        else:
            y += 1
        path.append((x, y))
    kinds = []
    for index in range(width * height):
        seed = _mix(seed)
        kinds.append(("straight", "bend", "tee")[(seed >> 14) % 3])
    for step, (cx, cy) in enumerate(path):
        came = _LEFT if step == 0 else (_LEFT if path[step - 1][0] < cx else _UP)
        goes = _RIGHT if step == len(path) - 1 else (_RIGHT if path[step + 1][0] > cx else _DOWN)
        kinds[cy * width + cx] = "straight" if (came - goes) % 4 == 2 else "bend"
    start, extra = [], 0
    while True:
        rotations = []
        for index in range(width * height):
            seed = _mix(seed + extra)
            rotations.append((seed >> 12) % 4)
        if not wired(kinds, rotations, width, height):
            return kinds, rotations
        extra += 1


def lit_tiles(kinds, rotations, width, height):
    """The tiles power reaches from the left edge of the top left tile."""
    lit, todo = set(), []
    if _LEFT in tile_sides(kinds[0], rotations[0]):
        lit.add(0)
        todo.append(0)
    while todo:
        index = todo.pop()
        x, y = index % width, index // width
        for side in tile_sides(kinds[index], rotations[index]):
            nx, ny = x + (0, 1, 0, -1)[side], y + (-1, 0, 1, 0)[side]
            if not (0 <= nx < width and 0 <= ny < height):
                continue
            other = ny * width + nx
            if other not in lit and (side + 2) % 4 in tile_sides(kinds[other], rotations[other]):
                lit.add(other)
                todo.append(other)
    return lit


def wired(kinds, rotations, width, height):
    last = width * height - 1
    return last in lit_tiles(kinds, rotations, width, height) and _RIGHT in tile_sides(kinds[last], rotations[last])


def _whole(value, top=10**7):
    return isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= top


# R4-PT-2: field team missions. Send two people with two pieces of kit. Every job needs one person with the right
# skill and one of its two items on the sled. Nothing is timed; a team that falls short simply comes back and retries.
TEAM = {
    "ana": ("Ana", ("ground", "talk")), "bo": ("Bo", ("build", "power")), "cyl": ("Cyl", ("health", "ground")),
    "dag": ("Dag", ("power", "talk")), "esi": ("Esi", ("build", "health")),
}
KIT = {"probe": "Ground probe", "planks": "Planks and jacks", "generator": "Spare generator",
       "medbag": "Medical bag", "radio": "Long-range radio", "pumps": "Drain pumps"}
SKILLS = {"ground": "ground science", "talk": "talking people through", "build": "building", "power": "power",
          "health": "care"}
PICKS = 2
MISSIONS = (
    ("Sinking schoolhouse", "A village school is leaning on thawing ground.", (
        ("Find how deep the thaw goes", "ground", ("probe", "pumps")),
        ("Shore up the floor", "build", ("planks", "generator")),
        ("Calm the parents", "talk", ("radio", "planks")))),
    ("Dark station", "A research station has lost its heating.", (
        ("Get the heating back", "power", ("generator", "radio")),
        ("Check the crew for cold", "health", ("medbag", "planks")),
        ("Tell the mainland they are safe", "talk", ("radio", "pumps")))),
    ("Broken boardwalk", "The only path to the health post has slumped.", (
        ("Survey the ground", "ground", ("probe", "radio")),
        ("Lay a new walkway", "build", ("planks", "pumps")),
        ("Reach the waiting patient", "health", ("medbag", "planks")))),
    ("Flooded cellar store", "Meltwater is filling a village food store.", (
        ("Pump it out", "power", ("pumps", "generator")),
        ("Stop the walls bowing", "build", ("planks", "probe")),
        ("Find where the water comes from", "ground", ("probe", "pumps")))),
    ("Silent sensor line", "The borehole sensors stopped reporting.", (
        ("Restore power to the mast", "power", ("generator", "planks")),
        ("Re-seat the probes", "ground", ("probe", "medbag")),
        ("Report the readings", "talk", ("radio", "generator")))),
    ("Road to the clinic", "The clinic road has a new hollow under it.", (
        ("Map the hollow", "ground", ("probe", "radio")),
        ("Bridge it", "build", ("planks", "generator")),
        ("Carry a neighbour across", "health", ("medbag", "planks")))),
    ("Cracked water tank", "The village water tank has split.", (
        ("Drain it safely", "power", ("pumps", "generator")),
        ("Patch the frame", "build", ("planks", "medbag")),
        ("Explain the boil notice", "talk", ("radio", "generator")))),
    ("Winter camp", "Researchers are stuck at a camp on soft ground.", (
        ("Choose firm ground", "ground", ("probe", "planks")),
        ("Look after a sprained ankle", "health", ("medbag", "generator")),
        ("Keep the radio alive", "power", ("generator", "radio")))),
)


def mission_problems(index, people, items):
    """What is still not covered by this team ([] when the mission is done)."""
    jobs = MISSIONS[index][2]
    missing = []
    for text, skill, options in jobs:
        lacks = []
        if not any(skill in TEAM[p][1] for p in people):
            lacks.append("someone for " + SKILLS[skill])
        if not set(options) & set(items):
            lacks.append(" or ".join(KIT[o].lower() for o in options))
        if lacks:
            missing.append(f"{text}: needs {' and '.join(lacks)}.")
    return missing


# R4-PT-3: the station's log, kept by Orla, the program that runs it. She is slowly failing, gently, and remembers one
# mistake. An entry opens when a run reaches its round; an opened entry stays.
LOG_ENTRIES = (
    (1, "Station log, Orla. Good morning. The kettle is on. I cannot drink it; I like that someone can."),
    (2, "I checked the boreholes. Twice. I will say why later."),
    (3, "The night was clear. I counted the stars over the mast and lost my place at two hundred. I started again."),
    (4, "You left the heater on for the sensors. Thank you. They do not say thank you, so I am saying it."),
    (5, "A small fault in my clock. I have been saying 'yesterday' about several different days."),
    (6, "Here is the why. Once I reported the north pit stable. It was not. The ground moved a week later."),
    (7, "Nobody was hurt. I would like that to be the first thing anyone reads about it, so I wrote it again."),
    (8, "Today a memory block would not open. I think it held the names of the first crew. I remember their boots."),
    (10, "The methane readings climb like someone on stairs, one step, then one step. I report every step now."),
    (12, "I have started leaving notes to myself. 'Trust the second reading.' 'You are allowed to be unsure.'"),
    (14, "If I stop mid-sentence, please do not worry. Restart me and I will finish the"),
    (16, "sentence. There. It was: the north pit taught me to say 'I do not know yet'. It is the best thing I have."),
    (20, "Fewer of my parts answer. The ones that do are glad you are still here."),
    (24, "I do not need to be whole to keep watch. I only need to say what I see, honestly, while I can."),
)


def log_entries(furthest):
    return [{"round": r, "text": t} for r, t in LOG_ENTRIES if r <= furthest]


def orla_comment(run):
    """One quiet line about the run on screen. `run` has: round, melting, protect, output, saved (degrees)."""
    if run["melting"] and not run["protect"]:
        return "The ground has started to go and nothing is holding it yet. It is not too late to hold some."
    if run["melting"]:
        return ("It is melting, and you are slowing it. Slower is not nothing. I have the figures: "
                f"{run['saved']:.1f} degrees kept off.")
    if run["protect"] >= run["output"] and run["protect"]:
        return "You are looking after the ground before it asks. I wish I had done that with the north pit."
    if run["output"] > run["protect"]:
        return "The work is paying well. I will keep an eye on the peat while you do it."
    if run["round"] <= 1:
        return "A quiet start. Take your time. I have plenty of it, some of it duplicated."
    return "Nothing bought yet. That is allowed. I am listening to the boreholes for you."


# R4-PT-4: the Ice Core Archive. The thirty datasets are in data/ice_cores.json (NOAA NCEI, read on the date in the
# file); reaching round 2 opens the first core, round 3 the second, and so on.
def cores_open(furthest, total):
    return min(total, max(0, furthest - 1))


def core_fact(core):
    """One sentence built only from the snapshot's own fields."""
    newest = core["dataset_newest_year_bp"]
    end = f"{newest:,} years before 1950" if newest >= 0 else f"{-newest:,} years after 1950"
    return (f"The dataset '{core['study_name']}' reaches from {core['dataset_oldest_year_bp']:,} years before 1950 "
            f"to {end}.")


# R4-PT-5: the long winter watch: a copy of the three regions keeps buying what you last bought, one round at a time.
WINTER_MAX = 60
QUIET_LINES = (
    "The wind picks at the mast. Nothing to report.", "A raven checks the drone hangar.", "The kettle boils. No change below.",
    "Snow settles on the sensor boxes.", "The boreholes read the same as before.", "Orla hums a test tone to herself.",
)


def clean_store(data):
    """The browser record behind the extras, with anything unexpected replaced by its empty form."""
    data = data if isinstance(data, dict) else {}
    drones = [
        {"name": d["name"][:NAME_MAX], "level": d["level"]}
        for d in (data.get("drones") if isinstance(data.get("drones"), list) else [])[:DRONE_MAX]
        if isinstance(d, dict) and isinstance(d.get("name"), str) and _whole(d.get("level"), DRONE_LEVELS)
    ]
    missions = data.get("missions")
    return {
        "drones": drones,
        "winters": data["winters"] if _whole(data.get("winters")) else 0,
        "log_round": data["log_round"] if _whole(data.get("log_round")) else 0,
        "missions": sorted({m for m in missions if _whole(m, len(MISSIONS) - 1)}) if isinstance(missions, list) else [],
    }
