"""R4-PS-7: the number shelf. A small plaque for each named size, the first time your lifetime gathering reaches it."""

import sol_runstate as runstate
from sol_ft import campaign_only, clean_ids, field, state, tick_hooks, view

# (name, power of ten, note)
SIZES = [
    ("Thousand", 3, "A thousand seconds is under seventeen minutes."),
    ("Million", 6, "A million seconds is about eleven and a half days."),
    ("Billion", 9, "A billion seconds is nearly thirty-two years."),
    ("Trillion", 12, "A trillion seconds ago there were no cities and no writing."),
    ("Quadrillion", 15, "A quadrillion seconds is about thirty-two million years."),
    ("Quintillion", 18, "Some estimates put Earth's grains of sand near seven quintillion."),
    ("Sextillion", 21, "A litre of water holds tens of septillions of atoms, so keep going."),
    ("Septillion", 24, "Earth weighs about six septillion kilograms."),
    ("Octillion", 27, "A human body holds a few octillion atoms."),
    ("Nonillion", 30, "The Sun weighs about two nonillion kilograms."),
    ("Decillion", 33, "Nothing in the solar system needs this word. You have it anyway."),
]

field("plaques", list, clean_ids([name for name, _p, _n in SIZES]))


def lifetime_total():
    return (runstate.lifetime_resources_mined_by_click + runstate.lifetime_resources_generated_by_automation
            + state.get("sum_bonus", 0))


@campaign_only
def check_shelf():
    total = lifetime_total()
    for name, power, _note in SIZES:
        if name not in state["plaques"] and total >= 10 ** power:
            state["plaques"].append(name)


tick_hooks.append(check_shelf)


def _shelf_data():
    check_shelf()
    ahead = [(name, power) for name, power, _n in SIZES if name not in state["plaques"]]
    return {
        "earned": [{"name": n, "power": p, "note": note} for n, p, note in SIZES if n in state["plaques"]],
        "total": len(SIZES), "gathered": float(lifetime_total()),
        "next": {"name": ahead[0][0], "power": ahead[0][1]} if ahead else None,
    }


view("shelf", _shelf_data)
