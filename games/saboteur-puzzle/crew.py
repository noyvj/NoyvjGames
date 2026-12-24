"""Saboteur Puzzle -- the Pallas: its 24 crew, its rooms and the ways it can be sabotaged. All invented."""

# (id, name, job, height in cm, two short lines for the crew file)
_ROWS = (
    ("orsa", "Orsa", "pilot", 181, "Flies well and apologises to doors.", "Keeps a tin of buttons nobody has asked about."),
    ("rhee", "Rhee", "cook", 164, "Seasons by memory and is usually right.", "Has not slept a full night since the second galley fire."),
    ("bo", "Bo", "rigger", 193, "Ties knots that nobody else can undo.", "Would rather carry a crate than a conversation."),
    ("idris", "Idris", "medic", 176, "Very calm about everything except paperwork.", "Writes letters and never sends them."),
    ("juno", "Juno", "engineer's mate", 158, "Fixes things that are not broken yet.", "Owes three people a favour and remembers all three."),
    ("kasimir", "Kasimir", "purser", 187, "Counts the spoons twice.", "Sends most of their pay home and says nothing of it."),
    ("lio", "Lio", "cargo hand", 170, "Hums through every shift.", "Afraid of the dark, carries two torches."),
    ("mabs", "Mabs", "signaller", 162, "Hears a bad relay before it fails.", "Keeps a list of everyone's birthdays."),
    ("nell", "Nell", "botanist", 167, "Talks to the beans.", "Has been meaning to ask for leave for a year."),
    ("otto", "Otto", "steward", 190, "Makes beds with alarming corners.", "Snores, and denies it with dignity."),
    ("pim", "Pim", "apprentice", 155, "Asks good questions at bad moments.", "Has failed the hatch exam twice and will pass it."),
    ("quill", "Quill", "archivist", 173, "Files everything, including apologies.", "Is certain the ship's clock runs fast."),
    ("sefa", "Sefa", "electrician", 179, "Labels every wire in neat capitals.", "Plays one card game, badly, with great hope."),
    ("tamsin", "Tamsin", "loadmaster", 185, "Can tell a crate's weight by looking.", "Has a brother who still has not written back."),
    ("ulla", "Ulla", "hull tech", 172, "Enjoys long walks outside the hull.", "Keeps a spare glove for no clear reason."),
    ("vesper", "Vesper", "navigator", 183, "Right about the course, wrong about mealtimes.", "Draws the stars on napkins."),
    ("yarrow", "Yarrow", "chemist", 166, "Smells faintly of solvent.", "Wants to be trusted with the good cupboard."),
    ("zeb", "Zeb", "mechanic", 196, "Bangs things until they agree.", "Cried over a broken kettle and will not discuss it."),
    ("dov", "Dov", "safety officer", 174, "Reads the warning labels aloud.", "Has never once been first to the muster point."),
    ("hale", "Hale", "deckhand", 188, "Whistles to announce themself.", "Saving for a very small house."),
    ("fenna", "Fenna", "surveyor", 160, "Measures twice, then once more for company.", "Misses weather."),
    ("cato", "Cato", "clerk", 169, "Keeps the rota and resents it.", "Practises speeches nobody will hear."),
    ("amrit", "Amrit", "welder", 178, "Leaves a tidy seam and an untidy bunk.", "Is teaching themself the flute through a mask."),
    ("greta", "Greta", "second mate", 151, "Gives orders as if asking a favour.", "Has a plan for retirement and four spare plans."),
)
CREW = {r[0]: {"id": r[0], "name": r[1], "job": r[2], "height": r[3], "lines": (r[4], r[5])} for r in _ROWS}
CREW_IDS = tuple(r[0] for r in _ROWS)

# room id -> name
ROOMS = {"bridge": "Bridge", "galley": "Galley", "engine": "Engine Bay", "cargo": "Cargo Hold",
         "airlock": "Airlock", "med": "Med Nook", "bunks": "Bunks"}
ROOM_IDS = tuple(ROOMS)

# failure id -> (room, what happened, the verb phrase after "Whoever", short label)
FAILURES = {
    "airlock": ("airlock", "The inner airlock door stuck halfway.", "jammed the airlock", "stuck airlock"),
    "alarm": ("galley", "The galley alarm was quietly muted.", "muted the alarm", "muted alarm"),
    "log": ("bridge", "A page of the bridge log was rewritten.", "edited the log", "edited log"),
    "fridge": ("med", "The med fridge was switched off.", "switched off the fridge", "warm fridge"),
    "valve": ("engine", "A coolant valve was left loose.", "loosened the valve", "loose valve"),
    "crane": ("cargo", "The cargo crane was locked in place.", "locked the crane", "locked crane"),
}
SHIFT_NAMES = {1: ("that shift",), 2: ("early", "late"), 3: ("early", "middle", "late")}
