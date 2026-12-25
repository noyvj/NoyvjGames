"""QI-49: the community bar (rules and queries). routes_community.py owns the routes.

One shared monthly total that everyone who joined fills together. Cooperative only: the public answer is the total
and the goal, with no names, no per-player figures and no order. A player's own count is shown to that player alone.

What counts: a member playing a game on a day (noted from the progress post and the account save the game already
sends), at most DAILY_CAP games per member per UTC day, so nobody can fill it alone by clicking."""

from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import catalogue
import friends
from models import CommunityDeed, CommunityMember, User

MONTHLY_GOAL = 300
DAILY_CAP = 3


def _month_start():
    return friends.now_utc().date().replace(day=1)


def month_key(back: int = 0) -> str:
    """"YYYY-MM" of this month, or of the one before with back=1."""
    start = _month_start()
    if back:
        start = (start - timedelta(days=1)).replace(day=1)
    return start.isoformat()[:7]


def is_member(db: Session, user_id: str) -> bool:
    return db.query(CommunityMember.user_id).filter(CommunityMember.user_id == user_id).first() is not None


def record_deed(db: Session, user_id: str, game_id: str) -> None:
    """Note that this account played `game_id` today. Nothing unless it joined; never raises on a double post."""
    if game_id not in catalogue.GAMES or not is_member(db, user_id):
        return
    day = friends.today()
    todays = [r[0] for r in db.query(CommunityDeed.game_id).filter(
        CommunityDeed.user_id == user_id, CommunityDeed.day == day).all()]
    if game_id in todays or len(todays) >= DAILY_CAP:
        return
    db.add(CommunityDeed(user_id=user_id, game_id=game_id, day=day))
    # Only this month and last month are ever shown.
    db.query(CommunityDeed).filter(CommunityDeed.day < month_key(1)).delete(synchronize_session=False)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()


def _total(db: Session, month: str) -> int:
    return int(
        db.query(func.count(CommunityDeed.id))
        .join(User, User.id == CommunityDeed.user_id)
        .filter(CommunityDeed.day.like(month + "-%"), User.is_test.is_(False))
        .scalar() or 0
    )


def bar(db: Session) -> dict:
    """The public answer: this month's and last month's totals against the goal."""
    total, last = _total(db, month_key()), _total(db, month_key(1))
    return {
        "month": month_key(), "goal": MONTHLY_GOAL, "total": total,
        "percent": min(100, total * 100 // MONTHLY_GOAL), "reached": total >= MONTHLY_GOAL,
        "last_month": {"month": month_key(1), "total": last, "reached": last >= MONTHLY_GOAL},
    }


def mine(db: Session, user_id: str) -> dict:
    count = db.query(func.count(CommunityDeed.id)).filter(
        CommunityDeed.user_id == user_id, CommunityDeed.day.like(month_key() + "-%")).scalar() or 0
    return {"joined": is_member(db, user_id), "mine_this_month": int(count), "daily_cap": DAILY_CAP}


def set_joined(db: Session, user_id: str, joined: bool) -> None:
    """Join, or leave and delete everything this account added."""
    if joined:
        if not is_member(db, user_id):
            db.add(CommunityMember(user_id=user_id))
    else:
        delete_for(db, user_id)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()


def export_block(db: Session, user_id: str) -> dict:
    rows = db.query(CommunityDeed).filter(CommunityDeed.user_id == user_id).order_by(
        CommunityDeed.day, CommunityDeed.game_id).all()
    return {"joined": is_member(db, user_id), "play_days": [{"game": r.game_id, "date": r.day} for r in rows]}


def delete_for(db: Session, user_id: str) -> None:
    """Account deletion and leaving. The caller commits."""
    db.query(CommunityDeed).filter(CommunityDeed.user_id == user_id).delete(synchronize_session=False)
    db.query(CommunityMember).filter(CommunityMember.user_id == user_id).delete(synchronize_session=False)
