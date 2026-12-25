"""LZ-4: the optional deck panels whose code is fetched the first time the panel is opened (packs in modules.json,
loaded by shared/lazy-packs.js). Only panels with no saved field, no notice and no after-action step belong here: their
progress lives in the career record book, which a save keeps whether or not the panel was ever loaded.
"""

import lazy_packs

from grid_deck import draw, esc, lazy_panel, para
from grid_ui import set_html

# (panel id, mount, title, the panel it sits after, pack id, modules the packs write, in import order)
LAZY_PANELS = (
    ("curve-panel", "deck-plants", "Your solar cost against the real price curve", "continent-panel", "solar-curve",
     ("grid_curve",)),
    ("haunt-panel", "deck-play", "The haunted substation", "brownout-panel", "haunted-substation", ("grid_haunt",)),
    ("tiles-panel", "deck-play", "Rule tiles", "family-panel", "rule-tiles", ("grid_tiles", "grid_tiles_ui")),
    ("script-panel", "deck-play", "Storm scripts", "tiles-panel", "storm-scripts", ("grid_script", "grid_script_ui")),
    ("coop-panel", "deck-play", "Two operators", "script-panel", "two-operators", ("grid_coop", "grid_coop_ui")),
    ("terminal-panel", "deck-play", "Control room terminal", "coop-panel", "terminal", ("grid_terminal",)),
)


def lazy_modules():
    return [name for row in LAZY_PANELS for name in row[5]]


def _say(panel_id, text):
    set_html(f"{panel_id}-body", para(text))


async def open_pack(spec, pack_id, modules):
    """Fetch a panel's files, import them and draw it. A failure says so in the panel; reopening tries again."""
    _say(spec["id"], "Loading…")
    result = await lazy_packs.require(pack_id)
    if not result["ok"]:
        _say(spec["id"], esc(result["message"]) + " Close this panel and open it again to retry. Your game is unchanged.")
        return False
    try:
        for name in modules:
            lazy_packs.import_pack(name)
    except Exception:  # noqa: BLE001 -- a broken download must not break the page
        _say(spec["id"], "This panel could not start. Reload the page to try again. Your game is unchanged.")
        return False
    draw(spec)
    return True


def _loader_for(pack_id, modules):
    return lambda spec: lazy_packs.spawn(open_pack(spec, pack_id, modules))


for _panel_id, _mount, _title, _after, _pack_id, _modules in LAZY_PANELS:
    lazy_panel(_panel_id, _mount, _title, _after, _loader_for(_pack_id, _modules))
