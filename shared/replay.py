"""shared/replay.py: the shared replay format (planning/TODO.md Z-14), Python side.

A replay is the SEED plus the PLAYER'S INPUTS, never the state. Because a game's engine is deterministic for a
given seed, feeding the same inputs back reproduces the whole run, step by step, from a few dozen bytes:

    {"v": 1, "game": "signal", "seed": "2026-10-05", "mode": "easy",
     "inputs": [{"action": "ping", "r": 4, "c": 4}, {"action": "mark", "r": 2, "c": 6}, ...],
     "result": {"won": true, "score": 4, "stats": [5]}}          (result is null for an unfinished run)

    seed    text up to 32 characters of A-Z a-z 0-9 : _ . -   (a date, a practice code, a run seed: the game decides)
    mode    "" or up to 8 characters of a-z 0-9
    inputs  at most schema["max_inputs"] (never more than MAX_INPUTS) requests the engine ACCEPTED, in order.
            Each is {"action": name, <whole-number arguments>}. The game's ``schema`` lists the actions and the
            argument names, so a code can never carry text, a name, an account or anything but small numbers.
    result  a CLAIM about how the run ended (won, a score, up to two more numbers). It is only displayed:
            the replay recomputes the real end, and a decoded code is never a verified score (``verified`` False).

The schema a game passes in:  {"game": "signal", "actions": ["ping", "mark", ...], "args": {"ping": ["r", "c"], ...},
"max_inputs": 120, "max_arg": 63}. The ORDER of ``actions`` is part of the code format (an action is written as its
index), so a game may only append to it.

Share code (the run-code style, planning/SHARED-COMPONENTS.md "Run codes"):

    REPLAY-SIGNAL-8H0M2-.....-CCCC      readable header, packed body in groups of 5 (base 32), 4-character checksum

Functions (all pure: no I/O, no clock, no randomness; a bad value never raises, it returns an error):
    validate(record, schema)   -> {"ok", "reason", "message", "record"}   (record is a cleaned copy: unknown keys dropped)
    encode(record, schema)     -> code text; raises ReplayError (.reason)
    decode(text, schema)       -> {"ok", "error", "message", "code", "record", "verified": False}
    replay(handle, record, schema, start, frame)
                               -> feeds the inputs to ``handle`` (a callable: request dict -> response dict) and
                                  returns {"ok", "frames", "steps", "rejected"}; see its docstring.

BUG REPRODUCTION (no backend involved): a player who hits a problem copies their replay code into the bug report; an
admin pastes it into that game's Replay panel and watches the same puzzle and moves, read-only, on their own device.

``shared/replay.js`` implements the SAME format (validate, encode, decode); ``shared/tests/test_replay_browser.py``
pins the two together. A deliberate change to the format must bump FORMAT_VERSION, because shared codes would otherwise
change meaning. Needs only the standard library, so it runs under CPython 3.9 and Pyodide.
"""

import re

FORMAT_VERSION = 1
HEADER = "REPLAY"
B32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"   # Crockford base 32: no I, L, O or U (same as run codes)
CHECK_LEN = 4                               # 20 bits
GROUP = 5
MAX_INPUTS = 200
MAX_ARG = 65535
MAX_VALUE = (1 << 31) - 1
MAX_SEED = 32
MAX_MODE = 8
MAX_STATS = 2
MAX_INPUT_LEN = 3000                        # longer pasted text is refused without reading it
MAX_JSON_LEN = 30000                        # longest record text a game should accept from the page
MAX_FRAMES = MAX_INPUTS + 1

_SEED_OK = re.compile(r"^[A-Za-z0-9:_.\-]{1,%d}$" % MAX_SEED)
_MODE_OK = re.compile(r"^[a-z0-9]{0,%d}$" % MAX_MODE)
_GAME_OK = re.compile(r"^[a-z0-9\-]{2,24}$")
_NAME_OK = re.compile(r"^[a-z_]{1,16}$")
_DASHES = re.compile(r"[\u2010\u2011\u2012\u2013\u2014\u2212_]")
_SPACE = re.compile(r"[ \t\r\n\f\v\u00a0\u2000-\u200b\u202f\u205f\u3000\ufeff]+")
_ALIASES = {"O": "0", "I": "1", "L": "1"}

