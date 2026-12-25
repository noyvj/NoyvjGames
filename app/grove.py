"""R4-PC-13: the shared grove (rules and queries). routes_grove.py owns the routes.

Two players tend one 4x4 grove by invite code. Seat 1 owns the west half (columns A and B), seat 2 the east half
(C and D). A player plants and tends only their own half and may send one kind of help a day across the border to the
other. The server owns the grove; a browser only ever sends a word from a fixed list and a plot number. No free text
and no names. Nothing withers or is lost by staying away: the daily allowance simply starts again (UTC).
"""

import copy
from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

import invite_codes
from models import GroveMember, GroveWorld

SIDE = 4
PLOTS = SIDE * SIDE
SEATS = 2
GROWN = 3               # 0 bare, 1 sapling, 2 young tree, 3 grown
ACTS_PER_DAY = 3
HELPS_PER_DAY = 1
MAX_GROVES = 3          # per account
MAX_ROWS = 5000         # groves on the whole server
LOG_LENGTH = 12
ACTIONS = ("plant", "tend")
HELPS = ("water", "seedling", "nest")
START_SAPLINGS = (0, 3, 9, 10)


def today() -> date:
    """The current UTC date (tests replace this)."""
    return datetime.now(timezone.utc).date()


def owner_seat(plot: int) -> int:
    return 1 if plot % SIDE < SIDE // 2 else 2


def plot_name(index: int) -> str:
    return "ABCD"[index % SIDE] + str(index // SIDE + 1)


def new_state() -> dict:
    return {"plots": [{"g": 1 if i in START_SAPLINGS else 0, "n": False} for i in range(PLOTS)],
            "log": [], "helps": [0, 0]}


def fits(state: dict, action: str, plot: int) -> bool:
    if not 0 <= plot < PLOTS:
        return False
    cell = state["plots"][plot]
    if action in ("plant", "seedling"):
        return cell["g"] == 0
    if action in ("tend", "water"):
        return 0 < cell["g"] < GROWN
    if action == "nest":
        return cell["g"] == GROWN and not cell["n"]
    return False


def apply(state: dict, seat: int, action: str, plot: int, day: str) -> dict:
    """A new state with one checked move made (the caller has tested `fits` and whose half the plot is in)."""
    state = copy.deepcopy(state)
    cell = state["plots"][plot]
    if action == "nest":
        cell["n"] = True
    else:
        cell["g"] += 1
    if action in HELPS:
        state["helps"][seat - 1] += 1
    state["log"] = (state["log"] + [{"day": day, "seat": seat, "action": action, "plot": plot}])[-LOG_LENGTH:]
    return state


def used(member: GroveMember, day: str) -> tuple:
    """(own actions, helps) this member has used on `day`."""
    if member.day != day:
        return 0, 0
    return member.acts_used or 0, member.helps_used or 0


def spend(member: GroveMember, day: str, helped: bool) -> None:
    acts, helps = used(member, day)
    member.day, member.acts_used, member.helps_used = day, acts + (0 if helped else 1), helps + (1 if helped else 0)


# -- queries ----------------------------------------------------------------------------------
def lock_grove(db: Session, **where) -> Optional[GroveWorld]:
    """The grove, freshly read and row-locked until the next commit (sqlite ignores the lock)."""
    return db.query(GroveWorld).filter_by(**where).populate_existing().with_for_update().first()


def members_of(db: Session, grove_id: str) -> list:
    return db.query(GroveMember).filter(GroveMember.grove_id == grove_id).populate_existing().order_by(
        GroveMember.seat).all()


def memberships_of(db: Session, user_id: str) -> list:
    return db.query(GroveMember).filter(GroveMember.user_id == user_id).order_by(GroveMember.grove_id).all()


def view(grove: GroveWorld, members: list, user_id: str, now: date) -> dict:
    """What one member may see: the plots and who did what as "you" or "partner". Never a name or account id."""
    state = grove.state
    me = next(m for m in members if m.user_id == user_id)
    partner = next((m for m in members if m.user_id != user_id), None)
    acts, helps = used(me, now.isoformat())
    return {
        "id": grove.id,
        "code": invite_codes.show_code(grove.code) if partner is None else None,
        "seat": me.seat,
        "partner_joined": partner is not None,
        "acts_left": ACTS_PER_DAY - acts,
        "helps_left": HELPS_PER_DAY - helps,
        "grown": sum(1 for p in state["plots"] if p["g"] == GROWN),
        "helps_sent": state["helps"][me.seat - 1],
        "helps_received": state["helps"][2 - me.seat],
        "plots": [
            {"name": plot_name(i), "growth": p["g"], "nest": p["n"], "yours": owner_seat(i) == me.seat}
            for i, p in enumerate(state["plots"])
        ],
        "log": [
            {"day": e["day"], "who": "you" if e["seat"] == me.seat else "partner", "action": e["action"],
             "plot_name": plot_name(e["plot"])}
            for e in state["log"]
        ],
    }


def leave(db: Session, grove: GroveWorld, user_id: str) -> None:
    """Take one account out. An empty grove is deleted, otherwise the code changes so another friend can be invited.
    The caller holds the row lock and commits."""
    db.query(GroveMember).filter(GroveMember.grove_id == grove.id, GroveMember.user_id == user_id).delete(
        synchronize_session=False)
    if not members_of(db, grove.id):
        db.query(GroveWorld).filter(GroveWorld.id == grove.id).delete(synchronize_session=False)
    else:
        grove.code = invite_codes.new_code(db, GroveWorld.code)
        db.flush()


def export_block(db: Session, user_id: str) -> list:
    """Account export: each shared grove this account is in, as the player sees it (no partner name)."""
    result = []
    for row in memberships_of(db, user_id):
        grove = db.query(GroveWorld).filter(GroveWorld.id == row.grove_id).first()
        if grove is not None:
            entry = view(grove, members_of(db, grove.id), user_id, today())
            del entry["id"]
            result.append(entry)
    return result


def delete_for(db: Session, user_id: str) -> int:
    """Account deletion: leave every grove. The caller commits."""
    rows = memberships_of(db, user_id)
    for row in rows:
        grove = lock_grove(db, id=row.grove_id)
        if grove is not None:
            leave(db, grove, user_id)
    db.query(GroveMember).filter(GroveMember.user_id == user_id).delete(synchronize_session=False)
    return len(rows)
