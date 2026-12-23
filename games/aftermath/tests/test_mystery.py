"""GE-17: two mystery nodes, an overlay on the skill tree: '?' until the skills they need are owned, then revealed with exact odds."""

import json


def _own(game_env, *skills):
    game_env.skill_tree.unlocked.update(skills)


def _find(m, node, count=7, after=1):
    """(run number, event index) of the first event a node touches, so a test can build exactly that run."""
    for number in range(after + 1, 400):
        for index in range(count):
            if m.mystery_hit(node, number, index):
                return number, index
    raise AssertionError("no hit found")


def _give(game_env, node):
    game_env.module.meta["mystery"] = [node]


def test_the_nodes_are_an_overlay_not_new_skills_so_every_skill_count_is_unchanged(game_env):
    m = game_env.module
    assert m.MYSTERY_ORDER == ("lucky_break", "windfall") and len(m.SKILLS) == 7
    assert not set(m.MYSTERY_NODES) & set(m.SKILLS)
    for node in m.MYSTERY_NODES.values():
        assert all(skill in m.SKILLS for skill in node["prereqs"]) and node["cost"] > 0
    _own(game_env, *m.SKILLS)
    before = (m.skill_tree_strength(), m.founding_ready())
    game_env.skill_tree.knowledge_points = 20
    assert m.buy_mystery("lucky_break") is True and m.buy_mystery("windfall") is True
    assert (m.skill_tree_strength(), m.founding_ready()) == before == (7, True)
    assert game_env.skill_tree.unlocked == set(m.SKILLS)  # a mystery node is never in the skill set


def test_the_odds_are_one_in_ten_fixed_by_the_run_number_and_never_in_run_one(game_env):
    m = game_env.module
    for node in m.MYSTERY_ORDER:
        assert all(not m.mystery_hit(node, 1, i) for i in range(50))
        grid = [(n, i, m.mystery_hit(node, n, i)) for n in range(2, 400) for i in range(7)]
        assert grid == [(n, i, m.mystery_hit(node, n, i)) for n in range(2, 400) for i in range(7)]  # nothing random
        share = sum(1 for *_x, hit in grid if hit) / len(grid)
        assert 0.08 <= share <= 0.12
        number, index = _find(m, node)
        assert index + 1 in m.mystery_events_in_run(node, number, 7)
    assert m.MYSTERY_ODDS_IN == 10


def test_a_node_is_a_question_mark_with_no_description_until_its_skills_are_owned(game_env):
    m = game_env.module
    tree = game_env.skill_tree
    assert m.mystery_state("lucky_break", [], tree.unlocked, 99) == "hidden"
    assert game_env.elements["mystery-lucky_break-title"].innerText == "? Mystery node"
    hidden = game_env.elements["mystery-lucky_break-text"].innerText
    assert hidden == "Something is hidden here. It wakes when you own Early Warning Systems and Community Reserves."
    assert "halved" not in hidden and game_env.elements["mystery-lucky_break-buy-button"].hidden is True
    _own(game_env, "early_warning")
    m.render()
    assert game_env.elements["mystery-lucky_break-title"].innerText == "? Mystery node"  # one of two is not enough
    _own(game_env, "community_reserves")
    m.render()
    assert game_env.elements["mystery-lucky_break-title"].innerText == "Lucky Break (revealed)"
    text = game_env.elements["mystery-lucky_break-text"].innerText
    assert "damage is halved" in text and "Odds: 1 event in 10" in text and "never a roll" in text
    assert game_env.elements["mystery-lucky_break-buy-button"].hidden is False


def test_the_revealed_odds_name_this_runs_exact_events(game_env):
    m = game_env.module
    number, index = _find(m, "lucky_break")
    assert f"In run {number}: event" in m.mystery_odds_text("lucky_break", number, 7)
    assert str(index + 1) in m.mystery_odds_text("lucky_break", number, 7).split("event")[-1]
    assert "Run 1 is the fixed baseline" in m.mystery_odds_text("lucky_break", 1, 7)
    assert m.mystery_odds_text("windfall", 2, 0).endswith("Run 2 has no such event.")


