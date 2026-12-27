"""R4-PW-13 and R4-PW-5: kind notes and "played together" (rules and queries). routes_kindness.py owns the routes.

Both are off until the player switches them on, and both work only between accepted friends.
  * A kind note is one of NOTES (an id, never text). The receiver is not told who sent it.
  * "Played together": two friends who both switched it on and played the same game on the same UTC day each get a
    small badge for that game. Nothing names the other player and nothing is ranked."""

from datetime import timedelta

from sqlalchemy.orm import Session

import friends
from models import KindNote, KindSettings, PlayDay, TogetherBadge, User

NOTES = ("proud", "thinking", "well_done", "have_fun", "no_rush", "good_luck")
NOTE_DAYS = 14


def _oldest_day() -> str:
    return (friends.now_utc().date() - timedelta(days=NOTE_DAYS - 1)).isoformat()


def settings_row(db: Session, user_id: str):
    return db.query(KindSettings).filter(KindSettings.user_id == user_id).first()


def settings_out(row) -> dict:
    return {"accept_notes": bool(row is not None and row.accept_notes),
            "play_together": bool(row is not None and row.play_together)}


def apply_settings(db: Session, user_id: str, accept_notes, play_together) -> None:
    """Switching a feature off removes what it had waiting (notes received, play days). Badges stay. Caller commits."""
    row = settings_row(db, user_id)
    if row is None:
        row = KindSettings(user_id=user_id, accept_notes=False, play_together=False)
        db.add(row)
    if accept_notes is not None:
        row.accept_notes = accept_notes
        if not accept_notes:
            db.query(KindNote).filter(KindNote.to_id == user_id).delete(synchronize_session=False)
    if play_together is not None:
        row.play_together = play_together
        if not play_together:
            db.query(PlayDay).filter(PlayDay.user_id == user_id).delete(synchronize_session=False)


def _ids_with(db: Session, ids: list, column) -> set:
    if not ids:
        return set()
    return {r[0] for r in db.query(KindSettings.user_id).filter(KindSettings.user_id.in_(ids), column.is_(True)).all()}


def record_play(db: Session, user_id: str, game_id: str) -> bool:
    """Note today's play; badge me and every opted-in friend who played it today. True if I have today's match.
    The caller commits."""
    day = friends.today()
    db.query(PlayDay).filter(PlayDay.user_id == user_id, PlayDay.day < day).delete(synchronize_session=False)
    if db.query(PlayDay).filter(PlayDay.user_id == user_id, PlayDay.game_id == game_id).first() is None:
        db.add(PlayDay(user_id=user_id, game_id=game_id, day=day))
    willing = _ids_with(db, friends.friend_ids(db, user_id), KindSettings.play_together)
    if not willing:
        return False
    both = [r[0] for r in db.query(PlayDay.user_id).filter(
        PlayDay.user_id.in_(willing), PlayDay.game_id == game_id, PlayDay.day == day).all()]
    for who in ([user_id] + both) if both else []:
        if db.query(TogetherBadge).filter(TogetherBadge.user_id == who, TogetherBadge.game_id == game_id).first() is None:
            db.add(TogetherBadge(user_id=who, game_id=game_id, day=day))
    return bool(both)


def notes_for(db: Session, user_id: str) -> list:
    rows = db.query(KindNote).filter(KindNote.to_id == user_id, KindNote.day >= _oldest_day()).order_by(
        KindNote.day.desc(), KindNote.note).all()
    friend_set = set(friends.friend_ids(db, user_id))       # an unfriended sender's note disappears
    return [{"note": r.note, "date": r.day} for r in rows if r.sender_id in friend_set]


def badges_of(db: Session, user_id: str) -> list:
    rows = db.query(TogetherBadge).filter(TogetherBadge.user_id == user_id).order_by(TogetherBadge.game_id).all()
    return [{"game": r.game_id, "date": r.day} for r in rows]


def overview(db: Session, user_id: str) -> dict:
    """My switches, the notes I hold, my badges, and the friends who are taking notes (mine to send to)."""
    ids = friends.friend_ids(db, user_id)
    accepting = _ids_with(db, ids, KindSettings.accept_notes)
    names = dict(db.query(User.id, User.username).filter(User.id.in_(accepting)).all()) if accepting else {}
    sent = {r[0] for r in db.query(KindNote.to_id).filter(
        KindNote.sender_id == user_id, KindNote.day == friends.today()).all()}
    return {
        "settings": settings_out(settings_row(db, user_id)),
        "notes": notes_for(db, user_id),
        "badges": badges_of(db, user_id),
        "friends": sorted(({"username": name, "sent_today": uid in sent} for uid, name in names.items()),
                          key=lambda e: e["username"]),
    }


def export_block(db: Session, user_id: str) -> dict:
    return {"settings": settings_out(settings_row(db, user_id)), "notes_received": notes_for(db, user_id),
            "notes_sent": db.query(KindNote).filter(KindNote.sender_id == user_id).count(),
            "together_badges": badges_of(db, user_id)}


def delete_for(db: Session, user_id: str) -> None:
    """Account deletion. The caller commits."""
    db.query(KindNote).filter((KindNote.sender_id == user_id) | (KindNote.to_id == user_id)).delete(synchronize_session=False)
    for model in (KindSettings, PlayDay, TogetherBadge):
        db.query(model).filter(model.user_id == user_id).delete(synchronize_session=False)
