"""QI-46: private leaderboard groups (rules and queries). routes_groups.py owns the routes.

Privacy rules, all enforced here or in the routes:
  * A group exists only for the people who typed its invite code (or made it). Joining must say opt_in.
  * Members see each other's usernames, and the scores each has already posted to the opt-in score boards.
  * "Hide my score" is applied on the server: a hiding member's rows are never sent to anyone else.
  * Only members can read a group; everyone else gets the same "no such group" answer as for a made-up id.
  * No free text: the group name is two words picked by the server.
"""

import secrets
from typing import Optional

from sqlalchemy.orm import Session

from models import BoardGroup, BoardGroupMember, User

MAX_GROUPS = 10      # per account, made and joined together
MAX_MEMBERS = 30     # per group
# 32 symbols (no 0/O/1/I), 12 of them: 60 bits, far past guessing with the join limiters in front of it.
CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
CODE_LENGTH = 12

_FIRST = ("Amber", "Brave", "Calm", "Clear", "Copper", "Dusty", "Early", "Gentle", "Golden", "Green", "Hidden", "Indigo",
          "Lucky", "Mellow", "Misty", "Quiet", "Silver", "Slow", "Sunny", "Violet", "Warm", "Winter")
_SECOND = ("Badger", "Comet", "Fern", "Finch", "Harbour", "Heron", "Lantern", "Maple", "Meadow", "Moth", "Orchard", "Otter",
           "Pebble", "Pine", "Quasar", "Reef", "River", "Signal", "Sparrow", "Tide", "Willow", "Wren")


def new_name() -> str:
    return f"{secrets.choice(_FIRST)} {secrets.choice(_SECOND)}"


def new_code(db: Session) -> str:
    for _ in range(8):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if db.query(BoardGroup.id).filter(BoardGroup.code == code).first() is None:
            return code
    raise RuntimeError("could not make a unique group code")


def clean_code(text) -> Optional[str]:
    """What the player typed, without spaces or dashes and in capitals; None if it cannot be a code."""
    if not isinstance(text, str):
        return None
    code = "".join(ch for ch in text.upper() if ch not in " -")
    if len(code) != CODE_LENGTH or any(ch not in CODE_ALPHABET for ch in code):
        return None
    return code


def show_code(code: str) -> str:
    return "-".join(code[i:i + 4] for i in range(0, len(code), 4))


def membership(db: Session, group_id: str, user_id: str) -> Optional[BoardGroupMember]:
    return db.query(BoardGroupMember).filter(
        BoardGroupMember.group_id == group_id, BoardGroupMember.user_id == user_id).first()


def memberships_of(db: Session, user_id: str) -> list:
    return db.query(BoardGroupMember).filter(BoardGroupMember.user_id == user_id).order_by(BoardGroupMember.joined_at).all()


def member_count(db: Session, group_id: str) -> int:
    return db.query(BoardGroupMember).filter(BoardGroupMember.group_id == group_id).count()


def visible_member_ids(db: Session, group_id: str, viewer_id: str) -> list:
    """Whose scores this viewer may be sent: every member who is not hiding, and always the viewer."""
    rows = db.query(BoardGroupMember).filter(BoardGroupMember.group_id == group_id).all()
    return [r.user_id for r in rows if r.user_id == viewer_id or not r.hide_score]


def out(db: Session, group: BoardGroup, viewer_id: str) -> dict:
    rows = (
        db.query(BoardGroupMember, User.username)
        .join(User, User.id == BoardGroupMember.user_id)
        .filter(BoardGroupMember.group_id == group.id)
        .all()
    )
    mine = next((m for m, _ in rows if m.user_id == viewer_id), None)
    is_owner = group.owner_id == viewer_id
    members = sorted(
        ({"username": name, "you": m.user_id == viewer_id, "owner": m.user_id == group.owner_id} for m, name in rows),
        key=lambda e: e["username"],
    )
    return {
        "id": group.id, "name": group.name, "members": members, "owner": is_owner,
        "hide_score": bool(mine and mine.hide_score),
        "code": show_code(group.code) if is_owner else None,
    }


def leave(db: Session, group: BoardGroup, user_id: str) -> None:
    """Take one account out. An owner's group passes to the longest-standing member; an empty group is deleted.
    The caller commits."""
    db.query(BoardGroupMember).filter(
        BoardGroupMember.group_id == group.id, BoardGroupMember.user_id == user_id).delete(synchronize_session=False)
    if group.owner_id != user_id:
        return
    heir = db.query(BoardGroupMember).filter(BoardGroupMember.group_id == group.id).order_by(
        BoardGroupMember.joined_at, BoardGroupMember.id).first()
    if heir is None:
        db.query(BoardGroup).filter(BoardGroup.id == group.id).delete(synchronize_session=False)
    else:
        group.owner_id = heir.user_id
        group.code = new_code(db)   # the old owner knew the old code
        db.flush()


def export_block(db: Session, user_id: str) -> list:
    """Account export: the groups this account is in (other players by username only)."""
    result = []
    for row in memberships_of(db, user_id):
        group = db.query(BoardGroup).filter(BoardGroup.id == row.group_id).first()
        if group is not None:
            entry = out(db, group, user_id)
            del entry["id"]
            result.append(entry)
    return result


def delete_for(db: Session, user_id: str) -> int:
    """Account deletion: leave every group. The caller commits."""
    rows = memberships_of(db, user_id)
    for row in rows:
        group = db.query(BoardGroup).filter(BoardGroup.id == row.group_id).first()
        if group is not None:
            leave(db, group, user_id)
    db.query(BoardGroupMember).filter(BoardGroupMember.user_id == user_id).delete(synchronize_session=False)
    return len(rows)
