"""Small browser helpers: localStorage read and write."""

import tide_runstate as runstate


def _read_local_storage_item(key):
    """Lazy `import js` (same convention as _read_achievements_json())
    so this file stays importable outside a real browser. Broad except on
    the actual read below is deliberate: a real browser can refuse
    localStorage access entirely (private-browsing mode in some
    browsers), surfaced as a JS exception with no stable Python type to
    catch narrowly -- this feature is a nice-to-have, so it degrades to
    "no personal best recorded" rather than crashing the module import."""
    try:
        import js  # noqa: PLC0415 — Pyodide-only import, deliberately lazy
    except ImportError:
        return None
    storage = getattr(js, "localStorage", None)
    if storage is None:
        return None
    try:
        return storage.getItem(key)
    except Exception:  # noqa: BLE001 — see docstring above
        return None


def _write_local_storage_item(key, value):
    if runstate.watch_active:  # QI-56: the watched copy leaves no records on this device
        return
    try:
        import js  # noqa: PLC0415
    except ImportError:
        return
    storage = getattr(js, "localStorage", None)
    if storage is None:
        return
    try:
        storage.setItem(key, value)
    except Exception:  # noqa: BLE001 — see _read_local_storage_item's docstring
        pass


def _clamped_int(value, low, high):
    """Save-field validator: a real int (not bool) clamped to [low, high],
    else `low`."""
    if isinstance(value, bool) or not isinstance(value, int):
        return low
    return max(low, min(high, value))


def _finite_number(value, low, high):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and value == value
        and low <= value <= high
    )
