"""Earning and spending: new kinds of block, things for the home, places to work, seasons, habits and retiring a character.
Nothing bought is ever taken away, and nothing here costs real money."""

import day as planner
import people
import runs
import world
from blocks import BLOCKS, LOCKED_UNTIL_BOUGHT, lasting
from world import S, number

# id: (kind of thing, name, currency "o" output or "g" goodwill, price, what it does in words, bonuses)
UPGRADES = {
    "curtains": ("Blackout curtains", "o", 120, "Sleep gives back a little more energy.", {"sleep": 0.08}),
    "lamp": ("Sunrise lamp", "o", 140, "The body clock settles into a new routine faster.", {"entrain": 15}),
    "mattress": ("Better mattress", "o", 200, "Energy can fill a little higher.", {"ceiling": 6}),
    "kettle": ("A good kettle", "g", 25, "Meals cheer a little more.", {"mood_meal": 1}),
    "desklamp": ("Desk lamp", "o", 100, "Work earns a little more.", {"output": 0.08}),
    "bookshelf": ("Bookshelf", "o", 130, "Hobbies cheer a little more.", {"mood_hobby": 2}),
    "dogbed": ("A dog, with a bed", "g", 45, "Daylight walks are better with company.", {"mood_walk": 4}),
    "record": ("Record player", "g", 35, "Cozy rest is cozier.", {"mood_rest": 2}),
}
UNLOCKS = {"deep": ("o", 80), "meeting": ("o", 50), "cook": ("g", 20), "bath": ("o", 90)}
COMFORT = ("blanket", "mug", "photo", "cactus", "lights", "bear", "calendar", "plant", "radio", "teapot")
SLOTS = 6

HABITS = {
    "morning": ("Morning knack", "Daylight walks cheer more.", {"mood_walk": 3}),
    "nap": ("Nap talent", "Naps give back more energy.", {"nap": 0.5}),
    "cook": ("Slow cooker", "Meals give a little more energy.", {"energy_meal": 2}),
}

WORKPLACES = {
    "home": ("Home desk", None, 0, "No fixed hours. The kettle is very close.", [], 0.0),
    "office": ("The office, nine to five", "o", 60, "Weekdays have a commute and a fixed 9 to 5. Pay is a bit higher.",
               [("commute", 510, 30), ("work", 540, 480)], 0.12),
    "night": ("Night shift", "o", 150, "Weekdays run 22:00 to 06:00. The body clock will have to move. Pay is higher.",
              [("work", 1320, 480)], 0.25),
    "oncall": ("On call", "o", 100, "A meeting can land at a different time each weekday. Pay is a bit higher.", [], 0.18),
}
ONCALL_TIMES = (600, 840, 1140, 720, 960)
SEASONS = {"summer": ("Summer", "Long days."), "winter": ("Winter", "Short days: the peaks sit later, and daylight walks are worth more.")}
RETIRE_AT = 14


def _owned_loader(data):
    return world.id_list(tuple(UPGRADES) + LOCKED_UNTIL_BOUGHT + tuple(WORKPLACES) + COMFORT)(data)


def _wallet(data):
    if not isinstance(data, dict):
        return None
    return {k: number(data.get(k), 0, 10 ** 6, 0) for k in ("o", "g")}


def _placed(data):
    if not isinstance(data, dict):
        return None
    pick = world.id_list(tuple(UPGRADES) + COMFORT)
    return {char: (pick(items) or [])[:SLOTS] for char, items in data.items() if char in people.CAST}


world.keep("wallet", lambda: {"o": 0, "g": 0}, _wallet)
world.keep("owned", list, _owned_loader)
world.keep("placed", dict, _placed)
world.keep("workplace", lambda: "home", world.one_of(tuple(WORKPLACES)))
world.keep("season", lambda: "summer", world.one_of(tuple(SEASONS)))
world.keep("habits", list, world.id_list(tuple(HABITS)))
world.keep("legacy", lambda: 0, lambda v: number(v, 0, 10 ** 4))

