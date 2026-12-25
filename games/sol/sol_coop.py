"""R4-PS-19: a two-player split, passed back and forth as a link (no server, no chat). The Miner runs two worlds and
may only build Miners; the Keeper runs the other two and may only build Recyclers. Either may build on any of the
four worlds, paying from their own two, and either may send stock across. Turns are taken whenever you like."""

from sol_ft import clean_int, field, refuse, state, view

ROLES = ("Miner", "Keeper")
WORLD_NAMES = ("Earth", "Mars", "Moon", "Venus")
OWNER = (0, 0, 1, 1)
PRICE = 40
SHIP = 20
ACTIONS = 2
GOAL_STOCK = 600
GOAL_ECOLOGY = 50


def new_game():
    return {"turn": 0, "left": ACTIONS, "worlds": [[60, 80, 0, 0] for _w in WORLD_NAMES]}  # stock, ecology, miners, recyclers


def encode(game):
    return f"C1.{game['turn']}.{game['left']}." + ".".join("_".join(str(int(v)) for v in w) for w in game["worlds"])


def decode(text):
    """The game a code or invite link describes, or None."""
    code = str(text).strip().split("coop=")[-1]
    parts = code.split(".")
    if len(code) > 200 or len(parts) != 7 or parts[0] != "C1":
        return None
    try:
        turn, left = int(parts[1]), int(parts[2])
        worlds = [[int(v) for v in part.split("_")] for part in parts[3:]]
    except ValueError:
        return None
    limits = (99999, 100, 99, 99)
    if not (0 <= turn < 10_000 and 0 <= left <= ACTIONS):
        return None
    if not all(len(w) == 4 and all(0 <= v <= top for v, top in zip(w, limits)) for w in worlds):
        return None
    return {"turn": turn, "left": left, "worlds": worlds}


field("coop", str, lambda v: v if isinstance(v, str) and decode(v) else None)
field("coop_best", lambda: 0, clean_int(10_000))


def current():
    return decode(state["coop"]) or new_game()


def role_of(game):
    return game["turn"] % 2


def won(game):
    return sum(w[0] for w in game["worlds"]) >= GOAL_STOCK and all(w[1] >= GOAL_ECOLOGY for w in game["worlds"])


def _purse(game, role, amount):
    """The role's richer world, if it can pay."""
    best = max((i for i in range(4) if OWNER[i] == role), key=lambda i: game["worlds"][i][0])
    return best if game["worlds"][best][0] >= amount else None


def build(game, index):
    """The Miner adds a Miner, the Keeper a Recycler. False when it cannot be done."""
    role = role_of(game)
    purse = _purse(game, role, PRICE)
    if game["left"] <= 0 or purse is None or not 0 <= index < 4 or won(game):
        return False
    game["worlds"][purse][0] -= PRICE
    game["worlds"][index][2 + role] = min(99, game["worlds"][index][2 + role] + 1)
    game["left"] -= 1
    return True


def ship(game, index):
    """Send stock from your world `index` to the partner's poorer world."""
    role = role_of(game)
    if game["left"] <= 0 or not 0 <= index < 4 or OWNER[index] != role or game["worlds"][index][0] < SHIP or won(game):
        return False
    target = min((i for i in range(4) if OWNER[i] != role), key=lambda i: game["worlds"][i][0])
    game["worlds"][index][0] -= SHIP
    game["worlds"][target][0] += SHIP
    game["left"] -= 1
    return True


def end_turn(game):
    for world in game["worlds"]:
        stock, ecology, miners, recyclers = world
        output = 0 if ecology <= 0 else 0.75 if ecology < 10 else 1
        world[0] = min(99999, int(stock + miners * 10 * output))
        world[1] = max(0, min(100, ecology + recyclers * 20 - miners * 10))
    game["turn"] += 1
    game["left"] = ACTIONS


def _apply(move, text):
    game = current()
    if won(game) or not text.isdigit() or not move(game, int(text)):
        return refuse("That cannot be done this turn.")
    state["coop"] = encode(game)
    return ""


def _pass(_text):
    game = current()
    if won(game):
        return refuse("Already won. Start a new one when you like.")
    end_turn(game)
    state["coop"] = encode(game)
    if won(game):
        turns = game["turn"]
        state["coop_best"] = turns if not state["coop_best"] else min(turns, state["coop_best"])
        return f"Balanced! Both goals met in {turns} turns."
    return f"Turn passed to the {ROLES[role_of(game)]}. Send them the link."


def _join(text):
    game = decode(text)
    if game is None:
        return refuse("That link does not hold a shared game.")
    state["coop"] = encode(game)
    return f"Joined at turn {game['turn'] + 1}."


def _new(_text):
    state["coop"] = encode(new_game())
    return "A new shared system."


def _coop_data():
    game = current()
    return {
        "turn": game["turn"] + 1, "left": game["left"], "role": role_of(game), "roles": list(ROLES), "code": encode(game),
        "won": won(game), "best": state["coop_best"], "goalStock": GOAL_STOCK, "goalEcology": GOAL_ECOLOGY,
        "total": sum(w[0] for w in game["worlds"]), "price": PRICE, "ship": SHIP,
        "worlds": [{"name": WORLD_NAMES[i], "owner": OWNER[i], "stock": w[0], "ecology": w[1], "miners": w[2],
                    "recyclers": w[3]} for i, w in enumerate(game["worlds"])],
    }


view("coop", _coop_data, build=lambda t: _apply(build, t), ship=lambda t: _apply(ship, t), end=_pass, join=_join, new=_new)
