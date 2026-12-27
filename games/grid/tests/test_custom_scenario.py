"""C-9 custom scenario builder: a draft edited by sliders, applied only before the first build, saved by name in this
browser, shared as a checked code, saved with the run, and it only changes where a run begins."""
import copy
import json
import sys
from pathlib import Path

from .pagefiles import page_text
from .test_career import _install_storage

SPEC = {"funds": 600, "demand": 140, "growth": 15, "weather": 1, "coal": 2, "gas": 1, "solar": 0, "wind": 3}


def test_the_code_round_trips_and_has_a_fixed_shape(game_env):
    m = game_env.module
    code = m.custom_code(SPEC)
    assert code.startswith("GRIDSC1.600.140.15.1.2.1.0.3.") and len(code.split(".")[-1]) == 2
    spec, reason = m.parse_custom_code(" " + code.lower() + "\n")
    assert spec == SPEC and reason == ""
    default = m.custom_code(m.CUSTOM_DEFAULT)
    assert default.startswith("GRIDSC1.500.100.10.0.0.0.0.0.")


def test_bad_codes_are_refused_with_a_plain_reason(game_env):
    m = game_env.module
    good = m.custom_code(SPEC)
    for text, word in (
        ("", "Paste a scenario code"), ("x" * 200, "too long"), ("hello", "does not look like"),
        (good[:-2] + ("AA" if not good.endswith("AA") else "BB"), "typing mistake"),
        (None, "Paste a scenario code"), ("GRIDSC1.600.140.15.1.2.1.0.3", "does not look like"),
    ):
        spec, reason = m.parse_custom_code(text)
        assert spec is None and word in reason, (text, reason)
    out_of_range = {**SPEC, "funds": 5000}
    numbers = [out_of_range[k] for k in m.CUSTOM_FIELDS]
    forged = "GRIDSC1." + ".".join(str(n) for n in numbers) + "." + m._check_letters(numbers)
    assert m.parse_custom_code(forged)[0] is None


def test_spec_validation_rejects_wrong_steps_types_and_missing_keys(game_env):
    clean = game_env.module.clean_custom_spec
    assert clean(SPEC) == SPEC
    assert clean({**SPEC, "funds": 625}) is None  # not a multiple of the 50 step
    assert clean({**SPEC, "coal": 9}) is None and clean({**SPEC, "coal": True}) is None and clean({**SPEC, "coal": 1.5}) is None
    assert clean({k: v for k, v in SPEC.items() if k != "wind"}) is None and clean("x") is None


def test_applying_a_custom_start_sets_the_start_and_the_growth(game_env):
    s = game_env.state
    assert s.apply_custom_scenario(SPEC) is True
    assert (s.funds, s.demand, s.plant_counts["coal"], s.plant_counts["wind"], s.weather_variability_enabled) == (600, 140, 2, 3, True)
    assert s.base_demand_growth == 15 and s.demand_growth_this_round() == 15
    s.advance_round(rng=lambda: 1.0, age_rng=lambda: 1.0, weather_rng=lambda: 0.5)
    assert s.demand == 155
    assert game_env.module.GridState.base_demand_growth == 10  # the class (normal) value is untouched


def test_it_cannot_be_applied_after_the_first_build_or_in_a_campaign_level(game_env):
    s = game_env.state
    s.build_plant("coal")
    assert s.apply_custom_scenario(SPEC) is False and s.custom_scenario is None
    t = game_env.module.GridState()
    t.start_campaign_level("island")
    assert t.apply_custom_scenario(SPEC) is False
    u = game_env.module.GridState()
    assert u.apply_custom_scenario({**SPEC, "funds": 12}) is False


def test_clearing_returns_to_the_standard_start(game_env):
    s = game_env.state
    s.apply_custom_scenario(SPEC)
    assert s.clear_custom_scenario() is True
    assert (s.custom_scenario, s.funds, s.demand, s.base_demand_growth, s.weather_variability_enabled) == (None, 500, 100, 10, False)
    assert s.plant_counts["coal"] == 0


