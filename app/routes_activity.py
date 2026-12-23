"""Y-11: the community activity feed `GET /activity` and each account's opt-in to be named in it."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, StrictBool
from sqlalchemy.orm import Session

import activity
from auth import get_current_user
from database import get_db
from models import User
from rate_limits import _throttle, ACTIVITY_LIMITER, ACTIVITY_SETTING_LIMITER


router = APIRouter()


class ActivitySettingIn(BaseModel):
    show_username: StrictBool


@router.get("/activity")
def get_activity(request: Request, response: Response, db: Session = Depends(get_db)):
    _throttle(ACTIVITY_LIMITER, request)
    response.headers["Cache-Control"] = "public, max-age=60"
    return activity.feed(db)


@router.get("/users/me/activity")
def get_activity_setting(response: Response, current_user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return {"show_username": activity.shows_name(db, current_user.id)}


@router.put("/users/me/activity")
def set_activity_setting(payload: ActivitySettingIn, response: Response,
                         current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    if ACTIVITY_SETTING_LIMITER.blocked(current_user.id):
        raise HTTPException(status_code=429, detail="Too many changes, try again later")
    ACTIVITY_SETTING_LIMITER.record_failure(current_user.id)
    activity.set_show_name(db, current_user.id, payload.show_username)
    return {"show_username": payload.show_username}
