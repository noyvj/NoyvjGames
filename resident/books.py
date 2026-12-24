"""The resident's small local files (dreams, wishes, requests, the owner's answers, the game save): read and write
helpers. Reading never raises (a missing or broken file is empty); writing is atomic. Nothing here uses the network."""

import json
import os


def read_json(folder, name):
    """The dict in <folder>/<name>, or {} when it is missing, unreadable or not an object."""
    try:
        with open(os.path.join(folder, name), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_json(folder, name, data):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    with open(path + ".tmp", "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(path + ".tmp", path)
    return path


def read_items(folder, name, key):
    """The list of dicts with a text id under ``key`` in a file."""
    items = read_json(folder, name).get(key)
    return [i for i in items if isinstance(i, dict) and isinstance(i.get("id"), str)] if isinstance(items, list) else []


def write_items(folder, name, key, items, limit=200):
    return write_json(folder, name, {key: items[-limit:]})
