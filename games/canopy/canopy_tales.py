"""Branching stories (data/tales.json). Choices are yours, nothing is timed, and you can start again at any time."""

import json

from canopy_helpers import read_data_json
from canopy_journal import grove_add, grove_get, grove_set

TALES = read_data_json("TALES_JSON", "tales.json") or {}


def _tale_state(tale):
    state = grove_get("tale_" + tale, {})
    path = state.get("path")
    nodes = TALES[tale]["nodes"]
    if not isinstance(path, list) or not path or not all(isinstance(n, str) and n in nodes for n in path):
        return [TALES[tale]["start"]]
    return path


def tale_endings(tale):
    nodes = TALES[tale]["nodes"]
    return [n for n in grove_get("endings_" + tale, []) if n in nodes and "end" in nodes[n]]


def tale_json(tale):
    if tale not in TALES:
        return ""
    data, path = TALES[tale], _tale_state(tale)
    node = data["nodes"][path[-1]]
    return json.dumps({
        "title": data["title"], "intro": data["intro"], "text": node["text"], "end": node.get("end"), "step": len(path),
        "choices": [c["label"] for c in node.get("choices", [])], "found": len(tale_endings(tale)),
        "total": sum("end" in n for n in data["nodes"].values()),
    })


def tales_json():
    return json.dumps([{"id": key, "title": data["title"], "found": len(tale_endings(key)),
                        "total": sum("end" in n for n in data["nodes"].values())} for key, data in TALES.items()])


def tale_choose(tale, index):
    if tale not in TALES or type(index) is not int:
        return False
    path = _tale_state(tale)
    choices = TALES[tale]["nodes"][path[-1]].get("choices", [])
    if not 0 <= index < len(choices):
        return False
    path.append(choices[index]["to"])
    grove_set("tale_" + tale, {"path": path[-40:]})
    if "end" in TALES[tale]["nodes"][path[-1]]:
        grove_add("endings_" + tale, path[-1])
    return True


def tale_back(tale):
    """Rewind one choice (endings already found stay found)."""
    if tale not in TALES:
        return False
    path = _tale_state(tale)
    if len(path) < 2:
        return False
    grove_set("tale_" + tale, {"path": path[:-1]})
    return True


def tale_restart(tale):
    if tale in TALES:
        grove_set("tale_" + tale, {"path": [TALES[tale]["start"]]})
