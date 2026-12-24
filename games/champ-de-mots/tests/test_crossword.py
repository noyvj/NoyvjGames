"""L-6: the daily mots croises."""

import random


def _cw(env):
    import champ_crossword

    return champ_crossword


def test_words_are_plain_letters_without_article_or_accents(game_env):
    cw = _cw(game_env)
    assert cw.crossword_word("le café") == "CAFE"
    assert cw.crossword_word("la sœur") == "SOEUR"
    assert cw.crossword_word("l'école") == "ECOLE"
    assert cw.crossword_word("Comment ça va ?") is None
    assert cw.crossword_word("un") is None


def test_every_layout_is_consistent_and_small(game_env):
    cw = _cw(game_env)
    words = [cw.crossword_word(p.items[0]["fr"]) for p in cw.candidate_plots("2026-01-01")]
    for seed in range(40):
        rng = random.Random(seed)
        sample = rng.sample(words, 30)
        placed, rows, cols = cw.build_layout(sample)
        assert 4 <= len(placed) <= cw.WORDS_MAX and rows <= cw.GRID_MAX and cols <= cw.GRID_MAX
        grid = {}
        for e in placed:
            assert sample[e["index"]] == e["word"]
            for i, letter in enumerate(e["word"]):
                cell = (e["row"], e["col"] + i) if e["across"] else (e["row"] + i, e["col"])
                assert grid.setdefault(cell, letter) == letter
        # every run of two or more letters in the finished grid is exactly one of the placed words
        runs = []
        for across in (True, False):
            step = (0, 1) if across else (1, 0)
            for (r, c) in grid:
                if (r - step[0], c - step[1]) in grid:
                    continue
                word, rr, cc = "", r, c
                while (rr, cc) in grid:
                    word, rr, cc = word + grid[(rr, cc)], rr + step[0], cc + step[1]
                if len(word) > 1:
                    runs.append((r, c, across, word))
        assert sorted(runs) == sorted((e["row"], e["col"], e["across"], e["word"]) for e in placed)


def test_the_puzzle_is_one_per_day_and_the_same_all_day(game_env, monkeypatch):
    cw = _cw(game_env)
    monkeypatch.setattr(cw, "study_today", lambda: "2026-03-01")
    cw.ensure_puzzle()
    first = list(cw.puzzle["plots"])
    cw.ensure_puzzle()
    assert cw.puzzle["plots"] == first
    cw.puzzle["date"] = None
    cw.ensure_puzzle()
    assert cw.puzzle["plots"] == first
    monkeypatch.setattr(cw, "study_today", lambda: "2026-03-02")
    cw.ensure_puzzle()
    assert cw.puzzle["plots"] != first


def test_solving_the_grid_counts_and_survives_a_save(game_env, monkeypatch):
    cw, module = _cw(game_env), game_env.module
    monkeypatch.setattr(cw, "study_today", lambda: "2026-03-01")
    game_env.elements["crossword-toggle-button"].dispatch("click", None)
    assert game_env.elements["crossword-panel"].hidden is False
    ids = list(cw.puzzle["plots"])
    assert cw.check_word(ids[0], "zzzz") is False
    for plot_id in ids:
        cw.give_hint(plot_id)
        assert cw.check_word(plot_id, module.state.plots_by_id[plot_id].items[0]["fr"]) is True
    assert cw.is_complete() and cw.puzzle["finished"] == 1
    entry = module.practice_ledger["crossword"]
    assert entry["correct"] == len(ids) and entry["total"] == len(ids) + 1
    saved = module.get_state()
    game_env.elements["crossword-toggle-button"].dispatch("click", None)  # close: an open panel draws a fresh grid
    module.load_state({"version": 1, "current_day": 0, "plots": {}})
    assert cw.crossword_state() is None and "crossword" not in module.get_state()
    module.load_state(saved)
    assert cw.puzzle["plots"] == ids and cw.puzzle["solved"] == set(ids) and cw.puzzle["finished"] == 1


def test_without_a_readable_date_there_is_still_one_puzzle(game_env):
    cw = _cw(game_env)
    cw.ensure_puzzle()
    assert cw.puzzle["date"] == "1970-01-01" and cw.puzzle["plots"]


def test_a_damaged_save_is_ignored(game_env):
    cw, module = _cw(game_env), game_env.module
    for bad in ("x", [], {"date": "2026-01-01", "plots": ["nope"]}, {"date": "soon", "plots": []},
                {"finished": -3, "date": "2026-01-01", "plots": [5]}):
        module.load_state({"version": 1, "current_day": 0, "plots": {}, "crossword": bad})
        assert cw.puzzle["plots"] == [] and cw.puzzle["finished"] == 0


def test_the_clock_counts_only_while_open(game_env):
    cw, module = _cw(game_env), game_env.module
    game_env.elements["crossword-toggle-button"].dispatch("click", None)
    for _ in range(5):
        module.clock_tick()
    assert cw.elapsed_seconds() == 5
    game_env.elements["crossword-toggle-button"].dispatch("click", None)
    for _ in range(5):
        module.clock_tick()
    assert cw.elapsed_seconds() == 5
