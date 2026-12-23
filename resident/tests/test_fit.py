"""RES-2b: the affordance table, the style fit computed from fixed session signals, its effect on moods and on mode choice."""

import pytest

from resident import affordances as aff
from resident import fit
from resident import state as st
from resident.games.signal_adapter import SignalGame
from resident.players import FakePlayer
from resident.runner import play_game
from resident.styles import STYLE_KEYS, style_weights

OPT = style_weights("optimizer")
BRK = style_weights("breaker")
CHAOS = style_weights("chaos")


def signals(**kw):
    """A fixed session on Signal's hard daily: won in 4 pings against par 5, nothing odd."""
    base = {"game": "signal", "mode": "daily_hard", "finished": True, "won": True, "gave_up": False, "capped": None,
            "par": 5, "budget": 9, "pings_used": 4, "pings_vs_par": -1, "par_beaten": True, "fraction_solved": 1.0,
            "repeated_moves": 0, "boundary_moves": 0, "zero_readings": 0, "overlap_readings": 0,
            "moves_applied": 9, "moves_rejected": 0, "ping_log": []}
    base.update(kw)
    return base


# ------------------------------------------------------------------------------------------------ the table

def test_affordance_table_is_valid_and_covers_signal():
    assert aff.validate_affordances() == []
    assert set(aff.modes_for("signal")) == {"daily_easy", "daily_hard", "practice"}
    for mode in aff.modes_for("signal"):
        assert set(aff.get_affordance("signal", mode)) == set(STYLE_KEYS)
    assert aff.get_affordance("signal", "nope") is None and aff.get_affordance("chess", "daily_easy") is None


def test_signal_rewards_efficiency_most_on_the_hard_daily_and_novelty_most_in_practice():
    e, h, p = (aff.get_affordance("signal", m) for m in ("daily_easy", "daily_hard", "practice"))
    assert h["efficiency"] > e["efficiency"] and h["efficiency"] > p["efficiency"]
    assert p["novelty"] > h["novelty"] and p["novelty"] > e["novelty"]
    # the honest limit: one deterministic puzzle gives exploit and randomness little room anywhere
    assert max(m["exploit_seeking"] for m in (e, h, p)) <= 0.35


def test_a_bad_table_entry_is_reported():
    original = aff.AFFORDANCES
    try:
        aff.AFFORDANCES = {"g": {"m": {"efficiency": 2.0}}}
        assert len(aff.validate_affordances()) >= 2
    finally:
        aff.AFFORDANCES = original


# ------------------------------------------------------------------------------------------------ outlet

def test_outlet_depends_on_the_style():
    out = lambda w, m: fit.outlet(w, aff.get_affordance("signal", m))  # noqa: E731
    assert out(OPT, "daily_hard") > out(OPT, "practice") > out(OPT, "daily_easy")
    assert all(out(OPT, m) >= fit.NO_OUTLET for m in aff.modes_for("signal"))
    assert out(BRK, "daily_easy") < fit.NO_OUTLET and out(CHAOS, "daily_hard") < fit.NO_OUTLET
    assert out(BRK, "practice") >= fit.NO_OUTLET
    assert fit.outlet(OPT, None) == 0.0


# ------------------------------------------------------------------------------------------------ measured and fit (fixed numbers)

def test_measured_numbers_for_a_fixed_win():
    m = fit.measured(signals())
    assert m["efficiency"] == 1.0 and m["completion"] == 1.0
    assert m["risk"] == pytest.approx(1 - 4 / 9.0) and m["novelty"] == 0.2
    assert m["exploit_seeking"] == 0.0 and m["randomness"] == 0.0
    assert fit.measured(signals(), new_mode=True)["novelty"] == 1.0


def test_efficiency_falls_with_every_ping_over_par():
    eff = lambda **kw: fit.measured(signals(**kw))["efficiency"]  # noqa: E731
    assert eff() == 1.0
    assert eff(pings_vs_par=0, pings_used=5, par_beaten=False) == pytest.approx(0.85)
    assert eff(pings_vs_par=1, pings_used=6) == pytest.approx(0.70)
    assert eff(pings_vs_par=9, pings_used=9) == 0.1
    assert eff(won=False, fraction_solved=0.5) == pytest.approx(0.05)
    assert eff(gave_up=True, won=False) == 0.0 and eff(capped="move cap", won=False) == 0.0
    assert eff(finished=False, won=False) == 0.0


def test_odd_moves_show_up_as_exploit_seeking_and_randomness():
    m = fit.measured(signals(boundary_moves=2, moves_rejected=0, repeated_moves=2, zero_readings=3))
    assert m["exploit_seeking"] == 1.0 and m["randomness"] == 1.0
    m = fit.measured(signals(boundary_moves=1, repeated_moves=1, zero_readings=1))
    assert m["exploit_seeking"] == 0.5 and m["randomness"] == pytest.approx(1 / 3.0)


