"""QI-48: keepsake gifts between friends under /users/me/gifts (the rules are in gifts.py)."""

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StrictBool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import catalogue
import friends
import gifts
from auth import _normalize_username, get_current_user
from database import get_db
from models import GiftSetting, KeepsakeGift, User
from rate_limits import SOCIAL_WRITE_LIMITER


router = APIRouter()

# One answer for "no such account", "not your friend" and "not accepting gifts".
NOT_ACCEPTING = "They are not accepting keepsakes."
ONE_A_DAY = "You have given today's keepsake. Another one tomorrow (UTC)."


class GiftSettingIn(BaseModel):
    accept_gifts: StrictBool


class GiftIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    game: str = Field(min_length=1, max_length=64)


def _brake(key: str) -> None:
    if SOCIAL_WRITE_LIMITER.blocked(key):
        raise HTTPException(status_code=429, detail="Too many actions, try again later")
    SOCIAL_WRITE_LIMITER.record_failure(key)


@router.get("/users/me/gifts")
def get_gifts(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return gifts.overview(db, current_user.id)


@router.put("/users/me/gifts/settings")
def put_gift_settings(
    payload: GiftSettingIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    row = db.query(GiftSetting).filter(GiftSetting.user_id == current_user.id).first()
    if row is None:
        db.add(GiftSetting(user_id=current_user.id, accept_gifts=payload.accept_gifts))
    else:
        row.accept_gifts = payload.accept_gifts
    db.commit()
    return gifts.overview(db, current_user.id)


@router.post("/users/me/gifts")
def send_gift(
    payload: GiftIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    catalogue.require_game(payload.game)
    target = friends.user_by_name(db, _normalize_username(payload.username))
    if target is None or not friends.are_friends(db, current_user.id, target.id) or not gifts.accepts(db, target.id):
        raise HTTPException(status_code=404, detail=NOT_ACCEPTING)
    if payload.game not in gifts.collected(db, current_user.id):
        raise HTTPException(status_code=403, detail="You have not collected that keepsake yet: earn something in that game first.")
    if gifts.sent_today(db, current_user.id):
        raise HTTPException(status_code=409, detail=ONE_A_DAY)
    db.add(KeepsakeGift(sender_id=current_user.id, recipient_id=target.id, game_id=payload.game, day=friends.today()))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail=ONE_A_DAY)
    return gifts.overview(db, current_user.id)


@router.delete("/users/me/gifts/{gift_id}")
def put_gift_away(
    gift_id: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The receiver takes a keepsake off their shelf."""
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    row = db.query(KeepsakeGift).filter(
        KeepsakeGift.id == gift_id, KeepsakeGift.recipient_id == current_user.id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="No keepsake by that id.")
    row.dismissed = True
    db.commit()
    return gifts.overview(db, current_user.id)
