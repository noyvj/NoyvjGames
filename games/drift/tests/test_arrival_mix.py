"""R4-DR-1: who is arriving each round (always shown) and the optional settling bonus."""


def test_every_mix_adds_to_a_hundred_and_no_capacity_leads_every_round(game_env):
    m = game_env.module
    leaders = set()
    for round_number in range(1, len(m.MIX_CYCLE) + 1):
        mix = m.arrival_mix(round_number)
        assert sum(share for *_rest, share in mix) == 100
        need = {}
        for _key, _label, capacity, _words, share in mix:
            need[capacity] = need.get(capacity, 0) + share
        leaders.add(max(need, key=need.get))
    assert leaders == {"housing", "services", "infrastructure"}


def test_the_bar_is_always_shown_and_changes_nothing_while_the_rule_is_off(game_env):
    m, region = game_env.module, game_env.region
    m.render()
    html = m.document.getElementById("mix-box").innerHTML
    assert "Families 45%" in html and "Switch on Arrival mix" in html and "bought</li>" not in html
    game_env.invest("housing")
    game_env.advance_round()
    assert region.integrated_population == 0.0 and "civics" not in m.get_state()


def test_buying_what_the_groups_need_settles_people_at_once(game_env):
    m, region = game_env.module, game_env.region
    assert m.handle_action("toggle:mix") and m.runstate.assisted_run
    arrivals = region.arrivals_this_round()
    game_env.invest("housing")
    m.render()
    assert "Needs bought for 45%" in m.document.getElementById("mix-box").innerHTML
    game_env.advance_round()
    assert abs(region.integrated_population - arrivals * 0.15 * 0.45) < 1e-9
    assert region.civics["mix_met"] == 0
    for kind in ("services", "infrastructure"):
        game_env.invest(kind)
    before, arrivals = region.integrated_population, region.arrivals_this_round()
    steady = region.integration_this_round()
    game_env.advance_round()
    assert abs(region.integrated_population - before - steady - arrivals * 0.15 * 0.8) < 1e-9
    assert region.civics["mix_met"] == 1
    assert abs(region.ledger[-1]["integrated_new"] - (region.integrated_population - before)) < 0.01


def test_no_purchase_takes_nothing_away(game_env):
    m, region = game_env.module, game_env.region
    m.handle_action("toggle:mix")
    for _ in range(3):
        game_env.advance_round()
    assert region.integrated_population == 0.0 and region.civics["mix_met"] == 0


def test_the_rule_is_saved_replayed_and_old_saves_have_it_off(game_env):
    m, region = game_env.module, game_env.region
    m.handle_action("toggle:mix")
    for _ in range(3):
        for kind in ("housing", "services", "infrastructure"):
            game_env.invest(kind)
        game_env.advance_round()
    assert region.civics["mix_met"] == 3 and m.replay_matches(region)
    saved = m.get_state()
    kept = dict(region.civics)
    assert m.load_state(saved) and region.civics == kept
    old = dict(saved)
    del old["civics"]
    assert m.load_state(old) and region.civics["mix_on"] is False and region.civics["mix_met"] == 0
