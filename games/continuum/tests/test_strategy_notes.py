"""QI-55: every strategy note is checked by running the engine, so a rules change that makes one wrong fails here."""

import json
from pathlib import Path

import doctrines
import research
import save
import sim
import sustainability
import transition
import watch

GAME = Path(__file__).resolve().parents[1]
NOTES = json.loads((GAME / "strategy.json").read_text(encoding="utf-8"))["notes"]


def _town(era="tribal", **allocation):
    state = sim.CityState(era=era)
    for role in state.allocation:
        state.allocation[role] = allocation.get(role, 0)
    return state


def _effects(last_tier):
    tree = research.build_tree(sim.ERA_ORDER[-1])
    tree.restore([node_id for node_id, node in tree.nodes.items() if node.tier <= last_tier])
    return tree.effects()


def _fed_for(state, seasons):
    for season in range(1, seasons + 1):
        state.advance_season()
        if state.fed_fraction < 1.0:
            return season
    return None


def check_opening():
    start = sim.CityState()
    assert (start.allocation["foragers"], start.allocation["gatherers"]) == (3, 2)
    hungry = _fed_for(start, 30)
    assert hungry is not None and hungry <= 8
    keeper = _town(keepers=1)
    keeper.advance_season()
    assert keeper.resources["knowledge"] > 0 and keeper.last_extraction == 0


def check_stores():
    for people, born in ((15, True), (16, False)):
        state = _town()
        state.population = people
        state.buildings["shelter"] = 20
        state.resources["food"] = 1000.0
        state.advance_season()
        assert (state.growth_progress > 0) is born, people
    state = _town()
    state.population, state.land_health = 6, 0.3
    state.buildings["shelter"] = 20
    state.resources["food"] = 30.0
    state.advance_season()
    assert state.growth_progress == 0
    assert sim.BASE_FOOD_STORAGE == 30


def check_carrying():
    for last_tier, people in ((2, 18), (4, 33), (6, 39), (8, 66), (10, 86)):
        effects = _effects(last_tier)
        limit = sim.CityState().sustainable_yield(effects) / effects["extraction_efficiency"]
        assert int(limit / sim.FOOD_PER_PERSON) == people, last_tier


def check_protect():
    nodes = research.build_tree().nodes
    for name in ("Seasonal Rounds", "Irrigation Channels", "Crop Rotation"):
        effects = next(node for node in nodes.values() if node.name == name).effects
        assert effects.get("extraction_efficiency", 0) < 0 or effects.get("regen_mult", 0) > 0
    assert _effects(12)["extraction_efficiency"] == 0
    state = _town("digital", farmers=200)
    state.population = 200
    state.advance_season(_effects(12))
    assert state.land_health == 1.0


def check_borrow():
    needs = [rule["min_population"] for rule in transition.TRANSITION_REQUIREMENTS.values()]
    assert needs == [15, 25, 40, 60, 100, 150, 250]
    assert {rule["min_score_label"] for rule in transition.TRANSITION_REQUIREMENTS.values()} == {"Strained"}
    assert research.TIER_UNLOCK_REQUIREMENT == 2
    for era, rule in transition.TRANSITION_REQUIREMENTS.items():
        assert rule["min_tier"] == research.era_tiers(era)[-1]
    assert 39 < 40 and 86 < 100  # the carrying figures check_carrying() proves
    # Borrowing works: even with every discovery up to Industrial and the Highland doctrine the land feeds fewer
    # than 100 for good, yet the watch-mode caretaker, playing by the ordinary rules, gets past that wall.
    effects = _effects(10)
    effects["regen_mult"] += 0.04 * 4
    assert sim.CityState().sustainable_yield(effects) / effects["extraction_efficiency"] / sim.FOOD_PER_PERSON < 100
    campaign = save.Campaign()
    campaign.log.bootstrap(campaign.state, campaign.tree, campaign.tree.effects())
    for _season in range(350):
        watch.tend(campaign.state, campaign.tree, doctrines.apply_effects(campaign.tree.effects(), campaign.ui), campaign.ui)
        campaign.state.advance_season(doctrines.apply_effects(campaign.tree.effects(), campaign.ui))
        transition.attempt_transition(campaign)
    assert campaign.state.era == "digital"


def check_crafting():
    assert 0.7 <= sim.TOOLS_PER_CRAFTER * sim.MATERIALS_PER_TOOL <= 1.0
    state = _town(gatherers=1, crafters=4)
    state.resources["materials"] = 0.0
    state.advance_season()
    assert state.resources["materials"] == 0.0 and state.resources["tools"] > 0


def check_surplus():
    state = _town("agrarian")
    state.resources["food"] = 500.0
    state.advance_season()
    assert state.resources["surplus"] > 0
    calm = sustainability.equity(state)
    state.resources["surplus"] = 0.0
    bare = sustainability.equity(state)
    state.resources["surplus"] = 20.0 * state.population
    assert bare > calm
    assert abs((bare - sustainability.equity(state)) - 0.3) < 1e-9


def check_staffed():
    def harvest(administrators, canals):
        state = _town("classical", farmers=2, administrators=administrators)
        state.buildings["canals"] = canals
        state.resources["food"] = 0.0
        state.advance_season()
        return state.last_extraction

    assert harvest(0, 1) == harvest(0, 0) < harvest(2, 1)
    assert harvest(2, 1) == harvest(4, 1)
    ring = _town("space")
    roofs = ring.housing_capacity()
    ring.buildings["habitat_rings"] = 1
    assert ring.habitat_capacity() == 0 and ring.housing_capacity() == roofs
    ring.allocation["architects"] = 3
    full = ring.habitat_capacity()
    ring.allocation["architects"] = 6
    assert full > 0 and ring.habitat_capacity() == full


CHECKS = {name[len("check_"):]: function for name, function in globals().items() if name.startswith("check_")}


def test_every_note_has_a_check_and_every_check_a_note():
    assert [note["id"] for note in NOTES] == list(CHECKS)
    assert all(note["title"] and note["text"] for note in NOTES)


def test_each_claim_holds_in_the_engine():
    for note in NOTES:
        CHECKS[note["id"]]()
