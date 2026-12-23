"""I-10 Side by side: the player's region and the neighbouring district in two columns (tabs on phones), with the same
measure highlighted in both columns when one is hovered or focused."""

from js import document

import drift_runstate as runstate
from drift_model_region import region
from drift_rules import CAPACITY_LABEL, CAPACITY_TYPES

DUAL_TABS = ("region", "neighbor")
TAB_LABEL = {"region": "Your region", "neighbor": "Neighbouring district"}
# (metric id, label, value function, True when a higher number is better, number format)
METRICS = [
    ("funds", "Funds", lambda r: r.funds, True, "{:.0f}"),
    ("capacity", "Total capacity", lambda r: r.total_capacity(), True, "{:.0f}"),
    *[
        (t, f"{CAPACITY_LABEL[t]} capacity", (lambda r, t=t: r.capacity[t]), True, "{:.0f}")
        for t in CAPACITY_TYPES
    ],
    ("strain", "Strain", lambda r: r.strain_fraction() * 100, False, "{:.0f}%"),
    ("integrated", "Integrated people", lambda r: r.integrated_population, True, "{:.0f}"),
    ("wellbeing", "Wellbeing", lambda r: r.wellbeing_score(), True, "{:.0f}"),
]


def _lead(mine, theirs, higher_is_better):
    """'region' when `mine` is the better value of the pair (to the whole number), '' when level or worse."""
    a, b = round(mine), round(theirs)
    return "region" if a != b and (a > b) == higher_is_better else ""


def dual_column_html(side, own, other):
    rows = []
    for metric, label, value, higher_better, fmt in METRICS:
        mine, theirs = value(own), value(other)
        note = " (ahead)" if _lead(mine, theirs, higher_better) == "region" else ""
        text = f"{label}: {fmt.format(mine)}{note}"
        rows.append(
            f'<div class="dual-row" data-metric="{metric}" tabindex="0" aria-label="{TAB_LABEL[side]}, {text}">{text}</div>'
        )
    return f'<section class="dual-col dual-col--{side}" aria-label="{TAB_LABEL[side]}"><h3>{TAB_LABEL[side]}</h3>{"".join(rows)}</section>'


def dual_html():
    neighbor = runstate.neighbor
    if neighbor is None:
        return (
            '<p class="comparison-message">The neighbouring district is not open yet. It becomes available at round 3: open it '
            "from its panel and it will run beside your region here, one column each (tabs on a phone).</p>"
        )
    tab = runstate.dual_tab if runstate.dual_tab in DUAL_TABS else "region"
    tabs = "".join(
        f'<button type="button" role="tab" class="secondary dual-tab{" active" if t == tab else ""}" '
        f'aria-selected="{"true" if t == tab else "false"}" data-act="dual:tab:{t}">{TAB_LABEL[t]}</button>'
        for t in DUAL_TABS
    )
    return (
        f'<div class="dual-tabs" role="tablist" aria-label="Which region to show">{tabs}</div>'
        f'<div class="dual-grid" data-dual-tab="{tab}">'
        f'{dual_column_html("region", region, neighbor)}{dual_column_html("neighbor", neighbor, region)}</div>'
        '<p class="gauge-reference-note">Hover or focus a line in one column and the same measure lights up in the other. '
        "Ahead marks the better value of each pair (for strain, the lower one).</p>"
    )


def render_dual():
    toggle = document.getElementById("dual-toggle-button")
    toggle.innerText = "Hide Side by side" if runstate.dual_open else "↔️ Side by side"
    toggle.setAttribute("aria-expanded", "true" if runstate.dual_open else "false")
    panel = document.getElementById("dual-panel")
    panel.hidden = not runstate.dual_open
    if runstate.dual_open:
        document.getElementById("dual-body").innerHTML = dual_html()


def dual_action(arg):
    """The action behind a tab button ("tab:region" or "tab:neighbor"): the sentence to announce, or ""."""
    verb, _, tab = arg.partition(":")
    if verb != "tab" or tab not in DUAL_TABS or runstate.dual_tab == tab:
        return ""
    runstate.dual_tab = tab
    return f"Showing {TAB_LABEL[tab]}."
