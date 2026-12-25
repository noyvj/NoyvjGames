"""R4-PC-13: the shared grove under /users/me/grove (the rules are in grove.py)."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import grove
import invite_codes
from auth import get_current_user
from database import get_db
from models import GroveMember, GroveWorld, User
from rate_limits import _client_key, GROVE_JOIN_LIMITER, GROVE_JOIN_MISS_LIMITER, GROVE_WRITE_LIMITER


router = APIRouter()

# One answer for "no such grove" and "you are not in it".
NO_GROVE = "No such shared grove."
# One answer for "no grove has that code" and "that grove already has two".
BAD_CODE = "That invite did not work."


class GroveCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opt_in: StrictBool = False


class GroveJoinIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: StrictStr = Field(min_length=1, max_length=40)
    opt_in: StrictBool = False


class GroveActIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["plant", "tend"]
    plot: StrictInt = Field(ge=0, le=grove.PLOTS - 1)


class GroveHelpIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["water", "seedling", "nest"]
    plot: StrictInt = Field(ge=0, le=grove.PLOTS - 1)


def _brake(limiter, key: str) -> None:
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail="Too many grove actions, try again later")
    limiter.record_failure(key)


def _require_opt_in(opt_in: bool) -> None:
    if not opt_in:
        raise HTTPException(status_code=400, detail="opt_in must be true: the server keeps the grove you share")


def _room_for_one_more(db: Session, user: User) -> None:
    if len(grove.memberships_of(db, user.id)) >= grove.MAX_GROVES:
        raise HTTPException(status_code=409, detail="You are in too many shared groves. Leave one first.")


def _view(db: Session, world: GroveWorld, user_id: str) -> dict:
    out = grove.view(world, grove.members_of(db, world.id), user_id, grove.today())
    db.commit()
    return out


def _my_grove(db: Session, grove_id: str, user: User):
    """(the locked grove, this account's membership), only for a member of it."""
    world = grove.lock_grove(db, id=grove_id[:64])
    me = None if world is None else next((m for m in grove.members_of(db, world.id) if m.user_id == user.id), None)
    if me is None:
        raise HTTPException(status_code=404, detail=NO_GROVE)
    return world, me


@router.get("/users/me/grove")
def list_my_groves(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    groves = []
    for grove_id in [row.grove_id for row in grove.memberships_of(db, current_user.id)]:
        world = db.query(GroveWorld).filter(GroveWorld.id == grove_id).first()
        if world is not None:
            groves.append(grove.view(world, grove.members_of(db, grove_id), current_user.id, grove.today()))
    return {"groves": groves, "max_groves": grove.MAX_GROVES}


@router.post("/users/me/grove")
def start_grove(
    payload: GroveCreateIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _require_opt_in(payload.opt_in)
    _brake(GROVE_WRITE_LIMITER, current_user.id)
    _room_for_one_more(db, current_user)
    if db.query(GroveWorld.id).count() >= grove.MAX_ROWS:
        raise HTTPException(status_code=503, detail="There is no room for a new shared grove just now.")
    world = GroveWorld(code=invite_codes.new_code(db, GroveWorld.code), state=grove.new_state())
    db.add(world)
    db.flush()
    db.add(GroveMember(grove_id=world.id, user_id=current_user.id, seat=1))
    db.flush()
    return _view(db, world, current_user.id)


@router.post("/users/me/grove/join")
def join_grove(
    payload: GroveJoinIn,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Join by invite code. Every try counts against the account; a wrong code also against the address."""
    response.headers["Cache-Control"] = "no-store"
    _require_opt_in(payload.opt_in)
    where = _client_key(request)
    if GROVE_JOIN_MISS_LIMITER.blocked(where):
        raise HTTPException(status_code=429, detail="Too many wrong codes, try again later")
    _brake(GROVE_JOIN_LIMITER, current_user.id)
    code = invite_codes.clean_code(payload.code)
    world = grove.lock_grove(db, code=code) if code else None
    members = grove.members_of(db, world.id) if world is not None else []
    if any(m.user_id == current_user.id for m in members):
        return _view(db, world, current_user.id)   # already in: nothing changes
    if world is None or len(members) >= grove.SEATS:
        GROVE_JOIN_MISS_LIMITER.record_failure(where)
        raise HTTPException(status_code=404, detail=BAD_CODE)
    _room_for_one_more(db, current_user)
    taken = {m.seat for m in members}
    seat = next(n for n in range(1, grove.SEATS + 1) if n not in taken)
    db.add(GroveMember(grove_id=world.id, user_id=current_user.id, seat=seat))
    try:
        db.flush()
    except IntegrityError:   # two joins at once: the seat has gone
        db.rollback()
        raise HTTPException(status_code=404, detail=BAD_CODE)
    return _view(db, world, current_user.id)


def _move(db: Session, grove_id: str, user: User, action: str, plot: int, helping: bool) -> dict:
    world, me = _my_grove(db, grove_id, user)
    _brake(GROVE_WRITE_LIMITER, user.id)
    day = grove.today().isoformat()
    own = grove.owner_seat(plot) == me.seat
    if helping:
        if own:
            raise HTTPException(status_code=422, detail="Help goes across the border, to your partner's half.")
        if len(grove.members_of(db, world.id)) < grove.SEATS:
            raise HTTPException(status_code=422, detail="Nobody has joined yet, so there is nobody to help.")
    elif not own:
        raise HTTPException(status_code=422, detail="That plot is in your partner's half. You can send help there.")
    if not grove.fits(world.state, action, plot):
        raise HTTPException(status_code=422, detail="That does not fit that plot.")
    acts, helps = grove.used(me, day)
    if (helps >= grove.HELPS_PER_DAY) if helping else (acts >= grove.ACTS_PER_DAY):
        raise HTTPException(status_code=409, detail="That is today's share done. More after 00:00 UTC.")
    world.state = grove.apply(world.state, me.seat, action, plot, day)
    grove.spend(me, day, helping)
    db.flush()
    return _view(db, world, user.id)


@router.post("/users/me/grove/{grove_id}/act")
def act_in_grove(
    grove_id: str,
    payload: GroveActIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    return _move(db, grove_id, current_user, payload.action, payload.plot, False)


@router.post("/users/me/grove/{grove_id}/help")
def send_grove_help(
    grove_id: str,
    payload: GroveHelpIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    return _move(db, grove_id, current_user, payload.kind, payload.plot, True)


@router.delete("/users/me/grove/{grove_id}")
def leave_grove(
    grove_id: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    world, _me = _my_grove(db, grove_id, current_user)
    grove.leave(db, world, current_user.id)
    db.commit()
    return {"left": True}
