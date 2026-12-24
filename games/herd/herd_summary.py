"""The end-of-run report card, the copy-result fields and the numbers for the shareable farm card (farm-card.js).
Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import json

from js import document

import herd_runstate as runstate
from herd_model import rules_unranked
from herd_rules import BASE_COUPLING_RATIO, SUPPLY_CHAIN_MAX_UNITS
from herd_achievements import achievement_ids_earned, achievements_summary
from herd_blind import blind_hidden
from herd_messages import (
    COMPARE_FALLBACK, _request_comparison, beat_percentage_message, investment_summary_message,
    real_world_comparison_message, unranked_compare_note,
)
from herd_loadouts import audit_report_line
from herd_extras import policy_report_line
from herd_collection import RATING_TITLES, highlights_html, rating_index, rating_message
from herd_mixer import mixer_stats_message


def copy_result_fields():
    """Z-20: the fields shared/copy-result.js turns into one pasteable line,
    e.g. "Herd, 412 score, Careful Rancher, round 9, ...". Read by the page's
    own inline script through pyodide.globals when the shared Copy result
    button is pressed, so it always matches the farm as it stands."""
    methane_avoided = max(0.0, runstate.farm.counterfactual_methane - runstate.farm.methane)
    stats = [
        RATING_TITLES[rating_index()][0],
        f"round {runstate.farm.round_number}",
        f"{runstate.farm.decoupled_fraction() * 100:.0f}% decoupled",
        "blind run" if blind_hidden() else f"{methane_avoided:.0f} methane avoided",
    ]
    if rules_unranked():
        stats.append("custom rules, unranked")
    return {"game": "Herd (practice sandbox)" if runstate.sandbox_active else "Herd", "score": round(runstate.farm.score()), "unit": "score", "stats": stats}


FARM_CARD_HISTORY_POINTS = 100  # the sparkline on the farm card is thinned to at most this many rounds

FARM_CARD_BUTTON = (
    '<p class="farm-card-row"><button type="button" class="secondary" data-farm-card="1">Save farm card (PNG)</button> '
    '<span id="farm-card-status" role="status"></span></p>'
)


def farm_card_json():
    """F-4: what farm-card.js draws. A blind run keeps the baseline hidden here too (baseline is null)."""
    farm = runstate.farm
    history = list(farm.methane_history) or [0.0]
    step = max(1, -(-len(history) // FARM_CARD_HISTORY_POINTS))
    thinned = history[::step]
    if thinned[-1] != history[-1]:
        thinned.append(history[-1])
    note = "practice sandbox" if runstate.sandbox_active else ("custom rules, unranked" if rules_unranked() else "")
    levers = [["Feed additives", farm.decoupling_investment["feed"]], ["Herd caps", farm.decoupling_investment["caps"]],
              ["Capture systems", farm.decoupling_investment["capture"]], ["Plant-based", f"{farm.plant_based_fraction() * 100:.0f}%"],
              ["Breeding", farm.genetics_active], ["Supply chain", f"{farm.supply_chain_investment}/{SUPPLY_CHAIN_MAX_UNITS}"],
              ["Birds", farm.poultry_size], ["Second farm", farm.satellite_size]]
    return json.dumps({
        "title": RATING_TITLES[rating_index()][0], "round": farm.round_number, "note": note, "herd": farm.herd_size,
        "funds": farm.funds, "methane": farm.methane, "history": thinned, "coupling": farm.coupling_ratio(),
        "base_coupling": BASE_COUPLING_RATIO, "score": farm.score(),
        "baseline": None if blind_hidden() else farm.counterfactual_score(),
        "levers": levers, "achievements": [len(achievement_ids_earned()), len(achievements_summary())],
    })


def _report_stack(score, methane, funds, herd):
    """R4-HEMO-9: the lines in four groups. A phone shows one group per screen (swipe or the two buttons); on a wide
    screen the wrappers and headings vanish (style-5-round7.css) and it reads as one list."""
    pages = []
    for title, lines in (("Score", score), ("Methane", methane), ("Funds", funds), ("Herd", herd)):
        body = "".join(f'<p class="status-line summary-line">{line}</p>' for line in lines if line)
        pages.append(f'<section class="report-page"><h3 class="report-page-title">{title}</h3>{body}</section>')
    return (
        '<div class="report-stack" tabindex="0" role="group" aria-label="Report cards: score, methane, funds and herd">'
        + "".join(pages) + '</div><div class="report-nav">'
        '<button type="button" class="secondary" data-report-step="-1">Previous card</button>'
        '<span class="report-count" aria-live="polite">Card 1 of 4</span>'
        '<button type="button" class="secondary" data-report-step="1">Next card</button></div>'
    )


def report_card_html():
    """F3 — an on-demand end-of-session report card. Reuses the exact
    same counterfactual numbers as the live comparison (F1) and the
    baseline-farm card (F13); this just restates them with more
    breakdown, the same relationship Grid's Run Summary panel has to its
    own always-visible readouts."""
    gap = runstate.farm.score() - runstate.farm.counterfactual_score()
    methane_avoided = max(0.0, runstate.farm.counterfactual_methane - runstate.farm.methane)
    herd_line = f"Herd size: {runstate.farm.herd_size}, round {runstate.farm.round_number}."
    if blind_hidden():
        body = _report_stack(
            [f"Round {runstate.farm.round_number} — your score: {runstate.farm.score():.0f}. The comparison with the pure-growth baseline is hidden during your blind run; reveal it from the Baseline Farm card whenever you like.",
             rating_message()],
            [real_world_comparison_message()],
            [investment_summary_message()],
            [herd_line, policy_report_line(), mixer_stats_message()],
        )
        return body + f'<p id="report-card-compare" class="status-line summary-line">{unranked_compare_note() if rules_unranked() else COMPARE_FALLBACK}</p>' + highlights_html() + FARM_CARD_BUTTON
    body = _report_stack(
        [
            f"Round {runstate.farm.round_number} — your score: {runstate.farm.score():.0f} vs. pure-growth baseline: {runstate.farm.counterfactual_score():.0f}",
            rating_message(),
            (
                f"Net: decoupling investment is worth {gap:.0f} points to your score right now."
                if gap >= 0
                else f"Net: your score is currently {abs(gap):.0f} points behind the baseline — invest more in decoupling to close the gap."
            ),
            beat_percentage_message(),
        ],
        [
            f"Same herd size ({runstate.farm.herd_size}), but your methane is {runstate.farm.methane:.0f} vs. the baseline's {runstate.farm.counterfactual_methane:.0f} — {methane_avoided:.0f} avoided.",
            audit_report_line() if runstate.farm.audits_done else "",
            real_world_comparison_message(),
        ],
        [
            f"Your funds: {runstate.farm.funds:.0f} vs. baseline funds: {runstate.farm.counterfactual_funds:.0f} (baseline never spent on decoupling, but also never avoided any pressure).",
            investment_summary_message(),
        ],
        [herd_line, policy_report_line(), mixer_stats_message()],
    )
    # F7: filled in by index.html's window.herdCompare() when the shared
    # stats endpoint (planning/TODO.md Z1) is reachable; otherwise this
    # fallback text simply stays.
    compare_text = unranked_compare_note() if rules_unranked() else COMPARE_FALLBACK
    return body + f'<p id="report-card-compare" class="status-line summary-line">{compare_text}</p>' + highlights_html() + FARM_CARD_BUTTON


def on_toggle_report_card(event=None):
    runstate.report_card_open = not runstate.report_card_open
    update_report_card()


def update_report_card():
    toggle = document.getElementById("report-card-toggle-button")
    panel = document.getElementById("report-card-panel")
    toggle.innerText = "Hide Report Card" if runstate.report_card_open else "📊 Report Card"
    panel.hidden = not runstate.report_card_open
    if not runstate.report_card_open:
        return
    panel.innerHTML = report_card_html()
    _request_comparison()