HOME_PIECES = ("curtains", "lamp", "mattress", "kettle", "desklamp", "bookshelf", "dogbed", "record")
DEFAULT_PLACED = {"you": ["blanket", "mug"], "juno": ["calendar", "lights", "photo"], "teddy": ["blanket", "bear", "mug"],
                  "bram": ["teapot", "mug", "radio"], "ines": ["plant", "cactus", "photo"], "mags": ["radio", "teapot", "cactus"]}


def placed_for(char):
    found = S["placed"].get(char)
    return list(DEFAULT_PLACED[char] if found is None else found)


def has(item):
    return item in S["owned"] or item in COMFORT


def shop_on():
    """The sandbox has everything and keeps no money."""
    return S["mode"] != "sandbox"


def allowed_blocks():
    return set(LOCKED_UNTIL_BOUGHT) if S["mode"] in ("sandbox", "shift", "jetlag") else {k for k in LOCKED_UNTIL_BOUGHT if k in S["owned"]}


def fixed(char, run):
    if S["mode"] != "days":
        return []
    number_today = run["body"]["day"] + 1
    weekday = (number_today - 1) % 7
    if weekday >= 5:
        return []
    place = WORKPLACES[S["workplace"]]
    if S["workplace"] == "oncall":
        return [("meeting", ONCALL_TIMES[(number_today * 2 + weekday) % len(ONCALL_TIMES)], 60, "On call")]
    return [(kind, start, length, place[0]) for kind, start, length in place[4]]


def bonus(char, run):
    total = {}
    for item in S["owned"]:
        if item in UPGRADES:
            for key, value in UPGRADES[item][4].items():
                total[key] = total.get(key, 0) + value
    for habit in S["habits"]:
        for key, value in HABITS[habit][2].items():
            total[key] = total.get(key, 0) + value
    if "entrain" in total:
        total["entrain"] += 30
    if S["mode"] == "days":
        total["pay"] = WORKPLACES[S["workplace"]][5]
    if S["season"] == "winter":
        total["mood_walk"] = total.get("mood_walk", 0) + 3
    return total


def pay(char, run, before, day, report):
    if not shop_on():
        return
    S["wallet"]["o"] = min(10 ** 6, S["wallet"]["o"] + report["output"])
    S["wallet"]["g"] = min(10 ** 6, S["wallet"]["g"] + report["goodwill"])


def price_text(coin, price):
    return "%d %s" % (price, "Output" if coin == "o" else "Goodwill")


def buy(req):
    item = req.get("id")
    if item in UPGRADES:
        name, coin, price = UPGRADES[item][0], UPGRADES[item][1], UPGRADES[item][2]
    elif item in UNLOCKS:
        coin, price = UNLOCKS[item]
        name = BLOCKS[item]["label"]
    elif item in WORKPLACES and item != "home":
        name, coin, price = WORKPLACES[item][0], WORKPLACES[item][1], WORKPLACES[item][2]
    else:
        return False, "That is not for sale."
    if item in S["owned"]:
        return False, "You already have that."
    if S["wallet"][coin] < price:
        return False, "%s costs %s. You have %d so far." % (name, price_text(coin, price), S["wallet"][coin])
    S["wallet"][coin] -= price
    S["owned"].append(item)
    if item in UPGRADES:
        char, _run = planner.active()
        items = placed_for(char)
        if item != "curtains" and len(items) < SLOTS:
            S["placed"][char] = items + [item]
    return "%s is yours." % name


def place(req):
    item = req.get("id")
    char, _run = planner.active()
    if item not in UPGRADES and item not in COMFORT:
        return False, "There is no such thing."
    if not has(item):
        return False, "That is not yours yet."
    items = placed_for(char)
    if item in items:
        items.remove(item)
        S["placed"][char] = items
        return "Put away."
    if item == "curtains":
        return False, "The curtains are already hanging."
    if len(items) >= SLOTS:
        return False, "The room has six spots. Put something away first."
    S["placed"][char] = items + [item]
    return "Placed in the room."


