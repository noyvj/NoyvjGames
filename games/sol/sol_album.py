"""R4-PS-11: the build sticker album. A page per world; a sticker for each building, route and ship you have made.
Stickers stay when a world is reset or after a prestige."""

from sol_depot import shipment_hooks
from sol_ft import campaign_only, clean_ids, field, state, tick_hooks, view
from sol_rules import GAS_GIANT_BODIES, PLANETS, planet_state
from sol_why import name_of


def page_of(world):
    """[(sticker id, words)] for one world."""
    cfg = PLANETS[world]
    stickers = [(f"gen:{world}", cfg["generator_singular"]), (f"rec:{world}", "Recycler")]
    if world in GAS_GIANT_BODIES:
        stickers.append((f"sky:{world}", "Sky City"))
    stickers += [(f"route:{world}:{other}", f"Route to {name_of(other)}") for other in PLANETS if other != world]
    stickers += [(f"depot:{world}", "Depot ship"), (f"relief:{world}", "Relief ship")]
    return stickers


ALL_STICKERS = [sticker for world in PLANETS for sticker, _words in page_of(world)]
RELIEF_HOME = {}  # request id -> the world it ships from; filled by sol_relief

field("stickers", list, clean_ids(ALL_STICKERS))


@campaign_only
def add_sticker(sticker):
    if sticker in ALL_STICKERS and sticker not in state["stickers"]:
        state["stickers"].append(sticker)


@campaign_only
def check_album():
    for world in PLANETS:
        here = planet_state[world]
        if here["generator_count"] > 0:
            add_sticker(f"gen:{world}")
        if here["recycler_count"] > 0:
            add_sticker(f"rec:{world}")
        if here.get("sky_city_count", 0) > 0:
            add_sticker(f"sky:{world}")
        for other, count in here["trade_routes"].items():
            if count > 0:
                add_sticker(f"route:{world}:{other}")
    for request_id in state.get("relief_done", []):
        if request_id in RELIEF_HOME:
            add_sticker(f"relief:{RELIEF_HOME[request_id]}")


tick_hooks.append(check_album)
shipment_hooks.append(lambda world: add_sticker(f"depot:{world}"))


def _album_data():
    check_album()
    have = set(state["stickers"])
    return {
        "found": len(have), "total": len(ALL_STICKERS), "percent": len(have) * 100 // len(ALL_STICKERS),
        "pages": [{"key": world, "name": name_of(world),
                   "stickers": [{"text": words, "kind": sticker.split(":")[0], "has": sticker in have}
                                for sticker, words in page_of(world)]} for world in PLANETS],
    }


view("album", _album_data)
