"""R4-PI-21: bottle messages (rules and queries). routes_bottles.py owns the routes.

A bottle is one shell and one picked icon note, both words from the fixed lists below (games/tide/bottles.js draws
them; its tests keep the lists in step). Anyone with the code sees those two words and nothing else: no sender, no
date. Each account keeps its newest MAX_PER_ACCOUNT bottles and can take any of them back."""

from sqlalchemy.orm import Session

import invite_codes
from models import Bottle

SHELLS = ("scallop", "conch", "cowrie", "whelk", "sanddollar", "mussel")
NOTES = ("wave", "sun", "lighthouse", "heart", "star", "leaf", "fish", "boat")
MAX_PER_ACCOUNT = 10
MAX_ROWS = 20000        # bottles on the whole server


def rows_of(db: Session, user_id: str) -> list:
    """This account's bottles, newest first."""
    return db.query(Bottle).filter(Bottle.user_id == user_id).order_by(Bottle.number.desc()).all()


def _out(row: Bottle) -> dict:
    return {"code": invite_codes.show_code(row.code), "shell": row.shell, "note": row.note,
            "date": row.created_at.date().isoformat() if row.created_at is not None else None}


def mine(db: Session, user_id: str) -> dict:
    return {"bottles": [_out(r) for r in rows_of(db, user_id)], "max": MAX_PER_ACCOUNT}


def cork(db: Session, user_id: str, shell: str, note: str) -> bool:
    """Put one more bottle afloat, dropping this account's oldest beyond the cap. False when the server is full."""
    held = rows_of(db, user_id)
    if len(held) < MAX_PER_ACCOUNT and db.query(Bottle.id).count() >= MAX_ROWS:
        return False
    for old in held[MAX_PER_ACCOUNT - 1:]:
        db.delete(old)
    db.add(Bottle(user_id=user_id, code=invite_codes.new_code(db, Bottle.code), shell=shell, note=note,
                  number=(held[0].number + 1) if held else 1))
    db.commit()
    return True


def find(db: Session, code_text):
    code = invite_codes.clean_code(code_text)
    return db.query(Bottle).filter(Bottle.code == code).first() if code else None


def export_block(db: Session, user_id: str) -> list:
    return mine(db, user_id)["bottles"]


def delete_for(db: Session, user_id: str) -> int:
    """Account deletion. The caller commits."""
    return db.query(Bottle).filter(Bottle.user_id == user_id).delete(synchronize_session=False)
