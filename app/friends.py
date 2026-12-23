"""Y-4: the friends list (rules and queries). routes_friends.py owns the routes.

Privacy rules, all enforced here:
  * Nobody can send an account a request until that account switches "accept requests" on. "No such
    name" and "not accepting" are answered identically, so a name cannot be probed.
  * Both sides must agree: one asks, the other accepts.
  * A friend sees your last-played game and date, your run of play days and your board scores only
    while your "share" switch is on.
  * There is no free text anywhere between players.
"""

import time
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from models import FriendActivity, FriendLink, FriendSettings, Save, User

MAX_FRIENDS = 100
MAX_OUTGOING = 20
MAX_INCOMING = 50
SETTING_KEYS = ("accept_requests", "share_activity", "profile_friends")


def now_utc() -> datetime:
    return datetime.fromtimestamp(time.time(), tz=timezone.utc)


def today(now: Optional[datetime] = None) -> str:
    return (now or now_utc()).date().isoformat()


def yesterday(now: Optional[datetime] = None) -> str:
    return ((now or now_utc()).date() - timedelta(days=1)).isoformat()


# --- settings ------------------------------------------------------------------------------


def settings_row(db: Session, user_id: str) -> Optional[FriendSettings]:
    return db.query(FriendSettings).filter(FriendSettings.user_id == user_id).first()


def settings_out(row: Optional[FriendSettings]) -> dict:
    return {key: bool(getattr(row, key)) if row is not None else False for key in SETTING_KEYS}


def apply_settings(db: Session, user_id: str, changes: dict) -> dict:
    row = settings_row(db, user_id)
    if row is None:
        row = FriendSettings(user_id=user_id, accept_requests=False, share_activity=False, profile_friends=False)
        db.add(row)
    for key in SETTING_KEYS:
        if changes.get(key) is not None:
            setattr(row, key, bool(changes[key]))
    if not row.share_activity:
        db.query(FriendActivity).filter(FriendActivity.user_id == user_id).delete(synchronize_session=False)
    db.commit()
    return settings_out(row)


# --- links ---------------------------------------------------------------------------------


def _pair(one: str, two: str) -> tuple:
    return (one, two) if one < two else (two, one)


def link_between(db: Session, one: str, two: str) -> Optional[FriendLink]:
    a, b = _pair(one, two)
    return db.query(FriendLink).filter(FriendLink.user_a == a, FriendLink.user_b == b).first()


def new_link(requester_id: str, target_id: str) -> FriendLink:
    a, b = _pair(requester_id, target_id)
    return FriendLink(user_a=a, user_b=b, requester_id=requester_id, status="pending")


def are_friends(db: Session, one: str, two: str) -> bool:
    link = link_between(db, one, two)
    return link is not None and link.status == "accepted"


def links_of(db: Session, user_id: str) -> list:
    return db.query(FriendLink).filter(or_(FriendLink.user_a == user_id, FriendLink.user_b == user_id)).all()


def other_id(link: FriendLink, user_id: str) -> str:
    return link.user_b if link.user_a == user_id else link.user_a


def friend_ids(db: Session, user_id: str) -> list:
    return [other_id(link, user_id) for link in links_of(db, user_id) if link.status == "accepted"]


def sharing_friend_ids(db: Session, user_id: str) -> list:
    """Accepted friends who have their share switch on."""
    ids = friend_ids(db, user_id)
    if not ids:
        return []
    rows = db.query(FriendSettings.user_id).filter(
        FriendSettings.user_id.in_(ids), FriendSettings.share_activity.is_(True)
    ).all()
    return [row[0] for row in rows]


def count_links(db: Session, user_id: str) -> dict:
    out = {"friends": 0, "outgoing": 0, "incoming": 0}
    for link in links_of(db, user_id):
        if link.status == "accepted":
            out["friends"] += 1
        elif link.requester_id == user_id:
            out["outgoing"] += 1
        else:
            out["incoming"] += 1
    return out


def user_by_name(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


# --- activity ------------------------------------------------------------------------------


def record_activity(db: Session, user_id: str, game: str, now: Optional[datetime] = None) -> None:
    """Note that this account played `game` today. A no-op unless the share switch is on."""
    row = settings_row(db, user_id)
    if row is None or not row.share_activity:
        return
    day = today(now)
    activity = db.query(FriendActivity).filter(FriendActivity.user_id == user_id).first()
    if activity is None:
        db.add(FriendActivity(user_id=user_id, last_game=game, last_day=day, streak_days=1))
    else:
        if activity.last_day == yesterday(now):
            activity.streak_days = (activity.streak_days or 0) + 1
        elif activity.last_day != day:
            activity.streak_days = 1
        activity.last_game = game
        activity.last_day = day
    db.commit()


def activity_of(db: Session, user_id: str, now: Optional[datetime] = None) -> dict:
    """{"last_played": {"game", "date"} or None, "streak_days": int} for a SHARING account.
    Falls back to the newest account save when no play has been recorded since sharing was switched on."""
    activity = db.query(FriendActivity).filter(FriendActivity.user_id == user_id).first()
    last = {"game": activity.last_game, "date": activity.last_day} if activity is not None else None
    save = db.query(Save).filter(Save.user_id == user_id).order_by(Save.updated_at.desc()).first()
    if save is not None and save.updated_at is not None:
        saved_day = save.updated_at.date().isoformat()
        if last is None or saved_day > last["date"]:
            last = {"game": save.game_id, "date": saved_day}
    streak = 0
    if activity is not None and activity.last_day in (today(now), yesterday(now)):
        streak = activity.streak_days or 0
    return {"last_played": last, "streak_days": streak}
