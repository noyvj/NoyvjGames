"""GF-26 (advisor half): the policy advisor's one-liner after each round, a pure function of the standing."""


def test_no_line_before_the_first_round(game_env):
    game_env.module.render()
    assert game_env.elements["advisor-bubble"].hidden is True and game_env.elements["advisor-bubble"].innerText == ""


def test_the_line_follows_the_standing(game_env):
    m = game_env.module
    farm = game_env.farm
    farm.round_number = 4
    farm.counterfactual_funds, farm.funds = 100.0, 500.0
    assert "ahead of the pure-growth" in m.advisor_quip() or "Better score" in m.advisor_quip()
    farm.counterfactual_funds, farm.funds = 900.0, 100.0
    assert any(t in m.advisor_quip() for t in ("out in front", "still ahead of you"))
    farm.methane = 60.0
    assert any(t in m.advisor_quip() for t in ("pressure", "haze"))
    farm.methane = 0.0
    farm.decoupling_investment["capture"] = 6
    assert any(t in m.advisor_quip() for t in ("clean band", "Certification"))


def test_the_same_farm_hears_the_same_line(game_env):
    m = game_env.module
    game_env.farm.round_number = 5
    assert m.advisor_quip() == m.advisor_quip()
    game_env.farm.round_number = 6
    other = m.advisor_quip()
    game_env.farm.round_number = 5
    assert m.advisor_quip() != other


def test_rendering_shows_the_bubble_after_a_round(game_env):
    game_env.grow_herd()
    game_env.advance_round()
    bubble = game_env.elements["advisor-bubble"]
    assert bubble.hidden is False and bubble.innerText.startswith("\U0001F9D1‍\U0001F4BC Advisor: ")


def test_the_bubble_is_hidden_when_story_text_is_off():
    from pagefiles import page_text
    assert "#advisor-bubble" in page_text("index.html").split("data-story-selectors=")[1].split(">")[0]
