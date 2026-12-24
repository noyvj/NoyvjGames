"""Lexis -- the two farther worlds, planets 4 (tally) and 5 (turning), behind game.py.

game.py owns the request and the state; this module owns these two planets' worlds (the lit wall and the
store), their views, what an action does there and how they are saved. Every function takes the LexisState.
"""

import answers
import tally
import turning
from deduce_tally import determinate as tally_settled
from deduce_turning import determinate as turning_settled
from glyphs import TALLY_PATHS, TURNING_PATHS
from notebook import is_message
from tally_scenes import DIGIT_ORDER, tally_scenes
from turning_scenes import turning_scenes

PLANETS = ("tally", "turning")
NAMES = {"tally": "Planet 4: the tally moon", "turning": "Planet 5: the turning world"}
NEEDS = {"tally": ("compound", "bridge"), "turning": ("tally",)}

TSCENES = tally_scenes()
USCENES = turning_scenes()

TALLY_GOAL = 23
TURNING_GOAL = {"grain": 12, "fire": 7}
GOALS = {
    "tally": "Light exactly twenty-three tiles on the wall.",
    "turning": "Leave the store holding exactly twelve grain and seven fire, and no water.",
}

wall = 0
store = turning.Store()
_cache = {}


def reset():
    global wall, store
    wall = 0
    store = turning.Store()


def scene_totals():
    return {"tally": len(TSCENES), "turning": len(USCENES)}


def unlocked(state, planet):
    return all(state.contact.get(need) for need in NEEDS[planet])


def planets_view(state):
    return {p: {"name": NAMES[p], "unlocked": unlocked(state, p), "contact": bool(state.contact.get(p))}
            for p in PLANETS}


def settled(planet, k):
    if (planet, k) not in _cache:
        scenes, check = (TSCENES, tally_settled) if planet == "tally" else (USCENES, turning_settled)
        _cache[(planet, k)] = k > 0 and check(scenes[:k])
    return _cache[(planet, k)]


def next_scene(state, planet):
    if planet == "tally":
        state.tally_scenes_seen = min(state.tally_scenes_seen + 1, len(TSCENES))
    else:
        state.turning_scenes_seen = min(state.turning_scenes_seen + 1, len(USCENES))


def write(state, planet, form, gloss):
    if planet == "tally" and form in tally.DIGITS:
        state.tally_notebook.write(form, gloss)
    elif planet == "turning" and form in answers.PLACE_KEYS:
        state.turning_notebook.write(form, gloss)


def confirm(state, planet, forms):
    if planet == "tally":
        return answers.how_many(state.tally_notebook.entries, forms, answers.tally_truth)
    return answers.how_many(state.turning_notebook.entries, forms, answers.turning_truth)


def speak(state, planet, request):
    """Send a signal to planet 4 or 5; returns the reaction for the view."""
    global wall, store
    message = " ".join(str(request.get("message", "")).split())
    if planet == "tally":
        reaction = tally.react(message, wall)
        wall = reaction.wall
        log, goal = state.tally_spoken, wall == TALLY_GOAL
    else:
        reaction = turning.react(message, store)
        store = reaction.store
        log, goal = state.turning_spoken, dict(store.items) == TURNING_GOAL
    if is_message(message):
        log.append(message)
        del log[:-200]
    if goal and reaction.understood:
        state.contact[planet] = True
    state.flags["understood" if reaction.understood else "misunderstood"] = True
    return {"understood": reaction.understood, "text": reaction.text, "reason": reaction.reason}


def _tally_view(state):
    seen = TSCENES[:state.tally_scenes_seen]
    digits = [c for c in DIGIT_ORDER if any(c in s.token for s in seen)]
    return {
        "components": dict(TALLY_PATHS),
        "digits": digits,
        "scenes": [s.to_dict() for s in seen],
        "scenes_total": len(TSCENES),
        "notebook": dict(state.tally_notebook.entries),
        "wall": wall,
        "wall_max": tally.WALL_TILES,
        "wall_text": tally.describe_wall(wall),
        "spoken": list(state.tally_spoken[-20:]),
    }


def _turning_view(state):
    seen = USCENES[:state.turning_scenes_seen]
    signs = [s.message.split()[0] for s in seen]
    shapes = [c for c in turning.SHAPES if any(c in sign for sign in signs)]
    places = [{"key": shape + str(i + 1), "shape": shape, "place": ("front", "behind")[i]}
              for shape in shapes for i in (0, 1) if any(sign[i] == shape for sign in signs)]
    return {
        "components": {**TALLY_PATHS, **TURNING_PATHS},
        "shapes": shapes,
        "digits": list(DIGIT_ORDER),
        "places": places,
        "scenes": [s.to_dict() for s in seen],
        "scenes_total": len(USCENES),
        "notebook": dict(state.turning_notebook.entries),
        "store": store.to_dict()["items"],
        "store_text": turning.describe_store(store),
        "spoken": list(state.turning_spoken[-20:]),
    }


def view(state, planet):
    body = _tally_view(state) if planet == "tally" else _turning_view(state)
    body["planet"] = planet
    body["settled"] = settled(planet, len(body["scenes"]))
    body["goal"] = GOALS[planet]
    return body


# --- saving -----------------------------------------------------------------------------------------
def save_into(data):
    """Add the two worlds to a save, only when they differ from a fresh one."""
    if wall:
        data["wall"] = wall
    if store.items:
        data["store"] = [[thing, count] for thing, count in store.items]


def load_from(state, incoming, data):
    """Merge the farther worlds from a parsed save (`incoming`) and the raw data. Never raises on garbage."""
    global wall, store
    for mine, theirs in ((state.tally_notebook, incoming.tally_notebook),
                         (state.turning_notebook, incoming.turning_notebook)):
        for form, gloss in theirs.entries.items():
            mine.entries.setdefault(form, gloss)
    state.tally_scenes_seen = min(max(state.tally_scenes_seen, incoming.tally_scenes_seen), len(TSCENES))
    state.turning_scenes_seen = min(max(state.turning_scenes_seen, incoming.turning_scenes_seen), len(USCENES))
    state.tally_spoken = (incoming.tally_spoken
                          + [s for s in state.tally_spoken if s not in incoming.tally_spoken])[-200:]
    state.turning_spoken = (incoming.turning_spoken
                            + [s for s in state.turning_spoken if s not in incoming.turning_spoken])[-200:]
    data = data if isinstance(data, dict) else {}
    lit = data.get("wall", 0)
    wall = lit if isinstance(lit, int) and not isinstance(lit, bool) and 0 <= lit < tally.WALL_TILES else 0
    rebuilt = turning.Store()
    rows = data.get("store")
    for row in rows[:6] if isinstance(rows, list) else []:
        try:
            thing, count = row
        except (ValueError, TypeError):
            continue
        if thing in turning.THINGS and isinstance(count, int) and not isinstance(count, bool):
            rebuilt = rebuilt.with_count(thing, count)
    store = rebuilt
