"""LA-13 / R4-CA-4: the Boreal Forest and the Tropical Rainforest (engine, saves, sourced numbers, page)."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def test_the_boreal_grows_slower_and_the_tropics_faster(game_env):
    m = game_env.module
    main, boreal, tropical = m.Plot(0), m.Plot(0, region="boreal"), m.Plot(0, region="tropical")
    for plot in (main, boreal, tropical):
        plot.accrue_tick()
    assert main.value > 0
    assert abs(boreal.value - main.value * 0.6) < 1e-9
    assert abs(tropical.value - main.value * 1.5) < 1e-9


def test_the_wildlife_lists_match_the_data_file(game_env):
    m = game_env.module
    species = json.loads((DATA / "wildlife_status.json").read_text(encoding="utf-8"))["species"]
    for key in m.BIOME_KEYS:
        want = tuple((s["common_name"], s["iucn"]["code"]) for s in species if s["group"] == key)
        assert m.BIOMES[key]["wildlife"] == want
        assert all(code in m.IUCN_WORDS for _name, code in want)


def test_the_cause_lines_match_the_data_file(game_env):
    m = game_env.module
    countries = json.loads((DATA / "region_losses.json").read_text(encoding="utf-8"))["countries"]
    groups = (("boreal", ("Canada", "Russia")), ("tropical", ("Brazil", "Indonesia", "Democratic Republic of Congo")))
    for key, names in groups:
        cause = m.BIOMES[key]["cause"]
        assert "Global Forest Watch" in cause and "Our World in Data" in cause
        for name in names:
            totals = countries[name]["ten_year_total_ha"]
            driver = countries[name]["largest_driver"]
            share = round(100 * totals[driver] / sum(v or 0 for v in totals.values()))
            assert f"{share}%" in cause and name in cause and driver.lower() in cause.lower()
            assert countries[name]["ten_year_window"] == ["2015", "2024"]


def _open(game_env, key):
    m = game_env.module
    m.plots[0].value = m.BIOMES[key]["unlock"]
    game_env.tick(1)
    assert m.biome_state[key]["unlocked"] is True


def test_both_regions_start_locked_and_open_for_good_at_their_threshold(game_env):
    m = game_env.module
    assert [m.biome_state[k]["unlocked"] for k in m.BIOME_KEYS] == [False, False]
    assert m.WETLAND_UNLOCK_STANDING_VALUE_THRESHOLD < m.BIOMES["boreal"]["unlock"] < m.BIOMES["tropical"]["unlock"]
    _open(game_env, "boreal")
    assert m.biome_state["tropical"]["unlocked"] is False
    m.plots[0].value = 0.0
    game_env.tick(1)
    assert m.biome_state["boreal"]["unlocked"] is True


def test_the_opening_map_shows_each_cause_of_loss(game_env):
    m = game_env.module
    _open(game_env, "tropical")
    boreal, tropical = m.biome_state["boreal"]["plots"], m.biome_state["tropical"]["plots"]
    assert [i for i, p in enumerate(boreal) if p.state == m.REPLANTING] == [1, 2, 5, 6]
    assert boreal[1].replant_ticks_remaining == m.BIOMES["boreal"]["regrowth_ticks"] - 1
    assert [i for i, p in enumerate(tropical) if p.state == m.BARE] == [0, 4, 8]
    assert [i for i, p in enumerate(tropical) if p.state == m.REPLANTING] == [11]
    assert all(p.clear_count == 0 for p in boreal + tropical)


def test_burned_and_fallow_plots_grow_back_by_themselves_but_farmland_waits(game_env):
    m = game_env.module
    _open(game_env, "tropical")
    game_env.tick(m.BIOMES["boreal"]["regrowth_ticks"])
    assert all(m.biome_state["boreal"]["plots"][i].state == m.RECOVERED for i in (1, 2, 5, 6))
    assert m.biome_state["tropical"]["plots"][11].state == m.RECOVERED
    assert all(m.biome_state["tropical"]["plots"][i].state == m.BARE for i in (0, 4, 8))


def test_the_no_highland_challenge_keeps_them_sealed(game_env):
    m = game_env.module
    m.current_challenge = m.CHALLENGE_NO_HIGHLAND
    m.plots[0].value = m.BIOMES["tropical"]["unlock"]
    game_env.tick(1)
    assert not any(m.biome_state[k]["unlocked"] for k in m.BIOME_KEYS)


def test_reset_session_closes_the_regions_again(game_env):
    m = game_env.module
    _open(game_env, "boreal")
    game_env.reset_session()
    assert m.biome_state["boreal"]["unlocked"] is False
    assert m.biome_state["boreal"]["plots"][1].state == m.PRESERVED


def test_wildlife_comes_with_old_stands_and_stays_seen(game_env):
    m = game_env.module
    assert [m.biome_wildlife_need("boreal", n) for n in range(1, 7)] == [2, 4, 6, 8, 10, 12]
    assert [m.biome_wildlife_need("tropical", n) for n in range(1, 9)] == [2, 3, 5, 6, 8, 9, 11, 12]
    _open(game_env, "boreal")
    plots = m.biome_state["boreal"]["plots"]
    for plot in plots[:2]:
        plot.state, plot.ticks_intact = m.PRESERVED, 90
    assert m.note_biome_wildlife("boreal") == ["Canada lynx"]
    for plot in plots:
        plot.state, plot.ticks_intact = m.PRESERVED, 90
    m.note_biome_wildlife("boreal")
    assert len(m.biome_state["boreal"]["wildlife"]) == 6
    for plot in plots:
        plot.clear()
    assert m.note_biome_wildlife("boreal") == []
    assert len(m.biome_state["boreal"]["wildlife"]) == 6


def test_clear_and_replant_work_like_the_other_regions(game_env):
    m = game_env.module
    m.biome_select("boreal", 0)
    assert m.biome_clear("boreal") is None and m.biome_replant("boreal") is False
    _open(game_env, "boreal")
    plot = m.biome_state["boreal"]["plots"][0]
    plot.value = 50.0
    m.biome_select("boreal", 0)
    assert m.biome_clear("boreal") == 50.0
    assert m.biome_state["boreal"]["income"] == 50.0 and plot.state == m.BARE and plot.clear_count == 1
    assert m.biome_replant("boreal") is True and plot.state == m.REPLANTING
    m.biome_select("boreal", 12)
    assert m.biome_state["boreal"]["selected"] is None


def test_every_species_is_reachable_by_patience_alone(game_env):
    m = game_env.module
    _open(game_env, "tropical")
    for index in (0, 4, 8):
        m.biome_select("tropical", index)
        assert m.biome_replant("tropical") is True
    game_env.tick(80)
    assert len(m.biome_state["tropical"]["wildlife"]) == 8
    game_env.tick(50)
    assert len(m.biome_state["boreal"]["wildlife"]) == 6


def test_the_texts_name_status_and_what_comes_next(game_env):
    m = game_env.module
    _open(game_env, "boreal")
    assert m.biome_wildlife_text("boreal").startswith("Wildlife seen: none yet. The next one comes with 2 stands of 90+")
    m.biome_state["boreal"]["wildlife"].add("Reindeer or caribou")
    assert "Reindeer or caribou (Vulnerable)" in m.biome_wildlife_text("boreal")
    assert m.biome_coordinate_label(5) == "B2"
    assert "growing back" in m.biome_tooltip_text("boreal", m.biome_state["boreal"]["plots"][1])


def test_saves_carry_only_open_regions_and_old_saves_load_unchanged(game_env):
    m = game_env.module
    assert "boreal_region" not in m.get_state() and "tropical_region" not in m.get_state()
    _open(game_env, "boreal")
    m.biome_select("boreal", 3)
    m.biome_state["boreal"]["plots"][0].value = 12.5
    m.biome_state["boreal"]["wildlife"].add("Moose")
    state = m.get_state()
    assert "boreal_region" in state and "tropical_region" not in state
    assert state["boreal_region"]["wildlife"] == ["Moose"]
    m.reset_session()
    assert m.biome_state["boreal"]["unlocked"] is False
    m.load_state(state)
    boreal = m.biome_state["boreal"]
    assert boreal["unlocked"] is True and boreal["selected"] == 3 and boreal["wildlife"] == {"Moose"}
    assert boreal["plots"][0].value == 12.5 and boreal["plots"][1].state == m.REPLANTING
    state.pop("boreal_region")
    m.load_state(state)
    assert m.biome_state["boreal"]["unlocked"] is False and m.biome_state["boreal"]["plots"][1].state == m.PRESERVED


def test_a_damaged_region_key_is_cleaned_on_load(game_env):
    m = game_env.module
    state = m.get_state()
    state["boreal_region"] = {"plots": "x", "selected": 99, "income": "lots", "wildlife": ["Canada lynx", "Dodo", 3]}
    state["tropical_region"] = []
    m.load_state(state)
    boreal = m.biome_state["boreal"]
    assert boreal["unlocked"] is True and boreal["selected"] is None and boreal["income"] == 0.0
    assert boreal["wildlife"] == {"Canada lynx"} and boreal["plots"][1].state == m.REPLANTING
    assert m.biome_state["tropical"]["unlocked"] is False


def test_the_regions_draw_into_their_container(game_env):
    m = game_env.module
    els = game_env.elements
    m.render()
    assert els["boreal-section"].hidden is True and els["boreal-lock-banner"].hidden is True
    m.wetland_unlocked = True
    m.render()
    assert els["boreal-lock-banner"].hidden is False and "10000" in els["boreal-lock-banner"].innerText
    assert els["tropical-lock-banner"].hidden is True
    _open(game_env, "boreal")
    assert els["boreal-section"].hidden is False and els["boreal-lock-banner"].hidden is True
    assert els["tropical-lock-banner"].hidden is False
    assert els["boreal-cause"].innerText == m.BIOMES["boreal"]["cause"]
    assert els["boreal-wildlife"].innerText.startswith("Wildlife seen: none yet.")
    assert len(els["boreal-plot-grid"].children) == 12
    assert "growing back" in els["boreal-plot-1"].getAttribute("aria-label")


def test_tiles_and_buttons_clear_and_replant(game_env):
    m = game_env.module
    els = game_env.elements
    _open(game_env, "boreal")
    m.biome_state["boreal"]["plots"][0].value = 40.0
    els["boreal-plot-0"].dispatch("click", None)
    assert m.biome_state["boreal"]["selected"] == 0
    assert els["boreal-clear-button"].disabled is False and els["boreal-replant-button"].disabled is True
    els["boreal-clear-button"].dispatch("click", None)
    assert m.biome_state["boreal"]["plots"][0].state == m.BARE
    assert els["boreal-stats"].innerText.startswith("Harvested income: 40")
    els["boreal-replant-button"].dispatch("click", None)
    assert m.biome_state["boreal"]["plots"][0].state == m.REPLANTING
    assert els["boreal-section"].hidden is False
