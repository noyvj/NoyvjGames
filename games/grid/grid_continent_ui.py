"""R4-PG-22: the Continental Grid panel and its opening notice. The rules are in grid_continent.py."""

import grid_runstate as runstate
from grid_after_action import on_after_action
from grid_book import book_get, book_set, recording
from grid_continent import (
    BADGES, LINK_BONUS, LIT_LEVEL, LIT_MULTIPLIER, MAX_LEVEL, OPEN_ROUND, REGIONS, badges_earned, bank, best_upgrade,
    delivered, keep_badges, levels, price, run_seasons, season_output, seasons_run, upgrade,
)
from grid_deck import btn, notice, panel, para


def continent_open():
    return bool(book_get("cont:open")) or runstate.state.round_number >= OPEN_ROUND


@on_after_action
def open_the_continent():
    state = runstate.state
    if recording(state) and state.round_number >= OPEN_ROUND:
        book_set("cont:open", 1)


def big(number):
    """1234 -> "1,234"; 5200000000 -> "5.20 billion"."""
    for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if number >= size:
            return f"{number / size:,.2f} {word}"
    return f"{number:,.0f}"


@notice
def continent_notice():
    if not continent_open() or seasons_run():
        return ""
    return para("The Continental Grid is open. " + btn("open-panel", "See it", "continent-panel"), "callout")


def _title():
    if not continent_open():
        return f"Continental Grid (opens at round {OPEN_ROUND})"
    return f"Continental Grid ({big(delivered())} kWh, {len(badges_earned())} of {len(BADGES)} marks)"


def continent_body():
    if not continent_open():
        return para(f"An endgame for later: reach round {OPEN_ROUND} in any run and five regions can be run together.")
    current, money = levels(), bank()
    out = para(f"Run a season to deliver energy, then spend it on the regions. Each further region connected adds "
               f"{LINK_BONUS:.0%} to all of them, and every region at level {LIT_LEVEL} multiplies output by "
               f"{LIT_MULTIPLIER:g}. Nothing is timed or lost, and progress stays across runs.")
    if runstate.sandbox_active:
        return out + para("The Continental Grid rests while the practice sandbox is on.")
    out += para(f"To spend: {big(money)} kWh. Each season: {big(season_output(current))} kWh. "
                f"Delivered in all: {big(delivered())} kWh over {seasons_run()} seasons.", "status-line")
    out += btn("continent-run", "Run a season", "1") + btn("continent-run", "Run 10 seasons", "10")
    out += btn("continent-best", "Buy the best value step", disabled=best_upgrade() is None)
    for region, name, *_rest in REGIONS:
        level = current[region]
        if level >= MAX_LEVEL:
            out += f'<div class="deck-row"><strong>{name}</strong>: level {level}, complete.</div>'
            continue
        cost = price(region, level)
        label = f"{'Raise' if level else 'Connect'} {name} ({big(cost)} kWh)"
        where = f"level {level}" if level else "not connected"
        out += (f'<div class="deck-row"><strong>{name}</strong>: {where}. '
                f"{btn('continent-up', label, region, disabled=money < cost)}</div>")
    done = badges_earned()
    out += "<h4>Marks</h4><ul>" + "".join(
        f"<li>{'Done' if badge_id in done else 'Not yet'}: {text}</li>" for badge_id, text, _test in BADGES) + "</ul>"
    return out


def _after(changed):
    if changed:
        keep_badges()
    return False


def _run(arg, value):
    return _after(continent_open() and arg in ("1", "10") and run_seasons(int(arg)) > 0)


def _up(arg, value):
    return _after(continent_open() and upgrade(arg))


def _best(arg, value):
    region = best_upgrade()
    return _after(continent_open() and region is not None and upgrade(region))


panel("continent-panel", "deck-play", "Continental Grid", continent_body, summary=_title,
      actions={"continent-run": _run, "continent-up": _up, "continent-best": _best})
