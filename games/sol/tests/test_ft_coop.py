"""R4-PS-19 two-player split."""
import json


def _play(m, game):
    """A plain sensible partnership: miners where the ecology can take it, Recyclers where it cannot."""
    if m.role_of(game) == 0:
        for i in sorted(range(4), key=lambda i: game["worlds"][i][2] - game["worlds"][i][3] * 2):
            w = game["worlds"][i]
            if w[2] < w[3] * 2 or (w[2] == 0 and w[1] >= 70):
                m.build(game, i)
    else:
        for i in sorted(range(4), key=lambda i: game["worlds"][i][3] * 2 - game["worlds"][i][2]):
            w = game["worlds"][i]
            if w[3] * 2 < w[2] or w[1] < 60:
                m.build(game, i)
        for i in (0, 1, 2, 3):
            if game["worlds"][i][0] < 40:
                break
    m.end_turn(game)


def test_two_sensible_partners_can_reach_the_goal(game_env):
    m = game_env.module
    game = m.new_game()
    for _turn in range(80):
        if m.won(game):
            break
        _play(m, game)
    assert m.won(game), (game, sum(w[0] for w in game["worlds"]))


def test_roles_build_only_their_own_thing_and_the_link_carries_the_game(game_env):
    m = game_env.module
    act = lambda a, x="": json.loads(m.ft_action("coop", a, x))
    assert act("build", "2")["ok"]
    data = json.loads(m.ft_data("coop"))
    assert data["worlds"][2]["miners"] == 1 and data["worlds"][2]["recyclers"] == 0
    act("end")
    code = json.loads(m.ft_data("coop"))["code"]
    act("new")
    assert act("join", "https://x.test/games/sol/#coop=" + code)["ok"] and m.get_state()["coop"] == code
    assert act("join", "C1.0.9.1_1_1_1")["ok"] is False and act("join", "junk")["ok"] is False
    assert act("build", "0")["ok"] and json.loads(m.ft_data("coop"))["worlds"][0]["recyclers"] == 1
