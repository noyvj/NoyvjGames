"""The work split (F-8): an opt-in way to divide the farm team's time between the cattle, the flock and the plant-based
line once poultry is unlocked. More time on a segment means more output from it (and, for animals, more methane with
it); less time means less. The split starts even and an even split changes nothing, and so does a farm that never turns it
on. The care level is shown for comparison only; the welfare score is not affected.
Numbers only, no page code: the model reads the factors, herd_modes draws the box.
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import math

from herd_rules import HERD_INCOME_PER_UNIT, PLANT_BASED_EMISSIONS_MULTIPLIER

SEGMENTS = ("cattle", "poultry", "plant")
SEGMENT_LABELS = {"cattle": "Beef and dairy", "poultry": "Poultry", "plant": "Plant-based"}
MIX_EVEN = [34, 33, 33]  # the split a farm starts with
MIX_STEP = 5  # points moved by one button press
MIX_MIN_SHARE = 10  # no segment is ever left with less
MIX_OUTPUT_SWING = 0.15  # output multiplier is 1 + this x (sqrt(share / starting share) - 1)
MIX_CARE_POINTS = 10.0  # the care level shown per segment moves by this x the same curve


def curve(share, even):
    """0 at the starting share, positive above it with diminishing returns, negative below."""
    return math.sqrt(max(0.0, share) / even) - 1.0


def output_factor(share, even):
    return 1.0 + MIX_OUTPUT_SWING * curve(share, even)


def clean_mix(raw):
    """A usable [cattle, poultry, plant] split (whole numbers, none under the minimum, adding to 100), or None."""
    if not isinstance(raw, (list, tuple)) or len(raw) != 3:
        return None
    if any(isinstance(v, bool) or not isinstance(v, int) or v < MIX_MIN_SHARE for v in raw) or sum(raw) != 100:
        return None
    return list(raw)


def shift(mix, segment, direction):
    """Moves MIX_STEP points to (+1) or from (-1) a segment, taking them from the biggest other segment or giving them
    to the smallest. Returns the new split, or None when the move is not possible."""
    if clean_mix(mix) is None or segment not in SEGMENTS or direction not in (1, -1):
        return None
    new = list(mix)
    here = SEGMENTS.index(segment)
    others = [i for i in range(3) if i != here]
    if direction == 1:
        donor = max(others, key=lambda i: (new[i], -i))
        step = min(MIX_STEP, new[donor] - MIX_MIN_SHARE)
        new[donor] -= step
        new[here] += step
    else:
        taker = min(others, key=lambda i: (new[i], i))
        step = min(MIX_STEP, new[here] - MIX_MIN_SHARE)
        new[here] -= step
        new[taker] += step
    return new if step > 0 else None


def factors(farm):
    """(cattle, poultry, plant) output multipliers; all exactly 1 while the split is off."""
    if not farm.mix:
        return 1.0, 1.0, 1.0
    return tuple(output_factor(share, even) for share, even in zip(farm.mix, MIX_EVEN))


def herd_methane_factor(farm):
    """The split's effect on the herd's methane: the cattle and plant factors, weighted by how much each emits."""
    if not farm.mix:
        return 1.0
    cattle, _poultry, plant = factors(farm)
    pivot = farm.plant_based_fraction()
    dirty = 1.0 - pivot
    clean = pivot * PLANT_BASED_EMISSIONS_MULTIPLIER
    return (dirty * cattle + clean * plant) / (dirty + clean)


def care_level(base_welfare, share, even, top):
    return max(0.0, min(top, base_welfare + MIX_CARE_POINTS * curve(share, even)))


def segment_rows(farm, welfare_max):
    """What each segment earns and emits in one round (before the farm-wide income multipliers) and its care level."""
    cattle, poultry, plant = factors(farm)
    pivot = farm.plant_based_fraction()
    herd = farm.herd_size
    herd_ratio = farm._efficiency_coupling_ratio()
    mix = farm.mix or MIX_EVEN
    from_herd = herd * HERD_INCOME_PER_UNIT
    rows = [
        {"income": from_herd * (1 - pivot) * cattle, "methane": herd * herd_ratio * (1 - pivot) * cattle},
        {"income": farm.poultry_net_income() * poultry, "methane": farm.poultry_size * farm.poultry_coupling_ratio() * poultry},
        {
            "income": from_herd * pivot * farm.plant_income_multiplier() * plant,
            "methane": herd * herd_ratio * pivot * PLANT_BASED_EMISSIONS_MULTIPLIER * plant,
        },
    ]
    for segment, share, even, row in zip(SEGMENTS, mix, MIX_EVEN, rows):
        row.update(segment=segment, label=SEGMENT_LABELS[segment], share=share, care=care_level(farm.welfare(), share, even, welfare_max))
    return rows
