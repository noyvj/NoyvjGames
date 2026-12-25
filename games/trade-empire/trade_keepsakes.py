"""The colony album (R4-PE-1..3): wishlists, colony levels, gifts, relief runs, goodwill and postcards. State only, no page.

`album` is changed in place only. Gifts, goodwill and postcards belong to the player and carry over a charter renewal; wish progress
and a relief run in flight belong to the current corporation. Old saves have no `album` key and load with an empty one."""

from trade_album_data import GIFTS, POSTCARDS, THANK_YOU_NOTES, WISHLISTS
from trade_charter import development_threshold
from trade_colony import active_colony_ids, colony_states
from trade_research import travel_ticks
from trade_rules import ALL_COLONIES, GOOD_LABEL

COLONY_LEVEL_MAX = 5
WISH_COUNT_MAX = 10_000
SHIP_ID_TEXT = ("1", "2", "3", "4", "5", "6")
RELIEF_BELOW = 0.3  # a colony is short of a good when that need is under this
RELIEF_UNITS = 10
RELIEF_TICKS_MAX = 20
GOODWILL_MAX = 5
GOODWILL_STEP = 0.01  # each goodwill point adds 1% to every sale at that colony

album = {"gifts": set(), "wishes": {}, "goodwill": {}, "relief": None, "postcards": set()}


def album_clear():
    album["gifts"] = set()
    album["wishes"] = {}
    album["goodwill"] = {}
    album["relief"] = None
    album["postcards"] = set()


def postcards_held():
    """Collected postcards, plus any colony that is developed right now."""
    developed = {c for c, state in colony_states.items() if state.is_developed()}
    return album["postcards"] | developed


def _collect_postcards():
    new = postcards_held() - album["postcards"]
    album["postcards"] |= new
    if len(new) > 1:
        return [f"\U0001F4EE {len(new)} new postcards are waiting in the Colonies panel."]
    return [f"\U0001F4EE A postcard from {ALL_COLONIES[c]['name']}." for c in new]


def goodwill_multiplier(colony_id):
    return 1.0 + GOODWILL_STEP * album["goodwill"].get(colony_id, 0)


def short_good(colony_id):
    """The good a colony is shortest of, or None when nothing is under the line."""
    state = colony_states.get(colony_id)
    if state is None:
        return None
    needs = [(state.need_satisfaction, ALL_COLONIES[colony_id]["needs"])]
    if state.is_developed():
        needs.append((state.secondary_need_satisfaction, state.secondary_need()))
    level, good = min(needs, key=lambda pair: pair[0])
    return good if level < RELIEF_BELOW else None


def can_send_relief(colony_id):
    return album["relief"] is None and colony_id in active_colony_ids() and short_good(colony_id) is not None


def send_relief(colony_id):
    """A free shuttle of its own (no ship, no credits). One at a time."""
    if not can_send_relief(colony_id):
        return False
    album["relief"] = {"colony": colony_id, "good": short_good(colony_id), "left": travel_ticks()}
    return True


def relief_tick():
    """Moves the shuttle on; returns toast lines when it lands."""
    relief = album["relief"]
    if relief is None:
        return []
    relief["left"] -= 1
    if relief["left"] > 0:
        return []
    album["relief"] = None
    colony_id, good = relief["colony"], relief["good"]
    state = colony_states.get(colony_id)
    if state is None:
        return []
    if ALL_COLONIES[colony_id]["needs"] == good:
        state.deliver(RELIEF_UNITS)
    else:
        state.deliver_secondary(RELIEF_UNITS)
    album["goodwill"][colony_id] = min(GOODWILL_MAX, album["goodwill"].get(colony_id, 0) + 1)
    return [f"\U0001F48C {ALL_COLONIES[colony_id]['name']}: {thank_you_note(colony_id)}"]


def thank_you_note(colony_id):
    count = album["goodwill"].get(colony_id, 0)
    return THANK_YOU_NOTES[count - 1] if 1 <= count <= len(THANK_YOU_NOTES) else ""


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
    """Collects postcards and unlocks any gift now earned (all three wishes and level 5). Returns toast lines."""
    lines = _collect_postcards()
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
    if album["postcards"]:
        out["postcards"] = sorted(album["postcards"])
    wishes = {
        colony_id: {"done": sorted(p["done"]), "ships": sorted(p["ships"]), "count": p["count"]}
        for colony_id, p in album["wishes"].items() if p["count"]
    }
    if wishes:
        out["wishes"] = wishes
    if album["goodwill"]:
        out["goodwill"] = dict(sorted(album["goodwill"].items()))
    if album["relief"] is not None:
        out["relief"] = dict(album["relief"])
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
    cards = raw.get("postcards")
    if isinstance(cards, list):
        album["postcards"] = {c for c in cards if isinstance(c, str) and c in POSTCARDS}
    goodwill = raw.get("goodwill")
    if isinstance(goodwill, dict):
        album["goodwill"] = {c: n for c, n in goodwill.items() if c in WISHLISTS and _whole(n, GOODWILL_MAX)}
    relief = raw.get("relief")
    if isinstance(relief, dict):
        colony_id, good = relief.get("colony"), relief.get("good")
        if (isinstance(colony_id, str) and colony_id in WISHLISTS and colony_id in colony_states
                and isinstance(good, str) and good in GOOD_LABEL and _whole(relief.get("left"), RELIEF_TICKS_MAX)):
            album["relief"] = {"colony": colony_id, "good": good, "left": relief["left"]}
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
    return {"gifts": set(album["gifts"]), "goodwill": dict(album["goodwill"]), "postcards": postcards_held()}


def album_restore_lifetime(kept):
    album_clear()
    album["gifts"] = set(kept["gifts"])
    album["goodwill"] = dict(kept["goodwill"])
    album["postcards"] = set(kept["postcards"])
