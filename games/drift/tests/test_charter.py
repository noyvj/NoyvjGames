"""R4-PD-5: the region charter. A council goal every five rounds; clearing it writes a clause."""


def play(game_env, rounds, buy=()):
    for _ in range(rounds):
        for kind in buy:
            game_env.invest(kind)
        game_env.advance_round()


def test_clearing_the_stretch_goal_writes_one_clause(game_env):
    m, region = game_env.module, game_env.region
    play(game_env, 4, buy=("services",))
    assert region.civics["charter"] == []
    play(game_env, 1)
    assert region.civics["charter"] == [{"id": "classes", "round": 5}]
    assert "1 of 10 clauses" in m.document.getElementById("charter-summary").innerText
    assert "paid for year after year" in m.document.getElementById("charter-body").innerHTML
    line = m.document.getElementById("charter-line").innerText
    assert line.startswith("New clause") and "rounds 6 to 10" in line and m.CHARTER_BY_ID["homes"][1] in line


def test_a_missed_goal_comes_round_again(game_env):
    m, region = game_env.module, game_env.region
    play(game_env, 5)
    assert region.civics["charter"] == [] and m.charter_next(region)[0] == "classes"
    play(game_env, 5, buy=("services",))
    assert region.civics["charter"] == [{"id": "classes", "round": 10}]


def test_every_goal_can_be_met_in_order_by_ordinary_play(game_env):
    m, region = game_env.module, game_env.region
    for _ in range(100):
        region.funds += 40  # a comfortable region: this checks the goals are reachable, not the economy
        for kind in ("services", "services", "housing", "infrastructure"):
            game_env.invest(kind)
        if not any(region.policy_level.values()) and region.round_number > 30:
            region.invest_policy("sponsorship")
        game_env.advance_round()
        if m.charter_next(region) is None:
            break
    assert [e["id"] for e in region.civics["charter"]] == [entry[0] for entry in m.CHARTER]
    assert "complete" in m.charter_line()


def test_the_charter_is_saved_and_old_or_damaged_saves_start_empty(game_env):
    m, region = game_env.module, game_env.region
    play(game_env, 5, buy=("services",))
    saved = m.get_state()
    assert m.load_state(saved) and region.civics["charter"] == [{"id": "classes", "round": 5}]
    old = dict(saved)
    del old["civics"]
    assert m.load_state(old) and region.civics["charter"] == []
    bad = [{"id": "nope", "round": 5}, {"id": ["x"]}, {"id": "homes", "round": 0}, 7,
           {"id": "homes", "round": 10}, {"id": "homes", "round": 15}]
    assert m.load_state(dict(saved, civics={"charter": bad}))
    assert region.civics["charter"] == [{"id": "homes", "round": 10}]
    assert m.load_state(dict(saved, civics={"charter": "x"})) and region.civics["charter"] == []


def test_the_region_name_is_escaped_in_the_charter_page(game_env):
    m, region = game_env.module, game_env.region
    play(game_env, 5, buy=("services",))
    region.region_name = "<b>x</b>"
    assert "&lt;b&gt;x&lt;/b&gt;" in m.charter_html()
