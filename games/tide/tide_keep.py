"""The harbour additions' shared bones: the saved `harbour` fields, the keepsake shelves and the section registry.

A settlement keeps only the harbour fields that differ from their default (`state.harbour`), so an old save (which has
none) loads unchanged. Keepsakes (shells, jars, solved puzzles ...) live in this browser and travel in a save too.
Each panel under `#tide-harbour` registers itself here with `section()`; `tide_harbour.py` draws them."""

import json

import tide_runstate as runstate
from tide_bridge import _read_local_storage_item, _write_local_storage_item

KEEP_KEY = "tide-harbour-keep-v1"
FIELDS = {}  # key -> (default, clean(value) -> a safe value)
SECTIONS = {}  # id -> the panel's registry entry
_session = {}  # keepsakes won while this page is open (kept even when storage is refused)


# ---------------------------------------------------------------------------
# Saved fields
# ---------------------------------------------------------------------------
def field(key, default, clean):
    FIELDS[key] = (default, clean)


def _copy(value):
    return json.loads(json.dumps(value))


def c_int(low, high, default=0):
    def clean(v):
        if isinstance(v, bool) or not isinstance(v, int):
            return default
        return max(low, min(high, v))
    return clean


def c_float(low, high, default=0.0):
    def clean(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
            return default
        return float(max(low, min(high, v)))
    return clean


def c_bool(v):
    return v is True


def c_choice(options, default=""):
    def clean(v):
        return v if isinstance(v, str) and v in options else default
    return clean


def c_ids(allowed, limit=200):
    """A list of distinct ids from `allowed`, in the order given."""
    def clean(v):
        if not isinstance(v, list):
            return []
        out = []
        for item in v:
            if isinstance(item, (str, int)) and not isinstance(item, bool) and item in allowed and item not in out:
                out.append(item)
        return out[:limit]
    return clean


def c_counts(allowed, low, high):
    """A dict of id -> whole number, only for ids in `allowed` (ids are strings)."""
    def clean(v):
        if not isinstance(v, dict):
            return {}
        number = c_int(low, high)
        return {k: number(n) for k, n in v.items() if k in allowed and number(n) != 0}
    return clean


def hget(state, key):
    if key in state.harbour:
        return state.harbour[key]
    return _copy(FIELDS[key][0])


def hset(state, key, value):
    if value == FIELDS[key][0]:
        state.harbour.pop(key, None)
    else:
        state.harbour[key] = value


def save_harbour(state):
    return _copy(state.harbour)


def load_harbour(state, raw):
    state.harbour = {}
    if not isinstance(raw, dict):
        return
    for key, (_default, clean) in FIELDS.items():
        if key in raw:
            hset(state, key, clean(raw[key]))


# ---------------------------------------------------------------------------
# Keepsake shelves
# ---------------------------------------------------------------------------
def _clean_keep(raw):
    if not isinstance(raw, dict):
        return {}
    out = {}
    for kind, ids in raw.items():
        if isinstance(kind, str) and isinstance(ids, list):
            clean = []
            for item in ids:
                if isinstance(item, str) and len(item) <= 60 and item not in clean:
                    clean.append(item)
            if clean:
                out[kind] = clean[:200]
    return out


def _stored_keep():
    raw = _read_local_storage_item(KEEP_KEY)
    if raw is None:
        return {}
    try:
        return _clean_keep(json.loads(raw))
    except (ValueError, TypeError):
        return {}


def keepsakes():
    out = _stored_keep()
    for kind, ids in _session.items():
        have = out.setdefault(kind, [])
        have.extend(i for i in ids if i not in have)
    return out


def keep_ids(kind):
    return keepsakes().get(kind, [])


def has_keep(kind, item):
    return item in keep_ids(kind)


def keep_add(kind, item):
    """True when the item is new."""
    if runstate.watch_active or has_keep(kind, item):  # the watched copy earns nothing
        return False
    _session.setdefault(kind, []).append(item)
    _write_local_storage_item(KEEP_KEY, json.dumps(keepsakes()))
    return True


def keep_merge(raw):
    for kind, ids in _clean_keep(raw).items():
        for item in ids:
            keep_add(kind, item)


# ---------------------------------------------------------------------------
# Panel registry
# ---------------------------------------------------------------------------
def section(sid, group, title, blurb, body, act=None, live=None):
    """body(state) -> HTML; act(state, name, arg) -> a sentence to announce (or ""); live(name, value) -> (id, text)."""
    SECTIONS[sid] = {"group": group, "title": title, "blurb": blurb, "body": body, "act": act, "live": live}


def button(sid, name, label, arg="", off=False, title="", pressed=None, cls="secondary"):
    """One panel button. `aria-disabled` (not `disabled`) keeps focus on it after a redraw."""
    extra = ' aria-disabled="true"' if off else ""
    if pressed is not None:
        extra += f' aria-pressed="{"true" if pressed else "false"}"'
    if title:
        extra += f' title="{title}" aria-label="{title}"'
    ident = f"hb-{sid}-{name}" + (f"-{arg}" if str(arg) != "" else "")
    return (f'<button type="button" id="{ident}" class="{cls}" data-action="{sid}:{name}" data-arg="{arg}"{extra}>'
            f"{label}</button>")


def note(text, cls=""):
    return f'<p class="comparison-message{" " + cls if cls else ""}">{text}</p>'


def c_amounts(limit=40):
    """A small dict of label -> finite amount (money flow records)."""
    def clean(v):
        if not isinstance(v, dict):
            return {}
        number = c_float(-10**7, 10**7)
        return {k[:60]: number(n) for k, n in list(v.items())[:limit] if isinstance(k, str) and number(n) != 0}
    return clean
