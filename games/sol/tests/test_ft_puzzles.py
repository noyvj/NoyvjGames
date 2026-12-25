"""R4-PS-25 mystery signals and R4-PS-27 orbit sums."""
import json


def test_a_signal_needs_all_three_readings_and_gives_a_small_bonus(game_env):
    m = game_env.module
    act = lambda a, x: json.loads(m.ft_action("signals", a, x))["ok"]
    assert act("name", "Earth:machine") is False
    for i in range(3):
        assert act("check", f"Earth:{i}")
    assert act("name", "Earth:vent") is False and act("name", "Earth:machine") is True
    assert m.factor("yield", "Earth") == 1.02
    assert len({c[2] for c in m.CAUSES.values()}) == len(m.CAUSES)


def test_sums_are_whole_and_a_right_answer_adds_stock(game_env):
    m = game_env.module
    for n in range(200):
        question, answer = m.sum_number(n)
        assert answer > 0 and "{" not in question
    assert json.loads(m.ft_action("sums", "answer", "nonsense"))["ok"] is False
    _q, answer = m.sum_number(0)
    assert json.loads(m.ft_action("sums", "answer", str(answer)))["ok"] is True
    assert game_env.earth["resource_count"] == 20 and m.get_state()["sum_bonus"] == 20


def test_the_lab_is_post_game_only_and_every_breakage_can_be_found(game_env):
    m = game_env.module
    assert json.loads(m.ft_action("breakit", "push", "boom"))["ok"] is False
    m.best_run_ticks = 100
    before = m.get_state()
    pushes = ["halve", "boom", "boom", "boom", "boom", "boom", "boom", "boom", "boom", "spend", "square", "square",
              "square", "square", "square", "square", "square", "discount", "divide", "heal", "wither", "wither", "nothing"]
    for op in pushes:
        assert json.loads(m.ft_action("breakit", "push", op))["ok"], op
    data = json.loads(m.ft_data("breakit"))
    assert len(data["log"]) == data["total"] == 11, data["log"]
    after = m.get_state()
    after.pop("breakages")
    assert {k: v for k, v in after.items() if k != "achievements_earned"} == {k: v for k, v in before.items() if k != "achievements_earned"}


def test_a_postcard_reads_back_and_the_pal_sends_one_gift_a_visit(game_env):
    m = game_env.module
    code = m.postcard("Ana <b>", 0)
    assert m.read_postcard(code.lower()) == ("ANA B", "Earth") and m.read_postcard(code[:-1] + "0x") is None
    assert json.loads(m.ft_action("penpal", "write", "0:me"))["ok"] is False
    assert json.loads(m.ft_action("penpal", "add", code))["ok"]
    assert json.loads(m.ft_action("penpal", "gift", ""))["ok"] and game_env.earth["resource_count"] == 40
    assert json.loads(m.ft_action("penpal", "gift", ""))["ok"] is False
    data = m.get_state()
    m.load_state(data)
    assert m.get_state()["penpal"] == ["ANA B", "Earth"]
