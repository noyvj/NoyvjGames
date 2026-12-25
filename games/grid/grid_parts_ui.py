"""R4-PG-20: the Plant parts panel. The parts and their effects are in grid_parts.py."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_set, recording
from grid_deck import btn, panel, para
from grid_parts import PARTS, SLOTS, equip_part, part_fits, parts_capacity
from grid_rules import GENERATION_TYPES, PLANT_LABEL

_view = {"plant": "solar"}


def part_unlocked(part_id):
    return bool(book_get(f"part:{part_id}")) or bool(PARTS[part_id][8](runstate.state))


@on_after_action
def record_parts():
    if recording(runstate.state):
        for part_id, part in PARTS.items():
            if part[8](runstate.state):
                book_set(f"part:{part_id}", 1)


def parts_found():
    return sum(1 for part_id in PARTS if part_unlocked(part_id))


def _title():
    return f"Plant parts ({parts_found()} of {len(PARTS)} unlocked)"


def parts_body():
    state = runstate.state
    plant = _view["plant"]
    out = para("Nine parts open at fixed milestones; nothing is left to luck. Every power plant type has three slots, "
               "and a part can be fitted to as many types as you like. A fitted part works on every plant of that type, "
               "and can be changed at any time.")
    if state.works_blocker():
        out += para("Parts have no effect in this mode.")
    out += "".join(btn("parts-plant", f"{PLANT_LABEL[t]} ({len(state.parts.get(t, {}))}/{len(SLOTS)})", t,
                       pressed=t == plant) for t in GENERATION_TYPES)
    chosen = state.parts.get(plant, {})
    for slot, slot_name in SLOTS:
        fitted = chosen.get(slot)
        out += f"<h4>{PLANT_LABEL[plant]}: {slot_name} slot - {PARTS[fitted][1] if fitted else 'empty'}</h4>"
        for part_id, part in PARTS.items():
            if part[0] != slot:
                continue
            if not part_unlocked(part_id):
                out += f'<div class="deck-row">??? {part[1]}. {part[7]}</div>'
            elif part_fits(part_id, plant):
                on = fitted == part_id
                out += (f'<div class="deck-row">{btn("parts-equip", "Remove" if on else "Fit", part_id, pressed=on)} '
                        f"<strong>{part[1]}</strong>: {part[2]}.</div>")
            else:
                out += f'<div class="deck-row">{part[1]}: does not fit {PLANT_LABEL[plant]}.</div>'
    bonus = parts_capacity(state)
    out += para(f"Fitted parts add {bonus:.1f} capacity to what you sell." if bonus else
                "No fitted part is adding output yet.", "status-line")
    return out


def _pick(arg, value):
    if arg in GENERATION_TYPES:
        _view["plant"] = arg
    return False


def _equip(arg, value):
    if arg not in PARTS or not part_unlocked(arg):
        return False
    state, plant, slot = runstate.state, _view["plant"], PARTS[arg][0]
    fitted = state.parts.get(plant, {}).get(slot)
    return equip_part(state, plant, slot, "" if fitted == arg else arg)


panel("parts-panel", "deck-plants", "Plant parts", parts_body, summary=_title,
      actions={"parts-plant": _pick, "parts-equip": _equip})
