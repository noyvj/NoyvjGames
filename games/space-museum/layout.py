"""Space Museum -- where things are. A layout is {room id: {slot number (text): object id}}. An object is in at most one slot in the whole museum.
Nothing is ever destroyed: an object taken out of a slot is simply in the tray again."""

import catalogue
import rooms


def copy(layout):
    return {r: dict(s) for r, s in layout.items()}


def where(layout, oid):
    """(room id, slot) holding this object, or None."""
    for room_id, slots in layout.items():
        for slot, held in slots.items():
            if held == oid:
                return room_id, slot
    return None


def valid_slot(room_id, slot):
    room = rooms.BY_ID.get(room_id) if isinstance(room_id, str) else None
    return bool(room) and isinstance(slot, str) and slot.isdigit() and str(int(slot)) == slot and 1 <= int(slot) <= len(room["slots"])


def remove(layout, oid):
    at = where(layout, oid)
    if at:
        del layout[at[0]][at[1]]
        if not layout[at[0]]:
            del layout[at[0]]
    return at


def place(layout, oid, room_id, slot):
    """Put an object in a slot. Whatever was there swaps into the slot the object came from, or goes back to the tray."""
    old = layout.get(room_id, {}).get(slot)
    if old == oid:
        return
    came = remove(layout, oid)
    layout.setdefault(room_id, {})[slot] = oid
    if old and came:
        layout.setdefault(came[0], {})[came[1]] = old


def placed(layout, room_id, cat):
    """(kind, object) for the filled slots of a room, in slot order. Objects the catalogue does not know are skipped."""
    room = rooms.BY_ID[room_id]
    held = layout.get(room_id, {})
    out = []
    for n, kind in enumerate(room["slots"]):
        obj = cat.get(held.get(str(n + 1)))
        if obj:
            out.append((kind, obj))
    return out


def clean(data):
    """A saved layout, with unknown rooms and slots, ids that cannot be objects and second copies of an object dropped."""
    out, used = {}, set()
    data = data if isinstance(data, dict) else {}
    for room_id in rooms.ORDER:
        slots = data.get(room_id)
        if not isinstance(slots, dict):
            continue
        for n in range(len(rooms.BY_ID[room_id]["slots"])):
            oid = slots.get(str(n + 1))
            if not isinstance(oid, str) or oid in used:
                continue
            if catalogue.MUSEUM_ID.match(oid):
                if oid not in catalogue.MUSEUM:
                    continue
            elif not catalogue.SITE_ID.match(oid):
                continue
            used.add(oid)
            out.setdefault(room_id, {})[str(n + 1)] = oid
    return out
