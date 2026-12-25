"""Z-16: the co-op world under /users/me/coop (the rules are in coop.py and COOP-MERGE-RULES.md)."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StrictBool, StrictInt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import coop
from auth import get_current_user
from database import get_db
from models import CoopMember, CoopWorld, User
from rate_limits import _client_key, COOP_JOIN_LIMITER, COOP_JOIN_MISS_LIMITER, COOP_WRITE_LIMITER


router = APIRouter()

# One answer for "no such world" and "you are not in it".
NO_WORLD = "No such co-op forest."
# One answer for "no world has that code" and "that world is full".
BAD_CODE = "That invite code did not work."


class CoopCreateIn(BaseModel):
    opt_in: StrictBool = False


class CoopJoinIn(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    opt_in: StrictBool = False


class CoopTurnIn(BaseModel):
    action: Literal["tend", "replant", "clear"]
    plot: StrictInt = Field(ge=0, le=coop.PLOTS - 1)


def _brake(limiter, key: str) -> None:
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail="Too many co-op actions, try again later")
    limiter.record_failure(key)


def _require_opt_in(opt_in: bool) -> None:
    if not opt_in:
        raise HTTPException(status_code=400, detail="opt_in must be true: the server keeps the forest you share")


def _room_for_one_more(db: Session, user: User) -> None:
    if len(coop.memberships_of(db, user.id)) >= coop.MAX_WORLDS:
        raise HTTPException(status_code=409, detail="You are in too many co-op forests. Leave one first.")


def _settled_view(db: Session, world: CoopWorld, user_id: str) -> dict:
    """Merge whatever is due, build this member's view and save. The caller holds the world's row lock."""
    now = coop.today()
    members = coop.members_of(db, world.id)
    coop.settle(world, members, now)
    out = coop.view(world, members, user_id, now)
    db.commit()
    return out


def _my_world(db: Session, world_id: str, user: User) -> CoopWorld:
    """The locked world, only for a member of it."""
    world = coop.lock_world(db, id=world_id)
    if world is None or all(m.user_id != user.id for m in coop.members_of(db, world.id)):
        raise HTTPException(status_code=404, detail=NO_WORLD)
    return world


@router.get("/users/me/coop")
def list_my_coop_worlds(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    worlds = []
    for world_id in [row.world_id for row in coop.memberships_of(db, current_user.id)]:
        world = coop.lock_world(db, id=world_id)
        if world is not None and any(m.user_id == current_user.id for m in coop.members_of(db, world_id)):
            worlds.append(_settled_view(db, world, current_user.id))
    return {"worlds": worlds, "max_worlds": coop.MAX_WORLDS}


@router.post("/users/me/coop")
def create_coop_world(
    payload: CoopCreateIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _require_opt_in(payload.opt_in)
    _brake(COOP_WRITE_LIMITER, current_user.id)
    _room_for_one_more(db, current_user)
    world = CoopWorld(code=coop.new_code(db), state=coop.new_state(coop.today()))
    db.add(world)
    db.flush()
    db.add(CoopMember(world_id=world.id, user_id=current_user.id, seat=1))
    db.flush()
    return _settled_view(db, world, current_user.id)


@router.post("/users/me/coop/join")
def join_coop_world(
    payload: CoopJoinIn,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Join with an invite code. Every try counts against the account; a wrong code also against the address."""
    response.headers["Cache-Control"] = "no-store"
    _require_opt_in(payload.opt_in)
    where = _client_key(request)
    if COOP_JOIN_MISS_LIMITER.blocked(where):
        raise HTTPException(status_code=429, detail="Too many wrong codes, try again later")
    _brake(COOP_JOIN_LIMITER, current_user.id)
    code = coop.clean_code(payload.code)
    world = coop.lock_world(db, code=code) if code else None
    members = coop.members_of(db, world.id) if world is not None else []
    if world is not None and any(m.user_id == current_user.id for m in members):
        return _settled_view(db, world, current_user.id)   # already in: nothing changes
    if world is None or len(members) >= coop.SEATS:
        COOP_JOIN_MISS_LIMITER.record_failure(where)
        raise HTTPException(status_code=404, detail=BAD_CODE)
    _room_for_one_more(db, current_user)
    # Merge what was due while the first player was alone, before the newcomer takes a seat.
    coop.settle(world, members, coop.today())
    taken = {m.seat for m in members}
    seat = next(n for n in range(1, coop.SEATS + 1) if n not in taken)
    db.add(CoopMember(world_id=world.id, user_id=current_user.id, seat=seat))
    try:
        db.flush()
    except IntegrityError:   # two joins at once: the seat has gone
        db.rollback()
        raise HTTPException(status_code=404, detail=BAD_CODE)
    return _settled_view(db, world, current_user.id)


@router.post("/users/me/coop/{world_id}/turn")
def put_coop_turn(
    world_id: str,
    payload: CoopTurnIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Queue (or change) today's one turn. The day merges at once when both players have one waiting."""
    response.headers["Cache-Control"] = "no-store"
    world = _my_world(db, world_id, current_user)
    _brake(COOP_WRITE_LIMITER, current_user.id)
    now = coop.today()
    members = coop.members_of(db, world.id)
    coop.settle(world, members, now)
    if world.state["day"] != now.isoformat():
        db.commit()
        raise HTTPException(status_code=409, detail="Today has already been merged. Your next turn is after 00:00 UTC.")
    if not coop.fits(world.state, payload.action, payload.plot):
        db.commit()
        raise HTTPException(status_code=422, detail="That action does not fit that plot.")
    me = next(m for m in members if m.user_id == current_user.id)
    me.turn_day, me.turn_action, me.turn_plot = now.isoformat(), payload.action, payload.plot
    db.flush()
    return _settled_view(db, world, current_user.id)


@router.delete("/users/me/coop/{world_id}")
def leave_coop_world(
    world_id: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    world = _my_world(db, world_id, current_user)
    coop.leave(db, world, current_user.id)
    db.commit()
    return {"left": True}
