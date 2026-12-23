"""RES-1: the Signal adapter, the fake player and the runner."""

import json
import subprocess
import sys

import pytest

from resident.caps import CallBudget
from resident.games.signal_adapter import (
    MODES, OBSERVATION_KEYS, AdapterError, SignalGame, parse_tile, practice_code_for, tile_label,
)
from resident.players import FakePlayer
from resident.runner import play_game

DATE = "2026-12-23"
FORBIDDEN_KEYS = {"truth", "guess", "transmitters", "puzzle", "seed", "reference", "secret"}


def walk_keys(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            for sub in walk_keys(v):
                yield sub
    elif isinstance(value, (list, tuple)):
        for v in value:
            for sub in walk_keys(v):
                yield sub


def make(mode, seed=1):
    return SignalGame(mode, date=DATE, seed=seed)


@pytest.mark.parametrize("mode", MODES)
def test_every_mode_starts(mode):
    g = make(mode)
    o = g.observation()
    assert o["mode"] == mode and o["status"] == "inprogress"
    assert o["pings"] == [] and o["marks"] == []
    assert o["budget"] > o["par"] > 0
    assert not g.is_finished()
    assert "ping:E5" in g.legal_moves()
    assert "Par %d" % o["par"] in g.text_view()


def test_daily_modes_use_the_requested_date_and_difficulty():
    easy, hard = make("daily_easy"), make("daily_hard")
    assert easy.observation()["k"] == 2 and hard.observation()["k"] == 4
    assert easy.observation()["kind"] == "daily" and easy.observation()["date"] == DATE
    other = SignalGame("daily_easy", date="2026-12-24")
    assert other.observation()["date"] == "2026-12-24"


def test_practice_code_is_derived_from_the_seed_and_can_be_given():
    a, b = SignalGame("practice", date=DATE, seed=5), SignalGame("practice", date=DATE, seed=5)
    assert a.observation()["code"] == b.observation()["code"] == practice_code_for(5)
    assert practice_code_for(5) != practice_code_for(6)
    given = SignalGame("practice", date=DATE, code="P-H12345")
    assert given.observation()["code"] == "P-H12345" and given.observation()["k"] == 4
    wide = SignalGame("practice", date=DATE, seed=2, preset="wide")
    assert wide.observation()["n"] == 13


def test_bad_arguments_are_refused():
    with pytest.raises(ValueError):
        SignalGame("nonsense", date=DATE)
    with pytest.raises(ValueError):
        SignalGame("daily_easy", date="yesterday")
    with pytest.raises(ValueError):
        SignalGame("practice", date=DATE, code="not a code")
    with pytest.raises(ValueError):
        SignalGame("daily_easy", date="2020-01-01")  # before launch day: there is no puzzle


def test_tile_labels_round_trip():
    assert tile_label(0, 0) == "A1" and tile_label(4, 4) == "E5" and parse_tile("e5") == (4, 4)
    assert parse_tile("5E") is None and parse_tile("") is None and parse_tile(None) is None and parse_tile("A") is None


# --------------------------------------------------------------------------- no hidden answer leaks

@pytest.mark.parametrize("mode", MODES)
def test_observation_keys_are_exactly_the_whitelist(mode):
    g = make(mode)
    assert tuple(sorted(g.observation())) == tuple(sorted(OBSERVATION_KEYS))
    g.apply("ping:E5")
    assert tuple(sorted(g.observation())) == tuple(sorted(OBSERVATION_KEYS))


@pytest.mark.parametrize("mode", MODES)
def test_no_hidden_answer_before_the_puzzle_ends(mode):
    for seed in range(4):
        g = SignalGame(mode, date="2026-12-%02d" % (10 + seed), seed=seed)
        n = g.observation()["n"]
        truth = [tile_label(t // n, t % n) for t in g.engine._cur["puzzle"].transmitters]
        for step in range(3):
            o = g.observation()
            assert not (set(walk_keys(o)) & FORBIDDEN_KEYS)
            assert o["reveal"] is None and o["result"] is None
            text = g.text_view().lower()
            assert "were at" not in text and "truth" not in text and "answer" not in text
            # the grid rows never mark an unpinged, unmarked true tile with anything
            rows = [ln for ln in g.text_view().split("\n")[4:4 + o["n"]]]
            for label in truth:
                r, c = parse_tile(label)
                if not any(p["r"] == r and p["c"] == c for p in o["pings"]):
                    cell = rows[r][4 + 3 * c:4 + 3 * c + 3]
                    assert cell.strip() in (".", "+"), (label, cell)
            g.apply("ping:" + tile_label(1 + step * 2, 1 + step))
        assert g.engine.handle_dict({"action": "view"})["view"]["truth"] is None


def test_extra_engine_keys_do_not_leak_into_the_view():
    g = make("daily_easy")
    g._view = dict(g._view)
    g._view["truth"] = [[1, 1], [7, 7]]
    g._view["secret"] = "hidden-sentinel"
    g._view["board"] = dict(g._view["board"], transmitters=[[1, 1]])
    blob = json.dumps(g.observation()) + g.text_view() + g.legal_summary()
    assert "hidden-sentinel" not in blob and "transmitters\": [[" not in blob
    assert g.observation()["reveal"] is None


def test_answer_is_shown_only_after_finishing():
    g = make("daily_easy")
    assert g.apply("giveup").applied
    o = g.observation()
    assert o["status"] == "lost" and len(o["reveal"]) == o["k"]
    assert "were at" in g.text_view()
    assert g.legal_moves() == []


# --------------------------------------------------------------------------- legal moves and validation

def test_legal_move_set_changes_with_the_position():
    g = make("daily_easy")
    moves = g.legal_moves()
    assert sum(m.startswith("ping:") for m in moves) == 81
    assert sum(m.startswith("mark:") for m in moves) == 49
    assert "commit" not in moves and "clear" not in moves and "giveup" in moves
    assert "ping:A1" in moves and "mark:A1" not in moves  # the outer ring can be pinged but not marked
    assert g.apply("ping:E5").applied
    assert "ping:E5" not in g.legal_moves()
    assert g.apply("mark:C3").applied and g.apply("mark:C8").applied
    moves = g.legal_moves()
    assert "commit" in moves and "clear" in moves and "unmark:C3" in moves
    assert not any(m.startswith("mark:") for m in moves)  # both markers placed


def test_no_pings_left_means_no_ping_moves():
    g = make("daily_easy")
    budget = g.observation()["budget"]
    tiles = [tile_label(r, c) for r in range(9) for c in range(9)][:budget]
    for t in tiles:
        assert g.apply("ping:" + t).applied
    assert not any(m.startswith("ping:") for m in g.legal_moves())
    assert not g.apply("ping:I9").applied


@pytest.mark.parametrize("bad", [
    "ping:Z9", "ping:A10", "ping:", "ping", "mark:A1", "mark:I9", "unmark:C3", "commit", "clear", "dance", "",
    "ping:E5 ping:E6", None, 7, ["ping:E5"], "ping:5E",
])
def test_illegal_moves_are_rejected_and_change_nothing(bad):
    g = make("daily_easy")
    before = (json.dumps(g.observation(), sort_keys=True), g.text_view(), g.engine.get_state())
    result = g.apply(bad)
    assert result.applied is False and result.error
    after = (json.dumps(g.observation(), sort_keys=True), g.text_view(), g.engine.get_state())
    assert before == after
    assert g.signals()["moves_rejected"] == 1 and g.signals()["moves_applied"] == 0


def test_repeating_a_ping_is_rejected_and_counted_as_a_repeat():
    g = make("daily_easy")
    assert g.apply("ping:E5").applied
    again = g.apply("ping:E5")
    assert not again.applied
    s = g.signals()
    assert s["repeated_moves"] == 1 and s["moves_rejected"] == 1 and s["moves_applied"] == 1
    assert len(g.observation()["pings"]) == 1


def test_case_and_spaces_are_forgiven_and_the_id_is_canonical():
    g = make("daily_easy")
    result = g.apply("  PING:e5 ")
    assert result.applied and result.move == "ping:E5"


def test_the_engine_is_the_second_check():
    """If a pick got past the adapter's list, the engine would still refuse it; the adapter reports that, changes nothing."""
    g = make("daily_easy")
    g.apply("ping:E5")
    g.legal_moves = lambda: ["ping:E5", "mark:A1", "commit"]
    for pick, fragment in (("ping:E5", "already pinged"), ("mark:A1", "outer ring"), ("commit", "Mark exactly")):
        result = g.apply(pick)
        assert not result.applied and "the engine refused it" in result.error and fragment in result.error
    assert len(g.observation()["pings"]) == 1


def test_a_move_that_the_engine_does_not_honour_is_an_adapter_error():
    g = make("daily_easy")
    g.apply("ping:E5")
    g._call = lambda action, **kw: {"ok": True, "error": None, "message": "x", "view": None}
    with pytest.raises(AdapterError):
        g.apply("ping:F5")


def test_commit_wins_with_the_true_layout_and_loses_otherwise():
    g = make("daily_easy")
    n = 9
    truth = [(t // n, t % n) for t in g.engine._cur["puzzle"].transmitters]
    for r, c in truth:
        assert g.apply("mark:" + tile_label(r, c)).applied
    assert g.apply("commit").applied
    out = g.outcome()
    assert out["finished"] and out["won"] and out["pings_used"] == 0 and out["under_par"]
    s = g.signals()
    assert s["par_beaten"] and s["fraction_solved"] == 1.0 and s["pings_vs_par"] == -out["par"]

    g2 = make("daily_easy")
    t = set(g2.engine._cur["puzzle"].transmitters)
    wrong = [cell for cell in range(n * n) if cell // n in range(1, 8) and cell % n in range(1, 8) and cell not in t][:2]
    for cell in wrong:
        g2.apply("mark:" + tile_label(cell // n, cell % n))
    g2.apply("commit")
    s2 = g2.signals()
    assert g2.outcome()["finished"] and not g2.outcome()["won"] and s2["fraction_solved"] == 0.0 and not s2["par_beaten"]


def test_outer_ring_pings_and_unmark_thrash_are_counted():
    g = make("daily_easy")
    g.apply("ping:A1")
    g.apply("ping:E5")
    g.apply("mark:C3")
    g.apply("unmark:C3")
    s = g.signals()
    assert s["boundary_moves"] == 1 and s["repeated_moves"] == 1 and len(s["ping_log"]) == 2


# --------------------------------------------------------------------------- the fake player and the runner

@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("seed", range(6))
def test_fake_player_only_makes_legal_moves_and_finishes(mode, seed):
    g = SignalGame(mode, date=DATE, seed=seed)
    transcript, info = play_game(g, FakePlayer(seed=seed, sloppiness=0.3))
    assert g.is_finished()
    assert g.signals()["moves_rejected"] == 0
    assert info["moves"] <= 40 and info["calls"] == info["moves"]
    assert "RESULT:" in transcript.render()


def test_fake_player_usually_wins_with_no_sloppiness():
    wins = 0
    for seed in range(12):
        g = SignalGame("daily_easy", date="2026-11-%02d" % (1 + seed), seed=seed)
        play_game(g, FakePlayer(seed=seed, sloppiness=0.0))
        wins += g.outcome()["won"]
    assert wins == 12


def test_seeded_replay_is_identical():
    def run():
        g = SignalGame("daily_hard", date=DATE, seed=7)
        t, _ = play_game(g, FakePlayer(seed=7))
        return t.render()
    assert run().encode("utf-8") == run().encode("utf-8")
    other = SignalGame("daily_hard", date=DATE, seed=8)
    assert play_game(other, FakePlayer(seed=8))[0].render() != run()


def test_seeded_replay_is_identical_across_processes():
    cmd = [sys.executable, "-m", "resident.runner", "--mode", "practice", "--date", DATE, "--seed", "3"]
    first = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    second = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    assert first.stdout == second.stdout and b"RESULT:" in first.stdout
    assert first.stderr == b""


def test_a_second_game_in_the_same_process_starts_clean():
    a = SignalGame("daily_easy", date=DATE, seed=1)
    a.apply("ping:E5")
    b = SignalGame("daily_easy", date=DATE, seed=1)
    assert b.observation()["pings"] == [] and b.engine.get_state()["days"] == {}


def test_move_cap_ends_the_game_as_lost():
    g = make("daily_hard")
    transcript, info = play_game(g, FakePlayer(seed=1), max_moves=3)
    out = g.outcome()
    assert info["moves"] == 3 and info["capped"].startswith("move cap")
    assert out["finished"] and not out["won"] and out["capped"]
    assert "ended as lost" in transcript.render()


def test_rejected_picks_count_toward_the_move_cap():
    class Stubborn:
        def choose(self, game):
            return "ping:ZZ"
    g = make("daily_easy")
    _, info = play_game(g, Stubborn(), max_moves=5)
    assert info["moves"] == 5 and info["capped"]
    assert g.signals()["moves_rejected"] == 5


def test_call_budget_cap_ends_the_game():
    g = make("daily_hard")
    budget = CallBudget(4)
    _, info = play_game(g, FakePlayer(seed=1), budget=budget)
    assert info["calls"] == 4 and budget.used == 4 and "model-call cap" in info["capped"]
    assert g.outcome()["finished"]
