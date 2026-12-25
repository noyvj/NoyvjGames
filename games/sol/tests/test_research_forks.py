"""LA-13 / R4-SO-4: research forks, one side at a time, swappable for a quarter of the price."""


def _ready(game_env, node_id):
    """Researches every prerequisite of `node_id` (not the node itself) with plenty of Iron."""
    m = game_env.module
    order = []

    def visit(nid):
        if nid in order or nid in m.researched_nodes:
            return
        for req in m.RESEARCH_NODE_BY_ID[nid]["requires"]:
            visit(req)
        order.append(nid)

    for req in m.RESEARCH_NODE_BY_ID[node_id]["requires"]:
        visit(req)
    for nid in order:
        game_env.earth["resource_count"] = 100_000
        assert m.research_node_action(nid) is True


def test_forks_are_not_in_any_level(game_env):
    m = game_env.module
    assert [t["target"] for t in m.RESEARCH_TIERS] == [1000, 5000]
    assert not any(n.get("fork") for n in m.RESEARCH_NODES)
    assert len(m.FORK_NODES) == 6 and all(n["id"] in m.RESEARCH_NODE_BY_ID for n in m.FORK_NODES)


def test_choose_one_side_then_swap_for_a_quarter(game_env):
    m = game_env.module
    _ready(game_env, "deep_drills")
    game_env.earth["resource_count"] = 120
    assert m.research_node_action("deep_drills") is True and game_env.earth["resource_count"] == 0
    assert m.research_effect("yield_pct") * 100 >= 3
    game_env.earth["resource_count"] = 29
    assert m.research_node_action("lean_machines") is False
    game_env.earth["resource_count"] = 30
    assert m.research_node_action("lean_machines") is True and game_env.earth["resource_count"] == 0
    assert "deep_drills" not in m.researched_nodes and "lean_machines" in m.researched_nodes


def test_a_fork_needs_its_branch(game_env):
    m = game_env.module
    game_env.earth["resource_count"] = 100_000
    assert m.research_node_action("deep_drills") is False


def test_a_tampered_save_keeps_one_side(game_env):
    m = game_env.module
    _ready(game_env, "deep_drills")
    kept = m._clean_researched_nodes(set(m.researched_nodes) | {"deep_drills", "lean_machines"})
    assert "deep_drills" in kept and "lean_machines" not in kept


def test_forks_survive_a_save(game_env):
    m = game_env.module
    _ready(game_env, "lean_machines")
    game_env.earth["resource_count"] = 500
    m.research_node_action("lean_machines")
    m.load_state(m.get_state())
    assert "lean_machines" in m.researched_nodes


def test_the_fork_list_appears_after_its_branch(game_env):
    m = game_env.module
    m.update_research_display()
    assert game_env.elements["research-fork-list"].hidden is True
    _ready(game_env, "deep_drills")
    m.update_research_display()
    assert game_env.elements["research-fork-list"].hidden is False
    assert len(game_env.elements["research-fork-list"].children) == 2
