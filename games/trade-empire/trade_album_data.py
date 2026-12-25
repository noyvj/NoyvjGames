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