def test_a_custom_run_saves_and_loads_with_its_growth(game_env):
    m = game_env.module
    assert "custom_scenario" not in m.get_state()
    s = game_env.state
    s.apply_custom_scenario(SPEC)
    data = m.get_state()
    assert data["custom_scenario"] == SPEC
    m.runstate.state = m.GridState()
    for _ in range(2):
        m.load_state(copy.deepcopy(data))
        assert m.state.custom_scenario == SPEC and m.state.base_demand_growth == 15
    bad = copy.deepcopy(data)
    bad["custom_scenario"] = {**SPEC, "growth": 99}
    m.load_state(bad)
    assert m.state.custom_scenario is None and m.state.base_demand_growth == 10
    m.load_state(m.get_state())
    assert m.state.custom_scenario is None


def test_saved_scenarios_live_in_this_browser_and_are_cleaned_on_read(game_env):
    m = game_env.module
    storage = _install_storage()
    assert m.load_library() == []
    m.runstate.custom_draft = dict(SPEC)
    assert m.save_draft_as("Windy") == "Saved as Windy."
    assert m.save_draft_as("   ") == "Give it a name first."
    assert [e["name"] for e in m.load_library()] == ["Windy"]
    m.runstate.custom_draft = {**SPEC, "coal": 0}
    m.save_draft_as("Windy")  # the same name replaces
    assert m.load_library() == [{"name": "Windy", "spec": {**SPEC, "coal": 0}}]
    assert m.delete_saved("Windy") == "Deleted Windy." and m.load_library() == []
    assert m.delete_saved("Windy") == "Pick a saved scenario to delete."
    storage.setItem(m.CUSTOM_STORAGE_KEY, json.dumps([{"name": "ok", "spec": SPEC}, {"name": "", "spec": SPEC}, {"name": "bad", "spec": {"funds": 1}}, "x", {"name": "ok", "spec": SPEC}]))
    assert m.load_library() == [{"name": "ok", "spec": SPEC}]
    storage.setItem(m.CUSTOM_STORAGE_KEY, "not json")
    assert m.load_library() == []


def test_the_library_holds_eight(game_env):
    m = game_env.module
    _install_storage()
    m.runstate.custom_draft = dict(SPEC)
    for i in range(8):
        assert m.save_draft_as(f"s{i}").startswith("Saved")
    assert "keep 8" in m.save_draft_as("one more")


def test_sliders_clamp_and_snap_to_their_steps(game_env):
    m = game_env.module
    m.runstate.custom_draft = None
    assert m.set_draft_value("funds", "620") and m.draft()["funds"] == 600
    assert m.set_draft_value("funds", "99999") and m.draft()["funds"] == 1000
    assert m.set_draft_value("coal", 3.7) and m.draft()["coal"] == 3
    assert m.set_draft_value("coal", "abc") is False and m.draft()["coal"] == 3
    assert m.set_draft_value("bogus", 1) is False


def test_the_panel_works_end_to_end(game_env):
    _install_storage()
    el = game_env.elements
    m = game_env.module
    m.render()
    assert el["custom-funds-out"].innerText == "Funds: 500" and el["custom-code"].value.startswith("RUN-GRID-")
    el["custom-funds"].value = "700"
    el["custom-funds"].dispatch("input", type("E", (), {"target": el["custom-funds"]})())
    el["custom-wind"].value = "3"
    el["custom-wind"].dispatch("input", type("E", (), {"target": el["custom-wind"]})())
    assert el["custom-funds-out"].innerText == "Funds: 700" and el["custom-wind-out"].innerText == "Wind plants: 3"
    el["custom-name"].value = "Mine"
    el["custom-save-button"].dispatch("click", None)
    assert "Saved as Mine." == el["custom-note"].innerText and "Mine" in el["custom-saved"].innerHTML
    code = el["custom-code"].value
    el["custom-apply-button"].dispatch("click", None)
    assert game_env.state.funds == 700 and game_env.state.plant_counts["wind"] == 3
    assert el["custom-summary"].innerText == "Custom scenario: in use" and el["custom-apply-button"].disabled is False
    game_env.build("coal")
    assert el["custom-apply-button"].disabled is True
    el["custom-code"].value = code
    el["custom-load-button"].dispatch("click", None)
    assert el["custom-note"].innerText == "Code read. Press Start to use it."
    el["custom-code"].value = "nonsense"
    el["custom-load-button"].dispatch("click", None)
    assert "does not look like" in el["custom-note"].innerText
    el["custom-weather"].dispatch("change", type("E", (), {"target": type("T", (), {"checked": True})()})())
    assert m.draft()["weather"] == 1
    el["custom-saved"].dispatch("change", type("E", (), {"target": type("T", (), {"value": "Mine"})()})())
    assert m.draft()["funds"] == 700 and "Loaded Mine" in el["custom-note"].innerText
    assert el["custom-saved"].value == "Mine" and el["custom-delete-button"].disabled is False
    el["custom-delete-button"].dispatch("click", None)
    assert el["custom-note"].innerText == "Deleted Mine."


