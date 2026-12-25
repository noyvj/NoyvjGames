"""The Colonies panel: wishlists and gifts (R4-PE-1), relief runs (R4-PE-2), the postcard album (R4-PE-3)
and ship minds (R4-PE-5). Redrawn only when its text changes, so a button is never replaced
while it is being pressed."""

from js import document

import trade_runstate as runstate
from trade_album_data import GIFTS, POSTCARDS, SHIP_MINDS, WISHLISTS
from trade_colony import active_colony_ids
from trade_keepsakes import (
    COLONY_LEVEL_MAX, MIND_TRIPS, album, colony_level, postcards_held, send_relief, short_good, thank_you_note, wake_another_mind, wish_text,
    wishes_done,
)
from trade_rules import ALL_COLONIES, GOOD_LABEL
from trade_ships import ships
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


def _relief_html():
    under_way = album["relief"]
    parts = ["<h3>Relief runs</h3>",
             "<p>When a colony is short of something, send a free relief run. It costs nothing and uses none of your "
             "ships. Each one adds goodwill: 1% more on every sale there, up to 5%.</p>"]
    short = [(c, short_good(c)) for c in active_colony_ids() if c in WISHLISTS and short_good(c) is not None]
    if under_way is not None:
        parts.append(f"<p>A shuttle of {_html_escape(GOOD_LABEL[under_way['good']])} is on its way to "
                     f"{_html_escape(ALL_COLONIES[under_way['colony']]['name'])}.</p>")
    elif short:
        parts.append("".join(
            f'<button type="button" class="secondary" data-act="relief:{colony_id}">Send '
            f"{_html_escape(GOOD_LABEL[good])} to {_html_escape(ALL_COLONIES[colony_id]['name'])}</button> "
            for colony_id, good in short
        ))
    else:
        parts.append("<p>No colony is short right now.</p>")
    friends = [c for c in active_colony_ids() if album["goodwill"].get(c)]
    if friends:
        parts.append('<ul class="album-wishes">' + "".join(
            f"<li><strong>{_html_escape(ALL_COLONIES[c]['name'])}</strong>: goodwill {album['goodwill'][c]} of 5. "
            f"\u201c{_html_escape(thank_you_note(c))}\u201d</li>" for c in friends
        ) + "</ul>")
    return "".join(parts)


def _postcards_html():
    held = postcards_held()
    cards = "".join(
        f'<div class="album-card postcard"><p class="album-name"><strong>{_html_escape(ALL_COLONIES[c]["name"])}</strong></p>'
        f"<p>{_html_escape(POSTCARDS[c])}</p></div>"
        for c in POSTCARDS if c in held
    )
    missing = len(POSTCARDS) - len(held)
    note = "The album is complete." if not missing else f"{missing} still to come, one from each colony you develop."
    return f"<h3>Postcards</h3><p>{len(held)} of {len(POSTCARDS)}. {note}</p><div class=\"album-grid\">{cards}</div>"


def _minds_html():
    aboard = []
    for ship_id, (mind, trips) in sorted(album["aboard"].items()):
        name, quirk, _known = SHIP_MINDS[mind]
        known = mind in album["minds"]
        progress = "in your collection" if known else f"{trips} of {MIND_TRIPS} runs together"
        line = (f"<li><strong>{_html_escape(name)}</strong>, aboard {_html_escape(ships[ship_id].name)} "
                f"({progress}). {_html_escape(quirk)}")
        if known and len(album["minds"]) < len(SHIP_MINDS):
            line += (f' <button type="button" class="secondary" data-act="mind:{ship_id}">'
                     f"Wake another mind on {_html_escape(ships[ship_id].name)}</button>")
        aboard.append(line + "</li>")
    known = "".join(
        f"<li><strong>{_html_escape(SHIP_MINDS[m][0])}</strong>: {_html_escape(SHIP_MINDS[m][1])} "
        f"{_html_escape(SHIP_MINDS[m][2])}</li>" for m in SHIP_MINDS if m in album["minds"]
    )
    now = f'<ul class="album-wishes">{"".join(aboard)}</ul>' if aboard else "<p>Automate a ship and a mind wakes in it.</p>"
    return (f"<h3>Ship minds</h3><p>{len(album['minds'])} of {len(SHIP_MINDS)} collected. A mind is yours for good after "
            f"{MIND_TRIPS} runs together.</p>{now}" + (f'<ul class="album-wishes">{known}</ul>' if known else ""))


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
    html = _wishlists_html() + _relief_html() + _postcards_html() + _minds_html()
    if body.innerHTML != html:
        body.innerHTML = html


def on_toggle_album(event=None):
    runstate.album_open = not runstate.album_open
    render_album()


def on_album_click(event=None):
    try:
        node = event.target.closest("[data-act]")
        kind, _, arg = str(node.getAttribute("data-act")).partition(":")
    except Exception:  # noqa: BLE001 -- a click on empty space
        return
    if (kind == "relief" and send_relief(arg)) or (kind == "mind" and wake_another_mind(arg)):
        render_album()
