"""The resident's saved state: moods, lasting biases, memories and a little history, as a versioned JSON file.

Shape (schema 1):
    {
      "schema": 1, "character": "ohm", "style": "optimizer", "updated": "<iso text or null>",
      "moods":   {"boredom": 0..1, "curiosity": 0..1, "attachment": 0..1},
      "biases":  {"favourite": {"game", "strength"}, "grudge": {"key", "label", "strength"} | null,
                  "dislikes": [{"key", "label", "strength"}, ...]},
      "memories": [{"id": "m0001", "text", "game", "tags": [...], "mood": {3 moods}, "created", "pinned"}],
      "counters": {"memory": n, "wakes": n},
      "history":  {"sessions", "wins", "losses", "mistakes_total", "last_mode", "recent_modes": [...],
                   "mode_fit": {mode: 0..1}, "days_played": {"YYYY-MM-DD": [modes]}}
    }

Rules worth knowing:
* Loading never raises. A missing, unreadable, corrupt or newer-than-known file gives the defaults (and ``load_state``
  says why in its notes); a file with some bad fields keeps the good fields and repairs the bad ones.
* Time away changes nothing. No rule here takes a number of days: Ohm does not get lonelier, sadder or guiltier because
  the owner was away.
* Biases move in small capped steps (MAX_BIAS_STEP per session, whatever the rule asks for) so they shift slowly.
* Memories are capped (MAX_MEMORIES). When the store is full the oldest unpinned memory is dropped first (oldest =
  lowest id); if every memory is pinned the oldest pinned one goes. Pinned memories are the ones a later dream or a
  wish cited. Text is cut to MAX_MEMORY_TEXT characters, tags to MAX_TAGS tags of MAX_TAG_LEN characters.
* Nothing here reads the clock: callers pass ``now`` (an ISO text) so tests are deterministic.
"""

import copy
import json
import math
import os

from resident.styles import CHARACTERS, DEFAULT_CHARACTER, STYLES

SCHEMA_VERSION = 1
MOOD_KEYS = ("boredom", "curiosity", "attachment")
MAX_MEMORIES = 200
MAX_MEMORY_TEXT = 280
MAX_TAGS = 6
MAX_TAG_LEN = 24
MAX_DISLIKES = 8
MAX_RECENT_MODES = 7
MAX_DAYS_PLAYED = 14
MAX_BIAS_STEP = 0.05
MOOD_REGRESSION = 0.10  # each session a mood moves this fraction of the way back to the character's resting point


def clamp01(value):
    return max(0.0, min(1.0, value))


