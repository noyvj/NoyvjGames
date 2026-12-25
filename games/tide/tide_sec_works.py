"""Harbour works panels (R4-TI): the quota dial and its neighbours. Each registers a panel; the rules are in
tide_model_coast.py."""

from tide_coasts import heritage_sites
from tide_keep import button, has_keep, hget, keep_ids, note, section
from tide_stories import HERITAGE_STORIES
from tide_model_coast import (
    MEETING_EVERY, MEETING_PLANS, TURBINE_COST, TURBINE_MAX, DRAIN_COST, DRAIN_MAX, PUMP_COST, PUMP_MAX, PUMP_UPKEEP, RAIN_EVERY, SAND_COST, SAND_SEASONS, KING_SURGE_FACTOR, ZONE_DAMAGE_CUT, ZONE_GROWTH_SHARE, HATCHERY_COST, HATCHERY_DIE, HATCHERY_INCOME, HATCHERY_MAX, HATCHERY_SAFE, QUOTA_LEVELS, SEAWEED_COST, SEAWEED_MAX, SEAWEED_UPKEEP, SEAWEED_UPTAKE, STOCK_FULL_CATCH,
)


def meter(value, label):
    """A bar plus its number in words, so it never rests on colour or size alone."""
    return (f'<div class="hb-meter" role="img" aria-label="{label}"><span style="width:{max(0.0, min(100.0, value)):.0f}%"></span></div>'
            + note(label))


def locked(state):
    return note("Harbour works are off in Harbor Trials and the Daily Tide.") if not state.extras_ok() else ""


# ---- R4-TI-1 fishing quota -------------------------------------------------
def quota_body(state):
    if locked(state):
        return locked(state)
    level = hget(state, "quota")
    stock = hget(state, "stock")
    buttons = "".join(
        button("quota", "set", f"{n} {name}", arg=n, pressed=n == level) for n, (name, _s, _c) in QUOTA_LEVELS.items()
    )
    name, share, change = QUOTA_LEVELS[level]
    trend = "holds steady" if change == 0 else (f"recovers by {change}" if change > 0 else f"falls by {-change}")
    thin = "" if stock >= STOCK_FULL_CATCH else note(f"Stock is below {STOCK_FULL_CATCH:.0f}: catches are cut to {state.stock_factor() * 100:.0f}%.", "reef-warning")
    return (f'<div class="hb-row" role="group" aria-label="Fishing quota">{buttons}</div>'
            + note(f"{name}: fishing income x{share:g}; the stock {trend} each season. Acidity harms the fish separately.")
            + meter(stock, f"Fish stock {stock:.0f} of 100") + thin)


def quota_act(state, name, arg):
    if name != "set" or not arg.isdigit() or not state.set_quota(int(arg)):
        return "The quota cannot be changed now."
    return f"Quota set to {QUOTA_LEVELS[int(arg)][0]}."


section("quota", "works", "Fishing quota", "How much the boats take each season, against the fish stock. Balanced is the standard game.", quota_body, quota_act)


# ---- R4-TI-4 seaweed farms -------------------------------------------------
def seaweed_body(state):
    if locked(state):
        return locked(state)
    farms = hget(state, "seaweed")
    full = farms >= SEAWEED_MAX
    label = f"All {SEAWEED_MAX} planted" if full else f"Plant a farm ({SEAWEED_COST})"
    return (note(f"{farms} of {SEAWEED_MAX} farms. Together they take up {farms * SEAWEED_UPTAKE:g} acidity and cost {farms * SEAWEED_UPKEEP} funds a season.")
            + f'<div class="hb-row">{button("seaweed", "plant", label, off=full or state.funds < SEAWEED_COST)}</div>')


def seaweed_act(state, name, arg):
    if state.build_seaweed():
        return f"Planted a seaweed farm. {hget(state, 'seaweed')} standing. Funds now {state.funds:.0f}."
    return "Cannot plant a seaweed farm now."


section("seaweed", "works", "Seaweed farms", "Seaweed soaks up a little acidity nearby. A second way to fight acidification, besides spending on reduction.", seaweed_body, seaweed_act)