MESSAGES = {
    "type": "That is not a replay.",
    "version": "That replay was made by a newer version of the game. Update and try again.",
    "game": "That replay is for another game.",
    "seed": "That replay has no valid puzzle seed.",
    "mode": "That replay has an invalid mode.",
    "inputs": "That replay has too many or malformed moves.",
    "input": "That replay contains a move this game does not know.",
    "result": "That replay has an invalid result.",
    "empty": "Paste a replay code first.",
    "too-long": "That is too long to be a replay code.",
    "format": "That does not look like a replay code. Replay codes start with REPLAY and use letters and digits.",
    "checksum": "That replay code has a typing mistake: check each character and try again.",
    "wrong-game": "That replay code is for {other}, not this game.",
}


class ReplayError(ValueError):
    """Raised by ``encode``. ``reason`` is one of the validate reasons."""

    def __init__(self, reason, message):
        super().__init__(message)
        self.reason = reason


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _schema_ok(schema):
    return (isinstance(schema, dict) and isinstance(schema.get("actions"), list) and isinstance(schema.get("args"), dict)
            and _GAME_OK.match(str(schema.get("game", ""))) is not None
            and all(isinstance(a, str) and _NAME_OK.match(a) for a in schema["actions"])
            and len(schema["actions"]) <= 120)


def _limits(schema):
    max_inputs = min(MAX_INPUTS, schema.get("max_inputs", MAX_INPUTS)) if _is_int(schema.get("max_inputs", 0)) else MAX_INPUTS
    max_arg = min(MAX_ARG, schema.get("max_arg", MAX_ARG)) if _is_int(schema.get("max_arg", 0)) else MAX_ARG
    return max_inputs, max_arg


# -- validate ----------------------------------------------------------------------------------------
def _bad(reason):
    return {"ok": False, "reason": reason, "message": MESSAGES[reason], "record": None}


def clean_input(item, schema):
    """A cleaned copy of one request ({"action", args...}) for ``schema``, or None if it is not allowed."""
    if not isinstance(item, dict):
        return None
    action = item.get("action")
    if not isinstance(action, str) or action not in schema["actions"]:
        return None
    _, max_arg = _limits(schema)
    out = {"action": action}
    for name in schema["args"].get(action, []):
        value = item.get(name)
        if not _is_int(value) or not 0 <= value <= max_arg:
            return None
        out[name] = value
    return out


def validate(record, schema):
    """Check a replay record (never raises). ``record`` is a cleaned copy: unknown keys are dropped, every value is
    re-typed, and anything out of range rejects the whole record (a half-trusted replay is worse than none)."""
    if not _schema_ok(schema):
        return _bad("game")
    if not isinstance(record, dict):
        return _bad("type")
    if not _is_int(record.get("v")) or record["v"] != FORMAT_VERSION:
        return _bad("version" if _is_int(record.get("v")) and record["v"] > FORMAT_VERSION else "type")
    if record.get("game") != schema["game"]:
        return _bad("game")
    seed = record.get("seed")
    if not isinstance(seed, str) or not _SEED_OK.match(seed):
        return _bad("seed")
    mode = record.get("mode", "")
    if not isinstance(mode, str) or not _MODE_OK.match(mode):
        return _bad("mode")
    inputs = record.get("inputs")
    max_inputs, _ = _limits(schema)
    if not isinstance(inputs, list) or len(inputs) > max_inputs:
        return _bad("inputs")
    cleaned = []
    for item in inputs:
        one = clean_input(item, schema)
        if one is None:
            return _bad("input")
        cleaned.append(one)
    result = record.get("result")
    if result is not None:
        if not isinstance(result, dict) or not isinstance(result.get("won"), bool):
            return _bad("result")
        score, stats = result.get("score"), result.get("stats", [])
        if not _is_int(score) or not 0 <= score <= MAX_VALUE:
            return _bad("result")
        if not isinstance(stats, list) or len(stats) > MAX_STATS or not all(_is_int(s) and 0 <= s <= MAX_VALUE for s in stats):
            return _bad("result")
        result = {"won": result["won"], "score": score, "stats": list(stats)}
    clean = {"v": FORMAT_VERSION, "game": schema["game"], "seed": seed, "mode": mode, "inputs": cleaned, "result": result}
    return {"ok": True, "reason": "", "message": "", "record": clean}


# -- bytes <-> text ---------------------------------------------------------------------------------
def _varint(n):
    out = []
    while True:
        low, n = n % 128, n // 128
        out.append(low | 128 if n else low)
        if not n:
            return out


