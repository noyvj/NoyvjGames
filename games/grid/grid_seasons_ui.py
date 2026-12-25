"""R4-GR-4: the Summer and winter panel and its notice line. The rules are in grid_seasons.py."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_set, recording
from grid_deck import btn, esc, notice, panel, para
from grid_rules import GENERATION_TYPES, PLANT_LABEL
from grid_seasons import (
    BATTERY_SHARE, BOTH_PEAKS_BONUS, SEASON_FACTORS, SEASONS, both_met, season_result, seasons_active, set_seasons,
)

SEASON_SOURCES = (
    ("EIA Electric Power Monthly, Table 6.07.B (2025 monthly capacity factors)",
     "https://www.eia.gov/electricity/monthly/epm_table_grapher.php?t=epmt_6_07_b"),
    ("EIA Electric Power Annual, Table 4.3 (2025 net summer and winter capacity)",
     "https://www.eia.gov/electricity/annual/html/epa_04_03.html"),
    ("EIA, Hourly electricity consumption varies throughout the day and across seasons",
     "https://www.eia.gov/todayinenergy/detail.php?id=42915"),
)


@on_after_action
def record_seasons():
    state = runstate.state
    if recording(state) and state.seasons_met:
        book_set("seasons:met", state.seasons_met)


def _peak_line(season, supply, peak):
    mark = "met" if supply >= peak else f"short by {peak - supply:.0f}"
    return f"{season.title()} peak {peak:.0f}, you supply {supply:.0f} ({mark})"


def _next_round(state):
    return season_result(state, state.total_capacity(), state.demand, state.round_number)


@notice
def season_notice():
    state = runstate.state
    if not seasons_active(state):
        return ""
    result = _next_round(state)
    return para("Seasons: " + ". ".join(_peak_line(s, *result[s]) for s in SEASONS) + ".", "status-line")


def _title():
    best = int(book_get("seasons:met"))
    return f"Summer and winter (both peaks met in {best} rounds)" if best else "Summer and winter"


def seasons_body():
    state = runstate.state
    on = state.seasons_on
    out = para("Air conditioning makes a summer peak and heating a winter peak, and no kind of plant covers both the "
               "same way. With this on, each round's sales follow how much of each peak you meet; meeting both adds "
               f"{BOTH_PEAKS_BONUS:.0%}. The winter peak grows a little every round.")
    blocked = state.works_blocker()
    can = state.unstarted() and not blocked
    out += btn("seasons-toggle", "Play with seasons: ON" if on else "Play with seasons: off", pressed=on,
               disabled=not can)
    if blocked:
        out += para("Seasons are not used in this mode.")
    elif not can:
        out += para("Choose this before the first build or round of a run.")
    result = _next_round(state)
    out += "<ul>" + "".join(f"<li>{_peak_line(s, *result[s])}</li>" for s in SEASONS) + "</ul>"
    out += '<div class="deck-wide"><table><tr><th>Plant</th><th>Summer output</th><th>Winter output</th></tr>'
    out += "".join(f"<tr><td>{PLANT_LABEL[t]}</td><td>{SEASON_FACTORS[t][0]:.0%}</td>"
                   f"<td>{SEASON_FACTORS[t][1]:.0%}</td></tr>" for t in GENERATION_TYPES)
    out += f"<tr><td>Battery (needs solar or wind)</td><td>{BATTERY_SHARE[0]:.0%}</td><td>{BATTERY_SHARE[1]:.0%}</td></tr>"
    out += "</table></div>"
    if state.season_last:
        word = "Both peaks were met." if both_met(state.season_last) else "Not both peaks were met."
        out += para(f"Last round: {word} Rounds with both met this run: {state.seasons_met}.", "status-line")
    out += para("The plant percentages follow how summer and winter differed in US figures for 2025. The peak sizes, "
                "the battery rule and the bonus are this game's numbers.")
    out += para("Sources: " + "; ".join(f'<a href="{url}" target="_blank" rel="noopener">{esc(name)}</a>'
                                       for name, url in SEASON_SOURCES) + ".")
    return out


def _toggle(arg, value):
    return set_seasons(runstate.state, not runstate.state.seasons_on)


panel("seasons-panel", "deck-city", "Summer and winter", seasons_body, summary=_title,
      actions={"seasons-toggle": _toggle})
