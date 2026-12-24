"""Z-16: the co-op world (rules and queries). COOP-MERGE-RULES.md is the specification; routes_coop.py owns the routes.

The server owns the forest. A player only ever sends one turn (an action and a plot number), so nothing a browser
sends can overwrite the world. No free text, no names, no matchmaking.
"""

import copy
import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from models import CoopMember, CoopWorld

SIDE = 5
PLOTS = SIDE * SIDE
SEATS = 2
MAX_WORLDS = 3          # per account
MAX_AGE = 30
REPLANT_DAYS = 4
MAX_CATCH_UP = 60       # days replayed after a long absence
LOG_DAYS = 7
ACTIONS = ("tend", "replant", "clear")          # gentlest first: the order that settles a clash
NEEDS = {"tend": "forest", "replant": "bare", "clear": "forest"}
# 32 symbols (no 0/O/1/I), 12 of them: 60 bits, far past guessing with the join limiters in front of it.
CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
CODE_LENGTH = 12


def today() -> date:
    """The current UTC date (tests replace this)."""
    return datetime.now(timezone.utc).date()


# -- codes ------------------------------------------------------------------------------------
def new_code(db: Session) -> str:
    for _ in range(8):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if db.query(CoopWorld.id).filter(CoopWorld.code == code).first() is None:
            return code
    raise RuntimeError("could not make a unique co-op code")


def clean_code(text) -> Optional[str]:
    if not isinstance(text, str):
        return None
    code = "".join(ch for ch in text.upper() if ch not in " -")
    if len(code) != CODE_LENGTH or any(ch not in CODE_ALPHABET for ch in code):
        return None
    return code


def show_code(code: str) -> str:
    return "-".join(code[i:i + 4] for i in range(0, len(code), 4))