def set_season(req):
    name = req.get("id")
    if name not in SEASONS:
        return False, "That is not a season."
    S["season"] = name
    return "%s. %s" % SEASONS[name]


def set_workplace(req):
    name = req.get("id")
    if name not in WORKPLACES:
        return False, "That is not a workplace."
    if name != "home" and name not in S["owned"]:
        return False, "Buy that job first."
    S["workplace"] = name
    return "%s. %s" % (WORKPLACES[name][0], WORKPLACES[name][3])


def habit(req):
    name = req.get("id")
    if name not in HABITS:
        return False, "That is not a habit."
    if name in S["habits"]:
        return False, "That habit is already kept."
    if S["legacy"] < 1:
        return False, "A habit costs one Legacy point. Retire a character after %d days to earn one." % RETIRE_AT
    S["legacy"] -= 1
    S["habits"].append(name)
    return "%s kept for everyone." % HABITS[name][0]


retired = []        # f() hooks: achievements listen here


def retire(_req):
    char, run = planner.active()
    if S["mode"] != "days":
        return False, "Retiring belongs to ordinary days."
    if run["body"]["day"] < RETIRE_AT:
        return False, "%s needs %d days of stories before retiring; %d so far." % (runs.name_of(char), RETIRE_AT, run["body"]["day"])
    S["runs"][runs.key_for("days", char)] = runs.fresh_run(char, "days")
    S["legacy"] += 1
    for hook in retired:
        hook()
    return "%s has a well earned rest. You gain a Legacy point, and a fresh first day begins. The home and everything in it stays." % runs.name_of(char)


def view_part(view, char, run):
    wallet = S["wallet"]
    goods = []
    for item, row in UPGRADES.items():
        goods.append({"id": item, "name": row[0], "about": row[3], "price": price_text(row[1], row[2]), "group": "For the home",
                      "owned": item in S["owned"], "can": wallet[row[1]] >= row[2]})
    for item, (coin, cost) in UNLOCKS.items():
        info = BLOCKS[item]
        goods.append({"id": item, "name": info["label"] + " block", "about": "A new kind of block, %s by default." % lasting(info["default"]),
                      "price": price_text(coin, cost), "group": "New things to do", "owned": item in S["owned"], "can": wallet[coin] >= cost})
    jobs = []
    for key, row in WORKPLACES.items():
        jobs.append({"id": key, "name": row[0], "about": row[3], "on": S["workplace"] == key, "owned": key == "home" or key in S["owned"],
                     "price": "" if key == "home" else price_text(row[1], row[2]), "can": key == "home" or wallet[row[1]] >= row[2]})
    items = placed_for(char)
    things = [{"id": t, "on": t in items} for t in tuple(u for u in UPGRADES if u in S["owned"] and u != "curtains") + COMFORT]
    import art
    for entry in things:
        entry["name"] = art.ITEM_NAMES[entry["id"]]
    view["shop"] = {
        "open": shop_on(), "output": wallet["o"], "goodwill": wallet["g"], "goods": goods, "jobs": jobs,
        "seasons": [{"id": k, "name": v[0], "about": v[1], "on": S["season"] == k} for k, v in SEASONS.items()],
        "habits": [{"id": k, "name": v[0], "about": v[1], "on": k in S["habits"]} for k, v in HABITS.items()],
        "legacy": S["legacy"], "retire_ready": S["mode"] == "days" and run["body"]["day"] >= RETIRE_AT, "retire_at": RETIRE_AT,
    }
    view["home"] = {"things": things, "placed": items, "slots": SLOTS}


planner.allowed_sources.append(allowed_blocks)
planner.fixed_sources.append(fixed)
planner.bonus_sources.append(bonus)
planner.after_run.append(pay)
ACTIONS = {"buy": buy, "place": place, "season": set_season, "workplace": set_workplace, "habit": habit, "retire": retire}
