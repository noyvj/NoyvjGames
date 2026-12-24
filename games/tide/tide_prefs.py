"""Per-device scene and effect switches (living scene, boats, flood ripple, flood shake, net-cast animation).

They live in this browser's localStorage, never in a save, and every one defaults to on. The Settings panel rows are
built by `tide_scene.render_scene_settings`; the switches are read here so an earlier module (the coastline) can use them."""

from tide_bridge import _read_local_storage_item, _write_local_storage_item

# (id, localStorage key, Settings label). A stored "off" turns the effect off; anything else leaves it on.
SCENE_PREFS = (
    ("living", "tide-scene-living", "Living harbour scene: the sky follows the season, the water tint follows acidity, the fish follow the fishing yield"),
    ("boats", "tide-scene-boats", "Boats drifting across the harbour scene"),
    ("ripple", "tide-flood-ripple", "Flood ripple and foam when a row floods"),
    ("shake", "tide-flood-shake", "Brief screen shake when a row floods"),
    ("netcast", "tide-catch-anim", "Net-cast animation for the Lucky Catch"),
)
_KEYS = {pref_id: key for pref_id, key, _label in SCENE_PREFS}


def pref_on(pref_id):
    return _read_local_storage_item(_KEYS[pref_id]) != "off"


def set_pref(pref_id, enabled):
    _write_local_storage_item(_KEYS[pref_id], "on" if enabled else "off")


def reset_scene_prefs(event=None):
    """Settings 'Reset to Default': every switch back to on."""
    for pref_id in _KEYS:
        set_pref(pref_id, True)


def motion_reduced():
    """True when the in-game Reduce motion switch is on (the stylesheet also honours the OS setting)."""
    try:
        from js import document  # noqa: PLC0415 - same lazy import as tide_bridge
    except ImportError:
        return False
    root = getattr(document, "documentElement", None)
    getter = getattr(root, "getAttribute", None)
    return bool(getter) and getter("data-reduced-motion") == "true"
