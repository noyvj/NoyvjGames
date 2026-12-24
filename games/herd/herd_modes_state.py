"""Save and load for the optional modes (daily perk, crate and shelf, challenge medals, disasters, commodity contracts,
snapshot score to beat, rival ranches, work split). Each key is written only when it is not the default, and every value is checked on load, so an
old save loads unchanged. Part of the split of the old single-file game.py: see "File map" in games/herd/CLAUDE.md.
"""

import re

import herd_runstate as runstate
from herd_util import _is_finite_number, _safe_int
from herd_modifiers import COMMODITIES, CONTRACT_ROUNDS, DAILY_BOONS
from herd_crate import clean_shelf
from herd_ladder import clean_medals
from herd_snapshot import clean_challenge_beat
from herd_rivals import clean_beaten
from herd_mix import clean_mix
from herd_paddocks import clean_plots

_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def modes_save_fields():
    farm = runstate.farm
    state = {}
    if runstate.daily_boon:
        state["daily_boon"] = list(runstate.daily_boon)
    if runstate.crate_shelf:
        state["crate_shelf"] = list(runstate.crate_shelf)
    if runstate.crates_opened:
        state["crates_opened"] = runstate.crates_opened
    if runstate.challenge_medals:
        state["challenge_medals"] = dict(runstate.challenge_medals)
    if farm.crate_taken:
        state["crate_taken"] = True
    if farm.disasters_enabled:
        state["disasters_enabled"] = True
    if farm.disaster_hits:
        state["disaster_hits"] = farm.disaster_hits
    if farm.disaster_blunts:
        state["disaster_blunts"] = farm.disaster_blunts
    if farm.commodities_enabled:
        state["commodities_enabled"] = True
    if farm.contracts:
        state["contracts"] = {kind: list(value) for kind, value in farm.contracts.items()}
    if farm.map_plots:
        state["map_plots"] = dict(farm.map_plots)
    if farm.rivals_enabled:
        state["rivals_enabled"] = True
    if farm.mix:
        state["farm_mix"] = list(farm.mix)
    if runstate.rivals_beaten:
        state["rivals_beaten"] = list(runstate.rivals_beaten)
    if farm.challenge_beat is not None:
        state["challenge_beat"] = list(farm.challenge_beat)
    return state


def _clean_boon(raw):
    if (
        isinstance(raw, (list, tuple)) and len(raw) == 2 and isinstance(raw[0], str) and _DAY.match(raw[0])
        and isinstance(raw[1], str) and raw[1] in DAILY_BOONS
    ):
        return [raw[0], raw[1]]
    return None


def _clean_contracts(raw):
    contracts = {}
    if isinstance(raw, dict):
        for kind, value in raw.items():
            if (
                kind in COMMODITIES and isinstance(value, (list, tuple)) and len(value) == 2
                and all(_is_finite_number(v) for v in value) and 0.5 <= value[0] <= 1.6 and 1 <= value[1] <= CONTRACT_ROUNDS
            ):
                contracts[kind] = [round(float(value[0]), 3), int(value[1])]
    return contracts


def modes_load(data):
    """Puts the mode fields back from a (checked) save onto the current farm and the run state."""
    farm = runstate.farm
    runstate.daily_boon = _clean_boon(data.get("daily_boon"))
    runstate.crate_shelf = clean_shelf(data.get("crate_shelf"))
    runstate.crates_opened = max(len(runstate.crate_shelf), _safe_int(data.get("crates_opened"), 0))
    # Medals are kept for good: a save can add medals but never take one away from this device.
    merged = dict(runstate.challenge_medals)
    for key, value in clean_medals(data.get("challenge_medals")).items():
        merged[key] = max(merged.get(key, 0), value)
    runstate.challenge_medals = merged
    farm.crate_taken = data.get("crate_taken") is True
    farm.disasters_enabled = data.get("disasters_enabled") is True
    farm.disaster_hits = max(0, _safe_int(data.get("disaster_hits"), 0))
    farm.disaster_blunts = max(0, _safe_int(data.get("disaster_blunts"), 0))
    farm.commodities_enabled = data.get("commodities_enabled") is True
    farm.contracts = _clean_contracts(data.get("contracts")) if farm.commodities_enabled else {}
    farm.map_plots = clean_plots(data.get("map_plots"))
    farm.challenge_beat = clean_challenge_beat(data.get("challenge_beat"))
    farm.rivals_enabled = data.get("rivals_enabled") is True
    farm.mix = clean_mix(data.get("farm_mix"))
    # Kept for good, like the medals: a save can add a beaten rival but never take one away.
    runstate.rivals_beaten = clean_beaten(runstate.rivals_beaten + clean_beaten(data.get("rivals_beaten")))
