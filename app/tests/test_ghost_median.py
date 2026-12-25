"""Z-3f: the site-median ghost. GET /stats/games/{game}/ghost: one trace per account, small groups suppressed, only
numbers come back, and the trace rules agree with shared/ghost.py."""

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

import stats
from database import SessionLocal
from main import app
from models import Save, User

client = TestClient(app)
URL = "/stats/games/{}/ghost"


def _shared_ghost():
    path = Path(__file__).resolve().parents[2] / "shared" / "ghost.py"
    spec = importlib.util.spec_from_file_location("shared_ghost_for_median", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def trace(values, turns=None, label="best session"):
    return {"v": 1, "turns": len(values) if turns is None else turns, "values": values, "label": label}


def reset(game):
    db = SessionLocal()
    db.query(Save).filter(Save.game_id == game).delete()
    db.commit()
    db.close()
    stats.cache_clear()


def add(game, data):
    res = client.post("/saves", json={"game_id": game, "save_data": data})
    assert res.status_code == 200, res.text
    stats.cache_clear()


def add_for(user_id, game, data):
    db = SessionLocal()
    db.add(Save(save_code=f"GM-{user_id[:8]}-{db.query(Save).count()}", game_id=game, save_data=data, user_id=user_id))
    db.commit()
    db.close()
    stats.cache_clear()


def make_user(name, is_test=False):
    db = SessionLocal()
    user = db.query(User).filter(User.username == name).first()
    if user is None:
        user = User(username=name, password_hash="x", is_test=is_test)
        db.add(user)
        db.commit()
    uid = user.id
    db.close()
    return uid


def test_unknown_games_and_series_are_not_found():
    assert client.get(URL.format("tide")).status_code == 404
    assert client.get(URL.format("nope")).status_code == 404
    assert client.get(URL.format("canopy") + "?series=funds").status_code == 404


def test_two_traces_are_suppressed_and_three_give_the_median_per_turn():
    reset("canopy")
    add("canopy", {"best_trace": trace([1, 2, 3])})
    add("canopy", {"best_trace": trace([10, 20, 30])})
    body = client.get(URL.format("canopy")).json()
    assert body == {"game_id": "canopy", "series": "standing", "suppressed": True, "min_bucket": 3,
                    "count": None, "trace": None}
    add("canopy", {"best_trace": trace([5, 6, 700])})
    res = client.get(URL.format("canopy"))
    assert res.headers["cache-control"] == "public, max-age=300"
    body = res.json()
    assert body["suppressed"] is False and body["count"] == 3
    assert body["trace"] == {"v": 1, "turns": 3, "values": [5, 6, 30], "label": "site median"}
    reset("canopy")


def test_the_line_stops_where_fewer_than_three_runs_reach():
    reset("canopy")
    for values in ([1] * 10, [2] * 6, [3] * 4, [4] * 2):
        add("canopy", {"best_trace": trace(values)})
    body = client.get(URL.format("canopy")).json()
    assert body["count"] == 4 and body["trace"]["turns"] == 4      # the third longest run
    assert body["trace"]["values"] == [2.5, 2.5, 2, 2]
    reset("canopy")


def test_junk_traces_are_ignored_whole():
    reset("canopy")
    bad = [None, "x", [], {"values": [1, 2]}, trace([1]), trace([1, "2"]), trace([1, True]), trace([1, 1e13]),
           trace([1, 2], turns=1), trace([1, 2], turns=True), trace([1, 2], turns=10 ** 9), trace([1] * 121)]
    for entry in bad:
        add("canopy", {"best_trace": entry})
    add("canopy", {"other": 1})
    assert client.get(URL.format("canopy")).json()["suppressed"] is True
    reset("canopy")


def test_one_account_counts_once_and_test_accounts_not_at_all():
    reset("canopy")
    one = make_user("ghost_median_one")
    for _ in range(4):
        add_for(one, "canopy", {"best_trace": trace([1, 2])})
    add_for(make_user("aitest_ghost_median", is_test=True), "canopy", {"best_trace": trace([1, 2])})
    add_for(make_user("ghost_median_two"), "canopy", {"best_trace": trace([3, 4])})
    assert client.get(URL.format("canopy")).json()["suppressed"] is True
    add_for(make_user("ghost_median_three"), "canopy", {"best_trace": trace([5, 6])})
    body = client.get(URL.format("canopy")).json()
    assert body["count"] == 3 and body["trace"]["values"] == [3, 4]
    reset("canopy")


def test_nested_paths_and_no_text_from_a_save_comes_back():
    reset("grid")
    for n in range(3):
        add("grid", {"career": {"ghost": {"clean": trace([n, n + 1], label="SECRET name")}}})
    res = client.get(URL.format("grid") + "?series=clean")
    assert res.json()["trace"]["values"] == [1, 2] and "SECRET" not in res.text
    assert client.get(URL.format("grid") + "?series=funds").json()["suppressed"] is True
    reset("grid")


def test_long_runs_are_read_the_same_way_as_shared_ghost():
    ghost = _shared_ghost()
    recorder = ghost.Recorder()
    for turn in range(1, 1001):
        recorder.record(turn)
    stored = recorder.trace("best run")
    read = stats.read_trace({"t": stored}, "t")
    assert read is not None and read[0] == 1000
    for turn in (1, 2, 500, 999, 1000):
        assert stats.trace_value(read, turn) == ghost.value_at(stored, turn)
    median = stats.median_trace([read, read, read])
    assert ghost.load(median) == median and len(median["values"]) == stats.TRACE_MAX_LEN
    assert (ghost.MAX_LEN, ghost.MAX_TURNS, ghost.MAX_ABS) == (stats.TRACE_MAX_LEN, stats.TRACE_MAX_TURNS, stats.TRACE_MAX_ABS)
