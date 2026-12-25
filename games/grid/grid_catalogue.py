"""R4-PG-14 reference plant catalogue: a card for each real reference plant whose kind Grid has, found by building that
kind of plant once (in any run). The figures are the dated EIA snapshot in data/reference_plants.json."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_set, recording
from grid_deck import esc, panel, para
from grid_realgrid import read_data_json
from grid_rules import PLANT_LABEL, PLANT_TYPES


def load_reference_plants():
    return read_data_json("REFERENCE_PLANTS_JSON", "reference_plants.json")


def reference_plant_cards(data):
    return [p for p in data["plants"] if p["grid_plant_type"]]


def built_kind(plant_type):
    return runstate.state.cumulative_built.get(plant_type, 0) >= 1 or book_get(f"built:{plant_type}") > 0


@on_after_action
def record_kinds():
    state = runstate.state
    if recording(state):
        for plant_type in PLANT_TYPES:
            if state.cumulative_built[plant_type]:
                book_set(f"built:{plant_type}", 1)


def reference_plant_line(card):
    line = (f"{card['net_capacity_mw']:g} MW net, overnight cost ${card['capital_cost_usd_per_kw']:,.0f}/kW, fixed O&M "
            f"${card['fixed_om_usd_per_kw_year']:.2f}/kW-year, variable O&M ${card['variable_om_usd_per_mwh']:.2f}/MWh")
    if card["heat_rate_btu_per_kwh"] is not None:
        line += f", heat rate {card['heat_rate_btu_per_kwh']:,.0f} Btu/kWh"
    return line


def reference_plant_progress(data):
    cards = reference_plant_cards(data)
    return sum(1 for card in cards if built_kind(card["grid_plant_type"])), len(cards)


def _title():
    data = load_reference_plants()
    if data is None:
        return "Reference plant catalogue"
    found, total = reference_plant_progress(data)
    return f"Reference plant catalogue ({found} of {total} found, {round(100 * found / total)}%)"


def catalogue_body():
    data = load_reference_plants()
    if data is None:
        return para("Reference plant data could not be loaded.")
    out = para("Real reference power plants. Build a kind of plant once to open its cards; found cards stay open in later "
               "runs.")
    out += "<ul>"
    for card in reference_plant_cards(data):
        if built_kind(card["grid_plant_type"]):
            out += (f"<li><strong>{esc(card['name'])}</strong>: {esc(card['description'])}<br>"
                    f"{reference_plant_line(card)}</li>")
        else:
            out += (f"<li>Card {card['case']}: ??? Build a {PLANT_LABEL[card['grid_plant_type']]} plant to find this "
                    "one.</li>")
    out += "</ul>"
    source = data["source"]
    return out + para(f"Source: {esc(source['publisher'])}, {esc(source['name'])}; a dated snapshot read on "
                      f"{data['read']}. {source['url']}")


panel("catalogue-panel", "deck-goals", "Reference plant catalogue", catalogue_body, summary=_title)
