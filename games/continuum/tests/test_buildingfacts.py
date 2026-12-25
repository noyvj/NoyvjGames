"""R4-COPC-2/3 and R4-COMO-1: the facts behind the building card, menu and tap sheet (buildingfacts.py)."""

import json

import pytest

import buildingfacts
import hamlet
import sim


def card(env, station_id):
    return json.loads(env.module.inspect_building(station_id))


def test_every_station_has_research_effects_listed_for_it():
    assert set(buildingfacts.EFFECTS_BY_STATION) == set(hamlet.STATIONS_BY_ID)


def test_card_of_an_unreached_or_unknown_building_is_null(game_env):
    assert card(game_env, "relay") is None
    assert card(game_env, "nonsense") is None


def test_a_workplace_card_names_its_workers_output_and_next_upgrade(game_env):
    working = game_env.state.allocation["foragers"]
    data = card(game_env, "foragers")
    assert f"{working} foragers working" in data["facts"]
    assert any("food gathered per season" in line for line in data["output"])
    assert data["next_title"] == "Add one worker"
    assert any("food gathered per season" in line for line in data["next"])


def test_a_structure_card_shows_the_real_capacity_it_adds(game_env):
    data = card(game_env, "shelter")
    built = game_env.state.buildings["shelter"]
    assert f"{built} built" in data["facts"]
    assert any("shelter places" in line for line in data["output"])
    assert data["next_title"].startswith("Build one more (")
    assert f"+{sim.SHELTER_CAPACITY:g} shelter places" in data["next"]


def test_reading_a_card_changes_nothing(game_env):
    before = json.dumps(game_env.module.get_state(), sort_keys=True)
    for station_id in [s["id"] for s in hamlet.stations_for_era(game_env.state.era)]:
        card(game_env, station_id)
    assert json.dumps(game_env.module.get_state(), sort_keys=True) == before


def test_actions_use_the_game_rules_and_say_what_happened(game_env):
    game_env.state.resources["materials"] = 100
    built = game_env.state.buildings["granary"]
    assert game_env.module.inspect_action("granary", "build").startswith("Built")
    assert game_env.state.buildings["granary"] == built + 1
    working = game_env.state.allocation["foragers"]
    game_env.module.inspect_action("foragers", "unassign")
    assert game_env.state.allocation["foragers"] == working - 1
    assert game_env.module.inspect_action("foragers", "assign") == f"Foragers: {working} working."
    assert game_env.state.allocation["foragers"] == working
    assert game_env.module.inspect_action("granary", "assign") == "That is not something this building can do."
    assert game_env.module.inspect_action("relay", "build") == "That building is not available."


def test_actions_are_refused_while_watch_mode_runs(game_env):
    game_env.module.watch_start()
    assert game_env.module.inspect_action("foragers", "assign") == game_env.module.WATCHING
    game_env.module.watch_stop()


def test_research_rows_say_known_available_or_locked_and_study_goes_through_the_tree(game_env):
    rows = json.loads(game_env.module.inspect_research("foragers"))
    assert rows and {r["status"] for r in rows} <= {"known", "available", "locked"}
    target = next(r for r in rows if r["status"] == "available")
    assert "Not enough knowledge" in game_env.module.inspect_study(target["id"])
    game_env.state.resources["knowledge"] = 500
    assert game_env.module.inspect_study(target["id"]) == f"Studied {target['name']}."
    assert game_env.module.inspect_study(target["id"]).endswith("already known.")


def test_station_list_matches_the_hamlet_order(game_env):
    rows = json.loads(game_env.module.inspect_station_list())
    assert [r["id"] for r in rows] == [s["id"] for s in hamlet.stations_for_era(game_env.state.era)]


@pytest.mark.parametrize("era", sim.ERA_ORDER)
def test_every_card_of_every_era_can_be_built(game_env, era):
    game_env.state.era = era
    for station in hamlet.stations_for_era(era):
        data = card(game_env, station["id"])
        assert data["name"] and isinstance(data["output"], list)


def test_palette_index_lists_every_kind_and_the_node_lookup(game_env):
    items = json.loads(game_env.module.palette_index())
    kinds = {i["kind"] for i in items}
    assert {"Building", "Research", "Era"} <= kinds
    assert [i["id"] for i in items if i["kind"] == "Era"] == list(sim.ERA_ORDER)
    node_id = next(i["id"] for i in items if i["kind"] == "Research")
    assert json.loads(game_env.module.inspect_node(node_id))[0]["id"] == node_id
    assert game_env.module.inspect_node("nope") == "[]"


def test_a_local_slot_round_trips_and_refuses_rubbish(game_env):
    slot = json.loads(game_env.module.slot_json())
    assert (slot["era_label"], slot["season"]) == ("Tribal", game_env.state.season)
    game_env.advance_season(1)
    assert game_env.module.slot_load(json.dumps(slot["data"])) == ""
    assert game_env.module.runstate.state.season == slot["season"]
    assert game_env.module.slot_load("{") != ""
    assert game_env.module.slot_load(json.dumps({"game": "other"})) != ""


def test_data_tables_list_every_building_and_research_node(game_env):
    buildings, research_table, people = json.loads(game_env.module.data_tables())
    assert len(buildings["rows"]) == len(hamlet.STATIONS) - 1
    assert len(research_table["rows"]) == len(game_env.module.runstate.tree.nodes)
    for table in (buildings, research_table, people):
        assert all(len(row) == len(table["columns"]) for row in table["rows"])
    game_env.module.runstate.state.season = 3
    game_env.module.on_toggle_citizens()
    assert json.loads(game_env.module.data_tables())[2]["rows"]


def test_era_cards_mark_openable_current_and_later_eras(game_env):
    cards = json.loads(game_env.module.era_cards())
    assert [c["era"] for c in cards] == list(sim.ERA_ORDER)
    assert cards[0]["status"] == "now" and cards[1]["status"] == "later"


def test_advance_one_season_steps_once_and_refuses_while_looking_back(game_env):
    season = game_env.module.runstate.state.season
    assert game_env.module.advance_one_season() == f"Season {season + 1} begins."
    game_env.module.runstate.campaign.advance_to_era("agrarian")
    game_env.module.runstate.campaign.enter_revisit("tribal")
    assert "looking back" in game_env.module.advance_one_season()


def test_the_suggestion_is_one_real_action(game_env):
    state = game_env.module.runstate.state
    first = json.loads(game_env.module.inspect_suggestion())
    assert first["action"] == "assign" and first["id"] in ("foragers", "gatherers")
    while state.idle_workers():
        game_env.module.inspect_action(first["id"], "assign")
    state.resources.update(food=10, materials=0, knowledge=0)
    assert json.loads(game_env.module.inspect_suggestion())["action"] == ""
