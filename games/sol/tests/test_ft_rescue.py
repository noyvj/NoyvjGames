"""R4-SO-13 rescue worlds: each one is proved solvable by trying every order of building and running."""
import json


def _solve(m, rescue, limit=40):
    start = m.fresh_attempt(rescue)
    frontier, seen = [(start, [])], set()
    while frontier:
        run, path = frontier.pop(0)
        if m.solved(rescue, run):
            return path
        moves = [(i, m.build_part(rescue, run, i)) for i in range(len(rescue["parts"]))] + [("run", m.run_cycle(rescue, run))]
        for move, after in moves:
            if after is None or after["cycles"] > limit:
                continue
            key = (after["stock"], after["eco"], tuple(after["built"]))
            if key not in seen:
                seen.add(key)
                frontier.append((after, path + [move]))
    return None


def test_every_rescue_can_be_done(game_env):
    m = game_env.module
    assert len(m.RESCUES) == 6
    for rescue in m.RESCUES:
        path = _solve(m, rescue)
        assert path, rescue["id"]
        assert sum(1 for p in path if p != "run") >= 2, rescue["id"]


def test_playing_the_found_way_records_it_and_retry_is_free(game_env):
    m = game_env.module
    rescue = m.RESCUES[0]
    m.ft_action("rescue", "open", rescue["id"])
    for move in _solve(m, rescue):
        action = ("cycle", "") if move == "run" else ("build", str(move))
        assert json.loads(m.ft_action("rescue", *action))["ok"]
    assert m.get_state()["rescues"] == ["ceres"]
    m.ft_action("rescue", "open", rescue["id"])
    assert json.loads(m.ft_data("rescue"))["run"]["cycles"] == 0