# -- the forest (pure) ------------------------------------------------------------------------
def plot_name(index: int) -> str:
    return "ABCDE"[index % SIDE] + str(index // SIDE + 1)


def new_state(day: date) -> dict:
    return {"day": day.isoformat(), "income": 0, "log": [],
            "plots": [{"s": "forest", "age": 0, "clears": 0, "days": 0} for _ in range(PLOTS)]}


def worth(plot: dict) -> float:
    if plot["s"] != "forest":
        return 0.0
    return round((1 + 0.2 * plot["age"]) * max(0.4, 0.8 ** plot["clears"]), 2)


def standing(state: dict) -> float:
    return round(sum(worth(p) for p in state["plots"]), 2)


def fits(state: dict, action: str, plot: int) -> bool:
    return action in NEEDS and 0 <= plot < PLOTS and state["plots"][plot]["s"] == NEEDS[action]


def resolve_day(state: dict, turns: dict) -> None:
    """Merge one day in place. `turns` is {seat: (action, plot)}; both are resolved from the forest as it stood, so
    their order does not matter. Then the forest grows one day and the day moves on."""
    wanted: dict = {}
    for seat, (action, plot) in sorted(turns.items()):
        if fits(state, action, plot):
            wanted.setdefault(plot, []).append((seat, action))
    moves, replanted, finished = [], set(), set()
    for plot, asked in sorted(wanted.items()):
        winner = min((action for _seat, action in asked), key=ACTIONS.index)
        for seat, action in asked:
            moves.append({"seat": seat, "action": action, "plot": plot, "set_aside": action != winner})
        cell = state["plots"][plot]
        if winner == "tend":
            cell["age"] = min(MAX_AGE, cell["age"] + 2)
        elif winner == "replant":
            cell.update(s="replanting", days=REPLANT_DAYS, age=0)
            replanted.add(plot)
        else:
            state["income"] = round(state["income"] + worth(cell), 2)
            cell.update(s="bare", age=0, days=0, clears=cell["clears"] + 1)
    for index, cell in enumerate(state["plots"]):
        if cell["s"] == "replanting" and index not in replanted:
            cell["days"] -= 1
            if cell["days"] <= 0:
                cell.update(s="forest", days=0, age=0)
                finished.add(index)
        if cell["s"] == "forest" and index not in finished:
            cell["age"] = min(MAX_AGE, cell["age"] + 1)
    if moves:
        state["log"] = (state["log"] + [{"day": state["day"], "moves": moves}])[-LOG_DAYS:]
    state["day"] = (date.fromisoformat(state["day"]) + timedelta(days=1)).isoformat()


def settle(world: CoopWorld, members: list, now: date) -> None:
    """Merge every day that is due (see "Merging a day"). The caller holds the world's row lock and commits."""
    if date.fromisoformat(world.state["day"]) > now:
        return
    state = copy.deepcopy(world.state)
    merged = 0
    while date.fromisoformat(state["day"]) <= now:
        day = state["day"]
        turns = {m.seat: (m.turn_action, m.turn_plot) for m in members if m.turn_day == day}
        if day == now.isoformat() and not (len(members) == SEATS and len(turns) == SEATS):
            break
        resolve_day(state, turns)
        for member in members:
            if member.turn_day == day:
                member.turn_day = member.turn_action = member.turn_plot = None
        merged += 1
        if merged >= MAX_CATCH_UP and date.fromisoformat(state["day"]) < now:
            state["day"] = now.isoformat()
    if merged:
        world.state = state   # a new object, so the JSON column is written


# -- queries ----------------------------------------------------------------------------------
def lock_world(db: Session, **where) -> Optional[CoopWorld]:
    """The world, freshly read and row-locked until the next commit (sqlite ignores the lock)."""
    return db.query(CoopWorld).filter_by(**where).populate_existing().with_for_update().first()


def members_of(db: Session, world_id: str) -> list:
    return db.query(CoopMember).filter(CoopMember.world_id == world_id).populate_existing().order_by(CoopMember.seat).all()


def memberships_of(db: Session, user_id: str) -> list:
    """This account's memberships, in world id order (so two requests never lock worlds in opposite orders)."""
    return db.query(CoopMember).filter(CoopMember.user_id == user_id).order_by(CoopMember.world_id).all()


def view(world: CoopWorld, members: list, user_id: str, now: date) -> dict:
    """What one member may see: never a name, and never the partner's waiting turn (only that there is one)."""
    state = world.state
    me = next(m for m in members if m.user_id == user_id)
    partner = next((m for m in members if m.user_id != user_id), None)
    mine = None
    if me.turn_day == state["day"]:
        mine = {"action": me.turn_action, "plot": me.turn_plot, "plot_name": plot_name(me.turn_plot)}
    return {
        "id": world.id,
        "code": show_code(world.code) if partner is None else None,
        "day": state["day"],
        "merged_today": date.fromisoformat(state["day"]) > now,
        "your_turn": mine,
        "partner_joined": partner is not None,
        "partner_played": partner is not None and partner.turn_day == state["day"],
        "income": state["income"],
        "standing": standing(state),
        "plots": [
            {"name": plot_name(i), "state": p["s"], "age": p["age"], "clears": p["clears"], "days": p["days"],
             "worth": worth(p)}
            for i, p in enumerate(state["plots"])
        ],
        "log": [
            {"day": entry["day"], "moves": [
                {"who": "you" if m["seat"] == me.seat else "partner", "action": m["action"],
                 "plot_name": plot_name(m["plot"]), "set_aside": m["set_aside"]}
                for m in entry["moves"]
            ]}
            for entry in state["log"]
        ],
    }


def leave(db: Session, world: CoopWorld, user_id: str) -> None:
    """Take one account out (and its waiting turn). An empty world is deleted, otherwise the code changes so another
    player can be invited. The caller holds the row lock and commits."""
    db.query(CoopMember).filter(CoopMember.world_id == world.id, CoopMember.user_id == user_id).delete(
        synchronize_session=False)
    if not members_of(db, world.id):
        db.query(CoopWorld).filter(CoopWorld.id == world.id).delete(synchronize_session=False)
    else:
        world.code = new_code(db)
        db.flush()


def export_block(db: Session, user_id: str) -> list:
    """Account export: each co-op world this account is in, as the player sees it (no partner name)."""
    result = []
    for row in memberships_of(db, user_id):
        world = db.query(CoopWorld).filter(CoopWorld.id == row.world_id).first()
        if world is not None:
            entry = view(world, members_of(db, world.id), user_id, today())
            del entry["id"]
            result.append(entry)
    return result


def delete_for(db: Session, user_id: str) -> int:
    """Account deletion: leave every world. The caller commits."""
    rows = memberships_of(db, user_id)
    for row in rows:
        world = lock_world(db, id=row.world_id)
        if world is not None:
            leave(db, world, user_id)
    db.query(CoopMember).filter(CoopMember.user_id == user_id).delete(synchronize_session=False)
    return len(rows)
