"""R4-PW-13 and R4-PW-5: kind notes and "played together" under /users/me/kind (the rules are in kindness.py)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import catalogue
import friends
import kindness
from auth import _normalize_username, get_current_user
from database import get_db
from models import KindNote, User
from rate_limits import SOCIAL_WRITE_LIMITER


router = APIRouter()

# One answer for "no such account", "not your friend" and "not taking notes".
NOT_TAKING = "They are not taking notes."


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    accept_notes: Optional[StrictBool] = None
    play_together: Optional[StrictBool] = None


class NoteIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=64)
    note: str = Field(min_length=1, max_length=20)


class PlayedIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    game: str = Field(min_length=1, max_length=64)


def _brake(key: str) -> None:
    if SOCIAL_WRITE_LIMITER.blocked(key):
        raise HTTPException(status_code=429, detail="Too many actions, try again later")
    SOCIAL_WRITE_LIMITER.record_failure(key)


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:      # the same thing sent twice at once
        db.rollback()


@router.get("/users/me/kind")
def get_kind(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return kindness.overview(db, current_user.id)


@router.put("/users/me/kind/settings")
def put_settings(
    payload: SettingsIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    kindness.apply_settings(db, current_user.id, payload.accept_notes, payload.play_together)
    _commit(db)
    return kindness.overview(db, current_user.id)


@router.post("/users/me/kind/notes")
def send_note(
    payload: NoteIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """One note per friend per day. A second one the same day replaces the first."""
    response.headers["Cache-Control"] = "no-store"
    if payload.note not in kindness.NOTES:
        raise HTTPException(status_code=400, detail="Unknown note")
    _brake(current_user.id)
    target = friends.user_by_name(db, _normalize_username(payload.username))
    row = kindness.settings_row(db, target.id) if target is not None else None
    if row is None or not row.accept_notes or not friends.are_friends(db, current_user.id, target.id):
        raise HTTPException(status_code=404, detail=NOT_TAKING)
    db.query(KindNote).filter(KindNote.sender_id == current_user.id, KindNote.to_id == target.id).delete(
        synchronize_session=False)      # one waiting note per friend
    db.add(KindNote(sender_id=current_user.id, to_id=target.id, note=payload.note, day=friends.today()))
    _commit(db)
    return {"sent": True}


@router.delete("/users/me/kind/notes")
def clear_notes(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Put away the notes I have read."""
    response.headers["Cache-Control"] = "no-store"
    _brake(current_user.id)
    db.query(KindNote).filter(KindNote.to_id == current_user.id).delete(synchronize_session=False)
    db.commit()
    return kindness.overview(db, current_user.id)


@router.post("/users/me/kind/played")
def played(
    payload: PlayedIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """"I played this today", only kept while "played together" is on."""
    response.headers["Cache-Control"] = "no-store"
    catalogue.require_game(payload.game)
    row = kindness.settings_row(db, current_user.id)
    if row is None or not row.play_together:
        return {"together": False}
    _brake(current_user.id)
    together = kindness.record_play(db, current_user.id, payload.game)
    _commit(db)
    return {"together": together}
