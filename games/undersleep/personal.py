"""Make it you: a name, a face, a pet, a favourite meal, a comfort thing and your usual waking time. All optional, all changeable."""

import achievements
import art
import day as planner
import people
import runs
import shop
import view as viewer
import world
from blocks import clock
from world import S, number

NAME_LIMIT = 16
LOOK_FIELDS = {
    "hair": ("Hair", art.HAIR_NAMES),
    "hair_colour": ("Hair colour", ("Black", "Brown", "Chestnut", "Golden", "Red", "Silver")),
    "skin": ("Skin", ("Porcelain", "Peach", "Tan", "Bronze", "Brown", "Deep brown")),
    "top": ("Jumper", ("Blue", "Rose", "Green", "Plum", "Mustard", "Teal")),
    "extra": ("Extra", art.EXTRA_NAMES),
}
PETS = (("none", "No pet"), ("cat", "A cat"), ("dog", "A dog"), ("fish", "A fish"), ("bird", "A bird"))
MEALS = ("", "porridge", "noodle soup", "toast and jam", "dumplings", "rice and beans", "pancakes", "a good curry")
WAKES = tuple(range(300, 781, 30))


def clean_name(value):
    if not isinstance(value, str):
        return None
    name = " ".join(value.split())[:NAME_LIMIT].strip()
    if not name or not all(c.isalnum() or c in " '-." for c in name):
        return None
    return name


def _load(data):
    if not isinstance(data, dict):
        return None
    out = {}
    name = clean_name(data.get("name"))
    if name:
        out["name"] = name
    look = data.get("look")
    if isinstance(look, dict):
        kept = {k: v for k, v in look.items() if k in LOOK_FIELDS and number(v, 0, len(LOOK_FIELDS[k][1]) - 1) is not None}
        if kept:
            out["look"] = kept
    if data.get("pet") in dict(PETS) and data["pet"] != "none":
        out["pet"] = data["pet"]
    if data.get("meal") in MEALS and data["meal"]:
        out["meal"] = data["meal"]
    if data.get("comfort") in shop.COMFORT:
        out["comfort"] = data["comfort"]
    if data.get("wake") in WAKES and not isinstance(data["wake"], bool):
        out["wake"] = data["wake"]
    return out


world.keep("touches", dict, _load)


def check_achievements():
    touches = S["touches"]
    if touches:
        achievements.feat("personal_touch")
    if touches.get("name") and touches.get("look") and len(shop.placed_for("you")) >= 3:
        achievements.feat("made_it_mine")


def _rebuild_first_days():
    for key, run in S["runs"].items():
        if key.endswith(":you") and run["body"]["day"] == 0:
            S["runs"][key] = runs.fresh_run("you", key.split(":")[0])


def touch(req):
    field, value = req.get("field"), req.get("value")
    touches = S["touches"]
    if field == "name":
        if value == "":
            touches.pop("name", None)
            return "Back to the starting name."
        name = clean_name(value)
        if not name:
            return False, "A name is up to %d letters, numbers, spaces, hyphens or apostrophes." % NAME_LIMIT
        touches["name"] = name
    elif field in LOOK_FIELDS:
        index = number(value, 0, len(LOOK_FIELDS[field][1]) - 1)
        if index is None:
            return False, "That look does not exist."
        touches.setdefault("look", {})[field] = index
    elif field == "pet" and value in dict(PETS):
        touches["pet"] = value
        if value == "none":
            del touches["pet"]
    elif field == "meal" and value in MEALS:
        touches["meal"] = value
        if not value:
            del touches["meal"]
    elif field == "comfort" and (value == "" or value in shop.COMFORT):
        if not value:
            touches.pop("comfort", None)
        else:
            touches["comfort"] = value
            items = shop.placed_for("you")
            if value not in items:
                S["placed"]["you"] = (items + [value])[-shop.SLOTS:]
    elif field == "wake" and (value == "" or value in WAKES):
        if value == "":
            touches.pop("wake", None)
        else:
            touches["wake"] = value
        _rebuild_first_days()
        check_achievements()
        return "Usual waking time noted. The clock starts there on a first day, and drifts toward your plan after that."
    else:
        return False, "That is not something to change."
    check_achievements()
    return "Saved."


def keepsake_text():
    person = runs.person("you")
    touches = S["touches"]
    days = sum(run["body"]["day"] for key, run in S["runs"].items() if key.endswith(":you") or key in ("shift", "jetlag"))
    things = ", ".join(art.ITEM_NAMES[i] for i in shop.placed_for("you")) or "a corner waiting for things"
    lines = ["%s, from Undersleep" % person["name"],
             "%s clock, waking around %s" % ({"lark": "Early bird", "neither": "In between", "owl": "Night owl"}[person["chronotype"]],
                                             clock(runs.usual_wake("you"))),
             "At home: %s" % things]
    if touches.get("pet"):
        lines.append("Company: %s" % dict(PETS)[touches["pet"]].lower())
    if touches.get("meal"):
        lines.append("Favourite meal: %s" % touches["meal"])
    lines.append("%d days lived, %d achievements" % (days, len(achievements.earned())))
    return "\n".join(lines)


def keepsake(_req):
    achievements.feat("keepsake")
    return "Keepsake made."


def after_run(char, run, before, day, report):
    if char != "you":
        return
    touches = S["touches"]
    if touches.get("meal") and any(b["kind"] in ("meal", "cook") for b in day) and report["day"] % 3 == 0:
        report["lines"].append("There was %s. A very good day for it." % touches["meal"])
    if report["rough"] and touches.get("comfort"):
        report["lines"].append("%s did its best work tonight." % art.ITEM_NAMES[touches["comfort"]].capitalize())
    check_achievements()


def view_part(view, char, run):
    touches = S["touches"]
    person = runs.person("you")
    view["you"] = {
        "name": touches.get("name", ""), "shown_name": person["name"],
        "portrait": art.portrait(person["look"], person["name"]),
        "looks": [{"field": field, "label": label, "value": person["look"][field], "options": list(options)}
                  for field, (label, options) in LOOK_FIELDS.items()],
        "pets": [{"value": v, "label": t} for v, t in PETS], "pet": touches.get("pet", "none"),
        "meals": [{"value": m, "label": m.capitalize() or "No favourite"} for m in MEALS], "meal": touches.get("meal", ""),
        "comforts": [{"value": "", "label": "No comfort item"}] + [{"value": c, "label": art.ITEM_NAMES[c].capitalize()} for c in shop.COMFORT],
        "comfort": touches.get("comfort", ""),
        "wakes": [{"value": "", "label": "From the preset"}] + [{"value": w, "label": clock(w)} for w in WAKES], "wake": touches.get("wake", ""),
        "presets": [{"id": k, "label": v["label"], "blurb": v["blurb"], "on": S["preset"] == k} for k, v in people.PRESETS.items()],
        "keepsake": keepsake_text() if "keepsake" in S["feats"] else "",
    }


planner.after_run.append(after_run)
viewer.pet_of = lambda char: S["touches"].get("pet", "none") if char == "you" else people.CAST[char]["pet"]
ACTIONS = {"touch": touch, "keepsake": keepsake}
