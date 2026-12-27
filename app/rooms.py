"""R4-PW-14: two-person co-op rooms for any game (rules and queries). routes_rooms.py owns the routes.

One player opens a room for a game and gets an invite code; a second joins with it. They take turns, one message per
turn, and every message is one of MESSAGES (an id, never text). Nobody is named: a player sees "you" and "partner".
Nothing is timed: a room waits for up to STALE_DAYS without a turn before it may be cleared away."""

from datetime import timedelta

from sqlalchemy.orm import Session

import friends
import invite_codes
from models import CoopRoom

MESSAGES = ("yes", "no", "maybe", "ready", "wait", "left", "right", "up", "down", "look", "found", "try_again",
            "your_idea", "nice", "done", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
MAX_ROOMS = 6           # per account
MAX_ROWS = 5000         # rooms on the whole server
LOG_LENGTH = 20
STALE_DAYS = 30


def today() -> str:
    return friends.today()


def prune(db: Session) -> None:
    """Clear away rooms nobody has used for a month. The caller commits."""
    oldest = (friends.now_utc().date() - timedelta(days=STALE_DAYS)).isoformat()
    db.query(CoopRoom).filter(CoopRoom.day < oldest).delete(synchronize_session=False)


def rooms_of(db: Session, user_id: str) -> list:
    return db.query(CoopRoom).filter((CoopRoom.first_id == user_id) | (CoopRoom.second_id == user_id)).order_by(
        CoopRoom.game_id, CoopRoom.id).all()


def seat_of(room: CoopRoom, user_id: str):
    return 1 if room.first_id == user_id else 2 if room.second_id == user_id else None


def view(room: CoopRoom, user_id: str) -> dict:
    seat = seat_of(room, user_id)
    joined = bool(room.first_id and room.second_id)
    return {
        "id": room.id,
        "game": room.game_id,
        "code": invite_codes.show_code(room.code) if not joined else None,
        "partner_joined": joined,
        "your_turn": joined and room.turn == seat,
        "log": [{"who": "you" if e["seat"] == seat else "partner", "message": e["message"]} for e in room.log],
    }


def say(room: CoopRoom, seat: int, message: str) -> None:
    """One checked message by the player whose turn it is."""
    room.log = (list(room.log) + [{"seat": seat, "message": message}])[-LOG_LENGTH:]
    room.turn = 3 - seat
    room.day = today()


def leave(db: Session, room: CoopRoom, user_id: str) -> None:
    """Take one account out. An empty room is deleted; otherwise it starts over with a fresh code. Caller commits."""
    other = room.second_id if room.first_id == user_id else room.first_id
    if not other:
        db.delete(room)
        return
    room.first_id, room.second_id = other, None
    room.code = invite_codes.new_code(db, CoopRoom.code)
    room.log, room.turn = [], 1


def export_block(db: Session, user_id: str) -> list:
    out = []
    for room in rooms_of(db, user_id):
        entry = view(room, user_id)
        del entry["id"]
        out.append(entry)
    return out


def delete_for(db: Session, user_id: str) -> int:
    """Account deletion. The caller commits."""
    rows = rooms_of(db, user_id)
    for room in rows:
        leave(db, room, user_id)
    db.flush()      # before the account row goes (the rooms point at it)
    return len(rows)