# ---- R4-TI-5 hatchery ------------------------------------------------------
def hatchery_body(state):
    if locked(state):
        return locked(state)
    level = hget(state, "hatchery")
    health = state.hatchery_health()
    label = "Hatchery complete" if level >= HATCHERY_MAX else f"{'Open' if not level else 'Enlarge'} the hatchery ({HATCHERY_COST})"
    warning = ""
    if health < 1.0:
        warning = note("Early warning: larvae are dying. The adult fish catch follows years later.", "reef-warning")
    return (note(f"Level {level} of {HATCHERY_MAX}. Each level earns {HATCHERY_INCOME} funds a season while the young survive.")
            + meter(health * 100, f"Larvae surviving at acidity {state.acidity:.1f}: {health * 100:.0f}%") + warning
            + note(f"In this game larvae are safe below acidity {HATCHERY_SAFE:g} and all die at {HATCHERY_DIE:g}; adult fish cope far longer.")
            + f'<div class="hb-row">{button("hatchery", "build", label, off=level >= HATCHERY_MAX or state.funds < HATCHERY_COST)}</div>')


def hatchery_act(state, name, arg):
    return f"Hatchery level {hget(state, 'hatchery')}." if state.build_hatchery() else "Cannot build the hatchery now."


section("hatchery", "works", "Hatchery", "A shellfish and fish nursery. Its young die first when the water turns, so it warns you early.", hatchery_body, hatchery_act)


# ---- R4-TI-6 king tides ----------------------------------------------------
def king_body(state):
    if locked(state):
        return locked(state)
    on = hget(state, "king")
    seasons = state.next_king_seasons()
    calendar = "Next king tide seasons: " + ", ".join(str(s) for s in seasons) + "."
    wait = state.seasons_until_storm()
    if wait is None:
        overlap = "Storm seasons are off, so king tides have no storm to make worse. Turn them on under Coastal programmes."
    elif state.is_king_season(state.season + wait):
        overlap = f"Warning: the storm due in Season {state.season + wait} falls on a king tide. Its surge is {KING_SURGE_FACTOR:g} times stronger."
    else:
        overlap = f"The next storm (Season {state.season + wait}) misses the king tides."
    now = note("This is a king tide season.", "reef-warning") if state.is_king_season(state.season) else ""
    label = "King tides count: on" if on else "King tides count: off"
    return (note(calendar) + now + note(overlap if on else "Turn this on to let king tides strengthen storms that land on them.")
            + f'<div class="hb-row">{button("king", "toggle", label, pressed=on)}</div>')


def king_act(state, name, arg):
    if not state.set_king_tides(not hget(state, "king")):
        return "King tides cannot be changed now."
    return "King tides now count." if hget(state, "king") else "King tides switched off."


section("king", "works", "King tide seasons", "The highest tides are known years ahead. A storm on one is stronger, so you can prepare.", king_body, king_act)


# ---- R4-TI-7 zoning ----------------------------------------------------------
def zoning_body(state):
    if locked(state):
        return locked(state)
    on = hget(state, "zoning")
    room, _rate = state.growth_room()
    label = "Zoning: no new homes on the lowest row (on)" if on else "Zoning: off"
    return (note(f"On: sea damage is {ZONE_DAMAGE_CUT * 100:.0f}% lower from now on, but the town grows at {ZONE_GROWTH_SHARE * 100:.0f}% speed and new homes avoid the lowest row. Nobody already there is moved.")
            + note(f"New residents may fill up to {room} homes; {state.population} people live here.")
            + f'<div class="hb-row">{button("zoning", "toggle", label, pressed=on)}</div>')


def zoning_act(state, name, arg):
    if not state.set_zoning(not hget(state, "zoning")):
        return "Zoning cannot be changed now."
    return "Zoning on: the lowest row takes no new homes." if hget(state, "zoning") else "Zoning lifted."


section("zoning", "works", "Zoning the lowest row", "Planners can stop new homes where the sea comes first. Safer later, slower growth now.", zoning_body, zoning_act)


# ---- R4-TI-8 beach nourishment ---------------------------------------------
def sand_body(state):
    if locked(state):
        return locked(state)
    held = state.harbour.get("sand", {})
    rows = "".join(button("sand", "row", f"Restore row {r + 1} ({SAND_COST})", arg=r, off=state.funds < SAND_COST) for r in state.sandable_rows())
    holding = "".join(note(f"Row {int(r) + 1} holds on sand for {n} more season(s).") for r, n in sorted(held.items()))
    if not rows and not holding:
        rows = note("No shore row has gone under yet, so there is nothing to restore.")
    return (note(f"Sand lasts {SAND_SEASONS} seasons. You can pay again, as often as you like, but it never stops the sea.")
            + holding + f'<div class="hb-row">{rows}</div>')


def sand_act(state, name, arg):
    if arg.isdigit() and state.nourish(int(arg)):
        return f"Row {int(arg) + 1} restored with sand for {SAND_SEASONS} seasons."
    return "That row cannot be restored now."


section("sand", "works", "Beach nourishment", "Pay to truck sand onto a lost shore row. A short-term fix that teaches why it is not permanent.", sand_body, sand_act)


