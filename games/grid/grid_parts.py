"""R4-PG-20 equippable plant parts (engine, no page code): each of the six power plants has three slots, and nine parts
open at fixed milestones - no drops, no luck, and a part can go on as many plant types as you like. All numbers are this
game's own. Nothing is equipped until you choose it, and parts have no effect where plant works are off."""

from grid_rules import EMISSIONS_FACTOR, FOSSIL_TYPES, GENERATION_TYPES, PLANT_CAPACITY
from grid_state_features import capacity_adjuster, clean_bool, feature_field, note_money, round_end_hook

SLOTS = (("output", "Output"), ("care", "Care"), ("extra", "Extra"))


def _built(state):
    return sum(state.cumulative_built.values())


def _clean_share(state):
    return 1 - state.fossil_share() if state.total_capacity() > 0 else 0.0


# id: (slot, name, effect text, output %, age change a round, funds a unit a round, emissions cut, milestone text, test)
PARTS = {
    "fittings": ("output", "Polished fittings", "+3% output", 0.03, 0.0, 0.0, 0.0,
                 "Build 3 plants in one run.", lambda s: _built(s) >= 3),
    "governor": ("output", "Tuned governor", "+5% output", 0.05, 0.0, 0.0, 0.0,
                 "Reach round 25.", lambda s: s.round_number >= 25),
    "windings": ("output", "Uprated windings", "+8% output, but ages faster", 0.08, 0.25, 0.0, 0.0,
                 "Reach round 10.", lambda s: s.round_number >= 10),
    "grease": ("care", "Grease kit", "ages more slowly", 0.0, -0.2, 0.0, 0.0,
               "Maintain a plant once.", lambda s: s.maintenance_actions_count >= 1),
    "casing": ("care", "Weatherproof casing", "ages more slowly, +1% output", 0.01, -0.3, 0.0, 0.0,
               "Reach round 15.", lambda s: s.round_number >= 15),
    "mast": ("care", "Sensor mast", "ages much more slowly", 0.0, -0.4, 0.0, 0.0,
             "Maintain plants 4 times in one run.", lambda s: s.maintenance_actions_count >= 4),
    "meter": ("extra", "Smart meter", "+0.5 funds a round for each unit standing", 0.0, 0.0, 0.5, 0.0,
              "Make a quarter of your capacity clean.", lambda s: _clean_share(s) >= 0.25),
    "filter": ("extra", "Stack filter", "cuts this plant's emissions by 10% (coal and gas only)", 0.0, 0.0, 0.0, 0.1,
               "Have 5 plants standing.", lambda s: sum(s.plant_counts.values()) >= 5),
    "crew": ("extra", "Night-shift crew", "+1 funds a round for each unit standing, but ages faster", 0.0, 0.2, 1.0, 0.0,
             "Make three quarters of your capacity clean.", lambda s: _clean_share(s) >= 0.75),
}


def part_fits(part_id, plant_type):
    return (part_id in PARTS and plant_type in GENERATION_TYPES
            and (not PARTS[part_id][6] or plant_type in FOSSIL_TYPES))


def _clean_parts(raw):
    if not isinstance(raw, dict):
        return {}
    out = {}
    for plant_type in GENERATION_TYPES:
        chosen = raw.get(plant_type)
        if not isinstance(chosen, dict):
            continue
        kept = {slot: chosen[slot] for slot, _name in SLOTS
                if isinstance(chosen.get(slot), str) and part_fits(chosen[slot], plant_type) and PARTS[chosen[slot]][0] == slot}
        if kept:
            out[plant_type] = kept
    return out


feature_field("parts", dict, _clean_parts)  # {plant type: {slot: part id}}
feature_field("parts_used", lambda: False, clean_bool)  # a round was played with a part working


def equip_part(state, plant_type, slot, part_id):
    """Put a part (or "" for none) into one slot of one plant type. Unlocking is the caller's business."""
    if plant_type not in GENERATION_TYPES or slot not in dict(SLOTS):
        return False
    chosen = dict(state.parts.get(plant_type, {}))
    if not part_id:
        chosen.pop(slot, None)
    elif part_fits(part_id, plant_type) and PARTS[part_id][0] == slot:
        chosen[slot] = part_id
    else:
        return False
    parts = {t: v for t, v in state.parts.items() if t != plant_type}
    if chosen:
        parts[plant_type] = chosen
    state.parts = parts
    return True


def _fitted(state, column):
    """(plant type, total of one effect column over its fitted parts) for every type with something fitted."""
    if state.works_blocker():
        return []
    return [(t, sum(PARTS[p][column] for p in chosen.values())) for t, chosen in state.parts.items()]


def parts_capacity(state):
    return sum(state.plant_counts[t] * PLANT_CAPACITY[t] * share for t, share in _fitted(state, 3))


@capacity_adjuster
def _parts_output(state, capacity):
    return capacity + parts_capacity(state)


@round_end_hook
def parts_round_over(state, info):
    if not state.parts or state.works_blocker():
        return
    state.parts_used = True
    for plant_type, change in _fitted(state, 4):
        if change and state.plant_counts[plant_type] > 0:
            state.plant_age[plant_type] = max(0.0, state.plant_age[plant_type] + change)
    money = sum(state.plant_counts[t] * each for t, each in _fitted(state, 5))
    if money:
        state.funds += money
        state.lifetime_revenue += money
        note_money(state, "parts_income", money, 1)
    cut = sum(state.plant_counts[t] * PLANT_CAPACITY[t] * EMISSIONS_FACTOR[t] * share for t, share in _fitted(state, 6))
    if cut:
        state.emissions = max(0.0, state.emissions - cut)
        if state.emissions_history:
            state.emissions_history[-1] = state.emissions
