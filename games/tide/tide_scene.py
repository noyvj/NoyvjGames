"""D-13 living harbour scene, FY-21 fish and GD-16 boat traffic: the decorative surf scene at the top of the page reads the live
state (season of the year, acidity, a storm season, fishing yield, population) and the Settings switches for the scene
effects. Nothing here changes a number; every effect has a Settings switch and stands still under Reduce motion."""

from js import document

import tide_runstate as runstate
from tide_prefs import SCENE_PREFS, pref_on
from tide_rules import FISH_CRASH_LEVEL, FISH_DAMAGE_SCALE

SKIES = ("spring", "summer", "autumn", "winter")  # one per season of the year; the game's seasons cycle through them
MAX_BOATS = 4
MAX_FISH = 6
_scene_sig = {"boats": None, "fish": None}


def sky_for_season(season):
    """The season of the year for game season N (Season 1 is spring, Season 5 spring again)."""
    return SKIES[(max(1, int(season)) - 1) % len(SKIES)]


def water_for_acidity(acidity):
    """clear below 10% of the acidity scale, cloudy below 30%, murky from there on."""
    fraction = max(0.0, acidity) / FISH_DAMAGE_SCALE
    return "clear" if fraction < 0.10 else "cloudy" if fraction < 0.30 else "murky"


def boat_count(fish_yield, population, crashed):
    """Boats at sea: none while a fish crash is open, else 1 plus one each for a yield of at least 50% and 85% and for a
    population of at least 90 (so a fresh harbour shows 4)."""
    if crashed:
        return 0
    return min(MAX_BOATS, 1 + (fish_yield >= 0.5) + (fish_yield >= 0.85) + (population >= 90))


def hull_left_behind(min_fish_yield_ever):
    """One abandoned hull stays on the water once the stock has ever crashed (a quiet reminder; nothing is lost)."""
    return min_fish_yield_ever <= FISH_CRASH_LEVEL


def fish_count(fish_yield):
    """Fish drawn in the harbour: the fishing yield out of MAX_FISH, never none while any yield is left."""
    if fish_yield <= 0:
        return 0
    return max(1, min(MAX_FISH, int(fish_yield * MAX_FISH + 0.5)))


def scene_caption(season, water, storm, boats, hull, fish):
    """The visible words for what the scene shows (colour and pattern are never the only signal)."""
    parts = [f"{sky_for_season(season).capitalize()} sky", f"{water} water"]
    if storm:
        parts.append("storm sky")
    if boats:
        parts.append(f"{boats} boat{'s' if boats != 1 else ''} out")
    elif hull:
        parts.append("no boats out")
    if hull:
        parts.append("one abandoned hull")
    parts.append(f"{fish} of {MAX_FISH} fish in view")
    return " · ".join(parts)


def _ensure_parts(scene):
    """The caption, the boats layer and the fish layer are added to the scene once."""
    if document.getElementById("tide-scene-caption") is None:
        caption = document.createElement("span")
        caption.id = "tide-scene-caption"
        caption.className = "tide-scene-caption"
        scene.appendChild(caption)
    if document.getElementById("tide-boats") is None:
        layer = document.createElement("div")
        layer.id = "tide-boats"
        layer.className = "tide-boats"
        scene.appendChild(layer)
    if document.getElementById("tide-fish") is None:
        fish_layer = document.createElement("div")
        fish_layer.id = "tide-fish"
        fish_layer.className = "tide-fish"
        scene.appendChild(fish_layer)


def render_living_scene():
    scene = document.getElementById("tide-scene")
    if scene is None:
        return
    _ensure_parts(scene)
    state = runstate.state
    living = pref_on("living")
    water = water_for_acidity(state.acidity)
    storm = bool(state.storm_this_season())
    boats_on = pref_on("boats")
    crashed = bool(state.fish_crash_open)
    boats = boat_count(state.fish_yield_multiplier(), state.population, crashed) if boats_on else 0
    hull = boats_on and hull_left_behind(state.min_fish_yield_ever)
    fish = fish_count(state.fish_yield_multiplier())
    scene.setAttribute("data-living", "on" if living else "off")
    scene.setAttribute("data-sky", sky_for_season(state.season))
    scene.setAttribute("data-water", water)
    scene.setAttribute("data-storm", "true" if storm else "false")
    caption = document.getElementById("tide-scene-caption")
    words = scene_caption(state.season, water, storm, boats, hull, fish)
    if caption is not None:
        caption.hidden = not living
        caption.innerText = words
    # A screen reader gets the living picture as one image with the caption's words; switched off, it is decoration.
    scene.setAttribute("aria-hidden", "false" if living else "true")
    scene.setAttribute("role", "img")
    scene.setAttribute("aria-label", f"Harbour picture: {words}")
    # The boats are rebuilt only when their number changes, so a redraw never restarts the drifting.
    signature = (boats, bool(hull))
    layer = document.getElementById("tide-boats")
    if layer is not None and _scene_sig["boats"] != signature:
        _scene_sig["boats"] = signature
        layer.innerHTML = "".join(f'<span class="tide-boat tide-boat--{i}"></span>' for i in range(1, boats + 1)) + (
            '<span class="tide-hull"></span>' if hull else "")
    fish_layer = document.getElementById("tide-fish")
    if fish_layer is not None and _scene_sig["fish"] != fish:
        _scene_sig["fish"] = fish
        fish_layer.innerHTML = "".join(
            f'<span class="tide-scene-fish tide-live-fish tide-live-fish--{i}"></span>' for i in range(1, fish + 1))


def build_scene_settings():
    """Builds the Settings rows (one checkbox per effect) into the empty #tide-extra-settings, once."""
    box = document.getElementById("tide-extra-settings")
    if box is None or box.getAttribute("data-built") == "true":
        return
    box.setAttribute("data-built", "true")
    for pref_id, _key, label in SCENE_PREFS:
        row = document.createElement("div")
        row.className = "settings-row"
        row.innerHTML = (f'<label class="settings-checkbox-label" for="scene-pref-{pref_id}">'
                         f'<input type="checkbox" id="scene-pref-{pref_id}" checked> {label}</label>')
        box.appendChild(row)


def render_scene_settings():
    for pref_id, _key, _label in SCENE_PREFS:
        box = document.getElementById(f"scene-pref-{pref_id}")
        if box is not None:
            box.checked = pref_on(pref_id)
