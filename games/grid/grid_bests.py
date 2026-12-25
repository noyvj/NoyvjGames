"""R4-PG-19 own-best bars: for each scenario, the least you have spent, emitted and waited to reach the clean city mark
(200 capacity, demand met, 80% clean). Only your own past runs: no ranking against anyone."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_set, recording
from grid_deck import panel, para
from grid_rules import SCENARIOS, SCENARIO_ORDER

MARK_CAPACITY = 200
MARK_CLEAN_SHARE = 0.8
BEST_SCENARIOS = [s for s in SCENARIO_ORDER if s != "moon_base"]
METRICS = (
    ("cost", "Spent", lambda s: s.lifetime_build_spend),
    ("emissions", "Emitted", lambda s: s.emissions),
    ("rounds", "Round reached", lambda s: s.round_number),
)


def mark_reached(state):
    return (state.total_capacity() >= max(MARK_CAPACITY, state.demand)
            and state.fossil_share() <= 1 - MARK_CLEAN_SHARE + 1e-9)


def _counts(state):
    return state.scenario in BEST_SCENARIOS and not state.campaign_level and not state.custom_scenario


def own_best(scenario, metric):
    """The best so far, or None when the mark has not been reached in this scenario."""
    return book_get(f"min:{metric}:{scenario}", None)


@on_after_action
def record_bests():
    state = runstate.state
    if recording(state) and _counts(state) and mark_reached(state):
        for metric, _label, read in METRICS:
            book_set(f"min:{metric}:{state.scenario}", round(read(state), 1))


def bests_body():
    state = runstate.state
    out = para(f"The clean city mark: {MARK_CAPACITY} capacity or more, demand met, 80% or more clean. Lower is better. "
               "These are only your own past runs.")
    out += para("This run has " + ("reached" if _counts(state) and mark_reached(state) else "not yet reached")
                + " the mark.", "status-line")
    for scenario in BEST_SCENARIOS:
        out += f"<h4>{SCENARIOS[scenario]['label']}</h4>"
        if own_best(scenario, "cost") is None:
            out += para("Not reached yet.")
            continue
        for metric, label, read in METRICS:
            best = own_best(scenario, metric)
            text = f"{label}: best {best:g}"
            if scenario == state.scenario:
                now = read(state)
                share = 1.0 if now <= best else best / now
                text += f", this run {now:.0f}"
                out += (f'<div class="deck-row">{text}<br><progress max="1" value="{share:.3f}" '
                        f'aria-label="{text}"></progress></div>')
            else:
                out += f'<div class="deck-row">{text}</div>'
    return out


panel("bests-panel", "deck-goals", "Your own bests", bests_body)
