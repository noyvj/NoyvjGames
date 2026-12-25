"""R4-PS-24: colony tales. Three sentences each, written from what really happened in your game (which world, how many
machines stood there) and kept in a book. A tale, once written, stays."""

from sol_ft import campaign_only, field, state, tick_hooks, view
from sol_rules import PLANET_DISPLAY_NAMES, PLANETS, planet_state

# A detail each world brings to its own tales.
PLACES = {
    "Earth": ("the canteen", "rain"), "Mars": ("the ice shed", "red dust"), "Moon": ("the landing pad", "grey grit"),
    "Venus": ("the pressure hut", "yellow haze"), "AsteroidBelt": ("the tether station", "drifting rock"),
    "Pluto": ("the heated room", "pink frost"), "JupiterMoons": ("the radiation shelter", "the big red storm"),
    "SaturnMoons": ("the orange dome", "the rings"),
}
# kind: (title, test on the world's state, three sentences)
TALES = {
    "first": ("The first machine on {world}", lambda s: s["generator_count"] >= 1,
              "The first machine on {world} started with a cough. Somebody in {place} applauded and then pretended they had not. "
              "It has not stopped since, which is more than can be said for the applause."),
    "dry": ("The day {world} ran dry", lambda s: s["ecology_health"] <= 0,
            "On the day {world} ran dry, {n} machines stood in {weather} and not one of them turned. The crew sat in {place} and "
            "counted spare Recyclers. By evening somebody had drawn a plan on the back of a ration card."),
    "green": ("The year {world} turned green", lambda s: s["terraform_progress"] >= 100,
              "The year {world} turned green, {n} machines were still humming at the edges of it. People walked out of {place} "
              "without a suit and stood very still. Nobody said anything sensible for almost an hour."),
    "half": ("Halfway on {world}", lambda s: s["terraform_progress"] >= 50,
             "Halfway through the work on {world}, {weather} started to look temporary. A child in {place} asked what colour "
             "it used to be. Three adults gave three different answers, all of them confident."),
    "ship": ("The first ship from {world}", lambda s: bool(s["trade_routes"]),
             "The first ship left {world} with {n} machines' worth of cargo and one personal parcel. The parcel was not on any "
             "manifest. It arrived before the cargo did, and nobody in {place} will say how."),
}
TALE_IDS = [f"{kind}:{world}" for kind in TALES for world in PLANETS]


def _clean(value):
    """[[id, machines at the time], ...]"""
    if not isinstance(value, list):
        return None
    out, seen = [], set()
    for entry in value:
        if (isinstance(entry, list) and len(entry) == 2 and entry[0] in TALE_IDS and entry[0] not in seen
                and type(entry[1]) is int and 0 <= entry[1] < 10 ** 9):
            seen.add(entry[0])
            out.append(list(entry))
    return out


field("tales", list, _clean)


@campaign_only
def check_tales():
    written = {entry[0] for entry in state["tales"]}
    for world in PLANETS:
        here = planet_state[world]
        for kind, (_title, met, _text) in TALES.items():
            if f"{kind}:{world}" not in written and met(here):
                state["tales"].append([f"{kind}:{world}", int(here["generator_count"])])


tick_hooks.append(check_tales)


def tale(entry):
    tale_id, machines = entry
    kind, _, world = tale_id.partition(":")
    title, _met, text = TALES[kind]
    place, weather = PLACES[world]
    return {"title": title.format(world=PLANET_DISPLAY_NAMES.get(world, world)),
            "text": text.format(world=PLANET_DISPLAY_NAMES.get(world, world), n=machines, place=place, weather=weather)}


def _tale_data():
    check_tales()
    return {"total": len(TALE_IDS), "tales": [tale(e) for e in reversed(state["tales"])]}


view("tales", _tale_data)
