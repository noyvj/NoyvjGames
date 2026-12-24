"""Memory Archivist: the five banks, in order. Each bank's eight memories are in memories_N.py."""

import memories_1
import memories_2
import memories_3
import memories_4
import memories_5

OPEN_AT = 5          # restoring this many memories of a bank opens the next one

BANKS = (
    {"name": "Kitchen Hours", "intro": "Small things from the galley, in the first months. HALCY is learning what a good morning is.",
     "memories": memories_1.MEMORIES},
    {"name": "Corridors", "intro": "Lamps, hatches, boots and pipes: the station learning the four people who live in it.",
     "memories": memories_2.MEMORIES},
    {"name": "The Garden Deck", "intro": "Noor's plants, a tin of soil from home and one very slow pear.",
     "memories": memories_3.MEMORIES},
    {"name": "Night Shift", "intro": "The long dark, the radio, and a night HALCY has been trying not to find.",
     "memories": memories_4.MEMORIES},
    {"name": "The Last Winter", "intro": "A ship is coming. This is how the station ended, and how it did not.",
     "memories": memories_5.MEMORIES},
)

BY_ID = {m["id"]: m for bank in BANKS for m in bank["memories"]}
ORDER = [m["id"] for bank in BANKS for m in bank["memories"]]
BANK_OF = {m["id"]: i for i, bank in enumerate(BANKS) for m in bank["memories"]}
TOTAL = len(ORDER)
TOTAL_SCRAPS = sum(len(m["scraps"]) for m in BY_ID.values())
