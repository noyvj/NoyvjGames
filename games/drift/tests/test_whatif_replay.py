"""LA-13 / GI-10: the decision log and the What-if replay."""


def _buy(game_env, kind, times=1):
    for _ in range(times):
        game_env.invest(kind)


def _autopilot_run(game_env, rounds):
    game_env.region.calendar_enabled = True
    game_env.region.invest_policy("language_access")
    for _ in range(rounds):
        if game_env.region.brace_target() is not None:
            game_env.region.brace()
        for _ in range(25):
            total = game_env.region.total_capacity()
            kind = "services" if total == 0 or game_env.region.capacity["services"] / total < 0.5 else "housing"
            if game_env.region.funds < 60 or not game_env.region.invest(kind):
                break
        game_env.advance_round()
    game_env.region.reallocate("housing", "infrastructure")


def test_decisions_are_logged_and_merged_per_round(game_env):
    region = game_env.region
    _buy(game_env, "services", 3)
    _buy(game_env, "housing")
    game_env.advance_round()
    _buy(game_env, "services")
    assert region.decision_log == [[1, "invest", "services", 3], [1, "invest", "housing", 1], [2, "invest", "services", 1]]


def test_reset_round_drops_only_this_rounds_decisions(game_env):
    m = game_env.module
    _buy(game_env, "services")
    game_env.advance_round()
    _buy(game_env, "housing", 2)
    assert m.reset_round() is True
    assert game_env.region.decision_log == [[1, "invest", "services", 1]]


def test_the_log_is_saved_only_when_there_is_one(game_env):
    m = game_env.module
    assert "decision_log" not in m.get_state()
    _buy(game_env, "services")
    assert m.load_state(m.get_state())
    assert game_env.region.decision_log == [[1, "invest", "services", 1]]


def test_a_bad_log_loads_as_empty(game_env):
    m = game_env.module
    assert m.clean_decision_log([[1, "bribe", None, 1]]) == []
    assert m.clean_decision_log([[2, "invest", "housing", 1], [1, "invest", "housing", 1]]) == []
    assert m.clean_decision_log("x") == []


def test_an_unchanged_replay_matches_the_real_run(game_env):
    m = game_env.module
    _autopilot_run(game_env, 30)
    assert m.replay_matches(game_env.region) is True


def test_replay_copies_the_atlas_start_and_legacy_perks(game_env):
    m = game_env.module
    region = game_env.region
    m.legacy["runs"]["a"] = 20
    for node in ("seed_fund", "community_spaces", "hard_1"):
        assert m.buy_perk(node)
    region.apply_legacy(m.owned_perks(), 1)
    region.apply_atlas("coastal_port")
    region.invest_community()
    _autopilot_run(game_env, 8)
    assert m.replay_matches(region) is True


def test_a_run_without_a_log_or_with_the_neighbour_cannot_be_replayed(game_env):
    m = game_env.module
    for _ in range(4):
        _buy(game_env, "services")
        game_env.advance_round()
    assert m.scrubber_note() == ""
    m.open_neighbor()
    m.support_neighbor()
    assert m.scrubber_note().startswith("This run cannot be replayed")
    m.neighbor = None
    game_env.region.decision_log = []
    assert m.replay_matches(game_env.region) is False


def test_one_changed_decision_changes_the_ending(game_env):
    m = game_env.module
    _autopilot_run(game_env, 20)
    region = game_env.region
    index = next(i for i, e in enumerate(region.decision_log) if e[1] == "invest" and e[2] == "services")
    changed = m.whatif_log(region.decision_log, index, "housing")
    assert sum(e[3] for e in changed) == sum(e[3] for e in region.decision_log)
    policy = next(i for i, e in enumerate(region.decision_log) if e[1] == "policy")
    sim, _skipped = m.replay_region(region, m.whatif_log(region.decision_log, policy, None))
    assert sim.round_number == region.round_number
    assert sim.wellbeing_log != region.wellbeing_log and sim.policy_level["language_access"] == 0


def test_the_note_needs_three_rounds(game_env):
    assert game_env.module.scrubber_note().startswith("Play to round 3")


def test_run_whatif_keeps_a_curve_and_a_sentence(game_env):
    m = game_env.module
    for _ in range(5):
        _buy(game_env, "services")
        game_env.advance_round()
    assert m.run_whatif(0, "housing").startswith("What-if: wellbeing now")
    assert len(m.whatif["wellbeing"]) == 5
    game_env.advance_round()
    assert m.whatif is None


def test_the_panel_fills_its_choices_and_runs(game_env):
    for _ in range(3):
        _buy(game_env, "services")
        game_env.advance_round()
    game_env.elements["scrubber-toggle-button"].dispatch("click", None)
    assert game_env.elements["scrubber-panel"].hidden is False
    assert "Round 3" in game_env.elements["scrubber-round-select"].innerHTML
    game_env.elements["scrubber-run-button"].dispatch("click", None)
    assert game_env.elements["scrubber-result"].innerText.startswith("What-if:")
    assert "trend-line--whatif" in game_env.elements["trend-graph"].innerHTML
    game_env.elements["scrubber-clear-button"].dispatch("click", None)
    assert game_env.elements["scrubber-result"].innerText == ""
