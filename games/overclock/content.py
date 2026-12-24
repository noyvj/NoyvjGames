"""Overclock -- the content pipeline: the JSON files in content/ and the checks on them.

Every number and every name of a module, ship, enemy, sector and tree node lives in content/*.json. This module only reads and checks
them; `problems(data)` returns a list of plain sentences (empty when all is well) so a bad edit fails a test with a clear reason."""

import json
import os

import skill_tree                  # shared/skill_tree.py (the page copies it beside the game's own modules)

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ("modules", "ships", "enemies", "sectors", "tree")
TOP_KEYS = {"sectors": "regions"}
TOOLS = ("presets",)
KINDS = ("attack", "defence", "support", "heat")
INTENTS = {"attack": 1, "flare": 1, "jam": 1, "heal": 1, "guard": 1, "charge": 0, "idle": 0}


def read(name, folder=None):
    with open(os.path.join(folder or os.path.join(HERE, "content"), name + ".json"), encoding="utf-8") as handle:
        return json.load(handle)


def load(folder=None):
    data = {}
    for name in FILES:
        data[name] = read(name, folder)[TOP_KEYS.get(name, name)]
    return data


def _number(value, low=0):
    return isinstance(value, int) and not isinstance(value, bool) and value >= low


def _ids(rows, what, out):
    seen = set()
    for row in rows:
        rid = row.get("id") if isinstance(row, dict) else None
        if not isinstance(rid, str) or not rid:
            out.append("a %s has no id" % what)
        elif rid in seen:
            out.append("%s id %s is used twice" % (what, rid))
        seen.add(rid)
    return seen


def problems(data):
    out = []
    modules = _ids(data["modules"], "module", out)
    for m in data["modules"]:
        if m.get("kind") not in KINDS:
            out.append("module %s has an unknown kind" % m.get("id"))
        if not _number(m.get("oc_heat")):
            out.append("module %s needs a whole oc_heat" % m.get("id"))
        if not m.get("name") or not m.get("text"):
            out.append("module %s needs a name and a text" % m.get("id"))
    _ids(data["ships"], "ship", out)
    for s in data["ships"]:
        if not _number(s.get("slots"), 3) or not _number(s.get("swaps"), 1):
            out.append("ship %s needs slots (3 or more) and swaps" % s.get("id"))
        default = s.get("default", [])
        if len(default) != s.get("slots") or any(i not in modules for i in default):
            out.append("ship %s needs a default ring that fills its slots with known modules" % s.get("id"))
    _ids(data["enemies"], "enemy", out)
    for e in data["enemies"]:
        if not _number(e.get("hp"), 1) or not _number(e.get("armour")):
            out.append("enemy %s needs hp and armour" % e.get("id"))
        script = e.get("script")
        if not script:
            out.append("enemy %s has no script" % e.get("id"))
            continue
        for step in script:
            if not step or step[0] not in INTENTS or len(step) != 1 + INTENTS[step[0]] or any(not _number(v, 1) for v in step[1:]):
                out.append("enemy %s has a bad intent %r" % (e.get("id"), step))
    _ids(data["sectors"], "region", out)
    sectors = [s for region in data["sectors"] for s in region.get("sectors", [])]
    _ids(sectors, "sector", out)
    enemies = {e.get("id") for e in data["enemies"]}
    for s in sectors:
        if not _number(s.get("par"), 1) or not s.get("name") or not s.get("fights"):
            out.append("sector %s needs a name, a par and fights" % s.get("id"))
        for f in s.get("fights", []):
            if f.get("enemy") not in enemies or not _number(f.get("hp"), 1):
                out.append("sector %s has a bad fight %r" % (s.get("id"), f))
    out += ["tree: " + e for e in skill_tree.validate(data["tree"])]
    ships = {s.get("id") for s in data["ships"]}
    known = {"module": modules, "ship": ships, "tool": TOOLS}
    unlocked = set()
    for node in skill_tree.nodes_of(data["tree"]):
        kind, _, name = skill_tree.effect_of(node).partition(":")
        if name not in known.get(kind, ()):
            out.append("tree node %s unlocks nothing real" % node["id"])
        unlocked.add(skill_tree.effect_of(node))
    for what, rows in (("module", data["modules"]), ("ship", data["ships"])):
        for row in rows:
            if not row.get("starter") and "%s:%s" % (what, row.get("id")) not in unlocked:
                out.append("%s %s can never be unlocked" % (what, row.get("id")))
    return out


class Content:
    """The loaded content with lookups by id."""

    def __init__(self, folder=None):
        data = load(folder)
        errors = problems(data)
        if errors:
            raise ValueError("; ".join(errors))
        self.module_rows = data["modules"]
        self.ship_rows = data["ships"]
        self.enemy_rows = data["enemies"]
        self.region_rows = data["sectors"]
        self.sector_rows = [s for region in self.region_rows for s in region["sectors"]]
        self.sectors = {s["id"]: s for s in self.sector_rows}
        self.tree = data["tree"]
        self.modules = {m["id"]: m for m in self.module_rows}
        self.ships = {s["id"]: s for s in self.ship_rows}
        self.enemies = {e["id"]: e for e in self.enemy_rows}


CONTENT = Content()
