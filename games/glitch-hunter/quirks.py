"""Glitch Hunter -- the six defects. A room switches flags on; each flag is one deliberately broken version of one rule in rules.py.
The flag names the family (what the Defect Wall shows)."""

FAMILIES = (
    ("same_step", "Same-Step", "Two effects in one move resolve in the wrong order."),
    ("off_by_one", "Off-By-One", "A check lets one more through than it should."),
    ("wrap", "Wrap", "A number rolls past its end and comes back round."),
    ("double_apply", "Double-Apply", "An effect fires twice for one cause."),
    ("stale_copy", "Stale-Copy", "Something keeps its old place for one move too long."),
    ("sticky_slot", "Sticky-Slot", "The carry slot is not cleared when it should be."),
)
FAMILY_IDS = tuple(f[0] for f in FAMILIES)
FAMILY_NAME = {f[0]: f[1] for f in FAMILIES}

# flag -> (family, what it breaks, in plain words for the log)
FLAGS = {
    "samestep_push": ("same_step", "You are moved before the box is checked."),
    "samestep_gate": ("same_step", "The gate is checked before you leave the plate."),
    "samestep_hand": ("same_step", "The door reads your hands one action late."),
    "offby_east": ("off_by_one", "The edge check allows one column too many."),
    "offby_south": ("off_by_one", "The edge check allows one row too many."),
    "offby_toll": ("off_by_one", "The toll gate opens one coin early."),
    "wrap_meter": ("wrap", "The meter rolls from 0 to 255."),
    "wrap_edge": ("wrap", "Your position rolls over at the edge of the map."),
    "double_coin": ("double_apply", "A coin is counted twice."),
    "double_belt": ("double_apply", "A belt carries twice and only checks once."),
    "double_push": ("double_apply", "A push is applied twice and only checked once."),
    "stale_box": ("stale_copy", "A pushed box is remembered where it was."),
    "stale_plate": ("stale_copy", "A plate remembers its weight for one move."),
    "sticky_door": ("sticky_slot", "A door does not take the key out of your hands."),
    "sticky_drop": ("sticky_slot", "Putting a thing down does not empty the slot."),
    "sticky_swap": ("sticky_slot", "A refused swap marks a full slot as empty."),
}


def family_of(flag):
    return FLAGS[flag][0]
