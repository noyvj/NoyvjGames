"""Shared save widget integration (SAVE-BUTTON-INTEGRATION.md). Grid's
get_state()/load_state() are the per-game contract the shared
shared/save-widget.js drives — get_state() packages the GridState
instance's attributes (plus the info-page toggle) into one JSON-safe
dict, load_state() is its exact inverse and re-renders. Unlike SOL, Grid
has no non-JSON-native types (no sets) in its state, which the
json.dumps round trip below confirms directly.
"""

import json


EXPECTED_KEYS = {
    "round_number",
    "demand",
    "funds",
    "plant_counts",
    "cumulative_built",
    "emissions",
    "event_log",
    "last_event",
    "clean_fraction_log",
    "emissions_history",
    "avg_renewable_cost_history",
    "renewable_unlocked",
    "plant_age",
    "global_reference_emissions",
    "global_reference_emissions_history",
    "bau_emissions",
    "last_aging_event",
    "info_page_open",
    "maintenance_actions_count",
    "current_clean_streak",
    "best_clean_streak",
    "achievements_earned",
    "summary",
    "seen_retire_callout",
    "seen_maintain_callout",
    "renewable_50_reached",
    "lifetime_revenue",
    "lifetime_build_spend",
    "lifetime_maintenance_spend",
    "lifetime_disruption_spend",
    "steeper_demand_growth_enabled",
    "weather_variability_enabled",
    "scenario",
    # Round-3/4 fields (C7/C17/C19/C23 previously unsaved; C9/C27 new).
    "demand_response_level",
    "weather_log",
    "policy_lever_available",
    "active_policy",
    "last_policy_lever_round_offered",
    "maintenance_schedule",
    "stored_energy",
    "arbitrage_mode",
    "arbitrage_revenue_total",
    "emergency",
    "career",
    "funds_history",
    "demand_history",
    "aging_breakdown_count",
    "first_90_clean_round",
    "last_round_recap",
    # 2026-10-08 batch: seeded run, loadout, peek, Perfect Round, Ironman, nicknames, grants.
    "seed",
    "start_option",
    "immunity_available",
    "immunity_used",
    "peeked_round",
    "perfect_streak",
    "best_perfect_streak",
    "ironman",
    "plant_names",
    "name_serial",
    "last_eulogy",
    "grant_offer",
    "grant_effects",
    "last_grant_message",
}


def test_get_state_includes_every_expected_key(game_env):
    data = game_env.module.get_state()
    assert set(data.keys()) == EXPECTED_KEYS


def test_get_state_deep_copies_nested_containers(game_env):
    """A snapshot must not alias live mutable containers — building more
    plants (or advancing a round) after taking the snapshot must not
    silently change what was already "saved"."""
    game_env.build("coal")
    snapshot = game_env.module.get_state()

    game_env.build("gas")
    game_env.advance_round()

    assert snapshot["plant_counts"]["gas"] == 0
    assert game_env.state.plant_counts["gas"] == 1
    assert snapshot["event_log"] == []
    assert snapshot["round_number"] == 1
    assert game_env.state.round_number == 2


def test_load_state_deep_copies_the_input_dict(game_env):
    """The inverse aliasing risk: mutating the dict handed to load_state()
    afterwards must not reach back into live game state."""
    game_env.build("coal")
    data = game_env.module.get_state()

    game_env.module.load_state(data)
    data["plant_counts"]["coal"] = 999
    data["plant_age"]["coal"] = 999.0

    assert game_env.state.plant_counts["coal"] == 1
    assert game_env.state.plant_age["coal"] != 999.0


def test_full_round_trip_restores_every_tracked_field(game_env):
    state = game_env.state

    game_env.build("coal")
    game_env.build("solar")
    game_env.advance_round()
    game_env.advance_round()
    game_env.toggle_info_page()

    # Seed the harder-to-trigger event fields directly, so the round trip
    # exercises the full dict shape rather than only whatever the
    # probabilistic disruption/aging systems happened to fire.
    state.last_event = {"type": "damage", "severity": 0.7, "revenue_loss": 12.5, "damaged_plant": "coal"}
    state.event_log.append(dict(state.last_event))
    state.last_aging_event = {"type": "aging_breakdown", "plant": "coal", "repair_cost": 30.0}

    snapshot = game_env.module.get_state()

    # Diverge from the snapshot in every field before loading it back.
    game_env.build("wind")
    game_env.advance_round()
    game_env.toggle_info_page()
    state.last_event = None
    state.last_aging_event = None
    assert game_env.module.get_state() != snapshot

    result = game_env.module.load_state(snapshot)

    assert result is True
    restored = game_env.module.get_state()
    restored["career"].pop("book", None)  # the cross-run record book (grid_book.py) is never rolled back by a load
    snapshot["career"].pop("book", None)
    assert restored == snapshot
    assert state.round_number == snapshot["round_number"]
    assert state.demand == snapshot["demand"]
    assert state.funds == snapshot["funds"]
    assert state.plant_counts == snapshot["plant_counts"]
    assert state.cumulative_built == snapshot["cumulative_built"]
    assert state.emissions == snapshot["emissions"]
    assert state.event_log == snapshot["event_log"]
    assert state.last_event == snapshot["last_event"]
    assert state.clean_fraction_log == snapshot["clean_fraction_log"]
    assert state.emissions_history == snapshot["emissions_history"]
    assert state.avg_renewable_cost_history == snapshot["avg_renewable_cost_history"]
    assert state.renewable_unlocked == snapshot["renewable_unlocked"]
    assert state.plant_age == snapshot["plant_age"]
    assert state.global_reference_emissions == snapshot["global_reference_emissions"]
    assert state.global_reference_emissions_history == snapshot["global_reference_emissions_history"]
    assert state.bau_emissions == snapshot["bau_emissions"]
    assert state.last_aging_event == snapshot["last_aging_event"]
    assert game_env.module.info_page_open == snapshot["info_page_open"]


