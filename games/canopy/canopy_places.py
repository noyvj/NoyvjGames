"""The keeper's places: the recipe book and the cabin (grove-*.js draws them). Everything here is collected, never
spent: making something does not use up what it was made from."""

import json

from canopy_journal import grove_add, grove_get, grove_set
from canopy_puzzles import PANEL_GIFTS, panels_solved
from canopy_records import finds_found
from canopy_rules import species_planted
from canopy_worldvars import FOREST_FLOOR_FINDS

# --- R4-PC-28: the forager's recipe book -----------------------------------------------------------------------------
# (name, {"find": forest-floor finds needed, "planted": species planted at least once, "made": recipes made first})
RECIPES = (
    ("Meadow tea", {"planted": ("meadow",)}),
    ("Mushroom ink", {"find": ("Shaggy mane",)}),
    ("Lantern oil", {"planted": ("orchard",)}),
    ("Feather quill", {"find": ("Jay feather",)}),
    ("Acorn bead string", {"planted": ("oak",)}),
    ("Owl charm", {"find": ("Owl feather",)}),
    ("Resin candle", {"planted": ("pine",), "find": ("Bracket fungus",)}),
    ("Keen whetstone", {"find": ("Worn whetstone",)}),
    ("Horseshoe hook", {"find": ("Horseshoe",)}),
    ("Mended lantern", {"find": ("Lantern hinge",), "made": ("Lantern oil",)}),
    ("Woodcut stamp", {"find": ("Bent billhook",)}),
    ("Feather mobile", {"find": ("Magpie feather",)}),
)
RECIPE_WORDS = {"meadow": "plant a meadow strip", "orchard": "plant an orchard", "oak": "plant an oak", "pine": "plant a pine"}


def planted_kinds():
    return set(grove_get("planted_kinds", [])) | set(species_planted)


def made_recipes():
    names = [name for name, _needs in RECIPES]
    return [n for n in grove_get("made", []) if n in names]


def recipe_missing(needs):
    """What is still needed, in words."""
    found = set(FOREST_FLOOR_FINDS[:finds_found()])
    missing = [f"find the {item.lower()}" for item in needs.get("find", ()) if item not in found]
    missing += [RECIPE_WORDS[kind] for kind in needs.get("planted", ()) if kind not in planted_kinds()]
    missing += [f"make {name.lower()}" for name in needs.get("made", ()) if name not in made_recipes()]
    return missing


def recipes_json():
    made = made_recipes()
    return json.dumps({
        "recipes": [{"name": n, "made": n in made, "missing": recipe_missing(needs)} for n, needs in RECIPES],
        "made": len(made), "total": len(RECIPES),
    })


def recipe_make(name):
    needs = dict(RECIPES).get(name)
    if needs is None or name in made_recipes() or recipe_missing(needs):
        return False
    return grove_add("made", name)


# --- R4-PC-20: the cabin ---------------------------------------------------------------------------------------------
CABIN_PLACES = ("loft left", "loft right", "window sill", "mantel", "hearth", "wall hook", "shelf", "table", "rug", "porch")


def cabin_items():
    """Everything that can stand in the cabin, as (name, where it came from)."""
    items = [(name, "made") for name in made_recipes()]
    items += [(PANEL_GIFTS[n], "grove panel") for n in panels_solved()]
    return items + [(name, "found") for name in FOREST_FLOOR_FINDS[:finds_found()]]


def cabin_placed():
    stored, names = grove_get("cabin", {}), {name for name, _source in cabin_items()}
    return {place: item for place, item in stored.items() if place in CABIN_PLACES and item in names}


def cabin_place(place, item):
    """Puts an item in a place (moving it if it stood elsewhere). An empty item takes the place's thing down."""
    if place not in CABIN_PLACES:
        return False
    placed = cabin_placed()
    if not item:
        placed.pop(place, None)
    elif item in {name for name, _source in cabin_items()}:
        placed = {p: i for p, i in placed.items() if i != item}
        placed[place] = item
    else:
        return False
    grove_set("cabin", placed)
    return True


def cabin_json():
    placed = cabin_placed()
    return json.dumps({
        "places": [{"name": p, "item": placed.get(p)} for p in CABIN_PLACES],
        "items": [{"name": n, "source": s, "placed": n in placed.values()} for n, s in cabin_items()],
    })
