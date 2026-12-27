"""Keeper's Table's own rules: legal moves, the keeper's play, and a proof that every game can be won and the keeper never lets a slip go."""

from functools import lru_cache

import levels
import play
import rules


def brute_turns(level):
    """The fewest turns that beat this keeper, trying every turn you could take."""
    keeper = play.Solver(level)

    @lru_cache(maxsize=None)
    def turns(state):
        best = None
        for move in play.legal(level, state):
            after = play.apply(level, state, move)
            if play.over(after):
                value = None if level.get("sour") else 1
            else:
                answered = play.apply(level, after, keeper.reply(after))
                if play.over(answered):
                    value = 1 if level.get("sour") else None
                else:
                    more = turns(answered)
                    value = None if more is None else 1 + more
            if value is not None and (best is None or value < best):
                best = value
        return best

    return turns(play.start_state(level))


def test_every_game_can_be_won_in_its_par_and_no_faster():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            assert brute_turns(level) == level["par"], level["id"]
            done = rules.answer(level, rules.start(level))
            assert rules.solved(level, done) and len(done["you"]) == level["par"], level["id"]
            total += 1
    assert total == 20


def test_the_keeper_always_takes_a_slip():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            keeper = play.Solver(level)
            start = play.start_state(level)
            for move in play.legal(level, start):
                after = play.apply(level, start, move)
                if keeper.wins(after) and not play.over(after):
                    assert not keeper.wins(play.apply(level, after, keeper.reply(after))), (level["id"], move)


def test_moves_skittles_and_refusals():
    level = {"id": "t", "kind": "pins", "rows": [3, 2], "takes": None, "sour": False}
    state = play.start_state(level)
    assert (0, 2) in play.legal(level, state) and (2, 2) not in play.legal(level, state) and (3, 2) in play.legal(level, state)
    assert play.apply(level, state, (1, 2)) == ((1, 0, 0), (1, 1))
    assert rules.describe(level, (3, 2)) == "skittles 1 and 2 on shelf 2"
    first = rules.CHAPTERS[0]["levels"][0]
    work = rules.start(first)
    moved, words = rules.move(first, work, {"do": "take", "at": 0, "n": 1})
    assert moved["you"] == [[0, 1]] and "keeper" in words and work["you"] == []
    for bad in ({"do": "take", "at": 0, "n": 7}, {"do": "take", "at": 1, "n": 1}, {"do": "take", "at": 0, "n": True}, {"do": "put", "at": 0, "n": 1}):
        assert rules.move(first, work, bad)[0] is None, bad
    assert rules.clean(first, {"you": [[0, 9]]}) is None
    done = rules.answer(first, work)
    assert rules.move(first, done, {"do": "take", "at": 0, "n": 1})[0] is None


def test_losing_is_possible_and_the_suggestion_says_so():
    level = rules.CHAPTERS[0]["levels"][0]
    work, _ = rules.move(level, rules.start(level), {"do": "take", "at": 0, "n": 2})
    while rules.solver(level).replay(work["you"])[2] == "yours":
        state = rules.solver(level).replay(work["you"])[0]
        work, _ = rules.move(level, work, {"do": "take", "at": 0, "n": 1})
        assert state
    assert not rules.solved(level, work)
    assert "Undo" in rules.hint(level, work)["nudge"]
