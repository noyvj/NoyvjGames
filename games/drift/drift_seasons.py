"""GI-24 Seasons: the readout line, the picture tint and the optional-systems text for the (opt-in) seasons."""

from js import document

from drift_model_region import region
from drift_rules import SEASON_LENGTH, SEASONS, season_for_round


def rounds_left_in_season(round_number=None):
    """How many rounds of the current season remain, counting this one."""
    r = region.round_number if round_number is None else round_number
    return SEASON_LENGTH - ((max(1, r) - 1) % SEASON_LENGTH)


def season_line():
    """The always-visible line: this round's season and what comes next. Empty while Seasons is off."""
    season = region.season()
    if season is None:
        return ""
    left = rounds_left_in_season()
    upcoming = season_for_round(region.round_number + left)
    unit = "round" if left == 1 else "rounds"
    return (
        f"{season['icon']} Season: {season['label']} ({left} {unit} left): {season['text']}. "
        f"Next: {upcoming['icon']} {upcoming['label']}."
    )


def seasons_status_text():
    if not region.seasons_enabled:
        cycle = ", ".join(season["label"] for season in SEASONS)
        return (
            f"Off. Switch it on and the rounds cycle through {cycle}, {SEASON_LENGTH} rounds each, in that fixed order. "
            "Each season nudges that round's income and arrivals a little (winter brings housing pressure, the "
            "harvest brings income). It is shown ahead of time and nothing is random."
        )
    return season_line()


def render_seasons():
    line = document.getElementById("season-display")
    text = season_line()
    line.innerText = text
    line.hidden = text == ""
    season = region.season()
    # The picture tint is CSS keyed on data-season; an empty value matches no rule, so Seasons off means no tint.
    document.getElementById("region-visual").dataset.season = season["id"] if season is not None else ""
