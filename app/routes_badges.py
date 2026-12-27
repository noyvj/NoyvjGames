"""R4-CLP-9: Chronicle friends' badges (the rules are in badges.py). Sharing needs an account; a code can be read by
anyone who has it."""

from typing import List, Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import badges
from auth import get_current_user
from database import get_db
from models import User
from rate_limits import _throttle, BADGE_LOOKUP_LIMITER, BADGE_WRITE_LIMITER


router = APIRouter()

NO_CARD = "No badges are shared under that code."
SetId = Literal["presidents-sample", "history-of-computing", "ancient-greece", "history-of-food", "space-race"]


class BadgeCardIn(BaseModel):
    """Exactly the card the game sends; any extra key is refused."""

    model_config = ConfigDict(extra="forbid")

    emblem: Literal["lamp", "quill", "compass", "hourglass", "key", "scroll", "anchor", "owl"]
    sets: List[SetId] = Field(max_length=len(badges.SET_IDS))


def _brake(key: str) -> None:
    if BADGE_WRITE_LIMITER.blocked(key):
        raise HTTPException(status_code=429, detail="Too many changes, try again later")
    BADGE_WRITE_LIMITER.record_failure(key)


@router.get("/users/me/badge-card")
def get_badge_card(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return badges.mine(db, current_user.id)


@router.put("/users/me/badge-card")
def share_badge_card(
    payload: BadgeCardIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    try:
        stored = badges.publish(db, current_user.id, payload.emblem, payload.sets)
    except IntegrityError:   # two first shares at once
        db.rollback()
        stored = badges.publish(db, current_user.id, payload.emblem, payload.sets)
    if not stored:
        raise HTTPException(status_code=503, detail="There is no room to share just now.")
    return badges.mine(db, current_user.id)


@router.delete("/users/me/badge-card")
def stop_sharing_badges(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    gone = badges.delete_for(db, current_user.id)
    db.commit()
    if not gone:
        raise HTTPException(status_code=404, detail="You are not sharing your badges.")
    return {"removed": True}


@router.get("/badge-cards/{code}")
def read_badge_card(code: str, request: Request, response: Response, db: Session = Depends(get_db)):
    """A friend's emblem and finished sets. It names nobody."""
    response.headers["Cache-Control"] = "no-store"
    _throttle(BADGE_LOOKUP_LIMITER, request)
    card = badges.look(db, code[:40])
    if card is None:
        raise HTTPException(status_code=404, detail=NO_CARD)
    return card
