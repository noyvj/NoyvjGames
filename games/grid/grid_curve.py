"""R4-GR-13: your solar plant cost beside the real historical solar module price curve. The real series is read live
from Our World in Data by boot.js (window.SOLAR_CURVE_LIVE_CSV); without it the dated snapshot in data/ is used."""

import csv
import io

from grid_deck import esc, panel, para
from grid_realgrid import read_data_json
from grid_rules import MIN_COST_MULTIPLIER, RENEWABLE_COST_DECAY

import grid_runstate as runstate

SOLAR_CURVE_CSV_URL = "https://ourworldindata.org/grapher/solar-pv-prices-vs-cumulative-capacity.csv"


def parse_solar_csv(text):
    try:
        rows = [
            {"year": int(row["Year"]), "price": float(row["Solar PV module cost"]),
             "capacity_mw": float(row["Cumulative installed solar PV capacity"])}
            for row in csv.DictReader(io.StringIO(text))
            if row.get("Entity") == "World" and row.get("Solar PV module cost")
            and row.get("Cumulative installed solar PV capacity")
        ]
    except Exception:  # noqa: BLE001 -- a changed or broken file falls back to the snapshot
        return []
    return sorted(rows, key=lambda row: row["year"])


def load_solar_curve():
    """(rows, "live" | "snapshot" | "none", date read)."""
    try:
        import js  # noqa: PLC0415 -- Pyodide-only, deliberately lazy
    except ImportError:
        js = None
    window = getattr(js, "window", None) if js is not None else None
    text = getattr(window, "SOLAR_CURVE_LIVE_CSV", None) if window is not None else None
    live = parse_solar_csv(str(text)) if isinstance(text, str) else []
    if len(live) >= 20:
        return live, "live", str(getattr(window, "SOLAR_CURVE_LIVE_DATE", "") or "")
    data = read_data_json("SOLAR_CURVE_JSON", "solar_learning_curve.json")
    if data is None:
        return [], "none", ""
    return ([{"year": r["year"], "price": r["price_usd_per_watt"], "capacity_mw": r["cumulative_capacity_mw"]}
             for r in data["rows"]], "snapshot", data["read"])


def learning_curve_rows(rows, decay=RENEWABLE_COST_DECAY):
    """(doublings, x built, real price %, your plant cost %, year) for each doubling of solar built."""
    out = []
    for doublings in range(6):
        builds = 2 ** doublings
        first = next((r for r in rows if r["capacity_mw"] >= rows[0]["capacity_mw"] * builds), None)
        if first is not None:
            out.append((doublings, builds, round(100 * first["price"] / rows[0]["price"], 1),
                        round(100 * max(MIN_COST_MULTIPLIER, decay ** (builds - 1)), 1), first["year"]))
    return out


def learning_curve_svg(table, built=0):
    def points(column):
        return " ".join(f"{20 + 36 * row[0]},{100 - 0.9 * min(100, row[column]):.1f}" for row in table)

    marker = ""
    if built > 0:
        x = 20 + 36 * min(5.0, _log2(built))
        marker = f'<line x1="{x:.1f}" y1="8" x2="{x:.1f}" y2="100" stroke="currentColor" stroke-dasharray="1 3"/>'
    return ('<svg viewBox="0 0 220 110" width="100%" style="max-width:420px" role="img" aria-label="Real solar module '
            'price (solid line) and your solar plant cost (dashed line) as a percentage of the starting price after each '
            'doubling of solar built">'
            f'<polyline class="lc-real" fill="none" stroke="#6f8fe0" stroke-width="2" points="{points(2)}"/>'
            f'<polyline class="lc-game" fill="none" stroke="#e0c24c" stroke-width="2" stroke-dasharray="4 3" points="{points(3)}"/>'
            f"{marker}</svg>")


def _log2(value):
    steps = 0.0
    while value >= 2:
        value /= 2
        steps += 1
    return steps + (value - 1)


def curve_body():
    state = runstate.state
    rows, origin, date = load_solar_curve()
    if not rows:
        return para("Solar price data could not be loaded.")
    table = learning_curve_rows(rows)
    built = state.cumulative_built["solar"]
    out = para(f"Solid line: the real module price. Dashed line: what a solar plant costs in this game. You have built "
               f"{built} solar plant(s); one costs {state.plant_cost('solar'):.0f} now.")
    out += learning_curve_svg(table, built)
    out += '<div class="deck-wide"><table><tr><th>Solar built</th><th>Real module price</th><th>Your plant cost</th></tr>'
    out += "".join(f"<tr><td>x{b}</td><td>{real:.1f}% ({year})</td><td>{game:.1f}%</td></tr>"
                   for _d, b, real, game, year in table)
    out += "</table></div>"
    read = "read live on " if origin == "live" else "a dated snapshot read on "
    return out + para("Source: Our World in Data, Solar photovoltaic module prices vs. cumulative capacity (IRENA, Nemet, "
                      f"Farmer and Lafond), {read}{esc(date)}. The game's curve is gentler than the real one.")


panel("curve-panel", "deck-plants", "Your solar cost against the real price curve", curve_body)
