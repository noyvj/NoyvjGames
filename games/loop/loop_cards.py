"""GH-22 / FY-36: the Material cards panel. Six cards per goods category (24 in all, the secret yard included),
each a real material with a dated Wikipedia fact; a card opens when any chain of that goods reaches its circular
share in one cycle. The unlocking logic is in loop_career.py; this module only draws."""

import json

from js import document

from loop_career import card_progress, card_unlocked, load_materials, material_cards
from loop_rules import ALL_GOODS


def live_material_facts():
    """The facts boot.js read from Wikipedia when the panel opened ({} until then or when the read failed)."""
    try:
        import js as _js  # noqa: PLC0415 -- Pyodide / the pytest fake only
        raw = getattr(_js, "MATERIALS_LIVE", None)
    except ImportError:
        raw = None
    try:
        return json.loads(str(raw)) if raw else {}
    except ValueError:
        return {}


def render_cards():
    summary = document.getElementById("cards-summary")
    listing = document.getElementById("cards-list")
    source = document.getElementById("cards-source")
    listing.innerHTML = ""
    data = load_materials()
    if data is None:
        source.innerText = "Material facts could not be loaded."
        return
    found, total = card_progress(data)
    summary.innerText = f"🃏 Material cards ({found} of {total})"
    live = live_material_facts()
    facts = live.get("facts", {}) if isinstance(live, dict) else {}
    for category, spec in ALL_GOODS.items():
        for card in material_cards(data, category):
            item = document.createElement("li")
            if card_unlocked(category, card):
                fact = facts.get(card["material"], card["fact"])
                item.innerText = f"{card['material']} ({spec['label']}, {card['rarity']}): {fact}"
            else:
                item.innerText = (
                    f"??? {spec['label']} card ({card['rarity']}): reach {card['threshold']}% circular in one cycle"
                )
            listing.appendChild(item)
    when = f"read live on {live['date']}" if facts else f"a dated snapshot read on {data.get('read', 'an earlier day')}"
    source.innerText = f"Facts from Wikipedia (CC BY-SA 4.0), {when}."