def _num(value, default):
    """A finite float, else the default (bool and nan/inf are not numbers here)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    value = float(value)
    return value if math.isfinite(value) else default


def _r(value):
    return round(value, 4)


# ----------------------------------------------------------------------------------------------- defaults

def default_state(character=DEFAULT_CHARACTER, now=None):
    char = CHARACTERS.get(character) or CHARACTERS[DEFAULT_CHARACTER]
    return {
        "schema": SCHEMA_VERSION,
        "character": character if character in CHARACTERS else DEFAULT_CHARACTER,
        "style": char["style"],
        "updated": now,
        "moods": dict(char["start_moods"]),
        "biases": {
            "favourite": dict(char["favourite"]),
            "grudge": dict(char["grudge"]) if char.get("grudge") else None,
            "dislikes": [dict(d) for d in char["dislikes"]],
        },
        "memories": [],
        "counters": {"memory": 0, "wakes": 0},
        "history": {
            "sessions": 0, "wins": 0, "losses": 0, "mistakes_total": 0, "last_mode": None,
            "recent_modes": [], "mode_fit": {}, "days_played": {},
        },
    }


# ----------------------------------------------------------------------------------------------- validation

def _clean_text(value, limit):
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    return text[:limit] if text else None


def _clean_bias(item, strict_key=True):
    if not isinstance(item, dict):
        return None
    key = _clean_text(item.get("key"), 40)
    label = _clean_text(item.get("label"), 120)
    if key is None or label is None:
        return None
    return {"key": key, "label": label, "strength": _r(clamp01(_num(item.get("strength"), 0.5)))}


def _clean_memory(item):
    if not isinstance(item, dict):
        return None
    mid = item.get("id")
    if not isinstance(mid, str) or not mid.startswith("m") or not mid[1:].isdigit():
        return None
    text = _clean_text(item.get("text"), MAX_MEMORY_TEXT)
    game = _clean_text(item.get("game"), 40)
    if text is None or game is None:
        return None
    tags = []
    for tag in item.get("tags") if isinstance(item.get("tags"), list) else []:
        tag = _clean_text(tag, MAX_TAG_LEN)
        if tag and tag not in tags:
            tags.append(tag)
    mood = item.get("mood") if isinstance(item.get("mood"), dict) else {}
    return {
        "id": mid, "text": text, "game": game, "tags": tags[:MAX_TAGS],
        "mood": {k: _r(clamp01(_num(mood.get(k), 0.5))) for k in MOOD_KEYS},
        "created": item.get("created") if isinstance(item.get("created"), str) else None,
        "pinned": item.get("pinned") is True,
    }


def validate_state(data):
    """(state, problems): a clean, complete state built from ``data`` plus a list of what had to be repaired.
    Never raises; unusable input gives default_state() and a problem line."""
    problems = []
    if not isinstance(data, dict):
        return default_state(), ["state is not a JSON object: using defaults"]
    schema = data.get("schema")
    if isinstance(schema, bool) or not isinstance(schema, int):
        return default_state(), ["state has no integer schema: using defaults"]
    if schema > SCHEMA_VERSION:
        return default_state(), ["state is schema %d, newer than this code (%d): using defaults" % (schema, SCHEMA_VERSION)]
    data = _migrate(data)
    character = data.get("character") if data.get("character") in CHARACTERS else DEFAULT_CHARACTER
    if data.get("character") != character:
        problems.append("unknown character: using %s" % character)
    state = default_state(character, data.get("updated") if isinstance(data.get("updated"), str) else None)
    if data.get("style") in STYLES:
        state["style"] = data["style"]
    elif "style" in data:
        problems.append("unknown style: kept the character's own")

    moods = data.get("moods")
    if isinstance(moods, dict):
        for key in MOOD_KEYS:
            if key in moods and _num(moods[key], None) is None:
                problems.append("mood %s is not a number: kept the default" % key)
            state["moods"][key] = _r(clamp01(_num(moods.get(key), state["moods"][key])))
    elif "moods" in data:
        problems.append("moods is not an object: using defaults")

    biases = data.get("biases")
    if isinstance(biases, dict):
        fav = biases.get("favourite")
        if isinstance(fav, dict) and _clean_text(fav.get("game"), 40):
            state["biases"]["favourite"] = {"game": _clean_text(fav["game"], 40),
                                            "strength": _r(clamp01(_num(fav.get("strength"), 0.5)))}
        elif "favourite" in biases:
            problems.append("favourite is malformed: kept the default")
        if "grudge" in biases:
            grudge = _clean_bias(biases["grudge"]) if biases["grudge"] is not None else None
            if grudge is None and biases["grudge"] is not None:
                problems.append("grudge is malformed: kept the default")
            else:
                state["biases"]["grudge"] = grudge
        if isinstance(biases.get("dislikes"), list):
            dislikes, seen = [], set()
            for item in biases["dislikes"]:
                clean = _clean_bias(item)
                if clean is None or clean["key"] in seen:
                    problems.append("dropped a malformed or duplicate dislike")
                    continue
                seen.add(clean["key"])
                dislikes.append(clean)
            state["biases"]["dislikes"] = dislikes[:MAX_DISLIKES]
        elif "dislikes" in biases:
            problems.append("dislikes is not a list: kept the default")
    elif "biases" in data:
        problems.append("biases is not an object: using defaults")

    memories, seen_ids = [], set()
    if isinstance(data.get("memories"), list):
        for item in data["memories"]:
            clean = _clean_memory(item)
            if clean is None or clean["id"] in seen_ids:
                problems.append("dropped a malformed or duplicate memory")
                continue
            seen_ids.add(clean["id"])
            memories.append(clean)
    elif "memories" in data:
        problems.append("memories is not a list: starting empty")
    memories.sort(key=lambda m: int(m["id"][1:]))
    state["memories"] = memories[-MAX_MEMORIES:]

    counters = data.get("counters") if isinstance(data.get("counters"), dict) else {}
    highest = max([int(m["id"][1:]) for m in memories] or [0])
    state["counters"] = {
        "memory": max(highest, _int(counters.get("memory"))),
        "wakes": _int(counters.get("wakes")),
    }

    hist_in = data.get("history") if isinstance(data.get("history"), dict) else {}
    hist = state["history"]
    for key in ("sessions", "wins", "losses", "mistakes_total"):
        hist[key] = _int(hist_in.get(key))
    hist["last_mode"] = _clean_text(hist_in.get("last_mode"), 40)
    if isinstance(hist_in.get("recent_modes"), list):
        hist["recent_modes"] = [m for m in (_clean_text(x, 40) for x in hist_in["recent_modes"]) if m][-MAX_RECENT_MODES:]
    if isinstance(hist_in.get("mode_fit"), dict):
        for mode, value in list(hist_in["mode_fit"].items())[:20]:
            if isinstance(mode, str) and _num(value, None) is not None:
                hist["mode_fit"][mode[:40]] = _r(clamp01(_num(value, 0.0)))
    if isinstance(hist_in.get("days_played"), dict):
        for day, modes in hist_in["days_played"].items():
            if isinstance(day, str) and len(day) == 10 and isinstance(modes, list):
                clean_modes = [m for m in (_clean_text(x, 40) for x in modes) if m]
                if clean_modes:
                    hist["days_played"][day] = clean_modes[:6]
        for day in sorted(hist["days_played"])[:-MAX_DAYS_PLAYED]:
            del hist["days_played"][day]
    return state, problems


def _int(value):
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return max(0, value)


def _migrate(data):
    """Bring an older schema up to SCHEMA_VERSION. Only schema 1 exists, so there is nothing to do yet; the next
    version adds its step here (a function from schema n to n + 1) and bumps SCHEMA_VERSION."""
    return data


# ----------------------------------------------------------------------------------------------- files

def load_state(path):
    """(state, notes). Reads the JSON file at ``path``; a missing file is a normal first run, a corrupt one is
    reported in the notes and the defaults are used. Never raises."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = handle.read()
    except FileNotFoundError:
        return default_state(), ["no state file yet: starting fresh"]
    except (OSError, UnicodeDecodeError) as exc:
        return default_state(), ["could not read the state file (%s): using defaults" % exc.__class__.__name__]
    try:
        data = json.loads(raw)
    except ValueError:
        return default_state(), ["the state file is not valid JSON: using defaults"]
    state, problems = validate_state(data)
    return state, problems