# ---- R4-TI-9 rain flooding: drains and pumps ---------------------------------
def rain_body(state):
    if locked(state):
        return locked(state)
    on = hget(state, "rain")
    drains, pumps = hget(state, "drains"), hget(state, "pumps")
    wait = state.seasons_until_rain()
    forecast = ("Rain is due when this season ends." if wait == 0 else f"Next heavy rain: Season {state.season + wait}.") if on else (
        f"Turn on rain seasons to face heavy rain every {RAIN_EVERY}rd season.")
    return (note("Walls hold back the sea, but rain falls behind them. Drains and pumps are a separate defence.")
            + note(forecast) + note(f"Damage from a heavy rain now: {state.rain_damage()} funds.")
            + '<div class="hb-row">'
            + button("rain", "toggle", "Rain seasons: on" if on else "Rain seasons: off", pressed=on)
            + button("rain", "drains", f"Storm drain {drains}/{DRAIN_MAX} ({DRAIN_COST})", off=drains >= DRAIN_MAX or state.funds < DRAIN_COST)
            + button("rain", "pumps", f"Pumps {pumps}/{PUMP_MAX} ({PUMP_COST}, upkeep {PUMP_UPKEEP})", off=pumps >= PUMP_MAX or state.funds < PUMP_COST)
            + "</div>")


def rain_act(state, name, arg):
    if name == "toggle":
        if not state.set_rain_seasons(not hget(state, "rain")):
            return "Rain seasons cannot be changed now."
        return "Rain seasons on." if hget(state, "rain") else "Rain seasons off."
    if state.build_drainage(name):
        return f"Built. A heavy rain would now cost {state.rain_damage()} funds."
    return "That cannot be built now."


section("rain", "works", "Storm drains and pumps", "Floods have more than one cause: rain behind the seawall needs its own defence.", rain_body, rain_act)


# ---- R4-TI-10 tidal power ----------------------------------------------------
def tidal_body(state):
    if locked(state):
        return locked(state)
    have = hget(state, "turbines")
    upcoming = ", ".join(f"S{s}: {state.turbine_income(s)}" for s in range(state.season, state.season + 5))
    label = "All turbines in" if have >= TURBINE_MAX else f"Add a turbine ({TURBINE_COST})"
    return (note(f"{have} of {TURBINE_MAX} turbines. This season each earns {state.turbine_income()} funds; clean energy that follows the tide.")
            + note(f"Income per turbine in the coming seasons: {upcoming}.")
            + f'<div class="hb-row">{button("tidal", "build", label, off=have >= TURBINE_MAX or state.funds < TURBINE_COST)}</div>')


def tidal_act(state, name, arg):
    return "Tidal turbine added." if state.build_turbine() else "Cannot add a turbine now."


section("tidal", "works", "Tidal power", "A clean energy plant for a seaside town. Its income follows the tide cycle.", tidal_body, tidal_act)


# ---- R4-TI-12 money flow -------------------------------------------------------
def flow_rows(flow):
    if not flow:
        return note("Nothing yet.")
    biggest = max(abs(v) for v in flow.values())
    rows = []
    for label, value in sorted(flow.items(), key=lambda item: item[1]):
        word = "earned" if value > 0 else "spent"
        rows.append(f"<li><span>{label}: {word} {abs(value):.0f}</span>"
                    f'<div class="hb-meter" aria-hidden="true"><span style="width:{abs(value) / biggest * 100:.0f}%"></span></div></li>')
    return f'<ul class="hb-flow">{"".join(rows)}</ul>'


def money_body(state):
    now = {label: -value for label, value in state.harbour.get("spend", {}).items()}
    last = state.harbour.get("flow", {})
    spent = {label: -v for label, v in last.items() if v < 0}
    top = f" The biggest drain was {max(spent, key=spent.get).lower()} ({max(spent.values()):.0f})." if spent else ""
    return (note(f"Last season: {sum(v for v in last.values() if v > 0):.0f} in, {sum(spent.values()):.0f} out.{top}")
            + flow_rows(last) + note("Spent so far this season:") + flow_rows(now))


section("money", "works", "Money flow", "Where each season's funds go: fishing, upkeep, walls, reduction and the rest.", money_body)


# ---- R4-TI-13 pH explainer ----------------------------------------------------
# Real figures: "Between 1950 and 2026, the average pH of the ocean surface fell from approximately 8.15 to 8.05" and
# "a change of one in pH unit is equivalent to a tenfold change in hydrogen ion concentration"
# (Wikipedia, "Ocean acidification", read 2026-12-25). The game's acidity meter is its own scale; the pH shown for it is
# an illustration: 0 on the meter is 8.05 and each 10 points is 0.1 pH lower.
PH_TODAY, PH_EARLIER = 8.05, 8.15
PH_SOURCE = "https://en.wikipedia.org/wiki/Ocean_acidification"


