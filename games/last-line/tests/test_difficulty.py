"""Easy / Normal / Hard (TODO AN-17) and what a run tells the leaderboard: difficulty changes the starting lives and nothing else."""

import json
from pathlib import Path

import game as entry
import campaign
import run as run_mod
import waves

PLANS = json.loads((Path(__file__).parent / "plans.json").read_text(encoding="utf-8"))


def act(game, action, **more):
    return game.dispatch(dict(more, action=action))


def test_normal_is_the_game_as_designed_and_the_others_only_move_the_lives():
    normal, easy, hard = (run_mod.Run("LASTLINE-START", difficulty=d) for d in ("normal", "easy", "hard"))
    assert normal.lives == waves.START_LIVES
    assert hard.lives < normal.lives < easy.lives
    assert normal.gold == easy.gold == hard.gold
    assert normal.wave_spec(9) == easy.wave_spec(9) == hard.wave_spec(9)
    assert run_mod.Run(difficulty="nightmare").difficulty == "normal"


def test_every_stored_three_star_plan_still_earns_three_stars_on_every_difficulty():
    for level in campaign.ORDER:
        for difficulty in run_mod.DIFFICULTIES:
            run = run_mod.level_run(level, difficulty)
            for actions in PLANS[level]:
                for kind, pad, tower in actions:
                    ok = run.build(pad, tower)[0] if kind == "build" else run.upgrade(pad)[0]
                    assert ok, (level, difficulty, kind, pad)
                run.send()
            assert run.over == "won", (level, difficulty)
            assert campaign.stars_for(run.lives, run.max_lives) == 3, (level, difficulty)


def test_an_untouched_run_takes_the_choice_and_a_started_one_keeps_its_own():
    game = entry.Game()
    view = act(game, "difficulty", level="hard")
    assert view["run"]["difficulty"] == "hard" and view["run"]["lives"] == run_mod.lives_for(waves.START_LIVES, "hard")
    pad = sorted(game.run.maze.pads)[0]
    act(game, "build", pad=pad, kind="thorn")
    view = act(game, "difficulty", level="easy")
    assert view["difficulty"] == "easy" and view["run"]["difficulty"] == "hard" and "next run" in view["message"]
    view = act(game, "new")
    assert view["run"]["difficulty"] == "easy" and view["run"]["lives"] == run_mod.lives_for(waves.START_LIVES, "easy")
    assert not act(game, "difficulty", level="silly")["ok"]


def test_the_difficulty_of_a_run_survives_a_save_and_an_old_save_is_normal():
    game = entry.Game()
    act(game, "difficulty", level="hard")
    act(game, "level", level=campaign.ORDER[0])
    act(game, "send")
    saved = json.loads(json.dumps(game.to_dict()))
    assert saved["run"]["difficulty"] == "hard"
    other = entry.Game()
    other.load(saved)
    assert other.run.difficulty == "hard" and other.run.lives == game.run.lives and other.run.max_lives == game.run.max_lives
    old = dict(saved, run={k: v for k, v in saved["run"].items() if k != "difficulty"})
    other.load(old)
    assert other.run.difficulty == "normal"


def test_survived_counts_only_the_waves_the_run_got_through():
    run = run_mod.Run("LASTLINE-START")
    assert run.survived() == 0
    while not run.over:
        run.send()                                  # no towers: the line falls
    assert run.survived() == run.wave - 2
    game = entry.Game()
    game.run = run
    assert game.view()["run"]["survived"] == run.survived()
