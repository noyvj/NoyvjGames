"""R4-PW-14: two-person co-op rooms under /users/me/rooms (the rules are in rooms.py)."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr
from sqlalchemy.orm import Session

import catalogue
import invite_codes
import rooms
from auth import get_current_user
from database import get_db
from models import CoopRoom, User
from rate_limits import _client_key, ROOM_JOIN_LIMITER, ROOM_JOIN_MISS_LIMITER, ROOM_WRITE_LIMITER


router = APIRouter()

NO_ROOM = "No such room."                   # also "you are not in it"
BAD_CODE = "That invite did not work."      # also "that room already has two"


class RoomCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    game: StrictStr = Field(min_length=1, max_length=64)
    opt_in: StrictBool = False


class RoomJoinIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: StrictStr = Field(min_length=1, max_length=40)
    opt_in: StrictBool = False


class RoomSayIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: StrictStr = Field(min_length=1, max_length=20)


def _brake(limiter, key: str) -> None:
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail="Too many room actions, try again later")
    limiter.record_failure(key)


def _require_opt_in(opt_in: bool) -> None:
    if not opt_in:
        raise HTTPException(status_code=400, detail="opt_in must be true: the server keeps the room you share")


def _room_for_one_more(db: Session, user: User) -> None:
    if len(rooms.rooms_of(db, user.id)) >= rooms.MAX_ROOMS:
        raise HTTPException(status_code=409, detail="You are in too many rooms. Leave one first.")


def _locked(db: Session, **where):
    return db.query(CoopRoom).filter_by(**where).populate_existing().with_for_update().first()


def _mine(db: Session, room_id: str, user: User):
    room = _locked(db, id=room_id[:64])
    if room is None or rooms.seat_of(room, user.id) is None:
        raise HTTPException(status_code=404, detail=NO_ROOM)
    return room


@router.get("/users/me/rooms")
def list_rooms(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return {"rooms": [rooms.view(r, current_user.id) for r in rooms.rooms_of(db, current_user.id)],
            "max_rooms": rooms.MAX_ROOMS}


@router.post("/users/me/rooms")
def open_room(
    payload: RoomCreateIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _require_opt_in(payload.opt_in)
    catalogue.require_game(payload.game)
    _brake(ROOM_WRITE_LIMITER, current_user.id)
    rooms.prune(db)
    _room_for_one_more(db, current_user)
    if db.query(CoopRoom.id).count() >= rooms.MAX_ROWS:
        raise HTTPException(status_code=503, detail="There is no space for a new room just now.")
    room = CoopRoom(code=invite_codes.new_code(db, CoopRoom.code), game_id=payload.game, first_id=current_user.id,
                    log=[], turn=1, day=rooms.today())
    db.add(room)
    db.commit()
    return rooms.view(room, current_user.id)


@router.post("/users/me/rooms/join")
def join_room(
    payload: RoomJoinIn,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Join by invite code. Every try counts against the account; a wrong code also against the address."""
    response.headers["Cache-Control"] = "no-store"
    _require_opt_in(payload.opt_in)
    where = _client_key(request)
    if ROOM_JOIN_MISS_LIMITER.blocked(where):
        raise HTTPException(status_code=429, detail="Too many wrong codes, try again later")
    _brake(ROOM_JOIN_LIMITER, current_user.id)
    code = invite_codes.clean_code(payload.code)
    room = _locked(db, code=code) if code else None
    if room is not None and rooms.seat_of(room, current_user.id) is not None:
        return rooms.view(room, current_user.id)        # already in: nothing changes
    if room is None or room.second_id:
        ROOM_JOIN_MISS_LIMITER.record_failure(where)
        raise HTTPException(status_code=404, detail=BAD_CODE)
    _room_for_one_more(db, current_user)
    room.second_id = current_user.id
    room.day = rooms.today()
    db.commit()
    return rooms.view(room, current_user.id)


@router.post("/users/me/rooms/{room_id}/say")
def say_in_room(
    room_id: str,
    payload: RoomSayIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    if payload.message not in rooms.MESSAGES:
        raise HTTPException(status_code=400, detail="Unknown message")
    room = _mine(db, room_id, current_user)
    _brake(ROOM_WRITE_LIMITER, current_user.id)
    seat = rooms.seat_of(room, current_user.id)
    if not room.second_id:
        raise HTTPException(status_code=422, detail="Nobody has joined yet.")
    if room.turn != seat:
        raise HTTPException(status_code=409, detail="It is your partner's turn.")
    rooms.say(room, seat, payload.message)
    db.commit()
    return rooms.view(room, current_user.id)


@router.delete("/users/me/rooms/{room_id}")
def leave_room(
    room_id: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    room = _mine(db, room_id, current_user)
    _brake(ROOM_WRITE_LIMITER, current_user.id)
    rooms.leave(db, room, current_user.id)
    db.commit()
    return {"left": True}
