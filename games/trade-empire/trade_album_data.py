"""Invented text and small tables for the colony album (R4-PE-1..3): wishes and gifts. No state, no browser calls."""

# Three wishes per colony. A wish is (kind, number); the kinds are explained in trade_keepsakes.wish_text().
WISHLISTS = {
    "aurum": (("count", 8), ("ships", 3), ("full", 90)),
    "verdant": (("load", 13), ("auto", 1), ("second", 1)),
    "ferrum": (("count", 10), ("load", 13), ("ships", 2)),
    "cryo": (("full", 95), ("count", 8), ("auto", 1)),
    "helion": (("ships", 3), ("second", 1), ("load", 13)),
    "kepler_a": (("count", 10), ("auto", 1), ("full", 90)),
    "kepler_b": (("load", 14), ("ships", 2), ("second", 1)),
    "kepler_c": (("count", 12), ("full", 90), ("ships", 3)),
    "rift_a": (("load", 14), ("auto", 1), ("count", 10)),
    "rift_b": (("ships", 3), ("full", 95), ("second", 1)),
    "rift_c": (("count", 12), ("load", 14), ("auto", 1)),
    "deep_a": (("full", 95), ("ships", 3), ("load", 14)),
    "deep_b": (("auto", 1), ("second", 1), ("count", 12)),
    "deep_c": (("load", 15), ("full", 95), ("ships", 3)),
}

GIFTS = {
    "aurum": "an ore-glass paperweight",
    "verdant": "a pot of terrace seedlings",
    "ferrum": "a hand-hammered hull rivet",
    "cryo": "a sealed jar of ancient ice",
    "helion": "a palm-sized sun panel that still hums",
    "kepler_a": "a nugget with a map scratched into it",
    "kepler_b": "a seed packet labelled for every ship",
    "kepler_c": "a small lamp that runs cold",
    "rift_a": "a crystal that rings when tapped",
    "rift_b": "an empty, very well shielded locket",
    "rift_c": "a scarf spun from the first good batch",
    "deep_a": "a coin too heavy for its size",
    "deep_b": "a bubble of cold in a glass",
    "deep_c": "a kite that weighs almost nothing",
}

# R4-PE-2: thank-you notes, in the order a colony sends them.
THANK_YOU_NOTES = (
    "Thank you. The shuttle arrived and nobody had to ration anything this week.",
    "You came again. We have started keeping a chair for your crews at the long table.",
    "The children drew your shuttle on the airlock wall. It is not very accurate, and we love it.",
    "We have written your company into the colony charter, on the page about friends.",
    "No need to ask next time. Our docks are yours whenever you want them.",
)

# R4-PE-3: one short invented postcard from each colony, sent once it develops.
POSTCARDS = {
    "aurum": "Greetings from Aurum. The wind took the roof off the ore shed again. We nailed it back with a grain sack on top. Wish you were here to hold the other end.",
    "verdant": "Verdant Reach says hello. The top terrace has tomatoes. Somebody has named the new pump Gerald and will not explain why.",
    "ferrum": "From the Forge: it is warm here, as usual. We made a door so large we had to build a wall around it.",
    "cryo": "Cryo Vault, very quiet today. The ice sings when the pumps start. Bring socks if you visit.",
    "helion": "Sunny, as ever, on Helion. We have so much light that the night shift wears hats indoors.",
    "kepler_a": "Kepler Alpha sends a picture of a rock. It is an extremely good rock. You would have to see it.",
    "kepler_b": "Hydroponics report from Beta: the lettuce has escaped into the air ducts and is doing well there.",
    "kepler_c": "Gamma here. The isotope clerk counts everything twice and then counts the counting. All correct.",
    "rift_a": "From the edge of the chart: the stars thin out on one side, and the crystals catch what is left.",
    "rift_b": "All contained at Beta. Very, very contained. We are baking a cake to celebrate how contained it is.",
    "rift_c": "Rift Gamma: the first long spool came out without a single knot. We stood and looked at it for a while.",
    "deep_a": "Nadir Foundry. No sky to speak of, so we painted one on the canteen ceiling. Your crews like it.",
    "deep_b": "Hush Cryostat. Please write softly. The helium is resting.",
    "deep_c": "Tenebra Loom. We wove you something light enough to send by post, and then it floated off the desk.",
}

# R4-PE-5: robot ship minds. (name, quirk, what you learn once you know it well)
SHIP_MINDS = {
    "bodkin": ("Bodkin", "Counts every crate twice, then apologises to the crate.", "It has never once been wrong on the first count."),
    "marigold": ("Marigold", "Plays the same three notes on the hull speaker when docking.", "The three notes are the opening of a song it will not name."),
    "stoat": ("Stoat", "Takes the longest possible way around an empty patch of sky.", "It says the straight line is boring, and arrives on time anyway."),
    "quill": ("Quill", "Writes a short log entry about every single star it passes.", "Most entries say 'still there'. It finds that comforting."),
    "bramble": ("Bramble", "Refuses to leave a dock until someone has said goodbye.", "A recording of a goodbye also works. It knows, and accepts it."),
    "ocho": ("Ocho", "Believes it has eight engines. It has two.", "Nobody has had the heart to tell it, and it flies beautifully."),
    "linnet": ("Linnet", "Names the cargo. All of it. Individually.", "It remembers every name and asks after them."),
    "gudgeon": ("Gudgeon", "Keeps one loose bolt as a pet.", "The bolt's name is Sir. Sir has been to every colony."),
    "tamsin": ("Tamsin", "Hums while the autopilot is meant to be silent.", "The hum drops half a tone when the hold is full."),
    "osprey": ("Osprey", "Rates each docking clamp out of ten, politely.", "Cryo's third clamp is its only ten."),
    "fig": ("Fig", "Asks what grain tastes like, roughly once a week.", "It is building a very careful theory and is nearly there."),
    "ledger": ("Ledger", "Reads the accounts aloud as a bedtime story.", "The ending is always a modest profit, and it loves it."),
    "nutmeg": ("Nutmeg", "Leaves the cabin light on for whoever comes next.", "Nobody ever does. It leaves it on just in case."),
    "vesper": ("Vesper", "Slows down, very slightly, to watch a sunrise.", "It makes the time back before anyone notices."),
}
