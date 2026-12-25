"""R4-PI-21: bottle messages (the rules are in bottles.py). Sending needs an account; opening a code needs none."""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

import bottles
from auth import get_current_user
from database import get_db
from models import User
from rate_limits import _throttle, BOTTLE_LOOKUP_LIMITER, BOTTLE_WRITE_LIMITER


router = APIRouter()

NO_BOTTLE = "No bottle is afloat under that code."


class BottleIn(BaseModel):
    """Exactly the two picked words; any extra key is refused."""

    model_config = ConfigDict(extra="forbid")

    shell: Literal["scallop", "conch", "cowrie", "whelk", "sanddollar", "mussel"]
    note: Literal["wave", "sun", "lighthouse", "heart", "star", "leaf", "fish", "boat"]


def _brake(key: str) -> None:
    if BOTTLE_WRITE_LIMITER.blocked(key):
        raise HTTPException(status_code=429, detail="Too many bottles, try again later")
    BOTTLE_WRITE_LIMITER.record_failure(key)


@router.get("/users/me/bottles")
def list_my_bottles(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return bottles.mine(db, current_user.id)


@router.post("/users/me/bottles")
def send_bottle(
    payload: BottleIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    if not bottles.cork(db, current_user.id, payload.shell, payload.note):
        raise HTTPException(status_code=503, detail="The sea is full just now. Try again another day.")
    return bottles.mine(db, current_user.id)


@router.delete("/users/me/bottles/{code}")
def take_back_bottle(
    code: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    row = bottles.find(db, code[:40])
    if row is None or row.user_id != current_user.id:
        raise HTTPException(status_code=404, detail=NO_BOTTLE)
    db.delete(row)
    db.commit()
    return bottles.mine(db, current_user.id)


@router.get("/bottles/{code}")
def open_bottle(code: str, request: Request, response: Response, db: Session = Depends(get_db)):
    """What is in the bottle: two words. It names nobody."""
    response.headers["Cache-Control"] = "no-store"
    _throttle(BOTTLE_LOOKUP_LIMITER, request)
    row = bottles.find(db, code[:40])
    if row is None:
        raise HTTPException(status_code=404, detail=NO_BOTTLE)
    return {"shell": row.shell, "note": row.note}
