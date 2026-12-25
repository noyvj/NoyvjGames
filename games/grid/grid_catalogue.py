"""R4-PG-14 parts catalogue, 40 cards: 17 real reference plants (found by building that kind of plant once, in any run;
the dated EIA snapshot in data/reference_plants.json) and 23 real components - wind turbines, solar panels, inverters and
transformers (data/components.json). The Nth card of a kind opens once you have had N plants of it in one run; the Nth
transformer opens once you have built N+1 different kinds. Found cards stay open in later runs."""

import re

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_set, recording
from grid_deck import btn, esc, panel, para, redraw_page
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
                book_set(f"units:{plant_type}", state.cumulative_built[plant_type])


def load_components():
    return read_data_json("COMPONENTS_JSON", "components.json")


def units_of(plant_type):
    return int(max(runstate.state.cumulative_built.get(plant_type, 0), book_get(f"units:{plant_type}")))


def component_found(card):
    if card["kind"]:
        return units_of(card["kind"]) >= card["needs"]
    return sum(1 for plant_type in PLANT_TYPES if built_kind(plant_type)) >= card["needs"]


def component_progress(data):
    return sum(1 for card in data["cards"] if component_found(card)), len(data["cards"])


def component_hint(card):
    if card["kind"]:
        return f"Have {card['needs']} {PLANT_LABEL[card['kind']]} plants built in one run."
    return f"Build {card['needs']} different kinds of plant."


_live_notes = {}  # card id -> what the live read of its file said (this visit only)


def live_line(card, text):
    """What a freshly read turbine file says about the card's rated power."""
    found = re.search(r"^rated_power:[ \t]*([0-9.]+)", text or "", re.M)
    if not found:
        return "The live file could not be understood. The dated figures above stand."
    live, kept = float(found.group(1)), float(card["specs"][0][1].split()[0].replace(",", ""))
    same = "the same as the card" if live == kept else f"the card says {kept:g} kW"
    return f"Read live just now: rated power {live:g} kW, {same}."


def _check_live(arg, value):
    data = load_components()
    card = next((c for c in data["cards"] if c["id"] == arg and c["source"] == "turbines"), None) if data else None
    if card is None:
        return False

    def done(text):
        _live_notes[arg] = live_line(card, str(text))
        redraw_page()

    def failed(_error=None):
        _live_notes[arg] = "The live file could not be read. The dated figures above stand."
        redraw_page()

    try:
        import js  # noqa: PLC0415 -- Pyodide-only, deliberately lazy

        _live_notes[arg] = "Reading the live file..."
        js.window.fetch(card["url"]).then(
            lambda response: response.text() if response.ok else "").then(done, failed)
    except (ImportError, AttributeError):
        _live_notes[arg] = "Live reading is not available here."
    return False


def reference_plant_line(card):
    line = (f"{card['net_capacity_mw']:g} MW net, overnight cost ${card['capital_cost_usd_per_kw']:,.0f}/kW, fixed O&M "
            f"${card['fixed_om_usd_per_kw_year']:.2f}/kW-year, variable O&M ${card['variable_om_usd_per_mwh']:.2f}/MWh")
    if card["heat_rate_btu_per_kwh"] is not None:
        line += f", heat rate {card['heat_rate_btu_per_kwh']:,.0f} Btu/kWh"
    return line


def reference_plant_progress(data):
    cards = reference_plant_cards(data)
    return sum(1 for card in cards if built_kind(card["grid_plant_type"])), len(cards)


def _totals():
    plants, parts = load_reference_plants(), load_components()
    found, total = reference_plant_progress(plants) if plants else (0, 0)
    more, extra = component_progress(parts) if parts else (0, 0)
    return found + more, total + extra


def _title():
    found, total = _totals()
    if not total:
        return "Parts catalogue"
    return f"Parts catalogue ({found} of {total} found, {round(100 * found / total)}%)"


def _plant_cards(data):
    out = "<h4>Reference power plants</h4><ul>"
    for card in reference_plant_cards(data):
        if built_kind(card["grid_plant_type"]):
            out += (f"<li><strong>{esc(card['name'])}</strong>: {esc(card['description'])}<br>"
                    f"{reference_plant_line(card)}</li>")
        else:
            out += (f"<li>Card {card['case']}: ??? Build a {PLANT_LABEL[card['grid_plant_type']]} plant to find this "
                    "one.</li>")
    source = data["source"]
    return out + "</ul>" + para(f"Source: {esc(source['publisher'])}, {esc(source['name'])}; a dated snapshot read on "
                                f"{data['read']}. {source['url']}")


def _component_cards(data):
    out = ""
    for family in ("Wind turbine", "Solar panel", "Inverter", "Transformer"):
        cards = [c for c in data["cards"] if c["family"] == family]
        out += f"<h4>{family}s ({sum(1 for c in cards if component_found(c))} of {len(cards)})</h4><ul>"
        for card in cards:
            if not component_found(card):
                out += f"<li>??? {component_hint(card)}</li>"
                continue
            figures = "; ".join(f"{label}: {esc(value)}" for label, value in card["specs"])
            out += f"<li><strong>{esc(card['name'])}</strong><br>{esc(figures)}"
            if card["source"] == "turbines":
                out += "<br>" + btn("catalogue-live", "Check the live file", card["id"])
                if card["id"] in _live_notes:
                    out += f" {esc(_live_notes[card['id']])}"
            out += "</li>"
        out += "</ul>"
    sources = "; ".join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["name"])}</a>'
                        for s in data["sources"].values())
    return out + para(f"Component figures: a dated copy read on {data['read']} from {sources}.")


def catalogue_body():
    plants, parts = load_reference_plants(), load_components()
    if plants is None and parts is None:
        return para("Catalogue data could not be loaded.")
    out = para("Real power plants and the parts they are made of. Build a kind of plant to open its cards; building more "
               "of one kind in a run opens more of its parts. Found cards stay open in later runs.")
    if parts:
        out += _component_cards(parts)
    if plants:
        out += _plant_cards(plants)
    return out


panel("catalogue-panel", "deck-goals", "Parts catalogue", catalogue_body, summary=_title,
      actions={"catalogue-live": _check_live})
