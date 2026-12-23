"""Zero-G Shift -- the 48 bays of the freight hauler Marrow, in six decks of eight. Every deck and every bay is open from
the start, in any order. The rows, par and one stored shortest line live in bays_<deck>.py (found and proved by
tools/build_bays.py and the tests); this file only gathers them in order and names the decks."""

import bays_cargo
import bays_crates
import bays_doors
import bays_hatches
import bays_hold
import bays_posts
import rules

DECK_DEFS = (
    ("cargo", "Cargo Floor", bays_cargo,
     "Open floor and a single crate. Drift is the whole idea: thrust off a wall and you glide until something stops you.",
     "Thrust and glide. You slide until something stops you. Slide into a loose crate and it keeps going while you stay put. A dock pad catches a crate of its own kind."),
    ("crates", "Crates", bays_crates,
     "Two or three crates, each with its own shape and letter. Every crate has to reach the pad that matches it.",
     "More than one crate now: a circle, a square, a triangle or a diamond, and each needs its own pad. A crate slides over a pad that is not its own, and a docked crate stays put for good, so the order you dock them in matters."),
    ("posts", "Posts and Pads", bays_posts,
     "Pillars stand in the open floor and pads wait in awkward places. Plan which crate docks first.",
     "Posts are one-cell pillars that stop you and the crates like a wall, but they stand in the middle of the floor. A post makes a stopping place where there was none."),
    ("hatches", "Hatches", bays_hatches,
     "Slatted hatches: a crate slides through, you cannot. Push crates across lines you cannot cross yourself.",
     "A hatch is a slatted gate in the floor. A crate slides straight through it, but it stops you. Push a crate across a hatch and you stay on the near side."),
    ("doors", "Bumpers and Doors", bays_doors,
     "Cushioned bumpers stop you dead, and airlock doors stay shut until their pads are full.",
     "A bumper is a spring pad: you stop on it, and crates roll straight over. An airlock door is shut, like a wall, until every pad with its letter holds a docked crate; then it opens for you and the crates."),
    ("hold", "The Long Hold", bays_hold,
     "The big holds at the back of the Marrow: long slides, every part at once and several crates to place.",
     "The Long Hold is the biggest room on the ship, with hatches, bumpers, posts and sometimes a door all together. Slides are long here, so look for where each one ends."),
)

DECK_LIST = []
ALL_BAYS = []
BY_ID = {}
for _index, (_id, _name, _module, _blurb, _new) in enumerate(DECK_DEFS):
    _ids = []
    for _number, _spec in enumerate(_module.BAYS, start=1):
        _bay = rules.Bay(_spec)
        _bay.deck, _bay.number = _index, _number
        ALL_BAYS.append(_bay)
        BY_ID[_bay.id] = _bay
        _ids.append(_bay.id)
    DECK_LIST.append({"id": _id, "name": _name, "blurb": _blurb, "new": _new, "bays": _ids})
ORDER = [b.id for b in ALL_BAYS]
