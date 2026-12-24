"""L-12: Le Champ de Mots farm visits (the rules are in farm_visits.py). Sharing is opt-in and needs an account;
looking a farm up by its code needs none; leaving a care package needs an account."""

import json
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import farm_visits
from auth import get_current_user
from database import get_db
from models import CarePackage, FarmShare, User
from rate_limits import _throttle, CARE_PACKAGE_LIMITER, FARM_LOOKUP_LIMITER, FARM_SHARE_LIMITER


router = APIRouter()


class FarmIn(BaseModel):
    """Exactly the farm picture the game sends; any extra key is refused."""

    model_config = ConfigDict(extra="forbid")

    day: StrictInt = Field(ge=0, le=farm_visits.MAX_DAY)
    weeks: List[List[StrictInt]] = Field(min_length=1, max_length=farm_visits.MAX_WEEKS)
    layout: Dict[StrictStr, StrictStr] = Field(max_length=farm_visits.LAYOUT_ROWS * farm_visits.LAYOUT_COLS)
    skin: StrictStr = Field(max_length=16)


class FarmShareIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    farm: FarmIn


class CarePackageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    words: List[StrictStr] = Field(min_length=1, max_length=farm_visits.MAX_WORDS)


def _brake_account(limiter, key: str) -> None:
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail="Too many farm actions, try again later")
    limiter.record_failure(key)


def _share_by_code(db: Session, code: str) -> FarmShare:
    cleaned = farm_visits.clean_code(code)
    row = db.query(FarmShare).filter(FarmShare.code == cleaned).first() if cleaned else None
    if row is None:
        raise HTTPException(status_code=404, detail="No farm is shared under that code.")
    return row


@router.get("/users/me/farm-share")
def get_farm_share(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    return farm_visits.mine(db, current_user.id)


@router.put("/users/me/farm-share")
def share_farm(
    payload: FarmShareIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Store (or replace) the caller's farm picture. The code stays the same until they stop sharing."""
    response.headers["Cache-Control"] = "no-store"
    farm = payload.farm
    problem = farm_visits.farm_problem(farm.weeks, farm.layout, farm.skin)
    if problem:
        raise HTTPException(status_code=422, detail=problem)
    _brake_account(FARM_SHARE_LIMITER, current_user.id)
    stored = json.dumps({"day": farm.day, "weeks": farm.weeks, "layout": farm.layout, "skin": farm.skin},
                        separators=(",", ":"))
    for attempt in range(2):
        row = db.query(FarmShare).filter(FarmShare.user_id == current_user.id).first()
        if row is None:
            db.add(FarmShare(user_id=current_user.id, code=farm_visits.new_code(db), farm_json=stored))
        else:
            row.farm_json = stored
            row.updated_at = func.now()
        try:
            db.commit()
            break
        except IntegrityError:   # two first shares at once: the second attempt updates the row
            db.rollback()
            if attempt:
                raise
    return farm_visits.mine(db, current_user.id)


@router.delete("/users/me/farm-share")
def stop_sharing_farm(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    _brake_account(FARM_SHARE_LIMITER, current_user.id)
    db.query(CarePackage).filter(CarePackage.owner_id == current_user.id).delete(synchronize_session=False)
    gone = db.query(FarmShare).filter(FarmShare.user_id == current_user.id).delete(synchronize_session=False)
    db.commit()
    if not gone:
        raise HTTPException(status_code=404, detail="You are not sharing your farm.")
    return {"removed": True}


@router.delete("/users/me/farm-share/packages/{package_id}")
def remove_care_package(
    package_id: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake_account(FARM_SHARE_LIMITER, current_user.id)
    gone = db.query(CarePackage).filter(
        CarePackage.id == package_id[:64], CarePackage.owner_id == current_user.id).delete(synchronize_session=False)
    db.commit()
    if not gone:
        raise HTTPException(status_code=404, detail="No such care package.")
    return {"removed": True}


@router.get("/farm-visits/{code}")
def visit_farm(code: str, request: Request, response: Response, db: Session = Depends(get_db)):
    """The read-only farm picture for a code. It names nobody."""
    response.headers["Cache-Control"] = "no-store"
    _throttle(FARM_LOOKUP_LIMITER, request)
    return json.loads(_share_by_code(db, code).farm_json)


@router.post("/farm-visits/{code}/care-package")
def leave_care_package(
    code: str,
    payload: CarePackageIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    words = farm_visits.clean_words(payload.words)
    if words is None:
        raise HTTPException(status_code=422, detail="A care package is one to five different course words.")
    _brake_account(CARE_PACKAGE_LIMITER, current_user.id)
    row = _share_by_code(db, code)
    if row.user_id == current_user.id:
        raise HTTPException(status_code=422, detail="That is your own farm.")
    farm_visits.add_package(db, row.user_id, current_user.id, words)
    return {"left": True}
