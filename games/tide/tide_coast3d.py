"""R4-PI-29: the low-poly coast. This module says what the coast looks like now; harbour.js draws and turns it."""

import json

from tide_coasts import heritage_sites, row_flood_threshold
from tide_keep import hget, note, section
from tide_rules import COASTLINE_COLS, COASTLINE_ROWS


def coast3d_data(state):
    """Plain data for the drawing: the sea level and one entry per row, inland (row 0) first."""
    tier = state.current_tier_index()
    sand = hget(state, "sand")
    rows = []
    for row in range(COASTLINE_ROWS):
        kind = "retreat" if row in state.retreat_rows else "sand" if str(row) in sand else "land"
        rows.append({"h": row_flood_threshold(row, state.coastline), "kind": kind, "wall": bool(tier) and row >= COASTLINE_ROWS - tier})
    return {"sea": round(state.sea_level, 1), "cols": COASTLINE_COLS, "rows": rows,
            "sites": sorted(site["row"] for site in heritage_sites(state.coastline))}


def coast3d_words(state):
    data = coast3d_data(state)
    under = sum(1 for row in data["rows"] if row["kind"] == "land" and data["sea"] >= row["h"])
    walls = sum(1 for row in data["rows"] if row["wall"])
    return (f"The coast in 3D: sea level {state.sea_level:.0f}, {under} of {COASTLINE_ROWS} rows under water, "
            f"{walls} rows behind sea wall.")


def coast3d_body(state):
    words = coast3d_words(state)
    turns = "".join(f'<button type="button" class="secondary" id="hb-coast3d-{key}" data-coast3d-turn="{key}">{label}</button>'
                    for key, label in (("left", "Turn left"), ("right", "Turn right"), ("rise", "Show the water rising")))
    return (f"<canvas class=\"coast3d\" width=\"600\" height=\"400\" tabindex=\"0\" role=\"img\" aria-label=\"{words} "
            f"Left and right arrow keys turn it.\" data-coast3d='{json.dumps(coast3d_data(state), separators=(',', ':'))}'></canvas>"
            f'<div class="hb-row">{turns}</div>' + note(words) + note("Drag sideways, use the buttons or the arrow keys to turn it."))


section("coast3d", "views", "Low-poly coast", "Your coast in low-poly 3D. Turn it and watch where the water reaches.", coast3d_body)
