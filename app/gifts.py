"""QI-48: keepsake gifts between friends (rules and queries). routes_gifts.py owns the routes.

A keepsake is a small token of one game (catalogue.py). You have "collected" it once one of your account saves of that
game holds an earned achievement. Giving it away takes nothing from you, unlocks nothing and is never needed. One gift
per sender per UTC day, only to an accepted friend who switched receiving on. No words travel with it."""

from sqlalchemy.orm import Session

import catalogue
import friends
import stats
from models import GiftSetting, KeepsakeGift, Save, User

SHELF_SIZE = 100


def accepts(db: Session, user_id: str) -> bool:
    row = db.query(GiftSetting).filter(GiftSetting.user_id == user_id).first()
    return bool(row and row.accept_gifts)


def collected(db: Session, user_id: str) -> list:
    """The game slugs whose keepsake this account may give, from its own saves."""
    found = set()
    for game_id, data in db.query(Save.game_id, Save.save_data).filter(Save.user_id == user_id).all():
        if game_id in catalogue.GAMES and game_id not in found and stats.extract_achievements(data):
            found.add(game_id)
    return sorted(found)


def sent_today(db: Session, user_id: str) -> bool:
    return db.query(KeepsakeGift.id).filter(
        KeepsakeGift.sender_id == user_id, KeepsakeGift.day == friends.today()).first() is not None


def shelf(db: Session, user_id: str) -> list:
    """Gifts received and not put away, newest first, from people who are still friends."""
    ids = friends.friend_ids(db, user_id)
    if not ids:
        return []
    rows = (
        db.query(KeepsakeGift, User.username)
        .join(User, User.id == KeepsakeGift.sender_id)
        .filter(KeepsakeGift.recipient_id == user_id, KeepsakeGift.dismissed.is_(False), KeepsakeGift.sender_id.in_(ids))
        .order_by(KeepsakeGift.day.desc(), KeepsakeGift.id)
        .limit(SHELF_SIZE)
        .all()
    )
    return [{"id": g.id, "from": name, "game": g.game_id, "keepsake": catalogue.GAMES.get(g.game_id, "a keepsake"),
             "date": g.day} for g, name in rows]


def friends_who_accept(db: Session, user_id: str) -> list:
    ids = friends.friend_ids(db, user_id)
    if not ids:
        return []
    rows = (
        db.query(User.username)
        .join(GiftSetting, GiftSetting.user_id == User.id)
        .filter(User.id.in_(ids), GiftSetting.accept_gifts.is_(True))
        .all()
    )
    return sorted(r[0] for r in rows)


def overview(db: Session, user_id: str) -> dict:
    return {
        "accept_gifts": accepts(db, user_id),
        "keepsakes": [{"game": g, "keepsake": catalogue.GAMES[g]} for g in collected(db, user_id)],
        "sent_today": sent_today(db, user_id),
        "friends": friends_who_accept(db, user_id),
        "received": shelf(db, user_id),
    }


def export_block(db: Session, user_id: str) -> dict:
    return {
        "accept_gifts": accepts(db, user_id),
        "received": [{k: v for k, v in g.items() if k != "id"} for g in shelf(db, user_id)],
        "sent": [{"game": r.game_id, "date": r.day}
                 for r in db.query(KeepsakeGift).filter(KeepsakeGift.sender_id == user_id).order_by(KeepsakeGift.day).all()],
    }


def delete_for(db: Session, user_id: str) -> None:
    """Account deletion. The caller commits."""
    db.query(KeepsakeGift).filter(
        (KeepsakeGift.sender_id == user_id) | (KeepsakeGift.recipient_id == user_id)).delete(synchronize_session=False)
    db.query(GiftSetting).filter(GiftSetting.user_id == user_id).delete(synchronize_session=False)
