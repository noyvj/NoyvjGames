"""R4-PG-24: spare-capacity gift codes between friends."""
from .deck_helpers import body, press, quiet_round, send


def test_codes_round_trip_and_reject_tampering(game_env):
    m = game_env.module
    code = m.make_gift(12345, 25)
    assert m.read_gift(code.lower()) == (12345, 25)
    assert m.read_gift(code[:-1] + ("A" if code[-1] != "A" else "B")) is None
    assert m.read_gift("GIFT-") is None and m.read_gift(m.make_gift(1, 99)) is None


def test_taking_a_friends_gift_lasts_five_rounds_once(game_env):
    m = game_env.module
    state = game_env.state
    code = m.make_gift(777, 20)
    send(game_env, "gift-panel", "input", code, field="gift-code")
    press(game_env, "gift-panel", "gift-take")
    assert state.gift == {"units": 20, "left": 5} and "lends you 20" in body(game_env, "gift-panel")
    assert state.effective_capacity_for_revenue() == 20
    for _ in range(5):
        quiet_round(state)
    assert state.effective_capacity_for_revenue() == 0
    assert "One gift per run" in m.receive(state, m.make_gift(778, 10))
    assert m.make_code()[0] is None


def test_you_cannot_take_your_own_and_need_spare_to_send(game_env):
    m = game_env.module
    press(game_env, "gift-panel", "gift-make")
    assert "Your code" not in body(game_env, "gift-panel")
    game_env.state.plant_counts["nuclear"] = 2
    press(game_env, "gift-panel", "gift-make")
    mine = m.make_gift(m.my_sender(), 30)
    assert mine in body(game_env, "gift-panel")
    assert "your own code" in m.receive(game_env.state, mine)
    saved = m.get_state()
    saved["gift"] = {"units": 999, "left": 999}
    m.load_state(saved)
    assert m.state.gift == {"units": 30, "left": 5}
