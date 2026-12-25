"""R4-PN counts (champ_mine_badges.py)."""


def test_one_answer_that_waters_several_plots_is_logged_once_and_saved(game_env):
    module = game_env.module
    module.show_tool("compiler")
    module.choose_verb("finir")
    for person, ending in enumerate(module.ENDINGS["ir"]):
        module.set_rule(person, ending)
    module.run_tests()
    module.render()
    assert module.routes["found"] == {"compiler": [2, 1]}
    assert "mine-route" in game_env.elements
    saved = module.get_state()
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert module.routes == {"found": {}, "new": ""}
    module.load_state(saved)
    assert module.routes["found"] == {"compiler": [2, 1]}


def test_an_arcade_answer_that_credits_two_plots_counts_as_a_route(game_env):
    module = game_env.module
    core = __import__("champ_minigames_core")
    core._credit_fr(["une chemise", "un pull"], "boutique")
    assert module.routes["found"].get("boutique") == [2, 1]