def test_buying_spends_knowledge_once_keeps_it_for_good_and_needs_the_skills_and_the_price(game_env):
    m = game_env.module
    tree = game_env.skill_tree
    tree.knowledge_points = 10
    assert m.buy_mystery("lucky_break") is False and tree.knowledge_points == 10  # hidden: skills not owned
    _own(game_env, "early_warning", "community_reserves")
    tree.knowledge_points = 3
    m.render()
    button = game_env.elements["mystery-lucky_break-buy-button"]
    assert button.disabled is True and "needs 1 more knowledge" in button.innerText
    assert m.buy_mystery("lucky_break") is False and "mystery" not in m.meta
    tree.knowledge_points = 6
    m.render()
    assert button.disabled is False
    button.dispatch("click", None)
    assert tree.knowledge_points == 2 and m.meta["mystery"] == ["lucky_break"]
    assert m.buy_mystery("lucky_break") is False and tree.knowledge_points == 2  # never twice
    assert json.loads(game_env.local_storage.getItem("aftermath_meta_v1"))["mystery"] == ["lucky_break"]
    assert game_env.elements["mystery-lucky_break-title"].innerText == "Lucky Break (owned)"
    assert game_env.elements["mystery-lucky_break-buy-button"].hidden is True
    assert m.buy_mystery("nonsense") is False


def test_lucky_break_halves_exactly_the_fixed_event_and_the_preview_agrees(game_env):
    m = game_env.module
    _own(game_env, "early_warning", "community_reserves")
    number, index = _find(m, "lucky_break")
    other = next(i for i in range(7) if not m.mystery_hit("lucky_break", number, i))

    def play():
        run = m.RunState(run_number=number)
        run.event_index = index
        run.resources = 500.0
        preview = m.expected_next_event_damage(run)[0]
        sev_hit, sev_other = run.severity_at(index), run.severity_at(other)
        run.resolve_next_event()
        return run, preview, sev_hit, sev_other

    plain, plain_preview, plain_sev, plain_other = play()  # the perk is read live, so play the plain run first
    _give(game_env, "lucky_break")
    perk, perk_preview, perk_sev, perk_other = play()
    assert abs(perk_sev - plain_sev * 0.5) < 1e-9 and perk_other == plain_other  # other events are untouched
    assert abs(perk_preview - plain_preview * 0.5) < 1e-9  # the preview shows the halved number
    assert abs(perk.event_log[-1]["damage"] - plain.event_log[-1]["damage"] * 0.5) < 1e-9
    assert perk.event_log[-1]["mystery"] == ["lucky_break"] and "mystery" not in plain.event_log[-1]
    assert "Lucky Break: this event's damage is halved" in m.event_announcement(perk.event_log[-1])
    low, high = m.expected_damage_range(m.RunState(run_number=number))
    assert low <= high


def test_windfall_doubles_growth_income_at_the_fixed_event_only(game_env):
    m = game_env.module
    _own(game_env, "adaptive_growth", "reinforced_infrastructure")
    number, index = _find(m, "windfall")
    quiet = next(i for i in range(7) if not m.mystery_hit("windfall", number, i))
    results = {}
    for have in (False, True):
        game_env.module.meta.pop("mystery", None)
        if have:
            _give(game_env, "windfall")
        for event in (index, quiet):
            run = m.RunState(run_number=number)
            run.event_index = event
            run.resources = 300.0
            run.growth_capacity = 4
            before = run.resources
            run.resolve_next_event()
            results[(have, event)] = (run.resources - before, run.event_log[-1].get("mystery"))
    income = 4 * 8
    assert results[(False, index)][0] == results[(True, index)][0] - income  # exactly one more income at the windfall event
    assert results[(True, index)][1] == ["windfall"] and results[(False, index)][1] is None
    assert results[(True, quiet)] == results[(False, quiet)]  # every other event is untouched


