"""FY-55: share a run code with friends, under /users/me/friend-runs (the rules are in friend_runs.py)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import friend_runs
import friends
from auth import get_current_user
from database import get_db
from models import FriendRun, User
from rate_limits import FRIEND_WRITE_LIMITER


router = APIRouter()


class FriendRunIn(BaseModel):
    code: str = Field(min_length=1, max_length=friend_runs.MAX_INPUT_LEN)


def _brake(key: str) -> None:
    if FRIEND_WRITE_LIMITER.blocked(key):
        raise HTTPException(status_code=429, detail="Too many friend actions, try again later")
    FRIEND_WRITE_LIMITER.record_failure(key)


@router.get("/users/me/friend-runs")
def get_friend_runs(
    response: Response,
    game: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The caller's own shared codes and their accepted friends', optionally for one game."""
    response.headers["Cache-Control"] = "no-store"
    if game is not None and game not in friend_runs.GAMES:
        raise HTTPException(status_code=404, detail="This game has no run codes to share")
    return {
        "mine": friend_runs.mine(db, current_user.id, game),
        "friends": friend_runs.of_friends(db, friends.friend_ids(db, current_user.id), game),
    }


@router.put("/users/me/friend-runs")
def share_friend_run(
    payload: FriendRunIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Store this run code so accepted friends can see it (one per game, replaced on re-share)."""
    response.headers["Cache-Control"] = "no-store"
    parsed = friend_runs.parse(payload.code)
    if parsed is None:
        raise HTTPException(status_code=422, detail="That is not a run code from a game that shares them.")
    _brake(current_user.id)
    game, code = parsed
    for attempt in range(2):
        row = db.query(FriendRun).filter(FriendRun.user_id == current_user.id, FriendRun.game_id == game).first()
        if row is None:
            db.add(FriendRun(user_id=current_user.id, game_id=game, code=code))
        else:
            row.code = code
            row.updated_at = func.now()
        try:
            db.commit()
            break
        except IntegrityError:   # two first shares at once: the second attempt updates the row
            db.rollback()
            if attempt:
                raise
    return {"game": game, "code": code}


@router.delete("/users/me/friend-runs/{game_id}")
def stop_sharing_run(
    game_id: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    gone = db.query(FriendRun).filter(FriendRun.user_id == current_user.id, FriendRun.game_id == game_id[:64]).delete(
        synchronize_session=False)
    db.commit()
    if not gone:
        raise HTTPException(status_code=404, detail="You are not sharing a run for that game.")
    return {"removed": True}
