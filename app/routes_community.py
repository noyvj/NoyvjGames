"""QI-49: the community bar, GET /community and /users/me/community (the rules are in community.py)."""

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, StrictBool
from sqlalchemy.orm import Session

import community
from auth import get_current_user
from database import get_db
from models import User
from rate_limits import SOCIAL_WRITE_LIMITER


router = APIRouter()


class CommunityIn(BaseModel):
    joined: StrictBool


@router.get("/community")
def get_community_bar(response: Response, db: Session = Depends(get_db)):
    """Public: totals only."""
    response.headers["Cache-Control"] = "public, max-age=60"
    return community.bar(db)


@router.get("/users/me/community")
def get_my_community(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return community.mine(db, current_user.id)


@router.put("/users/me/community")
def put_my_community(
    payload: CommunityIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    if SOCIAL_WRITE_LIMITER.blocked(current_user.id):
        raise HTTPException(status_code=429, detail="Too many actions, try again later")
    SOCIAL_WRITE_LIMITER.record_failure(current_user.id)
    community.set_joined(db, current_user.id, payload.joined)
    return community.mine(db, current_user.id)
