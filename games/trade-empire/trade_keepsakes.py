"""The colony album (R4-PE-1): wishlists, colony levels and gifts. Numbers and state only, no page.

`album` is changed in place only. Gifts belong to the player and carry over a charter renewal; wish progress belongs to the
current corporation. Old saves have no `album` key and load with an empty one."""

from trade_album_data import GIFTS, WISHLISTS
from trade_charter import development_threshold
from trade_colony import active_colony_ids, colony_states
from trade_rules import ALL_COLONIES, GOOD_LABEL

COLONY_LEVEL_MAX = 5
WISH_COUNT_MAX = 10_000
SHIP_ID_TEXT = ("1", "2", "3", "4", "5", "6")

album = {"gifts": set(), "wishes": {}}


def album_clear():
    album["gifts"] = set()
    album["wishes"] = {}


def _progress(colony_id):
    return album["wishes"].setdefault(colony_id, {"done": set(), "ships": set(), "count": 0})


def colony_level(colony_id):
    """1 to 5: level 2 is the existing development, then one more for every development threshold delivered."""
    state = colony_states.get(colony_id)
    if state is None or not state.is_developed():
        return 1
    threshold = development_threshold()
    return max(2, min(COLONY_LEVEL_MAX, 1 + int(state.cumulative_delivered // threshold)))


def wish_text(colony_id, index):
    kind, number = WISHLISTS[colony_id][index]
    good = GOOD_LABEL[ALL_COLONIES[colony_id]["needs"]]
    if kind == "count":
        return f"{number} deliveries in all"
    if kind == "ships":
        return f"visits from {number} different ships"
    if kind == "full":
        return f"its {good} need at {number}% or more after a delivery"
    if kind == "load":
        return f"one load of {number} or more {good}"
    if kind == "auto":
        return "a delivery by an automated ship"
    state = colony_states.get(colony_id)
    second = GOOD_LABEL[state.secondary_need()] if state is not None else "goods"
    return f"a load of its second want, {second} (once developed)"


def wishes_done(colony_id):
    return set(album["wishes"].get(colony_id, {}).get("done", ()))


def _wish_met(kind, number, progress, state, is_need, is_second, ship, qty):
    if kind == "count":
        return progress["count"] >= number
    if kind == "ships":
        return len(progress["ships"]) >= number
    if kind == "full":
        return is_need and state.need_satisfaction * 100 >= number - 0.001
    if kind == "load":
        return is_need and qty >= number
    if kind == "auto":
        return ship.automated
    return is_second


def album_note_delivery(ship, colony_id, good, qty):
    """Call after a sale has been delivered. Returns a list of toast lines (new wishes filled)."""
    state = colony_states.get(colony_id)
    if state is None or qty <= 0 or colony_id not in WISHLISTS:
        return []
    is_need = ALL_COLONIES[colony_id]["needs"] == good
    is_second = state.is_developed() and state.secondary_need() == good
    if not (is_need or is_second):
        return []
    progress = _progress(colony_id)
    progress["count"] = min(WISH_COUNT_MAX, progress["count"] + 1)
    progress["ships"].add(ship.id)
    lines = []
    for index, (kind, number) in enumerate(WISHLISTS[colony_id]):
        if index not in progress["done"] and _wish_met(kind, number, progress, state, is_need, is_second, ship, qty):
            progress["done"].add(index)
            lines.append(f"\u2728 {ALL_COLONIES[colony_id]['name']}: a wish filled.")
    return lines


def album_sync():
    """Unlocks any gift that is now earned (all three wishes and level 5). Returns toast lines."""
    lines = []
    for colony_id in active_colony_ids():
        if colony_id in album["gifts"] or colony_id not in colony_states:
            continue
        if len(wishes_done(colony_id)) == len(WISHLISTS[colony_id]) and colony_level(colony_id) >= COLONY_LEVEL_MAX:
            album["gifts"].add(colony_id)
            lines.append(f"\U0001F381 {ALL_COLONIES[colony_id]['name']} sends a gift: {GIFTS[colony_id]}.")
    return lines


def album_for_save():
    out = {}
    if album["gifts"]:
        out["gifts"] = sorted(album["gifts"])
    wishes = {
        colony_id: {"done": sorted(p["done"]), "ships": sorted(p["ships"]), "count": p["count"]}
        for colony_id, p in album["wishes"].items() if p["count"]
    }
    if wishes:
        out["wishes"] = wishes
    return out


def _whole(value, high):
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= high else 0


def load_album(raw):
    """Restores from an untrusted save; anything odd is dropped."""
    album_clear()
    if not isinstance(raw, dict):
        return
    gifts = raw.get("gifts")
    if isinstance(gifts, list):
        album["gifts"] = {c for c in gifts if isinstance(c, str) and c in WISHLISTS}
    wishes = raw.get("wishes")
    if isinstance(wishes, dict):
        for colony_id, entry in wishes.items():
            if colony_id not in WISHLISTS or not isinstance(entry, dict):
                continue
            count = _whole(entry.get("count"), WISH_COUNT_MAX)
            if not count:
                continue
            progress = _progress(colony_id)
            progress["count"] = count
            done = entry.get("done")
            progress["done"] = {i for i in done if type(i) is int and 0 <= i < 3} if isinstance(done, list) else set()
            ships = entry.get("ships")
            progress["ships"] = {s for s in ships if isinstance(s, str) and s in SHIP_ID_TEXT} if isinstance(ships, list) else set()


def album_lifetime():
    """What a new charter keeps."""
    return {"gifts": set(album["gifts"])}


def album_restore_lifetime(kept):
    album_clear()
    album["gifts"] = set(kept["gifts"])