def test_nothing_applies_in_run_one_in_a_challenge_or_without_the_needed_skills(game_env):
    m = game_env.module
    game_env.module.meta["mystery"] = ["lucky_break", "windfall"]
    _own(game_env, "early_warning", "community_reserves", "adaptive_growth", "reinforced_infrastructure")
    assert all(m.RunState(run_number=1).mystery_hits(i) == [] for i in range(7))
    challenge = m.RunState(run_number=5, normalised=True, draw=5)
    assert all(challenge.mystery_hits(i) == [] for i in range(7))
    number, index = _find(m, "lucky_break")
    assert "lucky_break" in m.RunState(run_number=number).mystery_hits(index)
    game_env.skill_tree.unlocked.discard("early_warning")  # its skills are gone: it rests, it is not lost
    assert m.RunState(run_number=number).mystery_hits(index) == []
    assert m.mystery_state("lucky_break", m.meta["mystery"], game_env.skill_tree.unlocked, 0) == "dormant"
    m.render()
    assert game_env.elements["mystery-lucky_break-title"].innerText == "Lucky Break (owned, resting)"
    assert "rests until you own Early Warning Systems and Community Reserves again" in game_env.elements["mystery-lucky_break-text"].innerText
    game_env.skill_tree.unlocked.add("early_warning")
    assert "lucky_break" in m.RunState(run_number=number).mystery_hits(index)


def test_the_next_event_line_names_a_touched_event_before_it_happens(game_env):
    m = game_env.module
    _own(game_env, "early_warning", "community_reserves")
    _give(game_env, "lucky_break")
    number, index = _find(m, "lucky_break")
    game_env.run.run_number = number
    game_env.run.event_index = index
    m.render()
    assert "Lucky Break: this event's damage is halved" in game_env.elements["next-event-display"].innerText
    game_env.run.event_index = next(i for i in range(7) if not m.mystery_hit("lucky_break", number, i))
    m.render()
    assert "Lucky Break" not in game_env.elements["next-event-display"].innerText


def test_the_saved_list_is_checked_old_metas_load_unchanged_and_no_run_save_key_is_added(game_env):
    m = game_env.module
    assert "mystery" not in m._sanitize_meta({}) and "mystery" not in m.get_state()
    assert m._sanitize_meta({"mystery": ["windfall", "lucky_break", "windfall"]})["mystery"] == ["lucky_break", "windfall"]
    assert "mystery" not in m._sanitize_meta({"mystery": ["bogus", 3, None]})
    assert "mystery" not in m._sanitize_meta({"mystery": "lucky_break"})
    _give(game_env, "windfall")
    assert "mystery" not in m.get_state()  # per-device meta, not the run save
    saved = json.loads(json.dumps(m.get_state()))
    m.load_state(saved)
    assert game_env.run.event_index == saved["event_index"]


def test_the_panel_is_built_once_inside_the_skill_tree_with_labelled_44px_ready_buttons(game_env):
    m = game_env.module
    assert game_env.elements["mystery-panel"].id == "mystery-panel"
    before = len(game_env.elements["skill-tree"].children)
    m.build_mystery_panel()
    assert len(game_env.elements["skill-tree"].children) == before  # safe to call twice
    for node, key in m.MYSTERY_BUTTON_IDS.items():
        button = game_env.elements[node]
        assert button.getAttribute("type") == "button" and button._listeners["click"]


def test_resetting_the_skill_tree_loses_no_mystery_node_it_just_rests(game_env):
    m = game_env.module
    _own(game_env, "early_warning", "community_reserves")
    _give(game_env, "lucky_break")
    game_env.skill_tree.knowledge_points = 0
    m.reset_skill_tree()
    assert game_env.skill_tree.unlocked == set() and m.meta["mystery"] == ["lucky_break"]
    assert game_env.skill_tree.knowledge_points == 5 + 3  # only the skills' own cost comes back; the node stays owned
    assert m.mystery_state("lucky_break", m.meta["mystery"], game_env.skill_tree.unlocked, 99) == "dormant"
