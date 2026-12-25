"""R4-PN-24, suggestions only when asked (champ_mine_guide.py)."""


def test_nothing_is_suggested_until_asked_and_every_suggestion_opens(game_env):
    module = game_env.module
    module.render()
    guide = __import__("champ_mine_guide")
    assert "suggest-ask-button" in game_env.elements and not guide.suggestion["shown"]
    game_env.elements["suggest-ask-button"].dispatch("click")
    assert guide.suggestion["shown"] and game_env.elements["suggest-text"].innerText
    for _ in range(len(guide.suggestions())):
        key = guide.current_suggestion()[1]
        assert key is None or key in module.TOOLS
        guide.another()
    guide.dismiss()
    assert not guide.suggestion["shown"]
