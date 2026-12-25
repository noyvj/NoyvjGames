"""R4-PO-4: robot caretakers."""
import json

import caretakers


class _Click:
    def __init__(self, act):
        self.target = self
        self.act = act

    def closest(self, _selector):
        return self

    def getAttribute(self, _name):
        return self.act


def _stock(state, era="relay"):
    state.era = era
    state.resources.update(materials=2000.0, tools=200.0, knowledge=2000.0)


def test_there_are_eight_models_spread_over_the_last_three_eras():
    assert len(caretakers.MODELS) == 8
    assert {era for _n, era, _d, _j, _c in caretakers.MODELS.values()} == {"digital", "space", "relay"}


def test_commission_name_and_collect_them_all(game_env):
    m = game_env.module
    game_env.elements["caretakers-toggle-button"].dispatch("click", None)
    assert "arrives in the Digital era" in game_env.elements["caretakers-body"].innerHTML
    m.on_caretakers_click(_Click("commission:courier"))
    assert caretakers.owned(m.campaign.ui) == {}
    _stock(m.state)
    game_env.elements["caretaker-name-input"].value = "  Dot   the <b>  "
    m.on_caretakers_click(_Click("commission:courier"))
    assert caretakers.owned(m.campaign.ui) == {"courier": "Dot the <b>"}
    assert m.state.resources["materials"] == 2000 - 80
    assert "Dot the &lt;b&gt;" in game_env.elements["caretakers-body"].innerHTML
    for model in caretakers.MODELS:
        m.on_caretakers_click(_Click(f"commission:{model}"))
    assert len(caretakers.owned(m.campaign.ui)) == 8
    game_env.elements["caretaker-name-input"].value = "Biscuit"
    m.on_caretakers_click(_Click("rename:courier"))
    assert caretakers.owned(m.campaign.ui)["courier"] == "Biscuit"
    assert "8 of 8" in game_env.elements["caretakers-body"].innerHTML


def test_a_helper_does_its_job_each_season_and_none_changes_nothing(game_env):
    m = game_env.module
    plain = json.dumps(m.get_state()["ui"], sort_keys=True)
    assert caretakers.KEY not in plain
    _stock(m.state, "digital")
    m.campaign.ui[caretakers.KEY] = {"courier": "Parcel"}
    before = m.state.resources["materials"]
    caretakers.after_season(m.campaign.ui, m.state, 100.0)
    assert m.state.resources["materials"] == before + 3
    m.state.era = "tribal"  # a Look Back: it rests
    caretakers.after_season(m.campaign.ui, m.state, 100.0)
    assert m.state.resources["materials"] == before + 3


def test_saved_entries_are_cleaned():
    ui = {caretakers.KEY: {"courier": 5, "nobody": "x", "tutor": "a" * 200}}
    held = caretakers.owned(ui)
    assert held["courier"] == "Parcel" and len(held["tutor"]) == caretakers.NAME_MAX and "nobody" not in held
    assert caretakers.owned({caretakers.KEY: []}) == {}
