"""R4-CLP-9: Chronicle friends' badges (rules and queries). routes_badges.py owns the routes.

A player who chooses to share publishes a "badge card": an emblem and the ids of the sets they have finished, both from
the fixed lists below, under an invite code. Friends add the code in their own browser. The card names nobody and holds
no typed text; stopping sharing removes it."""

import json
from typing import Optional

from sqlalchemy.orm import Session

import invite_codes
from models import BadgeCard

EMBLEMS = ("lamp", "quill", "compass", "hourglass", "key", "scroll", "anchor", "owl")
# Chronicle's sets (games/chronicle/sets and data; its tests keep the page in step).
SET_IDS = ("presidents-sample", "history-of-computing", "ancient-greece", "history-of-food", "space-race")
MAX_ROWS = 20000


def card_of(db: Session, user_id: str) -> Optional[BadgeCard]:
    return db.query(BadgeCard).filter(BadgeCard.user_id == user_id).first()


def _public(row: BadgeCard) -> dict:
    stored = json.loads(row.sets_json)
    return {"emblem": row.emblem, "sets": [s for s in SET_IDS if s in stored]}


def mine(db: Session, user_id: str) -> dict:
    row = card_of(db, user_id)
    if row is None:
        return {"shared": False, "code": None, "emblem": None, "sets": []}
    return dict(_public(row), shared=True, code=invite_codes.show_code(row.code))


def publish(db: Session, user_id: str, emblem: str, sets: list) -> bool:
    """Store or replace this account's card (the code stays). False when the server is full."""
    stored = json.dumps([s for s in SET_IDS if s in sets])
    row = card_of(db, user_id)
    if row is None:
        if db.query(BadgeCard.user_id).count() >= MAX_ROWS:
            return False
        db.add(BadgeCard(user_id=user_id, code=invite_codes.new_code(db, BadgeCard.code), emblem=emblem,
                         sets_json=stored))
    else:
        row.emblem, row.sets_json = emblem, stored
    db.commit()
    return True


def look(db: Session, code_text) -> Optional[dict]:
    code = invite_codes.clean_code(code_text)
    row = db.query(BadgeCard).filter(BadgeCard.code == code).first() if code else None
    return None if row is None else _public(row)


def export_block(db: Session, user_id: str) -> dict:
    return mine(db, user_id)


def delete_for(db: Session, user_id: str) -> int:
    """Stop sharing, or account deletion. The caller commits."""
    return db.query(BadgeCard).filter(BadgeCard.user_id == user_id).delete(synchronize_session=False)
