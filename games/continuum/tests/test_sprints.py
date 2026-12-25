"""R4-PO-5: era sprints and the grid of medals."""
import json

import sim
import sprints
import sustainability
import watch


class _Click:
    def __init__(self, act):
        self.target = self
        self.act = act

    def closest(self, _selector):
        return self

    def getAttribute(self, _name):
        return self.act


def _play(era, bot=True):
    campaign = sprints.start_campaign(era)
    state, tree, run = campaign.state, campaign.tree, sprints.new_run(era)
    for _ in range(sprints.SEASONS):
        if bot:
            watch.tend(state, tree, tree.effects(), campaign.ui)
        state.advance_season(tree.effects())
        sprints.after_season(run, sustainability.score(state, tree.effects()), state.population)
    return run


def test_every_era_has_a_fixed_start_that_the_caretaker_can_take_to_gold():
    for era in sim.ERA_ORDER:
        first, again = sprints.start_campaign(era), sprints.start_campaign(era)
        assert first.state.resources == again.state.resources and first.state.population == sprints.START_PEOPLE
        earlier = sim.ERA_ORDER[:sim.era_index(era)]
        assert all(first.tree.nodes[n].era in earlier for n in first.tree.researched), era
        run = _play(era)
        assert run["done"] and run["medal"] == "gold", (era, sprints.average(run))


def test_doing_nothing_earns_no_medal():
    for era in sim.ERA_ORDER:
        assert _play(era, bot=False)["medal"] is None, era


def test_a_sprint_leaves_the_real_city_alone_and_files_its_medal_there(game_env):
    m = game_env.module
    before = json.dumps(m.get_state(), sort_keys=True)
    game_env.elements["sprints-toggle-button"].dispatch("click", None)
    assert game_env.elements["sprints-grid"].innerHTML.count("sprint-tile") == len(sim.ERA_ORDER)
    m.on_sprints_click(_Click("sprint:classical"))
    assert m.sprint_era == "classical" and m.state.era == "classical" and m.sim_speed == 0
    assert not m.sandbox_is_active()  # it is not the practice sandbox
    assert json.dumps(m.get_state(), sort_keys=True) == before
    materials = m.state.resources["materials"]
    m.on_advance_era()
    assert m.state.era == "classical"
    for _ in range(sprints.SEASONS):
        watch.tend(m.state, m.tree, m.current_effects(), m.campaign.ui)
        m.on_advance_season()
    assert m.sprint_run["done"] and m.sprint_run["medal"] == "gold"
    assert m.state.resources["materials"] < 400 and materials < 400  # no free stocks
    assert "Gold medal" in game_env.elements["sprint-banner-text"].innerText
    assert m.get_state()["ui"][sprints.KEY] == {"classical": "gold"}
    game_env.elements["sprint-leave-button"].dispatch("click", None)
    assert m.sprint_era is None and m.state.era == "tribal"
    assert sprints.medals(m.campaign.ui) == {"classical": "gold"}
    assert game_env.elements["sprint-banner"].hidden
    saved = m.get_state()
    m.load_state(saved)
    assert sprints.medals(m.campaign.ui) == {"classical": "gold"}


def test_medals_only_get_better_and_bad_entries_are_ignored():
    ui = {sprints.KEY: {"tribal": "silver", "nowhere": "gold", "agrarian": "tin"}}
    assert sprints.medals(ui) == {"tribal": "silver"}
    assert not sprints.keep_best(ui, "tribal", "bronze")
    assert sprints.keep_best(ui, "tribal", "gold")
    assert sprints.medals({sprints.KEY: "x"}) == {}
