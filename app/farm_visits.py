"""L-12: Le Champ de Mots "classmate farm visits" (the rules; routes_farm_visits.py owns the routes).

A player may press Share to publish a small picture of their farm: how many plots of each course week are at each
growth stage, the decor they placed, their plot skin and the in-game day number. No name, no save and no typed text.
Anyone with the code can read it. A signed-in visitor may leave a "care package" of up to five course word ids for the
owner to practise. Nothing is stored until Share is pressed; Stop sharing removes the picture and its packages; both
are part of the account export and go when the account is deleted.

The ids below mirror the game's own lists (games/champ-de-mots); its tests read this file and keep them in step.
"""

import json
import re
import secrets
from typing import Optional

from sqlalchemy.orm import Session

from models import CarePackage, FarmShare

GAME_ID = "champ-de-mots"
CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ"
CODE_LENGTH = 8
MAX_WEEKS = 40
STAGES = 5
MAX_PLOTS_PER_STAGE = 500
MAX_DAY = 100_000
LAYOUT_ROWS, LAYOUT_COLS = 8, 7
DECOR_IDS = ("fence", "flowers", "tree", "scarecrow", "bench", "lamp", "pond", "hive", "fountain", "windmill")
SKIN_IDS = ("", "clay", "stone", "crate", "lantern", "hedge", "gilt", "market", "fete")
MAX_WORDS = 5
MAX_PACKAGES = 20
WORD_ID_RE = re.compile(r"fren15[12]-w\d{1,2}-[a-z]+(?:-[a-z]+)?\d{2,3}-i\d{2,3}\Z")
CELL_RE = re.compile(r"[0-7],[0-6]\Z")


def clean_code(text) -> Optional[str]:
    """The eight stored characters of a farm code (dashes, spaces, case and a FARM prefix do not matter), or None."""
    if not isinstance(text, str) or len(text) > 40:
        return None
    raw = re.sub(r"[\s-]", "", text).upper()
    raw = raw[4:] if raw.startswith("FARM") else raw
    return raw if len(raw) == CODE_LENGTH and all(c in CODE_ALPHABET for c in raw) else None


def farm_problem(weeks: list, layout: dict, skin: str) -> Optional[str]:
    """One plain sentence when a farm picture is out of range, else None."""
    if not 1 <= len(weeks) <= MAX_WEEKS or any(
            len(week) != STAGES or any(not 0 <= n <= MAX_PLOTS_PER_STAGE for n in week) for week in weeks):
        return "Those plot counts are not a farm."
    if len(layout) > LAYOUT_ROWS * LAYOUT_COLS or any(
            not CELL_RE.match(cell) or piece not in DECOR_IDS for cell, piece in layout.items()):
        return "That decor layout is not one the game makes."
    if skin not in SKIN_IDS:
        return "That plot skin is not one the game has."
    return None


def clean_words(words: list) -> Optional[list]:
    """One to five different course word ids, or None."""
    if not 1 <= len(words) <= MAX_WORDS or len(set(words)) != len(words):
        return None
    return list(words) if all(isinstance(w, str) and WORD_ID_RE.match(w) for w in words) else None


def new_code(db: Session) -> str:
    for _ in range(20):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if db.query(FarmShare).filter(FarmShare.code == code).first() is None:
            return code
    raise RuntimeError("could not make a free farm code")


def _date(value) -> Optional[str]:
    return value.date().isoformat() if value is not None else None


def packages_for(db: Session, owner_id: str) -> list:
    rows = db.query(CarePackage).filter(CarePackage.owner_id == owner_id).order_by(
        CarePackage.created_at.desc(), CarePackage.id).all()
    return [{"id": r.id, "words": json.loads(r.words_json), "date": _date(r.created_at)} for r in rows]


def mine(db: Session, user_id: str) -> dict:
    row = db.query(FarmShare).filter(FarmShare.user_id == user_id).first()
    if row is None:
        return {"shared": False, "code": None, "date": None, "packages": []}
    return {"shared": True, "code": row.code, "date": _date(row.updated_at or row.created_at),
            "packages": packages_for(db, user_id)}


def add_package(db: Session, owner_id: str, sender_id: str, words: list) -> None:
    """One package per sender per farm (a second replaces the first); the oldest go beyond MAX_PACKAGES."""
    db.query(CarePackage).filter(CarePackage.owner_id == owner_id, CarePackage.sender_id == sender_id).delete(
        synchronize_session=False)
    db.add(CarePackage(owner_id=owner_id, sender_id=sender_id, words_json=json.dumps(words)))
    db.flush()
    extra = db.query(CarePackage).filter(CarePackage.owner_id == owner_id).order_by(
        CarePackage.created_at.desc(), CarePackage.id).offset(MAX_PACKAGES).all()
    for row in extra:
        db.delete(row)
    db.commit()


def export_block(db: Session, user_id: str) -> dict:
    """What the account export holds: the shared picture, packages received and packages sent (no other account)."""
    row = db.query(FarmShare).filter(FarmShare.user_id == user_id).first()
    sent = db.query(CarePackage).filter(CarePackage.sender_id == user_id).order_by(CarePackage.created_at).all()
    return {
        "shared": None if row is None else
        {"code": row.code, "farm": json.loads(row.farm_json), "date": _date(row.updated_at or row.created_at)},
        "care_packages_received": packages_for(db, user_id),
        "care_packages_sent": [{"words": json.loads(r.words_json), "date": _date(r.created_at)} for r in sent],
    }
