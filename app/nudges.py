"""QI-47: hint nudges (rules and queries). routes_nudges.py owns the routes.

A nudge can only answer a request: the player who is stuck posts "I am stuck on <game>" (that is their opt-in),
their accepted friends see it, and each may send one nudge for it. A nudge is a game and a sender, never text."""

from datetime import timedelta

from sqlalchemy.orm import Session

import friends
from models import HintNudge, HintWish, User

MAX_WISHES = 3      # open at once, per account
WISH_DAYS = 7


def _oldest_day() -> str:
    return (friends.now_utc().date() - timedelta(days=WISH_DAYS - 1)).isoformat()


def _drop(db: Session, wish_ids: list) -> None:
    if wish_ids:
        db.query(HintNudge).filter(HintNudge.wish_id.in_(wish_ids)).delete(synchronize_session=False)
        db.query(HintWish).filter(HintWish.id.in_(wish_ids)).delete(synchronize_session=False)


def prune(db: Session, user_id: str) -> None:
    """Delete this account's expired requests. The caller commits."""
    _drop(db, [r[0] for r in db.query(HintWish.id).filter(HintWish.user_id == user_id, HintWish.day < _oldest_day()).all()])


def open_wishes(db: Session, user_ids: list) -> list:
    if not user_ids:
        return []
    return db.query(HintWish).filter(HintWish.user_id.in_(user_ids), HintWish.day >= _oldest_day()).order_by(
        HintWish.day, HintWish.game_id).all()


def wish_of(db: Session, user_id: str, game_id: str):
    return db.query(HintWish).filter(
        HintWish.user_id == user_id, HintWish.game_id == game_id, HintWish.day >= _oldest_day()).first()


def drop_wish(db: Session, user_id: str, game_id: str) -> None:
    """Delete one request and its nudges. The caller commits."""
    _drop(db, [r[0] for r in db.query(HintWish.id).filter(HintWish.user_id == user_id, HintWish.game_id == game_id).all()])


def overview(db: Session, user_id: str) -> dict:
    """My open requests (with which current friends nudged) and my friends' open requests."""
    ids = friends.friend_ids(db, user_id)
    names = dict(db.query(User.id, User.username).filter(User.id.in_(ids)).all()) if ids else {}
    mine = open_wishes(db, [user_id])
    nudged = {}
    if mine:
        for row in db.query(HintNudge).filter(HintNudge.wish_id.in_([w.id for w in mine])).all():
            if row.sender_id in names:      # an unfriended sender disappears
                nudged.setdefault(row.wish_id, []).append(names[row.sender_id])
    theirs = open_wishes(db, ids)
    sent = set()
    if theirs:
        sent = {r[0] for r in db.query(HintNudge.wish_id).filter(
            HintNudge.sender_id == user_id, HintNudge.wish_id.in_([w.id for w in theirs])).all()}
    return {
        "wishes": [{"game": w.game_id, "date": w.day, "from": sorted(nudged.get(w.id, []))} for w in mine],
        "friends": sorted(
            ({"username": names[w.user_id], "game": w.game_id, "date": w.day, "sent": w.id in sent}
             for w in theirs if w.user_id in names),
            key=lambda e: (e["username"], e["game"]),
        ),
        "max_wishes": MAX_WISHES,
    }


def export_block(db: Session, user_id: str) -> dict:
    """Account export: my requests and who nudged, and how many nudges I sent that still stand."""
    out = overview(db, user_id)
    return {"requests": out["wishes"],
            "nudges_sent": db.query(HintNudge).filter(HintNudge.sender_id == user_id).count()}


def delete_for(db: Session, user_id: str) -> None:
    """Account deletion. The caller commits."""
    _drop(db, [r[0] for r in db.query(HintWish.id).filter(HintWish.user_id == user_id).all()])
    db.query(HintNudge).filter(HintNudge.sender_id == user_id).delete(synchronize_session=False)
