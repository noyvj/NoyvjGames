"""R4-SO-7 warning, R4-SO-8 wait times, R4-SO-12 status, R4-SO-14 buy amounts."""
import json


def test_warning_names_the_ticks_and_a_fix(game_env):
    m = game_env.module
    assert m.ecology_warning("Earth") == ""
    game_env.earth.update(generator_count=5, ecology_health=30.0, resource_count=500)
    text = m.ecology_warning("Earth")
    assert "Ecology reaches 10% in about 40 ticks" in text and "Recycler" in text


def test_wait_text(game_env):
    m = game_env.module
    assert m.wait_text(10, 10, 0) == "Affordable now"
    assert m.wait_text(20, 10, 2) == "Affordable in about 5 seconds"
    assert "mine by hand" in m.wait_text(20, 10, 0)


def test_buy_ten_is_all_or_nothing_and_max_takes_what_it_can(game_env):
    m = game_env.module
    assert json.loads(m.ft_action("buy", "step", "10"))["ok"]
    total = sum(m.generator_cost("Earth", i) for i in range(10))
    game_env.earth["resource_count"] = total - 1
    m._buy_generator("Earth")
    assert game_env.earth["generator_count"] == 0
    game_env.earth["resource_count"] = total
    m._buy_generator("Earth")
    assert game_env.earth["generator_count"] == 10 and game_env.earth["resource_count"] == 0
    m.ft_action("buy", "step", "0")
    game_env.earth["resource_count"] = m.recycler_cost("Earth") + m.recycler_cost("Earth", 1)
    m._buy_recycler("Earth")
    assert game_env.earth["recycler_count"] == 2
    m.ft_action("buy", "step", "1")


def test_status_is_three_sentences(game_env):
    m = game_env.module
    sentences = m.status_sentences()
    assert len(sentences) == 3 and sentences[2].startswith("Next:")
