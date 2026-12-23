"""GD-13 Lucky Catch: the fish collection (kept in this browser, and carried in a save) and the Lucky Catch board.

Nothing here is luck. A shoal passes after every third resolved season and waits until the player casts the net; the haul
follows the fishing yield; the species arrive in the fixed order of `FISH_SPECIES`, so the collection can always be finished."""

import json

from js import document, setTimeout
from pyodide.ffi import create_proxy

import tide_runstate as runstate
from tide_bridge import _read_local_storage_item, _write_local_storage_item
from tide_chrome import announce
from tide_model_extras import CATCH_BASE, CATCH_EVERY, FISH_SPECIES, FISH_SPECIES_IDS
from tide_prefs import motion_reduced, pref_on

COLLECTION_KEY = "tide-fish-collection"
NET_CAST_MS = 900
_catch_ui = {"message": "", "casting": False}


def load_collection():
    """Species ids caught on this browser, in the order of FISH_SPECIES (unknown or repeated ids are dropped)."""
    raw = _read_local_storage_item(COLLECTION_KEY)
    try:
        data = json.loads(raw) if raw else []
    except (ValueError, TypeError):
        return []
    found = set(data) if isinstance(data, list) and all(isinstance(x, str) for x in data) else set()
    return [species for species in FISH_SPECIES_IDS if species in found]


def merge_collection(species_ids):
    """Adds species to the stored collection (a union: merging the same list twice changes nothing)."""
    merged = set(load_collection()) | {s for s in species_ids if s in FISH_SPECIES_IDS}
    ordered = [s for s in FISH_SPECIES_IDS if s in merged]
    if ordered != load_collection():
        _write_local_storage_item(COLLECTION_KEY, json.dumps(ordered))
    return ordered


def next_species(collection=None):
    """The species the next cast brings: the first one not collected yet, in the fixed order (cycling once all 12 are in)."""
    collection = load_collection() if collection is None else collection
    for species_id in FISH_SPECIES_IDS:
        if species_id not in collection:
            return species_id
    return FISH_SPECIES_IDS[runstate.state.catch_casts() % len(FISH_SPECIES_IDS)]


def species_name(species_id):
    return next(name for sid, name, _note in FISH_SPECIES if sid == species_id)


def cast_the_net():
    """Casts the net for the waiting shoal. Returns the species id, or None when no shoal is waiting."""
    species_id = next_species()
    haul = runstate.state.cast_net(species_id)
    if haul is None:
        return None
    new = species_id not in load_collection()
    merge_collection([species_id])
    name = species_name(species_id)
    note = " A new species for the collection." if new else ""
    runstate.state._log_ticker(f"+{haul} lucky catch: a shoal of {name.lower()} came into the net.{note}")
    _catch_ui["message"] = f"+{haul} lucky catch: {name} logged." + (" New for the collection!" if new else "")
    _catch_ui["casting"] = pref_on("netcast") and not motion_reduced()
    announce(_catch_ui["message"])
    return species_id


def _stop_casting():
    _catch_ui["casting"] = False


def schedule_net_reset():
    """Ends the net-cast animation after NET_CAST_MS (the next redraw then draws the net at rest)."""
    holder = []

    def done():
        _stop_casting()
        net = document.getElementById("catch-net")
        if net is not None:
            net.classList.remove("catch-net--cast")
        holder[0].destroy()

    holder.append(create_proxy(done))
    setTimeout(holder[0], NET_CAST_MS)


def catch_status_text():
    state = runstate.state
    if state.catch_due() > 0:
        waiting = state.catch_due()
        shoals = f"{waiting} shoals are" if waiting > 1 else "A shoal is"
        return (f"{shoals} waiting. Casting now brings about +{state.catch_haul()} funds "
                f"(the haul follows the fishing yield) and logs {species_name(next_species())}.")
    return (f"The next shoal passes in {state.catch_seasons_until()} season(s): one comes after every {CATCH_EVERY} "
            f"seasons and waits for you. A haul is {CATCH_BASE} funds at full fishing yield.")


def collection_html():
    found = load_collection()
    items = []
    for number, (species_id, name, note) in enumerate(FISH_SPECIES, start=1):
        if species_id in found:
            items.append(f'<li class="catch-species catch-species--found"><span aria-hidden="true">\U0001F41F</span> '
                         f"<strong>{name}</strong>: {note}</li>")
        else:
            items.append(f'<li class="catch-species">? Not caught yet (number {number} in the rotation)</li>')
    return "".join(items), len(found)


def catch_board_html():
    state = runstate.state
    list_html, found = collection_html()
    cast_class = "catch-net catch-net--cast" if _catch_ui["casting"] else "catch-net"
    due = state.catch_due() > 0
    disabled = "" if due else ' aria-disabled="true"'  # stays focusable, so a keyboard user does not lose their place
    label = "Cast the net" if due else f"No shoal yet ({state.catch_seasons_until()} to go)"
    message = f'<p class="comparison-message catch-message" role="status">{_catch_ui["message"]}</p>' if _catch_ui["message"] else ""
    return (
        f'<p class="comparison-message">{catch_status_text()}</p>'
        f'<div class="catch-row"><span id="catch-net" class="{cast_class}" aria-hidden="true">\U0001F3A3</span>'
        f'<button id="catch-cast-button" class="secondary catch-board-button" type="button" data-action="catch-cast"{disabled}>{label}</button></div>'
        f"{message}"
        f'<p class="comparison-message">Fish collection: {found} of {len(FISH_SPECIES)}. Species arrive in this fixed order.</p>'
        f'<ul class="catch-list">{list_html}</ul>'
    )
