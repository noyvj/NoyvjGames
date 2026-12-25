"""R4-PS-1: relief requests from small outposts. A request waits as long as you like; sending it brings a thank-you
in the captain's log and a small permanent perk. Ignoring one costs nothing."""

from sol_econ import update_resource_display
from sol_ft import add_hook, clean_ids, field, refuse, state, view
from sol_rules import PLANETS, planet_state
from sol_story import line_sources, render_story_log, story_note
from sol_why import name_of, open_worlds

# (id, outpost, resource world, amount, perk kind, perk world, factor, perk words, thanks)
REQUESTS = [
    ("tharsis", "Tharsis Clinic", "Earth", 120, "restore", "Earth", 1.03, "Recyclers on Earth restore 3% more",
     "Tharsis Clinic has its filters. A child there drew you as a very square spaceship."),
    ("shackleton", "Shackleton Camp", "Mars", 80, "yield", "Moon", 1.02, "2% more Regolith",
     "Shackleton Camp has water again and has named its kettle after you."),
    ("tycho", "Tycho Weather Post", "Moon", 80, "yield", "Mars", 1.02, "2% more Water Ice",
     "The Tycho post sends bricks' worth of thanks and one forecast: grey."),
    ("maxwell", "Maxwell Balloon Station", "Earth", 300, "decay", "Venus", 0.97, "Venus loses ecology 3% slower",
     "The balloon station is still aloft. They say they will try to stay that way."),
    ("juno", "Juno Survey Raft", "AsteroidBelt", 100, "generator_cost", "Earth", 0.97, "Auto-Miners 3% cheaper",
     "Juno raft has its spares. They fixed the winch and kept one bolt as a souvenir."),
    ("pluto", "Pluto Station", "Mars", 200, "yield", "Pluto", 1.03, "3% more Tholins",
     "Pluto Station has its Water Ice. The message took hours to arrive and was worth it."),
    ("galileo", "Galileo Relay", "JupiterMoons", 120, "route_cost", "Mars", 0.95, "trade routes from Mars 5% cheaper",
     "Galileo Relay is talking again, mostly about soup."),
    ("huygens", "Huygens Hut", "SaturnMoons", 120, "terraform", "Moon", 1.03, "the Moon terraforms 3% faster",
     "Huygens Hut is warm. Its one resident reports the view is still very orange."),
    ("herschel", "Herschel Outpost", "Venus", 150, "recycler_cost", "Mars", 0.97, "Recyclers on Mars 3% cheaper",
     "Herschel Outpost can breathe without complaining. Briefly."),
    ("kuiper", "Kuiper Lantern", "Pluto", 150, "yield", "Earth", 1.02, "2% more Iron",
     "The Kuiper Lantern is lit. Nobody needed it, and everybody is glad."),
]
REQUEST_BY_ID = {r[0]: r for r in REQUESTS}
NEEDS_WORLD = {"tharsis": "Mars", "kuiper": "Pluto"}  # asked for only once this world is open too

field("relief_done", list, clean_ids(REQUEST_BY_ID))

for _id, _outpost, _from, _amount, _kind, _world, _factor, _words, _thanks in REQUESTS:
    add_hook(_kind, f"Thanks from {_outpost}",
             lambda planet, i=_id, w=_world, m=_factor: m if planet == w and i in state["relief_done"] else 1)

line_sources["relief"] = lambda key: REQUEST_BY_ID[key][8] if key in REQUEST_BY_ID else None


def waiting():
    """Requests that can be answered or are still to come."""
    opened = open_worlds()
    return [r for r in REQUESTS
            if r[0] not in state["relief_done"] and r[2] in opened and NEEDS_WORLD.get(r[0], r[2]) in opened]


def _send(request_id):
    request = next((r for r in waiting() if r[0] == request_id), None)
    if request is None:
        return refuse("Nobody is asking for that.")
    _id, outpost, world, amount = request[:4]
    store = planet_state[world]
    if store["resource_count"] < amount:
        return refuse(f"It needs {amount} {PLANETS[world]['resource_name']}.")
    store["resource_count"] -= amount
    state["relief_done"].append(request_id)
    story_note(f"relief:{request_id}")
    render_story_log()
    update_resource_display(world)
    return f"Sent to {outpost}. {request[8]}"


def _relief_data():
    return {
        "waiting": [{"id": r[0], "outpost": r[1], "world": name_of(r[2]), "amount": r[3],
                     "resource": PLANETS[r[2]]["resource_name"], "perk": r[7],
                     "can": planet_state[r[2]]["resource_count"] >= r[3]} for r in waiting()],
        "done": [{"id": r[0], "outpost": r[1], "perk": r[7], "thanks": r[8]} for r in REQUESTS if r[0] in state["relief_done"]],
        "total": len(REQUESTS),
    }


view("relief", _relief_data, send=_send)
