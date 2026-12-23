"""Page text for the newer features that have a GridState mixin (town support, then storms, the R&D lab, the market ...).
Kept apart from those modules because GridState itself must not need the page (`js`): tests and the shadow grid build
a GridState with no page at all. Part of the split of the old single-file game.py: see "File map" in games/grid/CLAUDE.md.
"""

from js import document

import grid_runstate as runstate
from grid_rules import PLANT_LABEL
from grid_rnd import RND_MAX_LEVEL, RND_TYPES
from grid_storm import STORM_NOTICE_ROUNDS, STORM_TRACKS
from grid_town import TOWN_PHASED_FEE, TOWN_RETRAIN_GAIN, town_text


def render_town():
    state = runstate.state
    document.getElementById("town-text").innerText = town_text(state)
    document.getElementById("town-summary").innerText = (
        f"Town support: {state.town_support}/100 ({state.town_word()})" if state.town_started else "Town support"
    )
    meter = document.getElementById("town-meter")
    meter.value = state.town_support
    meter.hidden = not state.town_started
    retrain = document.getElementById("town-retrain-button")
    retrain.innerText = f"Fund retraining ({state.town_retrain_cost():.0f}): +{TOWN_RETRAIN_GAIN} support"
    retrain.disabled = not state.can_fund_retraining()
    retrain.title = "Needs the town to have been tested, support below 100 and enough funds."
    phased = document.getElementById("town-phased-button")
    phased.innerText = f"Phased closures: {'ON' if state.town_phased else 'OFF'}"
    phased.title = (
        f"On: each coal or gas plant you retire costs {TOWN_PHASED_FEE} more and halves the support hit."
    )


def storm_text(state):
    if not state.storm_enabled:
        return (
            "Storm season is off. Switch it on and a named storm is forecast three rounds ahead: which plants are in its "
            "path and how many units it could hit. You can insulate, service plants and keep batteries to ride it out. "
            "A storm only cuts one round's output and costs a repair bill; no plant is ever destroyed."
        )
    storm = state.storm_ahead()
    if storm is None:
        text = f"Storm season is on. No storm is forecast within {STORM_NOTICE_ROUNDS} rounds."
    else:
        track = STORM_TRACKS[storm["track"]]
        path = " and ".join(PLANT_LABEL[t] for t in track["types"])
        when = "this round" if storm["ahead"] == 0 else f"in {storm['ahead']} round(s), round {storm['round']}"
        hits = state.storm_hits(storm)
        hit_text = ", ".join(f"{n} {PLANT_LABEL[t]}" for t, n in hits.items()) or "no plants"
        text = (
            f"Storm {storm['name']}, {track['label']}, lands {when}. In its path: {path}. Damage radius: up to "
            f"{storm['radius']} unit(s) of each. Expected to hit: {hit_text}."
        )
        if state.storm_insulated_for == storm["round"]:
            text += " The grid is insulated for it."
        else:
            text += f" Insulating costs {state.storm_insulate_cost(storm):.0f} and halves the hits; servicing (Maintain) the plants in its path trims them too."
    if state.last_storm_message:
        text += " " + state.last_storm_message
    return text


def render_storm():
    state = runstate.state
    document.getElementById("storm-text").innerText = storm_text(state)
    document.getElementById("storm-summary").innerText = (
        "Storm season: ON" + (" (storm forecast)" if state.storm_ahead() else "") if state.storm_enabled else "Storm season"
    )
    toggle = document.getElementById("storm-toggle-button")
    toggle.innerText = f"Storm season: {'ON' if state.storm_enabled else 'OFF'}"
    insulate = document.getElementById("storm-insulate-button")
    cost = state.storm_insulate_cost()
    insulate.innerText = f"Insulate the grid ({cost:.0f})" if cost else "Insulate the grid"
    insulate.disabled = not state.can_insulate()
    insulate.title = "Available once a storm is forecast and you can afford it."


def rnd_text(state):
    parts = []
    for plant_type in RND_TYPES:
        level = state.rnd_levels[plant_type]
        label = PLANT_LABEL[plant_type]
        if level >= RND_MAX_LEVEL:
            parts.append(f"{label}: fully researched (level {level} of {RND_MAX_LEVEL}).")
            continue
        guarantee = state.rnd_tries_to_guarantee(plant_type)
        sure = "the next try is certain" if guarantee == 0 else f"certain after {guarantee} more dead end(s) in a row"
        parts.append(
            f"{label}: level {level} of {RND_MAX_LEVEL}, a try costs {state.rnd_cost(plant_type):.0f}, odds "
            f"{state.rnd_odds(plant_type) * 100:.0f}% ({sure})."
        )
    text = " ".join(parts)
    if state.rnd_message:
        text += " " + state.rnd_message
    return text


def render_rnd():
    state = runstate.state
    document.getElementById("rnd-text").innerText = rnd_text(state)
    total = sum(state.rnd_levels.values())
    document.getElementById("rnd-summary").innerText = f"R&D lab: {total} breakthrough(s)" if total else "R&D lab"
    for plant_type in RND_TYPES:
        button = document.getElementById(f"rnd-{plant_type}-button")
        full = state.rnd_levels[plant_type] >= RND_MAX_LEVEL
        button.innerText = (
            f"{PLANT_LABEL[plant_type]}: done" if full
            else f"Research {PLANT_LABEL[plant_type]} ({state.rnd_cost(plant_type):.0f}, {state.rnd_odds(plant_type) * 100:.0f}%)"
        )
        button.disabled = not state.can_invest_rnd(plant_type)
        button.title = "A dead end refunds half the spend and raises the next try's odds."
