"""FY-55: run codes a player chooses to share with their friends (the rules; routes_friend_runs.py owns the routes).

A run code (shared/run_code.py, FY-7) is a short RUN-<GAME>-... string holding a seed, a mode word, a score, up to two
whole numbers and, for some games, a payload of numbers the game unpacks itself. Nothing a player typed is in it. The
app is deployed from app/ alone, so the checks below are a strict port of run_code.decode()'s checks;
tests/test_friend_runs.py pins them to the original.

Rules:
  * One stored code per (account, game). Sharing again replaces it. Nothing is stored until the player presses Share.
  * Only accepted friends can read it. There is no message, note, name or ranking beside it.
"""

import re
from typing import Optional

from sqlalchemy.orm import Session

from models import FriendRun, User

# The games whose pages can paste a run code.
GAMES = ("aftermath", "grid", "loop", "thaw", "tide")

B32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
CHECK_LEN = 3
GROUP = 5
MAX_INPUT_LEN = 2000
MAX_SHORT_LEN = 80          # longest code with no payload, dashes not counted
MAX_LONG_LEN = 1230         # longest code with a payload, dashes not counted
MAX_DATA = 720
MAX_VALUE = (1 << 48) - 1
SEED_LIMIT = 31 ** 5
_ALIASES = {"O": "0", "I": "1", "L": "1"}
_SPACE = re.compile("[ \t\r\n\f\v\u00a0\u2000-\u200b\u202f\u205f\u3000\ufeff]+")
_DASHES = re.compile("[\u2010\u2011\u2012\u2013\u2014\u2212_]")
_MODE_OK = re.compile(r"[a-z0-9]{1,8}\Z")


def prefix_for(game: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", game.upper())[:12]


_BY_PREFIX = {prefix_for(game): game for game in GAMES}


def _checksum(prefix: str, body: str) -> str:
    h = 0xCBF29CE484222325
    for byte in ("run-code-v1|%s|%s" % (prefix, body)).encode("utf-8"):
        h = ((h ^ byte) * 0x100000001B3) & ((1 << 64) - 1)
    v = (h ^ (h >> 32)) & 0x7FFF
    return B32[v >> 10] + B32[(v >> 5) & 31] + B32[v & 31]


def _bytes_of(body: str) -> Optional[list]:
    bits = "".join("{:05b}".format(B32.index(c)) for c in body)
    whole = len(bits) // 8 * 8
    if "1" in bits[whole:]:
        return None
    return [int(bits[i:i + 8], 2) for i in range(0, whole, 8)]


def _varint(data: list, pos: int):
    value = shift = 0
    for _ in range(7):
        if pos >= len(data):
            return None
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, pos
        shift += 7
    return None


def _body_is_sound(data: list) -> bool:
    """True when the bytes are exactly one well-formed run record."""
    flags = data[0]
    if flags >> 5 != 1:
        return False
    has_seed, has_result, n_stats, has_data = flags & 0x10, flags & 0x08, (flags >> 1) & 3, flags & 1
    if n_stats > 2 or (n_stats and not has_result):
        return False
    pos = 1
    if has_seed:
        if pos + 4 > len(data) or int.from_bytes(bytes(data[pos:pos + 4]), "big") >= SEED_LIMIT:
            return False
        pos += 4
    if pos >= len(data):
        return False
    length = data[pos]
    pos += 1
    if length > 8 or pos + length > len(data):
        return False
    if length and not _MODE_OK.match(bytes(data[pos:pos + length]).decode("latin-1")):
        return False
    pos += length
    for _ in range((1 + n_stats) if has_result else 0):
        found = _varint(data, pos)
        if found is None or found[0] > MAX_VALUE:
            return False
        pos = found[1]
    if has_data:
        found = _varint(data, pos)
        if found is None or not 1 <= found[0] <= MAX_DATA or found[1] + found[0] > len(data):
            return False
        pos = found[1] + found[0]
    return pos == len(data)


def parse(text) -> Optional[tuple]:
    """(game slug, canonical code) for a well-formed run code of a shareable game, else None. Never raises."""
    if not isinstance(text, str) or len(text) > MAX_INPUT_LEN:
        return None
    cleaned = _SPACE.sub("", _DASHES.sub("-", text)).upper()
    parts = cleaned.split("-")
    if len(parts) < 3 or parts[0] != "RUN" or parts[1] not in _BY_PREFIX:
        return None
    prefix = parts[1]
    rest = "".join(_ALIASES.get(c, c) for c in "".join(parts[2:]))
    if len(rest) <= CHECK_LEN or any(c not in B32 for c in rest):
        return None
    body, check = rest[:-CHECK_LEN], rest[-CHECK_LEN:]
    if check != _checksum(prefix, body):
        return None
    data = _bytes_of(body)
    if not data or not _body_is_sound(data):
        return None
    if len(cleaned.replace("-", "")) > (MAX_LONG_LEN if data[0] & 1 else MAX_SHORT_LEN):
        return None
    grouped = "-".join(body[i:i + GROUP] for i in range(0, len(body), GROUP))
    return _BY_PREFIX[prefix], "RUN-%s-%s-%s" % (prefix, grouped, check)


# --- queries -------------------------------------------------------------------------------


def _out(row: FriendRun) -> dict:
    stamp = row.updated_at or row.created_at
    return {"game": row.game_id, "code": row.code, "date": stamp.date().isoformat() if stamp else None}


def mine(db: Session, user_id: str, game: Optional[str] = None) -> list:
    query = db.query(FriendRun).filter(FriendRun.user_id == user_id)
    if game is not None:
        query = query.filter(FriendRun.game_id == game)
    return [_out(row) for row in query.order_by(FriendRun.game_id).all()]


def of_friends(db: Session, friend_ids: list, game: Optional[str] = None) -> list:
    """Friends' shared codes, by name then game. Deliberately not ordered by any score."""
    if not friend_ids:
        return []
    query = db.query(FriendRun, User.username).join(User, User.id == FriendRun.user_id).filter(
        FriendRun.user_id.in_(friend_ids))
    if game is not None:
        query = query.filter(FriendRun.game_id == game)
    rows = query.order_by(User.username, FriendRun.game_id).all()
    return [dict(_out(row), username=username) for row, username in rows]
