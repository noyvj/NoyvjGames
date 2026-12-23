"""Y-4: the friends list under /users/me/friends (the rules are in friends.py)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field, StrictBool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import challenges
import friends
from auth import _normalize_username, get_current_user
from database import get_db
from models import FriendLink, FriendSettings, User, UserProfile
from rate_limits import FRIEND_REQUEST_LIMITER, FRIEND_WRITE_LIMITER


router = APIRouter()

# One answer for "no such account", "not accepting requests" and "their list is full".
NOT_ACCEPTING = "Nobody by that name is accepting friend requests."


class FriendSettingsIn(BaseModel):
    accept_requests: Optional[StrictBool] = None
    share_activity: Optional[StrictBool] = None
    profile_friends: Optional[StrictBool] = None


class FriendRequestIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)


def _brake(limiter, key: str) -> None:
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail="Too many friend actions, try again later")
    limiter.record_failure(key)


def _friend_rows(db: Session, user: User) -> dict:
    links = friends.links_of(db, user.id)
    ids = [friends.other_id(link, user.id) for link in links]
    names, settings, public = {}, {}, set()
    if ids:
        names = dict(db.query(User.id, User.username).filter(User.id.in_(ids)).all())
        settings = {row.user_id: row for row in db.query(FriendSettings).filter(FriendSettings.user_id.in_(ids)).all()}
        public = {
            row[0] for row in db.query(UserProfile.user_id)
            .filter(UserProfile.user_id.in_(ids), UserProfile.is_public.is_(True)).all()
        }
    out = {"friends": [], "incoming": [], "outgoing": []}
    dares = challenges.from_friends(db, user.id, friends.friend_ids(db, user.id))
    for link in links:
        other = friends.other_id(link, user.id)
        name = names.get(other)
        if name is None:
            continue
        if link.status != "accepted":
            out["outgoing" if link.requester_id == user.id else "incoming"].append({"username": name})
            continue
        row = settings.get(other)
        shares = bool(row and row.share_activity)
        entry = {
            "username": name, "shares": shares, "last_played": None, "streak_days": None,
            "profile_visible": other in public or bool(row and row.profile_friends),
            "challenges": dares.get(other, []),
        }
        if shares:
            entry.update(friends.activity_of(db, other))
        out["friends"].append(entry)
    for key in out:
        out[key].sort(key=lambda e: e["username"])
    return out


@router.get("/users/me/friends")
def get_friends(response: Response, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    body = {"settings": friends.settings_out(friends.settings_row(db, current_user.id))}
    body.update(_friend_rows(db, current_user))
    return body


@router.put("/users/me/friends/settings")
def put_friend_settings(
    payload: FriendSettingsIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Only the switches sent change. Turning sharing off deletes the stored last-played record."""
    response.headers["Cache-Control"] = "no-store"
    _brake(FRIEND_WRITE_LIMITER, current_user.id)
    return {"settings": friends.apply_settings(db, current_user.id, payload.model_dump())}


@router.post("/users/me/friends")
def send_friend_request(
    payload: FriendRequestIn,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ask a player to be friends (-> "sent"), or accept when they already asked you (-> "friends")."""
    response.headers["Cache-Control"] = "no-store"
    _brake(FRIEND_REQUEST_LIMITER, current_user.id)
    name = _normalize_username(payload.username)
    if name == current_user.username:
        raise HTTPException(status_code=422, detail="That is your own name.")
    target = friends.user_by_name(db, name)
    link = friends.link_between(db, current_user.id, target.id) if target is not None else None
    if link is not None:
        if link.status == "accepted":
            return {"status": "friends"}
        if link.requester_id == current_user.id:
            return {"status": "sent"}
        link.status = "accepted"   # they asked first, so asking them back is the yes
        db.commit()
        return {"status": "friends"}
    row = friends.settings_row(db, target.id) if target is not None else None
    if row is None or not row.accept_requests or friends.count_links(db, target.id)["incoming"] >= friends.MAX_INCOMING:
        raise HTTPException(status_code=404, detail=NOT_ACCEPTING)
    mine = friends.count_links(db, current_user.id)
    if mine["outgoing"] >= friends.MAX_OUTGOING or mine["friends"] >= friends.MAX_FRIENDS:
        raise HTTPException(status_code=409, detail="You have too many friends or requests waiting. Remove one first.")
    db.add(friends.new_link(current_user.id, target.id))
    try:
        db.commit()
    except IntegrityError:   # both sides asked at the same moment; the pair already exists
        db.rollback()
    return {"status": "sent"}


def _link_or_404(db: Session, user: User, username: str) -> FriendLink:
    target = friends.user_by_name(db, _normalize_username(username))
    link = friends.link_between(db, user.id, target.id) if target is not None else None
    if link is None:
        raise HTTPException(status_code=404, detail="No friend or request by that name.")
    return link


@router.post("/users/me/friends/{username}/accept")
def accept_friend_request(
    username: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    response.headers["Cache-Control"] = "no-store"
    _brake(FRIEND_WRITE_LIMITER, current_user.id)
    link = _link_or_404(db, current_user, username)
    if link.status != "accepted":
        if link.requester_id == current_user.id:
            raise HTTPException(status_code=404, detail="No friend or request by that name.")
        if friends.count_links(db, current_user.id)["friends"] >= friends.MAX_FRIENDS:
            raise HTTPException(status_code=409, detail="Your friends list is full.")
        link.status = "accepted"
        db.commit()
    return {"status": "friends"}


@router.delete("/users/me/friends/{username}")
def remove_friend(
    username: str,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Unfriend, decline a request or cancel one: the row is deleted and the other side is not told."""
    response.headers["Cache-Control"] = "no-store"
    _brake(FRIEND_WRITE_LIMITER, current_user.id)
    db.delete(_link_or_404(db, current_user, username))
    db.commit()
    return {"removed": True}
