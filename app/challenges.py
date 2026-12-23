"""Z-2: asynchronous challenge links. Which games can be challenged, and the shared queries.
routes_challenges.py owns the routes.

A game joins with one register_game(...) call: its score direction and range, and the pattern its
seeds must match (so nothing but a real seed or puzzle code is ever stored). The page side is
shared/challenge.js. Scores come from the client: a friendly dare, not anti-cheat.
"""

import math
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

import friends
from models import Challenge, ChallengeResult, User

AUDIENCES = ("friends", "link")
MAX_PER_ACCOUNT = 50
MAX_RESULTS = 100
FRIEND_LIST_DAYS = 30
FRIEND_LIST_PER_PERSON = 3

GAMES: dict = {}


def register_game(game_id: str, *, order: str, low: float, high: float, unit: str, seed: str, integer: bool = True) -> None:
    if order not in ("asc", "desc") or not low < high:
        raise ValueError("order must be 'asc' or 'desc' and low below high")
    GAMES[game_id] = {"order": order, "low": low, "high": high, "unit": unit, "integer": integer, "seed": re.compile(seed)}


# Signal: a daily or archive puzzle ("2026-12-24:easy") or a practice code; the score is pings used
# on a winning run, lower is better.
register_game("signal", order="asc", low=0, high=20, unit="pings",
              seed=r"\A(?:P-[EHWB][0-9A-HJKMNP-TV-Z]{5}|\d{4}-\d{2}-\d{2}:(?:easy|hard))\Z")


def config(game_id: str) -> Optional[dict]:
    return GAMES.get(game_id)


def valid_score(cfg: dict, score) -> Optional[float]:
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
        return None
    if cfg["integer"] and score != int(score):
        return None
    return float(score) if cfg["low"] <= score <= cfg["high"] else None


def valid_seed(cfg: dict, seed: str) -> bool:
    return isinstance(seed, str) and len(seed) <= 64 and bool(cfg["seed"].match(seed))


def beats(cfg: dict, theirs: float, target: float) -> bool:
    return theirs < target if cfg["order"] == "asc" else theirs > target


def new_code() -> str:
    return secrets.token_urlsafe(8)


def by_code(db: Session, code: str) -> Optional[Challenge]:
    return db.query(Challenge).filter(Challenge.code == code).first()


def may_answer(db: Session, challenge: Challenge, user_id: str) -> bool:
    return challenge.audience == "link" or friends.are_friends(db, challenge.user_id, user_id)


def drop(db: Session, challenge_ids: list) -> None:
    if not challenge_ids:
        return
    db.query(ChallengeResult).filter(ChallengeResult.challenge_id.in_(challenge_ids)).delete(synchronize_session=False)
    db.query(Challenge).filter(Challenge.id.in_(challenge_ids)).delete(synchronize_session=False)


def summary(row: Challenge) -> dict:
    cfg = GAMES.get(row.game_id) or {}
    return {
        "code": row.code, "game": row.game_id, "seed": row.seed, "score": row.score, "unit": cfg.get("unit", ""),
        "order": cfg.get("order", "desc"), "audience": row.audience,
        "date": row.created_at.date().isoformat() if row.created_at else None,
    }


def results_for(db: Session, owner_id: str, rows: list) -> dict:
    """challenge id -> [(result, username)] the challenger may see: everyone on a "link" challenge,
    otherwise only people who are still friends."""
    if not rows:
        return {}
    found = (
        db.query(ChallengeResult, User.username).join(User, User.id == ChallengeResult.user_id)
        .filter(ChallengeResult.challenge_id.in_([row.id for row in rows]))
        .order_by(ChallengeResult.updated_at.desc()).all()
    )
    mates = set(friends.friend_ids(db, owner_id))
    by_id = {row.id: row for row in rows}
    out: dict = {}
    for result, username in found:
        if by_id[result.challenge_id].audience == "link" or result.user_id in mates:
            out.setdefault(result.challenge_id, []).append((result, username))
    return out


def from_friends(db: Session, user_id: str, friend_ids: list, now: Optional[datetime] = None) -> dict:
    """friend id -> their recent challenges (newest first), each with the caller's own answer."""
    if not friend_ids:
        return {}
    since = (now or datetime.now(timezone.utc)) - timedelta(days=FRIEND_LIST_DAYS)
    rows = (
        db.query(Challenge).filter(Challenge.user_id.in_(friend_ids), Challenge.created_at >= since.replace(tzinfo=None))
        .order_by(Challenge.created_at.desc(), Challenge.id).all()
    )
    mine = {
        r.challenge_id: r.score for r in db.query(ChallengeResult)
        .filter(ChallengeResult.user_id == user_id, ChallengeResult.challenge_id.in_([row.id for row in rows])).all()
    } if rows else {}
    out: dict = {}
    for row in rows:
        entries = out.setdefault(row.user_id, [])
        if len(entries) < FRIEND_LIST_PER_PERSON:
            entry = summary(row)
            entry["your_score"] = mine.get(row.id)
            entries.append(entry)
    return out
