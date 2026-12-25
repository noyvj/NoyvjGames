"""R4-PG-6 clever-solution badges: finish a scenario with a thrifty or a neat plan. A scenario counts as finished from
round 20 with demand met and at least 80% of capacity clean. Speed is never measured, so waiting costs nothing."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_set, recording
from grid_deck import notice, panel, para
from grid_rules import SCENARIOS, SCENARIO_ORDER

FINISH_ROUND = 20
CLEAN_SHARE_NEEDED = 0.8
NEAT_SPARE = 0.10
DEFAULT_PAR = 900
PAR_SPEND = {"standard": 700, "coal_legacy": 700, "greenfield": 700, "emergency": 900, "electrified": 900}
BADGE_SCENARIOS = [s for s in SCENARIO_ORDER if s != "moon_base"]  # the Moon is about nights, not spare capacity
BADGES = {"thrifty": "\U0001FA99 Thrifty plan", "neat": "\U0001F4D0 Neat plan"}


def par_spend(scenario):
    return PAR_SPEND.get(scenario, DEFAULT_PAR)


def finished(state):
    return (state.round_number >= FINISH_ROUND and state.total_capacity() >= state.demand
            and state.fossil_share() <= 1 - CLEAN_SHARE_NEEDED)


def earned_now(state):
    """The badges this grid meets right now."""
    if not finished(state) or state.scenario not in BADGE_SCENARIOS or state.campaign_level or state.custom_scenario:
        return []
    out = []
    if state.lifetime_build_spend <= par_spend(state.scenario):
        out.append("thrifty")
    if state.total_capacity() <= state.demand * (1 + NEAT_SPARE):
        out.append("neat")
    return out


_fresh = []


@on_after_action
def record_badges():
    state = runstate.state
    if not recording(state):
        return
    new = [kind for kind in earned_now(state) if book_set(f"badge:{kind}:{state.scenario}", 1)]
    if new:
        _fresh[:] = [state.round_number, ", ".join(BADGES[k] for k in new)]


@notice
def badge_notice():
    if _fresh and _fresh[0] == runstate.state.round_number:
        return para(f"Clever solution: {_fresh[1]} badge earned.", "callout")
    return ""


def _count():
    """Badges earned."""
    return sum(1 for s in BADGE_SCENARIOS for k in BADGES if book_get(f"badge:{k}:{s}"))


def badges_body():
    state = runstate.state
    out = para(f"Finish a scenario (round {FINISH_ROUND} or later, demand met, 80% or more clean) with a clever plan. "
               "Thrifty: keep total spending on plants and demand response within the par. Neat: capacity no more than "
               "10% above demand. Speed is never measured.")
    out += para(f"This run: {state.lifetime_build_spend:.0f} spent (par {par_spend(state.scenario)}), capacity "
                f"{state.total_capacity():.0f} against demand {state.demand:.0f}.", "status-line")
    out += "<ul>"
    for scenario in BADGE_SCENARIOS:
        got = [BADGES[k] for k in BADGES if book_get(f"badge:{k}:{scenario}")]
        out += (f"<li>{SCENARIOS[scenario]['label']} (par {par_spend(scenario)}): "
                f"{', '.join(got) if got else 'no badge yet'}</li>")
    return out + "</ul>"


panel("badges-panel", "deck-goals", "Clever-solution badges", badges_body,
      summary=lambda: f"Clever-solution badges ({_count()} of {len(BADGES) * len(BADGE_SCENARIOS)})")
