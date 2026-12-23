"""GD-6 Rival neighbour towns: three computer-run settlements, each on one fixed plan, played on the REAL engine
(`SettlementState`) under the same sea scenario and coastline as the player's run.

A rival's standing is a pure function of (plan, scenario, coastline), so nothing here is random and nothing is saved:
the timeline is rebuilt when it is needed. Beating a rival (its season-10 population AND funds, with standard rules)
unlocks its opening as a starting preset; the unlock is kept in this browser."""

import json

import tide_runstate as runstate
from tide_bridge import _read_local_storage_item, _write_local_storage_item
from tide_coasts import tile_row_state
from tide_model_season import SettlementState
from tide_rules import COASTLINE_ROWS, FLOODED

RIVAL_FINAL_SEASON = 10
RIVAL_TIMELINE_SEASONS = 20
BEATEN_KEY = "tide-rivals-beaten"
_timelines = {}


def _industrialist(state):
    """Every coin into output, nothing for the sea."""
    while state.invest("output"):
        pass


def _wall_builder(state):
    """Each season: two seawall investments, one cleaner-water investment, one output."""
    for category in ("adaptation", "adaptation", "reduction", "output"):
        state.invest(category)


def _diversifier(state):
    """Opens tourism and aquaculture first, keeps a little output, then clean water and walls."""
    for kind in ("tourism", "aquaculture"):
        state.diversify(kind)
    if state.capacity["output"] < 3:
        state.invest("output")
    state.invest("reduction")
    state.invest("adaptation")


# (id, name, plan in a sentence, the plan's one-season move)
RIVALS = (
    ("industrialist", "Greedy Industrialist", "Puts every coin into output and never looks at the sea.", _industrialist),
    ("wallbuilder", "Cautious Wall-builder", "Builds seawalls first, then cleaner water, with a little output.", _wall_builder),
    ("diversifier", "Diversifier", "Opens tourism and aquaculture first, then a little of everything.", _diversifier),
)
RIVAL_IDS = tuple(entry[0] for entry in RIVALS)


def rival_entry(rival_id):
    return next(entry for entry in RIVALS if entry[0] == rival_id)


def rival_timeline(rival_id, scenario, coastline):
    """The rival's standing after 0, 1, 2 ... RIVAL_TIMELINE_SEASONS resolved seasons: a list of dicts with funds,
    population, rows_dry, fish_yield and the flooded row flags. Built once per (plan, scenario, coastline)."""
    key = (rival_id, scenario, coastline)
    if key not in _timelines:
        policy = rival_entry(rival_id)[3]
        rival = SettlementState()
        rival.sea_scenario = scenario
        rival.set_coastline(coastline)
        standings = [_standing(rival)]
        for _ in range(RIVAL_TIMELINE_SEASONS):
            policy(rival)
            rival.advance_season()
            standings.append(_standing(rival))
        _timelines[key] = standings
    return _timelines[key]


def _standing(rival):
    return {
        "funds": round(rival.funds), "population": int(rival.population), "rows_dry": rival.rows_dry_count(),
        "fish_yield": round(rival.fish_yield_multiplier(), 3),
        "flooded": [tile_row_state(row, rival.sea_level, rival.coastline) == FLOODED for row in range(COASTLINE_ROWS)],
    }


def rival_standing(rival_id, seasons):
    """The rival after `seasons` resolved seasons on the player's scenario and coastline."""
    timeline = rival_timeline(rival_id, runstate.state.sea_scenario, runstate.state.coastline)
    return timeline[max(0, min(seasons, RIVAL_TIMELINE_SEASONS))]


def rival_target(rival_id):
    return rival_standing(rival_id, RIVAL_FINAL_SEASON)


def rival_opening(state, rival_id):
    """The rival's first season of buying, applied to a fresh settlement: the 'starting preset' a beaten rival unlocks.
    It spends the same funds the player could spend by hand; nothing is free."""
    rival_entry(rival_id)[3](state)


def rivals_beaten():
    raw = _read_local_storage_item(BEATEN_KEY)
    try:
        data = json.loads(raw) if raw else []
    except (ValueError, TypeError):
        return []
    found = set(data) if isinstance(data, list) and all(isinstance(x, str) for x in data) else set()
    return [rival_id for rival_id in RIVAL_IDS if rival_id in found]


def player_final():
    """The player's season-10 ledger row ({funds, population, ...}) or None before season 10 has resolved."""
    return next((e for e in runstate.state.season_ledger if e["season"] == RIVAL_FINAL_SEASON), None)


def beats(rival_id, entry):
    target = rival_target(rival_id)
    return entry["population"] >= target["population"] and entry["funds"] >= target["funds"]


def check_rival_wins():
    """Marks every rival the player has beaten at season 10 (standard rules only). Returns the newly beaten ids."""
    entry = player_final()
    if entry is None or runstate.state.keeps_records_out():
        return []
    already = rivals_beaten()
    newly = [rival_id for rival_id in RIVAL_IDS if rival_id not in already and beats(rival_id, entry)]
    if newly:
        _write_local_storage_item(BEATEN_KEY, json.dumps([r for r in RIVAL_IDS if r in already or r in newly]))
        for rival_id in newly:
            runstate.state._log_ticker(f"You out-ran the {rival_entry(rival_id)[1]}: its opening is now a starting preset.")
    return newly


def rival_strip_html(standing):
    cells = "".join(
        f'<span class="rival-cell rival-cell--{"flooded" if flooded else "dry"}" '
        f'title="Row {row + 1}: {"flooded" if flooded else "dry"}"></span>'
        for row, flooded in enumerate(standing["flooded"])
    )
    return (f'<div class="rival-strip" role="img" aria-label="Rival coastline: {standing["rows_dry"]} of {COASTLINE_ROWS} rows dry">'
            f"{cells}</div>")


def rival_card_html(rival_id, confirm=""):
    state = runstate.state
    name, plan = rival_entry(rival_id)[1], rival_entry(rival_id)[2]
    seasons = max(0, state.season - 1)
    now = rival_standing(rival_id, seasons)
    target = rival_target(rival_id)
    mine = f"You: population {state.population}, funds {state.funds:.0f}."
    if rival_id in rivals_beaten():
        armed = confirm == rival_id
        label = "Click again to replace this run" if armed else "Start a new run with this opening"
        tail = (f'<p class="comparison-message">Beaten. Its opening is unlocked. <button id="rival-start-{rival_id}" '
                f'class="secondary" type="button" data-action="rival-start" data-arg="{rival_id}">{label}</button></p>')
        if armed:
            tail += '<p class="comparison-message" role="status">This replaces the run on screen: use Save first if you want to keep it.</p>'
    else:
        tail = (f'<p class="comparison-message">To beat it, reach season {RIVAL_FINAL_SEASON} with population at least '
                f'{target["population"]} and funds at least {target["funds"]} (standard rules).</p>')
    return (
        f'<div class="rival-card"><strong>{name}</strong> <span class="comparison-message">{plan}</span>'
        f"{rival_strip_html(now)}"
        f'<p class="comparison-message">After season {min(seasons, RIVAL_TIMELINE_SEASONS)}: population {now["population"]}, '
        f'funds {now["funds"]}, {now["rows_dry"]} of {COASTLINE_ROWS} rows dry. {mine}</p>{tail}</div>'
    )


def rivals_board_html(confirm=""):
    return "".join(rival_card_html(rival_id, confirm) for rival_id in RIVAL_IDS)