def test_fit_for_the_fixed_optimizer_win_is_the_hand_computed_value():
    # sum(w*a*e)/sum(w): .855 + .05 + .012 + .25 = 1.167 over sum(w) = 2.0
    r = fit.session_fit(OPT, "signal", signals())
    assert r["fit"] == pytest.approx(0.5835, abs=1e-3)
    assert r["outlet"] == pytest.approx(0.6375, abs=1e-3)
    assert r["verdict"] == "flow" and set(r["measured"]) == set(STYLE_KEYS)


def test_better_play_fits_better_and_a_loss_does_not():
    f = lambda **kw: fit.session_fit(OPT, "signal", signals(**kw))["fit"]  # noqa: E731
    under, at, over = f(), f(pings_vs_par=0, pings_used=5), f(pings_vs_par=2, pings_used=7)
    lost = f(won=False, fraction_solved=0.5, pings_vs_par=4, pings_used=9)
    assert under > at > over > lost
    assert fit.session_fit(OPT, "signal", signals(gave_up=True, won=False, fraction_solved=0.0))["fit"] < 0.15


def test_verdict_thresholds_on_fixed_sessions():
    assert fit.session_fit(OPT, "signal", signals())["verdict"] == "flow"
    assert fit.session_fit(OPT, "signal", signals(pings_vs_par=2, pings_used=7, par_beaten=False))["verdict"] == "middling"
    assert fit.session_fit(OPT, "signal", signals(mode="daily_easy", pings_vs_par=0, pings_used=5, par=5, budget=8))["verdict"] == "middling"
    # the same perfect game gives a Breaker no outlet on the easy daily, whatever it does there
    assert fit.session_fit(BRK, "signal", signals(mode="daily_easy"))["verdict"] == "no_outlet"
    assert fit.session_fit(OPT, "chess", signals(mode="x"))["verdict"] == "no_outlet"


def test_a_novel_mode_adds_to_the_fit():
    old = fit.session_fit(OPT, "signal", signals(mode="practice"))["fit"]
    new = fit.session_fit(OPT, "signal", signals(mode="practice"), new_mode=True)["fit"]
    assert new > old


def test_fixed_real_transcript_fit_values_are_stable():
    """Real seeded games (the daily puzzles are frozen, so these do not drift)."""
    g = SignalGame("daily_hard", date="2026-12-01", seed=0)
    play_game(g, FakePlayer(seed=0, sloppiness=0.0))
    r = fit.session_fit(OPT, "signal", g.signals())
    assert (r["verdict"], g.signals()["pings_vs_par"]) == ("flow", -1)
    assert r["fit"] == pytest.approx(0.5735, abs=2e-3)
    again = SignalGame("daily_hard", date="2026-12-01", seed=0)
    play_game(again, FakePlayer(seed=0, sloppiness=0.0))
    assert fit.session_fit(OPT, "signal", again.signals()) == r


# ------------------------------------------------------------------------------------------------ effects on moods

MOODS = {"boredom": 0.3, "curiosity": 0.5, "attachment": 0.4}


def test_flow_raises_attachment_and_curiosity():
    r = fit.session_fit(OPT, "signal", signals())
    out = fit.apply_fit(MOODS, r)
    assert out["attachment"] == pytest.approx(0.4 + 0.12 * r["fit"], abs=1e-3)
    assert out["curiosity"] > 0.5 and out["boredom"] == 0.3
    assert MOODS == {"boredom": 0.3, "curiosity": 0.5, "attachment": 0.4}


def test_no_outlet_raises_boredom_and_nothing_else():
    r = fit.session_fit(BRK, "signal", signals(mode="daily_easy"))
    out = fit.apply_fit(MOODS, r)
    assert out["boredom"] == pytest.approx(0.42) and out["attachment"] == 0.4 and out["curiosity"] == 0.5


def test_middling_is_a_small_nudge_and_moods_stay_clamped():
    r = fit.session_fit(OPT, "signal", signals(pings_vs_par=2, pings_used=7, par_beaten=False))
    assert fit.apply_fit(MOODS, r)["boredom"] == pytest.approx(0.32)
    hot = {"boredom": 1.0, "curiosity": 1.0, "attachment": 1.0}
    assert all(0 <= v <= 1 for v in fit.apply_fit(hot, fit.session_fit(OPT, "signal", signals())).values())


