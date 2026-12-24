"""Binary Bakery -- chapter 3, A Full Byte (0 to 255): seven slips."""

from slips import exact

TITLE = "A Full Byte"
BLURB = "Eight trays, up to 128 buns. Eight switches make a byte: anything from nothing to 255."

SLIPS = [
    exact(8, 64, "baker", "64 plain rolls, so I can start the morning dough slowly.", "I will not check your sums. They were right anyway."),
    exact(8, 100, "vet", "100 buns for the farm. The whole lambing shed is awake.", "The farmer says the foal can have none. More for the farmer."),
    exact(8, 128, "painter", "128 rolls. A street's worth, for the unveiling.", "The sign is still wet. So is my sleeve."),
    exact(8, 170, "gardener", "170 seed buns for the allotment fair, packed flat.", "I left you a jar of plum jam by the till."),
    exact(8, 200, "student", "200 buns for the exam-week study hall.", "Half of us passed already, on sugar alone."),
    exact(8, 231, "cleaner", "231 rolls. Every office on the street, one each.", "Every desk will smell of you in the morning."),
    exact(8, 255, "fisher", "255 buns for the whole fleet. Every tray there is.", "All eight switches on. The water looked warmer."),
]
