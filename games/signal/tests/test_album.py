"""R4-PU-1: the pattern album. Layouts are filed when a puzzle ends, saved in a ledger and rebuilt for older saves."""
import json

import signal_ledger as ledger_mod


def album(g):
    return g.call("collection")["collection"]["album"]


def pages(g):
    return {p["id"]: p["count"] for p in album(g)["pages"]}


def test_the_shapes_are_recognised():
    of = ledger_mod.patterns_of
    assert of([(2, 1), (2, 5)]) == ["row_pair"]
    assert of([(1, 1), (4, 4)]) == ["diagonal_pair"]
    assert of([(1, 1), (2, 3)]) == ["knight_pair"]
    assert "far_pair" in of([(1, 1), (7, 7)])
    assert "line" in of([(1, 1), (1, 3), (1, 6)])
    assert "right_triangle" in of([(1, 1), (5, 1), (5, 4)])
    assert "rectangle" in of([(1, 1), (1, 5), (4, 1), (4, 5)])
    assert "slanted_box" in of([(1, 2), (1, 6), (4, 1), (4, 5)])
    assert "line_plus_one" in of([(2, 1), (2, 2), (2, 3), (5, 6)])


def test_every_page_can_be_filled_from_real_puzzles(game):
    """Easy to 100%: each of the twelve pages turns up on some practice board."""
    found = set()
    letters = game.CODE_ALPHABET
    for preset, letter in (("easy", "E"), ("hard", "H")):
        board = game.board_for(preset)
        for i in range(400):
            code = "P-%s%s%s%sAA" % (letter, letters[i % 32], letters[(i // 32) % 32], letters[(i * 7) % 32])
            seed = game.practice_seed(preset, code)
            cells = game.puzzle_for_seed(preset, seed).transmitters
            found |= set(ledger_mod.patterns_of([(t // board.n, t % board.n) for t in cells]))
            if len(found) == len(ledger_mod.PATTERN_IDS):
                return
    assert found == set(ledger_mod.PATTERN_IDS)


def test_a_finished_puzzle_is_filed_once_won_or_lost(g):
    g.call("boot")
    assert album(g)["found"] == 0 and "ledger" not in g.m.get_state()
    g.win_current()
    first = pages(g)
    assert sum(first.values()) > 0 and max(first.values()) == 1
    assert len(g.m.get_state()["ledger"]) == 1
    g.call("open", date=g.set_day(0), mode="hard")
    g.lose_current()
    assert len(g.m.get_state()["ledger"]) == 2


def test_an_unfinished_puzzle_is_not_filed(g):
    g.call("boot")
    g.call("ping", r=4, c=4)
    assert album(g)["found"] == 0


def test_the_album_survives_a_save_and_merges_without_double_counting(g):
    g.call("boot")
    g.win_current()
    saved = json.loads(json.dumps(g.m.get_state()))
    counts = pages(g)
    assert g.m.load_state(saved)
    assert pages(g) == counts
    g.m.reset_engine()
    g.call("boot")
    assert g.m.load_state(saved) and pages(g) == counts


def test_an_older_save_files_its_won_days_again(g):
    g.call("boot")
    g.win_current()
    saved = json.loads(json.dumps(g.m.get_state()))
    counts = pages(g)
    del saved["ledger"]
    g.m.reset_engine()
    g.call("boot")
    assert g.m.load_state(saved)
    assert pages(g) == counts


def test_junk_in_the_ledger_is_dropped(g):
    g.call("boot")
    junk = {"D:2026-09-27:easy": {"p": ["row_pair", "nonsense"], "won": 1, "par": "yes", "mode": "easy"},
            "D:2026-13-99:easy": {"p": [], "mode": "easy"}, "X": {}, "P:P-E00000": "no"}
    assert ledger_mod.clean_ledger(junk) == {
        "D:2026-09-27:easy": {"p": ["row_pair"], "won": False, "par": False, "mode": "easy"}}
    assert ledger_mod.clean_ledger(None) == {}
