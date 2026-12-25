"""The Colonies panel: wishlists and gifts (R4-PE-1). Redrawn only when its text changes, so a button is never replaced
while it is being pressed."""

from js import document

import trade_runstate as runstate
from trade_album_data import GIFTS, WISHLISTS
from trade_colony import active_colony_ids
from trade_keepsakes import COLONY_LEVEL_MAX, album, colony_level, wish_text, wishes_done
from trade_rules import ALL_COLONIES
from trade_uikit import _html_escape


FILLED = "\u2713 Filled:"
WANTED = "\u25cb Wanted:"


def _wishlists_html():
    cards = []
    for colony_id in active_colony_ids():
        if colony_id not in WISHLISTS:
            continue
        name = _html_escape(ALL_COLONIES[colony_id]["name"])
        done = wishes_done(colony_id)
        items = "".join(
            f'<li>{FILLED if i in done else WANTED} {_html_escape(wish_text(colony_id, i))}</li>'
            for i in range(len(WISHLISTS[colony_id]))
        )
        if colony_id in album["gifts"]:
            goal = f"Gift on your shelf: {_html_escape(GIFTS[colony_id])}."
        else:
            goal = (f"Get {name} to level {COLONY_LEVEL_MAX} and fill all three wishes to unlock "
                    f"{_html_escape(GIFTS[colony_id])}.")
        cards.append(
            f'<div class="album-card"><p class="album-name"><strong>{name}</strong> '
            f"\u2014 level {colony_level(colony_id)} of {COLONY_LEVEL_MAX}, wishes {len(done)} of 3</p>"
            f'<ul class="album-wishes">{items}</ul><p class="album-goal">{goal}</p></div>'
        )
    return (f"<h3>Wishlists</h3><p>Gifts on the shelf: {len(album['gifts'])} of {len(WISHLISTS)}.</p>"
            f'<div class="album-grid">{"".join(cards)}</div>')


def render_album():
    panel = document.getElementById("album-panel")
    toggle = document.getElementById("album-toggle-button")
    if panel is None or toggle is None:
        return
    panel.hidden = not runstate.album_open
    toggle.setAttribute("aria-expanded", "true" if runstate.album_open else "false")
    if not runstate.album_open:
        return
    body = document.getElementById("album-body")
    html = _wishlists_html()
    if body.innerHTML != html:
        body.innerHTML = html


def on_toggle_album(event=None):
    runstate.album_open = not runstate.album_open
    render_album()
