"""QI-47: hint nudges between friends under /users/me/nudges (the rules are in nudges.py)."""

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StrictBool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import catalogue
import friends
import nudges
from auth import _normalize_username, get_current_user
from database import get_db
from models import HintNudge, HintWish, User
from rate_limits import SOCIAL_WRITE_LIMITER


router = APIRouter()

# One answer for "no such account", "not your friend" and "not asking".
NOT_ASKING = "They are not asking for a nudge on that game."


class WishIn(BaseModel):
    opt_in: StrictBool = False


class NudgeIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    game: str = Field(min_length=1, max_length=64)


def _brake(key: str) -> None:
    if SOCIAL_WRITE_LIMITER.blocked(key):
        raise HTTPException(status_code=429, detail="Too many actions, try again later")
    SOCIAL_WRITE_LIMITER.record_failure(key)


@router.get("/users/me/nudges")
def get_nudges(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return nudges.overview(db, current_user.id)


@router.put("/users/me/nudges/wishes/{game_id}")
def put_wish(
    game_id: str,
    payload: WishIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """"I am stuck on this game": shown to accepted friends for a week."""
    response.headers["Cache-Control"] = "no-store"
    catalogue.require_game(game_id)
    if not payload.opt_in:
        raise HTTPException(status_code=400, detail="opt_in must be true: your friends will see the game you name")
    _brake(current_user.id)
    nudges.prune(db, current_user.id)
    if nudges.wish_of(db, current_user.id, game_id) is None:
        if len(nudges.open_wishes(db, [current_user.id])) >= nudges.MAX_WISHES:
            raise HTTPException(status_code=409, detail="You have as many open requests as you can. Remove one first.")
        db.add(HintWish(user_id=current_user.id, game_id=game_id, day=friends.today()))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
    return nudges.overview(db, current_user.id)


@router.delete("/users/me/nudges/wishes/{game_id}")
def delete_wish(
    game_id: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    nudges.drop_wish(db, current_user.id, game_id)
    db.commit()
    return nudges.overview(db, current_user.id)


@router.post("/users/me/nudges")
def send_nudge(
    payload: NudgeIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """One nudge per friend per request. Sending it again changes nothing."""
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    target = friends.user_by_name(db, _normalize_username(payload.username))
    wish = None
    if target is not None and friends.are_friends(db, current_user.id, target.id):
        wish = nudges.wish_of(db, target.id, payload.game)
    if wish is None:
        raise HTTPException(status_code=404, detail=NOT_ASKING)
    sent = db.query(HintNudge).filter(HintNudge.wish_id == wish.id, HintNudge.sender_id == current_user.id).first()
    if sent is None:
        db.add(HintNudge(wish_id=wish.id, sender_id=current_user.id, day=friends.today()))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
    return {"sent": True}
