"""Y-11: the hub's "around the site this week" feed (the rules; routes_activity.py owns the routes).

Every line is a structured record (a game slug and numbers, never a sentence or anything a player typed):
  * anonymous: how many saved games of one game were updated in the last seven days. Suppressed below
    stats.MIN_BUCKET, test accounts left out.
  * named: only for accounts that switched "show my username" on (off by default): username, game, day and
    achievement count. One line per account, newest first.
The feed is cached in-process for CACHE_SECONDS and dropped whenever a switch changes or an account is deleted.
"""

import re
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

import stats
from models import ActivitySetting, Save, User, UserProfile

DAYS = 7
MAX_NAMED = 10
MAX_GAMES = 12
CACHE_SECONDS = 300
SLUG_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,39}\Z")

_cache = {"at": None, "feed": None}


def clear_cache() -> None:
    _cache.update(at=None, feed=None)


def shows_name(db: Session, user_id: str) -> bool:
    row = db.query(ActivitySetting).filter(ActivitySetting.user_id == user_id).first()
    return bool(row and row.show_name)


def set_show_name(db: Session, user_id: str, value: bool) -> None:
    row = db.query(ActivitySetting).filter(ActivitySetting.user_id == user_id).first()
    if row is None:
        db.add(ActivitySetting(user_id=user_id, show_name=value))
    else:
        row.show_name = value
    db.commit()
    clear_cache()


def _since() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=DAYS)


def _game_lines(db: Session) -> list:
    test_users = db.query(User.id).filter(User.is_test.is_(True))
    rows = (
        db.query(Save.game_id, func.count(Save.save_code))
        .filter(Save.updated_at >= _since())
        .filter(or_(Save.user_id.is_(None), ~Save.user_id.in_(test_users)))
        .group_by(Save.game_id)
        .all()
    )
    kept = [(game, count) for game, count in rows if count >= stats.MIN_BUCKET and SLUG_RE.match(game or "")]
    kept.sort(key=lambda r: (-r[1], r[0]))
    return [{"kind": "saves", "game": game, "count": count} for game, count in kept[:MAX_GAMES]]


def _player_lines(db: Session) -> list:
    rows = (
        db.query(Save.game_id, Save.updated_at, Save.save_data, User.username, UserProfile.is_public)
        .join(User, User.id == Save.user_id)
        .join(ActivitySetting, ActivitySetting.user_id == User.id)
        .outerjoin(UserProfile, UserProfile.user_id == User.id)
        .filter(ActivitySetting.show_name.is_(True), User.is_test.is_(False), Save.updated_at >= _since())
        .order_by(Save.updated_at.desc())
        .limit(200)
        .all()
    )
    lines, seen = [], set()
    for game, updated, save_data, username, public in rows:
        if username in seen or not SLUG_RE.match(game or ""):
            continue
        seen.add(username)
        lines.append({"kind": "player", "username": username, "game": game, "day": updated.date().isoformat(),
                      "achievements": len(stats.extract_achievements(save_data)), "profile": bool(public)})
        if len(lines) >= MAX_NAMED:
            break
    return lines


def feed(db: Session) -> dict:
    now = time.monotonic()
    if _cache["feed"] is None or now - _cache["at"] > CACHE_SECONDS:
        _cache.update(at=now, feed={"days": DAYS, "lines": _player_lines(db) + _game_lines(db)})
    return _cache["feed"]
