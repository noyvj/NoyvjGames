"""Sonar Archive -- the 36 things in the Field Catalogue: 24 creatures and 12 wrecks, all invented. Each has its own outline (its sonar
signature), a field note and, for the wrecks, one line recovered from the hull. Nothing here hurts anyone."""

ZONES = (
    {"id": 1, "name": "The Shelf", "size": 6, "blurb": "Grey water over sand. Sounders only."},
    {"id": 2, "name": "Kelp Dark", "size": 6, "blurb": "The light gives out under the weed. Sounders only."},
    {"id": 3, "name": "Twilight Slope", "size": 7, "blurb": "Line sweeps join the sounders."},
    {"id": 4, "name": "Midnight Water", "size": 7, "blurb": "No daylight at all. Sounders and line sweeps."},
    {"id": 5, "name": "Abyssal Plain", "size": 8, "blurb": "Listening dishes join in."},
    {"id": 6, "name": "The Trench", "size": 8, "blurb": "Four contacts on a chart, and very long silences."},
)

# (id, zone, "creature"|"wreck", name, outline, field note, wreck log or "")
_ROWS = (
    ("silt_thumb", 1, "creature", "Silt Thumb", "two", "Lies half buried and lifts its two knuckles when a ping passes over.", ""),
    ("glass_ribbon", 1, "creature", "Glass Ribbon", "three", "So clear that only its stomach shows. It never seems to eat.", ""),
    ("elbow_crab", 1, "creature", "Elbow Crab", "bend", "Walks in right angles. Turns its back to the ship, politely.", ""),
    ("bell_mouth", 1, "creature", "Bell Mouth", "block", "A square of soft lips on the sand. It hums the ping back a little flat.", ""),
    ("skiff_amity", 1, "wreck", "Skiff Amity", "tee", "A rowing skiff with its oars still shipped.",
     "Amity: Out to check the pots. Back before supper."),
    ("lark_tender", 1, "wreck", "Buoy Tender Lark", "bar4", "A narrow work boat, upright on the bottom as if moored.",
     "Lark: Lamp on buoy four is out again. Going alone."),
    ("kelp_widow", 2, "creature", "Kelp Widow", "skew", "Stands among the stems and sways against the current.", ""),
    ("lantern_hook", 2, "creature", "Lantern Hook", "ell", "Holds one dim light out on a stalk and waits. Nothing comes.", ""),
    ("pocket_ray", 2, "creature", "Pocket Ray", "p5", "A thick little ray that folds its wings over something it keeps.", ""),
    ("long_pilgrim", 2, "creature", "Long Pilgrim", "l5", "Crawls the same furrow every night, always the same way.", ""),
    ("cutter_grace", 2, "wreck", "Cutter Grace Note", "y5", "A sailing cutter with the mast laid neatly beside it.",
     "Grace Note: Fog. We can hear a bell but there is no bell on the chart."),
    ("barge_nine", 2, "wreck", "Coal Barge Nine", "n5", "Broke in two and settled a step apart.",
     "Barge Nine: Tow line cast off. Not by us."),
    ("antler_star", 3, "creature", "Antler Star", "t5", "Three short arms and one long one, each tipped with an eye spot.", ""),
    ("cradle_eel", 3, "creature", "Cradle Eel", "u5", "Curls into a cup and holds still for hours, as if rocking nothing.", ""),
    ("corner_saint", 3, "creature", "Corner Saint", "v5", "Always found tucked into a right-angled ledge.", ""),
    ("thimble_host", 3, "creature", "Thimble Host", "f5", "A crowd of small mouths sharing one foot.", ""),
    ("switchback", 3, "wreck", "Survey Sub Switchback", "z5", "A one-seat survey sub. The hatch is closed and latched from outside.",
     "Switchback: Depth holds. Someone is tapping the hull in fives."),
    ("mail_boat", 3, "wreck", "Mail Packet Tern", "i5", "Long, thin and still carrying sealed sacks.",
     "Tern: Thirty letters aboard. One has no sender and is addressed to the ship."),
    ("stair_mother", 4, "creature", "Stair Mother", "w5", "Climbs the slope one step a day and lays nothing that we can find.", ""),
    ("cross_medusa", 4, "creature", "Cross Medusa", "x5", "Four equal bells around a fifth. Turns slowly, never drifts.", ""),
    ("slab_sleeper", 4, "creature", "Slab Sleeper", "rect6", "Flat, grey and very large. Breathes once in eleven minutes.", ""),
    ("heap_shepherd", 4, "creature", "Heap Shepherd", "stairs6", "Gathers shells into its own shape and then lies beside them.", ""),
    ("dredger_maud", 4, "wreck", "Dredger Maud", "p6", "A dredger with its bucket still down in the mud.",
     "Maud: The bucket brought up a child's shoe, then another, both new."),
    ("trawler_moll", 4, "wreck", "Trawler Moll Dunn", "fish6", "Nets spread all round it, mended and empty.",
     "Moll Dunn: Heavy haul. Winch cannot lift it. Cutting nothing loose."),
    ("tall_listener", 5, "creature", "Tall Listener", "t6", "A broad crest on a thin neck. It turns to face the sonar.", ""),
    ("hand_of_night", 5, "creature", "Night Hand", "cross6", "Five blunt fingers and a wrist. It does not reach.", ""),
    ("open_jaw", 5, "creature", "Quiet Gape", "c6", "A mouth held open to the falling snow. Very gentle, very patient.", ""),
    ("twin_horn", 5, "creature", "Twin Horn", "u6", "Two pale horns rise from the mud. The rest is under it.", ""),
    ("tug_orla", 5, "wreck", "Tug Orla Vane", "h6", "A tug with both stacks standing and one porthole still lit.",
     "Orla Vane: Answering a distress call. The voice gives our own call sign."),
    ("liner_boat", 5, "wreck", "Lifeboat Seven", "long6", "A long lifeboat, covers laced tight.",
     "Lifeboat Seven: All counted. Counted again. One more than all."),
    ("yoke_angler", 6, "creature", "Yoke Angler", "y6", "Carries two lamps on a bar across its head, like a water bearer.", ""),
    ("vast_crook", 6, "creature", "Vast Crook", "v6", "A bent spine longer than the ship's boat. Sleeps along the wall.", ""),
    ("zig_wyrm", 6, "creature", "Zigzag Wyrm", "z6", "Lies in a sharp zigzag and keeps it, even when it moves.", ""),
    ("step_maw", 6, "creature", "Terrace Maw", "w6", "Three shelves of soft teeth. Tastes the water and lets it go.", ""),
    ("station_bell", 6, "wreck", "Diving Station Ember", "s6", "A small habitat slid off its legs. The air lock reads dry inside.",
     "Ember: Supplies fine. The window is fine. We stopped looking out of it."),
    ("ghost_ferry", 6, "wreck", "Night Ferry Caraway", "dumb6", "A flat ferry with its ramp down, as though expecting cars.",
     "Caraway: Waiting at the slip. The passenger is always one more crossing late."),
)

SPECIES = tuple({"id": i, "zone": z, "kind": k, "name": n, "shape": s, "note": note, "log": log} for i, z, k, n, s, note, log in _ROWS)
BY_ID = {s["id"]: s for s in SPECIES}
IDS = tuple(BY_ID)
TOTAL = len(SPECIES)
CREATURES = sum(1 for s in SPECIES if s["kind"] == "creature")
WRECKS = TOTAL - CREATURES