def save_state(path, state):
    """Write the state atomically (a temp file, then a rename) so a crash cannot leave half a file."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(tmp, path)


# ----------------------------------------------------------------------------------------------- memories

def add_memory(state, text, game, tags=(), now=None, pinned=False):
    """Add one memory (stamped with the moods at that moment), prune if over the cap, return the memory."""
    clean_tags = []
    for tag in tags:
        tag = _clean_text(tag, MAX_TAG_LEN)
        if tag and tag not in clean_tags:
            clean_tags.append(tag)
    state["counters"]["memory"] += 1
    memory = {
        "id": "m%04d" % state["counters"]["memory"],
        "text": _clean_text(text, MAX_MEMORY_TEXT) or "(nothing written)",
        "game": _clean_text(game, 40) or "unknown",
        "tags": clean_tags[:MAX_TAGS],
        "mood": {k: _r(state["moods"][k]) for k in MOOD_KEYS},
        "created": now,
        "pinned": bool(pinned),
    }
    state["memories"].append(memory)
    prune_memories(state)
    return memory


def prune_memories(state):
    """Keep at most MAX_MEMORIES: drop the oldest unpinned first, the oldest pinned only if nothing else is left."""
    memories = state["memories"]
    while len(memories) > MAX_MEMORIES:
        victim = next((m for m in memories if not m["pinned"]), memories[0])
        memories.remove(victim)
    return state


def pin_memory(state, memory_id, pinned=True):
    for memory in state["memories"]:
        if memory["id"] == memory_id:
            memory["pinned"] = bool(pinned)
            return True
    return False


# ----------------------------------------------------------------------------------------------- what a session touched

def _row_of(tile):
    digits = "".join(ch for ch in tile if ch.isdigit())
    return int(digits) if digits else None


# bias key -> function(signals) -> True if the session touched it. Signals come from a game adapter.
TRIGGERS = {
    "reading_sum_7": lambda s: any(r == 7 for _, r in s.get("ping_log", [])),
    "row_5": lambda s: any(_row_of(t) == 5 for t, _ in s.get("ping_log", [])),
    "finish_par_plus_one": lambda s: bool(s.get("won")) and s.get("pings_vs_par") == 1,
    "corner_a1": lambda s: any(t == "A1" for t, _ in s.get("ping_log", [])),
}


def detect_triggers(biases, signals):
    """The keys of the grudge and dislikes that this session touched."""
    keys = [d["key"] for d in biases.get("dislikes", [])]
    if biases.get("grudge"):
        keys.append(biases["grudge"]["key"])
    return [k for k in keys if k in TRIGGERS and TRIGGERS[k](signals)]


def session_facts(signals, state):
    """What happened in one session, boiled down to the few numbers the update rules use."""
    history = state["history"]
    mode = signals.get("mode")
    return {
        "game": signals.get("game"),
        "mode": mode,
        "finished": bool(signals.get("finished")),
        "won": bool(signals.get("won")),
        "surprise": int(signals.get("overlap_readings", 0)) + (1 if signals.get("par_beaten") else 0),
        "repeats": int(signals.get("repeated_moves", 0)),
        "same_mode_as_last": mode is not None and mode == history.get("last_mode"),
        "new_mode": mode is not None and mode not in history.get("recent_modes", []),
        "favourite_game": signals.get("game") == state["biases"]["favourite"]["game"],
        "over_par": max(0, int(signals.get("pings_vs_par", 0))) if signals.get("won") else 0,
        "triggers": detect_triggers(state["biases"], signals),
    }


# ----------------------------------------------------------------------------------------------- mood rules

def update_moods(moods, facts, baseline):
    """A new moods dict after one session (plain function; ``moods`` is not changed).

    First every mood moves MOOD_REGRESSION of the way back to the character's resting ``baseline``, then:
      boredom    +0.12 if it played the same mode as last time; +0.04 per repeated move (at most 3); +0.03 if nothing
                 surprised it; +0.03 per touched grudge or dislike (at most 2); -0.10 if the mode was new to it;
                 -0.05 per surprise (at most 2)
      curiosity  +0.07 per surprise (at most 3: a reading no single transmitter could give, or beating par);
                 +0.05 for a new mode; -0.03 for the same mode with no surprise
      attachment +0.05 if it was its favourite game and it finished; +0.04 for a win; -0.02 for a loss
    All results are clamped to 0..1 and rounded. There is no term for days away, on purpose."""
    new = {}
    for key in MOOD_KEYS:
        value = moods[key]
        new[key] = value + MOOD_REGRESSION * (baseline[key] - value)
    surprise = facts["surprise"]
    if facts["same_mode_as_last"]:
        new["boredom"] += 0.12
    new["boredom"] += 0.04 * min(facts["repeats"], 3)
    if surprise == 0:
        new["boredom"] += 0.03
    new["boredom"] += 0.03 * min(len(facts["triggers"]), 2)
    if facts["new_mode"]:
        new["boredom"] -= 0.10
        new["curiosity"] += 0.05
    new["boredom"] -= 0.05 * min(surprise, 2)
    new["curiosity"] += 0.07 * min(surprise, 3)
    if facts["same_mode_as_last"] and surprise == 0:
        new["curiosity"] -= 0.03
    if facts["favourite_game"] and facts["finished"]:
        new["attachment"] += 0.05
    if facts["won"]:
        new["attachment"] += 0.04
    elif facts["finished"]:
        new["attachment"] -= 0.02
    return {k: _r(clamp01(new[k])) for k in MOOD_KEYS}


# ----------------------------------------------------------------------------------------------- bias rules

def shift_strength(item, delta):
    """Move a bias strength by ``delta``, capped to +-MAX_BIAS_STEP and kept in 0..1. Returns the actual change."""
    step = max(-MAX_BIAS_STEP, min(MAX_BIAS_STEP, delta))
    before = item["strength"]
    item["strength"] = _r(clamp01(before + step))
    return item["strength"] - before


def update_biases(biases, facts):
    """Slow drift (in place). Every change goes through shift_strength, so none is bigger than MAX_BIAS_STEP.
      favourite  +0.02 after a win at the favourite game, -0.01 after a loss there, -0.005 if it did not play it
      grudge     +0.03 if touched in a game it lost, +0.01 if touched in a win, -0.005 if not touched
      dislikes   +0.03 if touched in a loss or over par, -0.01 if touched in a clean win, -0.003 if not touched"""
    fav = biases["favourite"]
    if facts["favourite_game"] and facts["finished"]:
        shift_strength(fav, 0.02 if facts["won"] else -0.01)
    elif not facts["favourite_game"]:
        shift_strength(fav, -0.005)
    bad = (facts["finished"] and not facts["won"]) or facts["over_par"] > 0
    if biases.get("grudge"):
        touched = biases["grudge"]["key"] in facts["triggers"]
        shift_strength(biases["grudge"], (0.03 if not facts["won"] else 0.01) if touched else -0.005)
    for item in biases["dislikes"]:
        if item["key"] in facts["triggers"]:
            shift_strength(item, 0.03 if bad else -0.01)
        else:
            shift_strength(item, -0.003)
    return biases


# ----------------------------------------------------------------------------------------------- one session

def apply_session(state, signals, date, now=None):
    """Fold one finished session into the state (in place) and return its facts: moods, biases, history.
    Memories and the style-fit effect are separate steps (add_memory, fit.apply_fit)."""
    facts = session_facts(signals, state)
    baseline = CHARACTERS[state["character"]]["baseline_moods"]
    state["moods"] = update_moods(state["moods"], facts, baseline)
    update_biases(state["biases"], facts)
    hist = state["history"]
    hist["sessions"] += 1
    if facts["won"]:
        hist["wins"] += 1
    elif facts["finished"]:
        hist["losses"] += 1
    hist["mistakes_total"] += mistakes_in(signals)
    if facts["mode"]:
        hist["last_mode"] = facts["mode"]
        hist["recent_modes"] = (hist["recent_modes"] + [facts["mode"]])[-MAX_RECENT_MODES:]
        day_modes = hist["days_played"].setdefault(date, [])
        day_modes.append(facts["mode"])
        for old in sorted(hist["days_played"])[:-MAX_DAYS_PLAYED]:
            del hist["days_played"][old]
    state["counters"]["wakes"] += 1
    state["updated"] = now
    return facts


def mistakes_in(signals):
    """What Ohm counts as its own mistakes in a session: pings over par, rejected picks, and a lost puzzle."""
    over = max(0, int(signals.get("pings_vs_par", 0))) if signals.get("won") else 0
    lost = 1 if signals.get("finished") and not signals.get("won") else 0
    return over + int(signals.get("moves_rejected", 0)) + lost


def copy_state(state):
    return copy.deepcopy(state)