def game_ph(acidity):
    return max(6.0, PH_TODAY - max(0.0, acidity) * 0.01)


def ph_line(ph):
    ph = max(6.0, min(8.3, ph))
    ratio = 10 ** (PH_EARLIER - ph)
    return f"pH {ph:.2f}: {ratio:.2f} times the hydrogen ions of the 1950 average ({PH_EARLIER})."


def ph_body(state):
    ph = game_ph(state.acidity)
    return (note(f"Your water, on the game's illustrative scale: {ph_line(ph)}")
            + '<label for="hb-ph-slider">Try a pH (lower is more acidic)</label>'
            + f'<input type="range" id="hb-ph-slider" min="6.15" max="8.15" step="0.05" value="8.15" data-live="ph:slide">'
            + f'<p id="hb-ph-readout" class="comparison-message" role="status">{ph_line(PH_EARLIER)}</p>'
            + note("Each whole step down the scale is ten times more hydrogen ions: 7.15 is 10 times, 6.15 is 100 times.")
            + note(f"Real figures: the ocean surface averaged about {PH_EARLIER} in 1950 and about {PH_TODAY} now "
                   f'(<a href="{PH_SOURCE}" target="_blank" rel="noopener">Wikipedia, Ocean acidification</a>, read 2026-12-25).'))


def ph_live(name, value):
    try:
        ph = float(value)
    except ValueError:
        ph = PH_EARLIER
    return "hb-ph-readout", ph_line(max(6.0, min(8.3, ph)))


section("ph", "works", "What acidity means: the pH scale", "A small pH change is a big deal, because the scale counts in tenfold steps.", ph_body, live=ph_live)


# ---- R4-TI-14 heritage stories --------------------------------------------------
def stories_body(state):
    out = []
    for site in heritage_sites(state.coastline):
        if has_keep("stories", site["id"]):
            out.append(f'<p class="comparison-message"><strong>{site["emoji"]} {site["name"]}</strong><br>'
                       + "<br>".join(HERITAGE_STORIES[site["id"]]) + "</p>")
        else:
            out.append(note(f"{site['emoji']} {site['name']}: protect it (Coastal programmes) to hear its story."))
    return "".join(out) + note(f"Stories kept across all coasts: {len(keep_ids('stories'))} of {len(HERITAGE_STORIES)}.")


section("stories", "shelves", "Heritage stories", "Each saved site has a short story. Invented, like the town.", stories_body)


# ---- R4-TI-2 managed retreat voices ------------------------------------------------
def retreat_body(state):
    row = state.next_retreat_row()
    if row is None or len(state.retreat_rows) >= 2:
        return note("There is no more retreat to make.")
    voices = "".join(f"<li>{v}</li>" for v in state.retreat_voices(row))
    return (note(f"Before you press the Managed retreat button (Coastal programmes), hear the three sides about row {row + 1}.")
            + f'<ul class="hb-flow">{voices}</ul>'
            + note("All three are right about something. There is no wrong choice, only a cost."))


section("retreat", "works", "Managed retreat: who says what", "Residents, farmers and the council each see the same move differently.", retreat_body)


# ---- R4-TI-3 town meeting ------------------------------------------------------
def meeting_body(state):
    if locked(state):
        return locked(state)
    if not state.meeting_open():
        return note(f"The next meeting is at the start of Season {(max(state.meeting_number(), 0) + 1) * MEETING_EVERY + 1}. Meetings never block the season.")
    cards = []
    for plan_id, (who, words, funds, acidity, walls) in MEETING_PLANS.items():
        effects = [f"{funds:+d} funds"] + ([f"{acidity:+g} acidity"] if acidity else []) + ([f"+{walls} adaptation"] if walls else [])
        cards.append(f'<p class="comparison-message"><strong>{who}</strong>: "{words}" ({", ".join(effects)})</p>'
                     + f'<div class="hb-row">{button("meeting", "pick", f"Back {who.lower()}", arg=plan_id, off=state.funds < -funds)}</div>')
    return note("The meeting is open. Three groups speak; choose one plan or the compromise.", "reef-warning") + "".join(cards)


def meeting_act(state, name, arg):
    if state.meeting_choose(arg):
        return f"The town went with {MEETING_PLANS[arg][0].lower()}."
    return "That plan cannot be chosen now."


section("meeting", "works", "Town meeting", "Every five seasons three groups argue for different plans, and you choose.", meeting_body, meeting_act)
