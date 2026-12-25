"""R4-PS-22 Other Stars: seeded, repeatable and always finishable."""
import json


def _play(m, run):
    worlds = m.system(run["seed"])
    for _cycle in range(1500):
        if m.complete(run):
            return run["cycles"]
        for i in range(m.open_count(run)):
            eco, terra, miners, recyclers = run["w"][i]
            heal = worlds[i]["heal"]
            if recyclers == 0:
                m.star_build(run, i, "recycler")
            elif miners < 3 and recyclers * heal >= (miners + 1) * 10 and eco >= 70:
                m.star_build(run, i, "miner")
            elif recyclers * heal < miners * 10:
                m.star_build(run, i, "recycler")
        m.cycle(run)
    return None


def test_the_same_name_gives_the_same_eight_worlds(game_env):
    m = game_env.module
    assert m.system("kestrel") == m.system("KES-TREL") != m.system("kestrel2")
    assert len({w["name"] for w in m.system("sol")}) >= 6 and len(m.system("sol")) == 8


def test_systems_can_be_finished_and_the_best_is_kept(game_env):
    m = game_env.module
    for seed in ("A", "SOL", "KESTREL", "ZZZZZZZZZZZZ", "42"):
        assert _play(m, m.new_run(seed)), seed
    act = lambda a, x="": json.loads(m.ft_action("stars", a, x))["ok"]
    assert act("start", "") is False and act("start", "Vega 9")
    run = m.get_state()["stars_run"]
    assert run["seed"] == "VEGA9"
    assert act("build", "0:miner") and act("run", "5")
    m.load_state(m.get_state())
    assert m.get_state()["stars_run"]["cycles"] == 5
