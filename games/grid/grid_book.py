"""The record book: collections and bests that last across runs (work orders, incident files, badges, own bests ...).
A flat {key: number} dict kept in the career as career["book"], written only once something is in it, so older careers
and saves stay as they were. Keys that start "min:" are lowest-is-best; every other key keeps the highest value."""

import grid_runstate as runstate

BOOK_MAX_KEYS = 800
BOOK_MAX_VALUE = 10 ** 12
_stores = []


def validate_book(raw):
    out = {}
    if not isinstance(raw, dict):
        return out
    for key, value in raw.items():
        if (isinstance(key, str) and 0 < len(key) <= 60 and not isinstance(value, bool)
                and isinstance(value, (int, float)) and value == value and 0 <= value <= BOOK_MAX_VALUE):
            out[key] = value
        if len(out) >= BOOK_MAX_KEYS:
            break
    return out


def merge_books(first, second):
    out = validate_book(first)
    for key, value in validate_book(second).items():
        if key not in out:
            out[key] = value
        else:
            out[key] = min(out[key], value) if key.startswith("min:") else max(out[key], value)
    return out


def recording(state):
    """Only the real grid writes to the book: never the sandbox, watch mode, a replay or a shadow run."""
    return state is runstate.state and not runstate.sandbox_active and not runstate.watch_active


def book_get(key, default=0):
    career = runstate.career
    return career.get("book", {}).get(key, default) if career else default


def book_put(key, value):
    """Replace a preference (None removes it): unlike book_set, the newest value wins."""
    if runstate.career is None:
        return
    book = dict(runstate.career.get("book", {}))
    if value is None:
        book.pop(key, None)
    else:
        book[key] = value
    runstate.career["book"] = book
    _store()


def book_set(key, value):
    """Store a value (the better of old and new). Returns True when something changed."""
    if runstate.career is None or runstate.sandbox_active or runstate.watch_active:
        return False
    before = runstate.career.get("book", {})
    after = merge_books(before, {key: value})
    if after == before:
        return False
    runstate.career["book"] = after
    _store()
    return True


def book_add(key, amount=1):
    return book_set(key, book_get(key) + amount)


def book_count(prefix):
    career = runstate.career
    return sum(1 for key in (career or {}).get("book", {}) if key.startswith(prefix))


def set_store(save_career):
    """grid_career_data (imported after this module) hands over the function that writes the career."""
    _stores[:] = [save_career]


def _store():
    for save_career in _stores:
        save_career()
