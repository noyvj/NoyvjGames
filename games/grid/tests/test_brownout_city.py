"""R4-PG-12: Brownout City, eight nights with several viewpoints and five reachable endings."""
from .deck_helpers import body, press


def test_every_ending_is_reachable_within_the_supply(game_env):
    m = game_env.module
    choices = [[x for x in range(32) if m.load_of(x) <= n[0]] for n in m.NIGHTS]
    best = lambda night, key: max(choices[night], key=key)  # noqa: E731
    lit = lambda x, d: m.is_lit(x, d)  # noqa: E731
    plans = {
        "dry": [0] * 8,
        "spire": [best(n, lambda x: (lit(x, "spire"), lit(x, "pumps"), m.load_of(x))) for n in range(8)],
        "below": [best(n, lambda x: (not lit(x, "spire"), lit(x, "pumps"), lit(x, "low"), lit(x, "rust")))
                  for n in range(8)],
    }
    for name, masks in plans.items():
        assert m.ending_for(masks) == name, (name, m.dark_counts(masks))
    plans["shared"] = []
    for night in range(8):  # whoever has been dark most goes first, the pumps before anyone
        counts = m.dark_counts(plans["shared"])
        plans["shared"].append(best(night, lambda x: (lit(x, "pumps"), sum((counts[d[0]] + 1) ** 2 for d in m.DISTRICTS
                                                                          if lit(x, d[0])))))
    assert m.ending_for(plans["shared"]) == "shared", m.dark_counts(plans["shared"])
    plans["usual"] = [best(n, lambda x: (lit(x, "pumps"), n < 4 and lit(x, "spire"), lit(x, "rust"), lit(x, "low")))
                      for n in range(8)]
    assert m.ending_for(plans["usual"]) == "usual", m.dark_counts(plans["usual"])
    assert set(plans) == set(m.ENDINGS)


def test_voices_change_and_the_run_saves(game_env):
    m = game_env.module
    press(game_env, "brownout-panel", "brownout-toggle", "2")
    press(game_env, "brownout-panel", "brownout-night")
    assert game_env.state.brownout == [4] and "fridge hummed" in body(game_env, "brownout-panel")
    assert "Marit" in body(game_env, "brownout-panel")
    saved = m.get_state()
    saved["brownout"] = [4, 31, 1]
    m.load_state(saved)
    assert m.state.brownout == [4]
    for _ in range(7):
        press(game_env, "brownout-panel", "brownout-night")
    assert "Ending: Dry Taps" in body(game_env, "brownout-panel") and m.book_get("end:brownout:dry") == 1
    press(game_env, "brownout-panel", "brownout-reset")
    assert m.state.brownout == [] and "Endings seen: 1 of 5" in body(game_env, "brownout-panel")
