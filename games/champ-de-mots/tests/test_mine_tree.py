"""R4-PN-19, the French skill tree (champ_mine_tree.py)."""


def test_branches_level_at_5_15_and_30_grown_plots_and_nothing_is_saved(game_env):
    module, state = game_env.module, game_env.state
    assert module.total_levels() == 0
    basics = module.BRANCHES[0]
    plots = [p for p in state.plots if p.sequence <= basics[4]]
    for number, plot in enumerate(plots[:30], start=1):
        plot.stage = "sprout"
        assert module.tree_level(module.tree_grown(basics)[0]) == (3 if number >= 30 else 2 if number >= 15 else int(number >= 5))
    module.show_tool("tree")
    module.render()
    assert module.total_levels() == 3 and "tree-basics" in game_env.elements
    for branch in module.BRANCHES[1:]:
        for plot in [p for p in state.plots if branch[3] <= p.sequence <= branch[4]][:30]:
            plot.stage = "sprout"
    assert module.total_levels() == 12
    assert "tree" not in module.get_state().get("mine", {})