def _read_varint(data, pos):
    value, scale = 0, 1
    for i in range(5):
        if pos + i >= len(data):
            return None
        byte = data[pos + i]
        value += (byte % 128) * scale
        scale *= 128
        if byte < 128:
            if i > 0 and byte == 0:
                return None  # a canonical varint never ends in a zero group
            return value, pos + i + 1
    return None


def _to_b32(data):
    bits = "".join("{:08b}".format(b) for b in data)
    bits += "0" * (-len(bits) % 5)
    return "".join(B32[int(bits[i:i + 5], 2)] for i in range(0, len(bits), 5))


def _from_b32(text):
    bits = "".join("{:05b}".format(B32.index(c)) for c in text)
    whole = len(bits) // 8 * 8
    if "1" in bits[whole:]:
        return None
    return [int(bits[i:i + 8], 2) for i in range(0, whole, 8)]


def _fnv1a64(text):
    h = 0xCBF29CE484222325
    for byte in text.encode("utf-8"):
        h ^= byte
        h = (h * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


def _checksum(prefix, body):
    h = _fnv1a64("replay-v%d|%s|%s" % (FORMAT_VERSION, prefix, body))
    v = (h ^ (h >> 32)) & 0xFFFFF
    return B32[v >> 15] + B32[(v >> 10) & 31] + B32[(v >> 5) & 31] + B32[v & 31]


def prefix_for(game):
    return re.sub("[^A-Z0-9]", "", game.upper())[:12]


def _group(body):
    return "-".join(body[i:i + GROUP] for i in range(0, len(body), GROUP))


# -- encode / decode -------------------------------------------------------------------------------
def encode(record, schema):
    """The share code for a record; raises ``ReplayError`` when the record is not valid for ``schema``."""
    checked = validate(record, schema)
    if not checked["ok"]:
        raise ReplayError(checked["reason"], checked["message"])
    rec = checked["record"]
    result = rec["result"]
    flags = FORMAT_VERSION << 5
    if result is not None:
        flags |= 0x10 | (0x08 if result["won"] else 0) | (len(result["stats"]) << 1)
    out = [flags, len(rec["seed"])] + list(rec["seed"].encode("ascii"))
    out += [len(rec["mode"])] + list(rec["mode"].encode("ascii"))
    out += _varint(len(rec["inputs"]))
    for item in rec["inputs"]:
        out.append(schema["actions"].index(item["action"]))
        for name in schema["args"].get(item["action"], []):
            out += _varint(item[name])
    if result is not None:
        out += _varint(result["score"])
        for s in result["stats"]:
            out += _varint(s)
    body = _to_b32(out)
    prefix = prefix_for(schema["game"])
    return "%s-%s-%s-%s" % (HEADER, prefix, _group(body), _checksum(prefix, body))


def _fail(error, **fmt):
    return {"ok": False, "error": error, "message": MESSAGES[error].format(**fmt), "code": "", "record": None, "verified": False}


def decode(text, schema):
    """Read a pasted replay code (never raises). Forgives case, spaces, odd dashes and the look-alikes O (0), I and L (1).
    Returns {"ok", "error", "message", "code" (canonical), "record" (validated), "verified": False}."""
    if not _schema_ok(schema):
        return _fail("game")
    if not isinstance(text, str):
        return _fail("empty")
    if len(text) > MAX_INPUT_LEN:
        return _fail("too-long")
    s = _SPACE.sub("", _DASHES.sub("-", text)).upper()
    if not s:
        return _fail("empty")
    prefix = prefix_for(schema["game"])
    flat = s.replace("-", "")
    lead = HEADER + prefix
    if flat.startswith(lead):
        rest = flat[len(lead):]
    else:
        parts = s.split("-")
        if parts[0] != HEADER or len(parts) < 3 or not re.match("^[A-Z0-9]{2,12}$", parts[1]):
            return _fail("format")
        return _fail("wrong-game", other=parts[1])
    rest = "".join(_ALIASES.get(c, c) for c in rest)
    if len(rest) <= CHECK_LEN or any(c not in B32 for c in rest):
        return _fail("format")
    body, check = rest[:-CHECK_LEN], rest[-CHECK_LEN:]
    if check != _checksum(prefix, body):
        return _fail("checksum")
    data = _from_b32(body)
    if not data:
        return _fail("format")
    flags = data[0]
    if flags >> 5 != FORMAT_VERSION:
        return _fail("version")
    has_result, won, n_stats, reserved = bool(flags & 0x10), bool(flags & 0x08), (flags >> 1) & 3, flags & 1
    if reserved or n_stats > MAX_STATS or (not has_result and (won or n_stats)):
        return _fail("format")
    pos = 1
    texts = []
    for limit, pattern in ((MAX_SEED, _SEED_OK), (MAX_MODE, _MODE_OK)):
        if pos >= len(data):
            return _fail("format")
        n = data[pos]
        pos += 1
        if n > limit or pos + n > len(data):
            return _fail("format")
        value = bytes(data[pos:pos + n]).decode("latin-1")
        pos += n
        if not pattern.match(value):
            return _fail("format")
        texts.append(value)
    r = _read_varint(data, pos)
    max_inputs, _ = _limits(schema)
    if r is None or r[0] > max_inputs:
        return _fail("format")
    count, pos = r
    inputs = []
    for _ in range(count):
        if pos >= len(data) or data[pos] >= len(schema["actions"]):
            return _fail("format")
        action = schema["actions"][data[pos]]
        pos += 1
        item = {"action": action}
        for name in schema["args"].get(action, []):
            r = _read_varint(data, pos)
            if r is None:
                return _fail("format")
            item[name], pos = r
        inputs.append(item)
    result = None
    if has_result:
        r = _read_varint(data, pos)
        if r is None:
            return _fail("format")
        score, pos = r
        stats = []
        for _ in range(n_stats):
            r = _read_varint(data, pos)
            if r is None:
                return _fail("format")
            stats.append(r[0])
            pos = r[1]
        result = {"won": won, "score": score, "stats": stats}
    if pos != len(data):
        return _fail("format")
    checked = validate({"v": FORMAT_VERSION, "game": schema["game"], "seed": texts[0], "mode": texts[1],
                        "inputs": inputs, "result": result}, schema)
    if not checked["ok"]:
        return _fail("format")
    return {"ok": True, "error": "", "message": "", "code": "%s-%s-%s-%s" % (HEADER, prefix, _group(body), check),
            "record": checked["record"], "verified": False}


# -- the driver -------------------------------------------------------------------------------------
def _step(handle, request, frame):
    """(ok, message, frame) for one request; an engine exception becomes a rejected step, never a crash."""
    try:
        resp = handle(dict(request))
    except Exception as exc:  # noqa: BLE001 -- a replay must never take the page down
        return False, "The engine refused this step (%s)." % exc, None
    if not isinstance(resp, dict):
        return False, "The engine gave no answer for this step.", None
    return bool(resp.get("ok")), resp.get("message") or resp.get("error"), frame(resp)


def replay(handle, record, schema, start=(), frame=None):
    """Feed a record's inputs through ``handle`` and return every step.

    handle   callable taking a request dict and returning a response dict (a game's ``handle_dict``, wrapped so it
             cannot touch the player's real save: see games/signal/signal_replay.py)
    record   a replay record; it is validated first, so a hostile record is refused before any engine call
    start    requests sent first, not part of the record (for example boot and open-this-puzzle); their answers are
             not frames, but the LAST one gives frame 0
    frame    callable response -> JSON-safe value kept for each step (default: the response's "view")

    Returns {"ok": False, "error", "message"} for a bad record, else {"ok": True, "frames": [...], "steps": n,
    "rejected": k, "record": cleaned}. frames[0] is the state before any input; frames[i] the state after input i:
    {"i": i, "request": the input or None, "ok": bool, "message": text or None, "view": frame(response)}. A step the
    engine rejects keeps its frame (ok False) and the replay goes on, so one stale move cannot hide the rest.
    Deterministic: the same record and engine always give the same frames."""
    checked = validate(record, schema)
    if not checked["ok"]:
        return {"ok": False, "error": checked["reason"], "message": checked["message"]}
    rec = checked["record"]
    pick = frame or (lambda resp: resp.get("view"))
    last = None
    for request in start:
        ok, message, last = _step(handle, request, pick)
        if not ok:
            return {"ok": False, "error": "start", "message": message or "The replay could not open its puzzle."}
    frames = [{"i": 0, "request": None, "ok": True, "message": None, "view": last}]
    rejected = 0
    for i, item in enumerate(rec["inputs"], 1):
        ok, message, view = _step(handle, item, pick)
        if not ok:
            rejected += 1
            view = frames[-1]["view"]
        frames.append({"i": i, "request": item, "ok": ok, "message": message, "view": view})
    return {"ok": True, "frames": frames, "steps": len(rec["inputs"]), "rejected": rejected, "record": rec}