def test_load_state_preserves_plant_keys_missing_from_an_older_save(game_env):
    """load_state() must merge plant_counts/cumulative_built/plant_age
    key-by-key rather than replacing the live dict wholesale. A save
    written before a plant type existed (or a hand-edited/truncated
    payload) can be missing one of those keys entirely -- every consumer
    (render(), total_capacity(), plant_cost(), ...) does
    state.plant_counts[plant_type] unconditionally for every type in
    PLANT_TYPES, so dropping a key from the live dict crashes on the very
    next access, after the widget already reported a successful load."""
    game_env.build("hydro")
    snapshot = game_env.module.get_state()
    del snapshot["plant_counts"]["hydro"]
    del snapshot["cumulative_built"]["hydro"]
    del snapshot["plant_age"]["hydro"]

    game_env.build("hydro")  # diverge further before loading the older-shaped save

    result = game_env.module.load_state(snapshot)

    assert result is True
    assert "hydro" in game_env.state.plant_counts
    assert "hydro" in game_env.state.cumulative_built
    assert "hydro" in game_env.state.plant_age
    # Untouched types still round-trip normally.
    assert game_env.state.plant_counts["coal"] == snapshot["plant_counts"]["coal"]

    # Must not crash accessing the now-missing key.
    game_env.module.render()


def test_load_state_tolerates_an_older_save_missing_top_level_keys(game_env):
    """load_state() must merge/backfill at the top level too, not just
    within the per-plant-type dicts. _merge_plant_dict already protects
    against a *sub*-key being missing from plant_counts/cumulative_built/
    plant_age, but every field before this fix was pulled out of the
    saved dict with bare `data["key"]` indexing -- an older save written
    before a later milestone/pass added a field (global_reference_emissions
    and global_reference_emissions_history landed in Pass 2, last_aging_event
    in Pass 2, plant_age in Pass 2) would be missing that key entirely, and
    `data["plant_age"]` itself (not just a sub-key inside it) would raise a
    bare KeyError before _merge_plant_dict ever got a chance to run --
    crashing load_state() outright, after the save widget already reported
    a successful load."""
    game_env.build("coal")
    game_env.build("solar")
    game_env.advance_round()

    # Shape of a save written before Pass 2's fields existed at all --
    # only the Milestone 1/2 keys are present.
    old_format_save = {
        "round_number": 3,
        "demand": 120,
        "funds": 250.0,
        "plant_counts": {"coal": 2, "gas": 0, "nuclear": 0, "solar": 1, "wind": 0, "hydro": 0},
        "cumulative_built": {"coal": 2, "gas": 0, "nuclear": 0, "solar": 1, "wind": 0, "hydro": 0},
        "emissions": 42.0,
        "event_log": [],
        "last_event": None,
        "clean_fraction_log": [0.5, 0.6],
        "emissions_history": [10.0, 42.0],
        "avg_renewable_cost_history": [80.0, 80.0],
        "renewable_unlocked": True,
        # plant_age, global_reference_emissions,
        # global_reference_emissions_history, last_aging_event and
        # info_page_open are all absent, as an older save format would be.
    }

    result = game_env.module.load_state(old_format_save)

    assert result is True
    assert game_env.state.round_number == 3
    assert game_env.state.funds == 250.0
    assert game_env.state.plant_counts["coal"] == 2
    # Fields missing from the save fall back to whatever the live state
    # already had, rather than crashing.
    assert isinstance(game_env.state.plant_age, dict)
    assert set(game_env.state.plant_age.keys()) == set(game_env.module.PLANT_TYPES)
    assert isinstance(game_env.state.global_reference_emissions_history, list)

    # Must not crash accessing any of the backfilled fields.
    game_env.module.render()


def test_load_state_re_renders_the_ui(game_env):
    game_env.build("coal")
    game_env.build("coal")
    snapshot = game_env.module.get_state()

    game_env.build("gas")  # diverge

    game_env.module.load_state(snapshot)

    assert game_env.elements["funds-display"].innerText == f"Funds: {game_env.state.funds:.0f}"
    assert game_env.elements["coal-count"].innerText == "2"
    assert game_env.elements["gas-count"].innerText == "0"


def test_load_state_re_renders_the_info_page_visibility(game_env):
    game_env.toggle_info_page()  # open it
    snapshot = game_env.module.get_state()
    assert snapshot["info_page_open"] is True

    game_env.toggle_info_page()  # close it, diverging from the snapshot
    assert game_env.elements["info-page-panel"].hidden is True

    game_env.module.load_state(snapshot)
    assert game_env.module.info_page_open is True
    assert game_env.elements["info-page-panel"].hidden is False


def test_get_state_round_trips_cleanly_through_json(game_env):
    """Confirms every value in the dict is genuinely JSON-native (Grid
    tracks no sets or other non-JSON types, unlike SOL's unlocked_bodies)
    — json.dumps would raise on anything that wasn't."""
    game_env.build("coal")
    game_env.build("wind")
    game_env.advance_round()
    game_env.toggle_info_page()

    data = game_env.module.get_state()
    raw = json.dumps(data)
    restored = json.loads(raw)

    assert restored == data

    game_env.build("hydro")  # diverge
    result = game_env.module.load_state(restored)

    assert result is True
    assert game_env.state.plant_counts == data["plant_counts"]
    assert game_env.state.round_number == data["round_number"]