def test_names_with_markup_are_escaped_in_the_list(game_env):
    _install_storage()
    m = game_env.module
    m.runstate.custom_draft = dict(SPEC)
    m.save_draft_as('<b>"x"</b>')
    m.render()
    html = game_env.elements["custom-saved"].innerHTML
    assert "<b>" not in html and "&lt;b&gt;" in html


def test_markup_and_pc_config():
    html = page_text("index.html")
    for id_ in ("custom-panel", "custom-summary", "custom-note", "custom-weather", "custom-apply-button", "custom-name", "custom-save-button", "custom-saved", "custom-delete-button", "custom-code", "custom-copy-button", "custom-load-button", "custom-funds", "custom-wind-out"):
        assert f'id="{id_}"' in html
    config = json.loads((Path(__file__).resolve().parents[1] / "pc-config.json").read_text(encoding="utf-8"))
    assert any(c["id"] == "pc-custom-panel" and "#custom-panel" in c["members"] for c in config["composites"])


# --- FY-25: the share code is the site's shared run code ------------------------------------------------

def test_the_share_code_is_a_run_code_and_round_trips_every_setting(game_env):
    m = game_env.module
    code = m.custom_share_code(SPEC)
    assert code.startswith("RUN-GRID-") and len(code) < 45
    assert m.read_share_code(" " + code.lower()) == (SPEC, "")
    for key in m.CUSTOM_FIELDS:
        low, high, _step = m.CUSTOM_LIMITS[key]
        for value in (low, high):
            spec = {**SPEC, key: value}
            assert m.read_share_code(m.custom_share_code(spec)) == (spec, "")


def test_old_scenario_codes_still_load(game_env):
    m = game_env.module
    assert m.read_share_code(m.custom_code(SPEC)) == (SPEC, "")
    spec, reason = m.read_share_code("")
    assert spec is None and "Paste a scenario code" in reason


def test_other_run_codes_and_damaged_ones_are_refused(game_env):
    m = game_env.module
    run_code = sys.modules["run_code"]
    good = m.custom_share_code(SPEC)
    for text, word in (
        (run_code.encode({"game": "tide", "mode": "scen", "score": 1}), "for TIDE"),
        (run_code.encode({"game": "grid", "mode": "hard", "score": 1}), "not a Grid scenario"),
        (run_code.encode({"game": "grid", "mode": "scen"}), "not a Grid scenario"),
        (run_code.encode({"game": "grid", "mode": "scen", "score": 10 ** 12}), "outside the allowed range"),
        (good[:-1] + ("0" if good[-1] != "0" else "1"), "typing mistake"),
    ):
        spec, reason = m.read_share_code(text)
        assert spec is None and word in reason, (text, reason)


def test_the_page_boot_writes_the_shared_run_code_module(game_env):
    # boot.js writes every shared helper in GRID_SHARED_PY under its own file name.
    assert '"../../shared/run_code.py"' in page_text("index.html")
    assert "GRID_PY_MODULES.concat(GRID_SHARED_PY)" in page_text("index.html")
    assert "pyodide.FS.writeFile(name, source" in page_text("index.html")
