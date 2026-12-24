"""G-9: the optional scientist view. It rewrites the friendly lines as quantities with units and footnotes, and adds a
table of the regions and the footnotes to the Climate Scientist panel. Off by default, a per-device setting.

Every number in the game is chosen for play and the footnotes say so. The one real-world figure is never stored here:
scientist-view.js reads it from Wikipedia while the panel is open and names the article on screen."""

from js import document

import thaw_runstate as runstate
from thaw_bridge import _read_local_storage_item, _write_local_storage_item
from thaw_model import (
    base_rise_per_round, challenge_blind_now, deg, feedback_rate, max_dampening, region, region_b, region_c, region_d,
)
from thaw_rules import (
    BASE_TEMP_RISE_PER_ROUND, CRITICAL_ACCELERATION_FACTOR, DAMPENING_PER_MONITOR_UNIT, DAMPENING_PER_PRESERVE_UNIT,
    MELT_THRESHOLD, OUTPUT_INCOME_PER_UNIT,
)


SCIENTIST_STORAGE_KEY = "thaw_scientist_view_v1"


def load_scientist_view():
    return _read_local_storage_item(SCIENTIST_STORAGE_KEY) == "1"


def set_scientist_view(on):
    runstate.scientist_view = bool(on)
    _write_local_storage_item(SCIENTIST_STORAGE_KEY, "1" if on else "0")


def sci(value, digits=1, plus=False):
    """deg() with the unit always written: the plain degree sign becomes °C."""
    text = deg(value, digits, plus)
    return text + "C" if text.endswith("\u00b0") else text


def apply_scientist_labels():
    """Called at the end of render(), so the friendly lines it wrote are replaced. The funds and temperature lines are
    left alone: the phone funds bar and the vibration read their numbers from them."""
    if not runstate.scientist_view:
        return
    base, bonus = region.base_rise(), region.feedback_bonus()
    document.getElementById("rise-rate-display").innerText = (
        f"Warming rate: {sci(region.current_rise_rate(), 2)} per round = {sci(base, 2)} background [2] + "
        f"{sci(bonus, 2)} methane feedback [3]"
    )
    excess = max(0.0, region.temperature - MELT_THRESHOLD)
    document.getElementById("melt-status-display").innerText = (
        f"Melt: {sci(excess, 2)} past the {sci(MELT_THRESHOLD)} threshold, adding {sci(bonus, 2)} per round [3]"
        if region.is_melting() else f"Melt: below the {sci(MELT_THRESHOLD)} threshold, feedback 0 [3]"
    )
    document.getElementById("dampening-display").innerText = (
        f"Feedback dampening: {region.effective_dampening_fraction() * 100:.0f}% of the feedback term removed "
        f"(investment limit {max_dampening(region.round_number) * 100:.0f}%) [4]"
    )
    document.getElementById("acceleration-display").innerText = (
        f"Warming rate over background: \u00d7{region.acceleration_factor():.2f} "
        f"(critical from \u00d7{CRITICAL_ACCELERATION_FACTOR:g}) [6]"
    )


def scientist_footnotes():
    rise = base_rise_per_round()
    changed = "" if abs(rise - BASE_TEMP_RISE_PER_ROUND) < 1e-9 else f" (this run: {sci(rise, 2)})"
    return [
        "Temperature is warming above where the run started. It is not a reading from any real place.",
        f"Background rise: {sci(BASE_TEMP_RISE_PER_ROUND, 2)} per round{changed}. Chosen for the game, not measured; "
        "difficulty, the long game and Hold the Line change it.",
        f"Melt feedback: past {sci(MELT_THRESHOLD)}, each extra degree adds {sci(feedback_rate(), 2)} per round. The loop "
        "(warming thaws ground, thawing releases gas, gas warms) is real; these numbers are chosen for play.",
        f"Dampening: each Preservation unit removes {DAMPENING_PER_PRESERVE_UNIT * 100:.0f}% of the feedback term and "
        f"each Monitoring unit {DAMPENING_PER_MONITOR_UNIT * 100:.0f}%. Chosen for play.",
        f"Funds and prices are game units, not money. Each Output unit earns {OUTPUT_INCOME_PER_UNIT} a round. "
        "Chosen for play.",
        f"Critical means warming at {CRITICAL_ACCELERATION_FACTOR:g} times the background rate. Chosen for play.",
    ]


def _region_rows():
    regions = [("A", region), ("B", region_b), ("C", region_c)]
    if runstate.worst_case_region_revealed:
        regions.append(("D", region_d))
    blind = challenge_blind_now()
    rows = []
    for label, r in regions:
        cells = [
            sci(r.temperature, 2, plus=True),
            "hidden" if blind else sci(r.current_rise_rate(), 2),
            "hidden" if blind else f"{r.effective_dampening_fraction() * 100:.0f}%",
            "hidden" if blind else f"\u00d7{r.acceleration_factor():.2f}",
            sci(r.temperature_saved(), 2),
        ]
        rows.append(f'<tr><th scope="row">{label}</th>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return "".join(rows)


def scientist_view_html():
    """The toggle, and when on the region table, the footnotes and the place the live figure is read into."""
    on = runstate.scientist_view
    button = (
        f'<button type="button" id="scientist-view-toggle" class="secondary" data-action="scientist-view" '
        f'aria-pressed="{"true" if on else "false"}">Scientist view: {"on" if on else "off"}</button>'
    )
    if not on:
        return button + '<p class="climate-scientist-source">Shows units and where each number comes from.</p>'
    head = "".join(
        f'<th scope="col">{name}</th>'
        for name in ("Region", "Warming [1]", "Per round [2][3]", "Dampening [4]", "Rate [6]", "Saved [1]")
    )
    notes = "".join(f"<li>{text}</li>" for text in scientist_footnotes())
    return (
        button
        + f'<div class="scientist-table-wrap" tabindex="0" role="region" aria-label="Region figures"><table class="scientist-table"><thead><tr>{head}</tr></thead>'
        f"<tbody>{_region_rows()}</tbody></table></div>"
        f'<ol class="scientist-footnotes" aria-label="Where each number comes from">{notes}</ol>'
        '<h3 class="scientist-real-heading">One real figure, read live</h3>'
        '<div class="scientist-real" data-live="permafrost-carbon" aria-live="polite">Reading\u2026</div>'
        '<p class="climate-scientist-source">Nothing in the game is calculated from it or converted into game units.</p>'
    )


runstate.scientist_view = load_scientist_view()
