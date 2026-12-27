"""The keeper's journal: everything Canopy remembers about you rather than about one forest (collections, activities).
It lives in this browser (localStorage), never in a save."""

import json

from canopy_helpers import _read_local_storage_item, _write_local_storage_item

GROVE_STORAGE_KEY = "canopy_grove_v1"


def _grove_all():
    try:
        data = json.loads(_read_local_storage_item(GROVE_STORAGE_KEY) or "{}")
    except (ValueError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


def grove_get(section, default):
    """A stored section, or a copy of `default` when it is missing or of the wrong kind. A list keeps only its words and
    numbers (every stored list is made of them), so a hand-edited entry cannot break a lookup."""
    value = _grove_all().get(section)
    if not isinstance(value, type(default)):
        return json.loads(json.dumps(default))
    return [item for item in value if isinstance(item, (str, int, float))] if isinstance(value, list) else value


def grove_set(section, value):
    data = _grove_all()
    data[section] = value
    _write_local_storage_item(GROVE_STORAGE_KEY, json.dumps(data, separators=(",", ":")))


def grove_count(section, by=1):
    """Adds to a counter and returns it: every activity counts toward something you can see."""
    total = grove_get(section, 0) + by
    grove_set(section, total)
    return total


def grove_add(section, item, limit=400):
    """Adds an item to a stored list once. True when it was new."""
    items = grove_get(section, [])
    if item in items:
        return False
    grove_set(section, (items + [item])[-limit:])
    return True


def grove_opened(activity_id):
    if isinstance(activity_id, str) and activity_id:
        grove_add("opened", activity_id[:30])


# --- R4-PC-2: the Night Forest ----------------------------------------------------------------------------------------
NIGHT_ANIMALS = (
    ("\U0001F989", "tawny owl"), ("\U0001F987", "bat"), ("\U0001F994", "hedgehog"), ("\U0001F9A1", "badger"),
    ("\U0001F98B", "hawk moth"), ("\U0001F438", "toad"), ("\U0001F426", "nightjar"), ("\U0001F401", "dormouse"),
)


def night_on():
    return grove_get("night_on", False)


def set_night(on):
    grove_set("night_on", bool(on))


def night_animal(index):
    return NIGHT_ANIMALS[index % len(NIGHT_ANIMALS)]


def night_seen():
    seen = grove_get("night_seen", [])
    return [animal for animal in NIGHT_ANIMALS if animal[1] in seen]


def meet_night_animal(index):
    """By night, looking at a plot with wildlife files its animal in the log."""
    if night_on():
        grove_add("night_seen", night_animal(index)[1])


def night_log_line():
    seen = night_seen()
    if not seen and not night_on():
        return ""
    names = " ".join(f"{icon} {name}" for icon, name in seen) if seen else "none yet"
    return f"\nNight animals ({len(seen)}/{len(NIGHT_ANIMALS)}): {names}"


def night_json():
    seen = {name for _icon, name in night_seen()}
    return json.dumps({"on": night_on(), "animals": [{"icon": i, "name": n, "seen": n in seen} for i, n in NIGHT_ANIMALS]})
