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
    """A stored section, or a copy of `default` when it is missing or of the wrong kind."""
    value = _grove_all().get(section)
    return value if isinstance(value, type(default)) else json.loads(json.dumps(default))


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