def test_the_remembered_fit_follows_the_newest_session():
    s = st.default_state()
    fit.record_fit(s, "daily_hard", 0.6)
    assert s["history"]["mode_fit"]["daily_hard"] == 0.6
    fit.record_fit(s, "daily_hard", 0.2)
    assert s["history"]["mode_fit"]["daily_hard"] == pytest.approx(0.4)


# ------------------------------------------------------------------------------------------------ choosing the next mode

MODES = ["daily_easy", "daily_hard", "practice"]


def test_a_fresh_optimizer_picks_the_hard_daily():
    mode, scores = fit.pick_mode(st.default_state(), OPT, "signal", MODES, seed=1)
    assert mode == "daily_hard" and scores["daily_hard"] > scores["practice"] > scores["daily_easy"]


def test_a_style_with_no_outlet_does_not_pick_that_mode():
    s = st.default_state()
    mode, scores = fit.pick_mode(s, BRK, "signal", MODES, seed=1)
    assert mode == "practice" and scores["daily_easy"] < scores["practice"] - 0.3


def test_boredom_pushes_it_off_the_mode_it_just_played():
    s = st.default_state()
    s["history"]["last_mode"] = "daily_hard"
    s["history"]["recent_modes"] = ["daily_hard"] * 3
    s["moods"]["boredom"] = 0.9
    mode, _ = fit.pick_mode(s, OPT, "signal", MODES, seed=1)
    assert mode != "daily_hard"
    s["moods"].update(boredom=0.0, curiosity=0.0)
    assert fit.pick_mode(s, OPT, "signal", MODES, seed=1)[0] == "daily_hard"


def test_curiosity_pulls_toward_novel_modes():
    s = st.default_state()
    s["moods"].update(boredom=0.0, curiosity=1.0, attachment=0.0)
    _, high = fit.pick_mode(s, OPT, "signal", MODES, seed=1)
    s["moods"]["curiosity"] = 0.0
    _, low = fit.pick_mode(s, OPT, "signal", MODES, seed=1)
    assert high["practice"] - low["practice"] > high["daily_hard"] - low["daily_hard"]


def test_attachment_pulls_back_to_what_has_worked():
    s = st.default_state()
    s["history"]["mode_fit"]["daily_easy"] = 0.9
    s["moods"].update(boredom=0.0, curiosity=0.0, attachment=1.0)
    _, scores = fit.pick_mode(s, OPT, "signal", MODES, seed=1)
    s["moods"]["attachment"] = 0.0
    _, flat = fit.pick_mode(s, OPT, "signal", MODES, seed=1)
    assert scores["daily_easy"] - flat["daily_easy"] == pytest.approx(0.45)


def test_excluded_modes_are_skipped_unless_nothing_is_left():
    s = st.default_state()
    assert fit.pick_mode(s, OPT, "signal", MODES, seed=1, exclude=["daily_hard"])[0] == "practice"
    assert fit.pick_mode(s, OPT, "signal", MODES, seed=1, exclude=MODES)[0] == "daily_hard"


def test_ties_are_broken_by_the_seed_and_are_repeatable():
    original = aff.AFFORDANCES
    try:
        same = aff.get_affordance("signal", "daily_hard")
        aff.AFFORDANCES = {"tie": {"a": dict(same), "b": dict(same), "c": dict(same), "d": dict(same)}}
        s = st.default_state()
        s["moods"].update(boredom=0.0, curiosity=0.0, attachment=0.0)
        picks = [fit.pick_mode(s, OPT, "tie", ["a", "b", "c", "d"], seed=seed)[0] for seed in range(40)]
        assert len(set(picks)) > 1  # different seeds break the tie differently
        assert picks == [fit.pick_mode(s, OPT, "tie", ["a", "b", "c", "d"], seed=seed)[0] for seed in range(40)]
    finally:
        aff.AFFORDANCES = original


def test_a_run_of_no_outlet_sessions_raises_boredom_and_changes_the_pick():
    """A Breaker made to sit in the easy daily: boredom climbs and the choice moves away from it."""
    s = st.default_state()
    s["style"] = "breaker"
    sig = signals(mode="daily_easy", par=5, budget=8, pings_used=4)
    first = fit.pick_mode(s, BRK, "signal", MODES, seed=1)[0]
    b0 = s["moods"]["boredom"]
    for day in range(4):
        facts = st.session_facts(sig, s)
        result = fit.session_fit(BRK, "signal", sig, new_mode=facts["new_mode"])
        st.apply_session(s, sig, "2026-12-%02d" % (10 + day))
        s["moods"] = fit.apply_fit(s["moods"], result)
        fit.record_fit(s, "daily_easy", result["fit"])
    assert s["moods"]["boredom"] > b0 + 0.2
    assert fit.pick_mode(s, BRK, "signal", MODES, seed=1)[0] != "daily_easy" and first != "daily_easy"
