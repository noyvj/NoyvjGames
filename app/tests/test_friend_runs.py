"""FY-55: run codes shared with friends, and the server's run-code check pinned to shared/run_code.py."""

import random
import sys
from pathlib import Path

from fastapi.testclient import TestClient

import friend_runs
from main import app

sys.path.append(str(Path(__file__).resolve().parents[2] / "shared"))
import run_code  # noqa: E402

client = TestClient(app)


def signup(name):
    token = client.post("/auth/signup", json={"username": name, "password": "pw"}).json()["bearer_token"]
    return {"Authorization": "Bearer " + token}


def befriend(one, one_name, two, two_name):
    client.put("/users/me/friends/settings", json={"accept_requests": True}, headers=two)
    assert client.post("/users/me/friends", json={"username": two_name}, headers=one).status_code == 200
    assert client.post("/users/me/friends/%s/accept" % one_name, headers=two).status_code == 200


def code(game="tide", score=4210, **extra):
    return run_code.encode(dict({"game": game, "score": score}, **extra))


def test_the_server_check_accepts_every_code_the_shared_module_makes():
    rng = random.Random(7)
    for game in friend_runs.GAMES:
        for _ in range(40):
            fields = {"game": game}
            if rng.random() < 0.5:
                fields["seed"] = "%s-K7F2Q" % friend_runs.prefix_for(game)
            if rng.random() < 0.7:
                fields["mode"] = rng.choice(["hard", "ghost", "takeover", "a1"])
            if rng.random() < 0.7:
                fields["score"] = rng.choice([0, 1, 4210, run_code.MAX_VALUE])
                fields["stats"] = [rng.randrange(1000) for _ in range(rng.randrange(3))]
            if rng.random() < 0.3:
                fields["data"] = [rng.randrange(256) for _ in range(rng.choice([1, 40, run_code.MAX_DATA]))]
            made = run_code.encode(fields)
            assert friend_runs.parse(made) == (game, made)
            assert friend_runs.parse("  " + made.lower() + "\n") == (game, made)


def test_the_server_check_agrees_with_the_shared_module_on_damaged_codes():
    rng = random.Random(11)
    base = code(seed="TIDE-K7F2Q", mode="hard", stats=[3, 9])
    for _ in range(600):
        chars = list(base)
        for _ in range(rng.choice([1, 1, 2])):
            chars[rng.randrange(len(chars))] = rng.choice(run_code.B32 + "-UO")
        text = "".join(chars)
        theirs = run_code.decode(text)
        ours = friend_runs.parse(text)
        if theirs["ok"] and theirs["game"] == "TIDE":
            assert ours == ("tide", theirs["code"])
        else:
            assert ours is None


def test_junk_and_games_without_run_codes_are_refused():
    for bad in (None, 5, "", "hello there", "RUN-TIDE-", "RUN-TIDE-AAAAA-AAA", "x" * 5000,
                run_code.encode({"game": "canopy", "score": 1}), "REPLAY-TIDE-AAAA-BBBB"):
        assert friend_runs.parse(bad) is None


def test_share_then_only_accepted_friends_see_it_and_it_can_be_removed():
    amy, ben, cat = signup("runs_amy"), signup("runs_ben"), signup("runs_cat")
    befriend(amy, "runs_amy", ben, "runs_ben")
    made = code()
    res = client.put("/users/me/friend-runs", json={"code": made.lower()}, headers=amy)
    assert res.status_code == 200 and res.json() == {"game": "tide", "code": made}

    seen = client.get("/users/me/friend-runs", headers=ben).json()
    assert seen["mine"] == [] and [(f["username"], f["game"], f["code"]) for f in seen["friends"]] == [("runs_amy", "tide", made)]
    assert client.get("/users/me/friend-runs", headers=cat).json() == {"mine": [], "friends": []}
    assert client.get("/users/me/friend-runs?game=grid", headers=ben).json()["friends"] == []
    assert client.get("/users/me/friend-runs?game=nope", headers=ben).status_code == 404
    assert client.get("/users/me/friend-runs").status_code == 401

    newer = code(score=9)   # sharing again replaces the one row, a lower score included
    client.put("/users/me/friend-runs", json={"code": newer}, headers=amy)
    assert [m["code"] for m in client.get("/users/me/friend-runs", headers=amy).json()["mine"]] == [newer]
    assert client.get("/users/me/export", headers=amy).json()["shared_runs"][0]["code"] == newer

    assert client.delete("/users/me/friend-runs/tide", headers=amy).json() == {"removed": True}
    assert client.delete("/users/me/friend-runs/tide", headers=amy).status_code == 404
    assert client.get("/users/me/friend-runs", headers=ben).json()["friends"] == []


def test_unfriending_hides_runs_and_deleting_the_account_removes_them():
    dee, eli = signup("runs_dee"), signup("runs_eli")
    befriend(dee, "runs_dee", eli, "runs_eli")
    client.put("/users/me/friend-runs", json={"code": code("grid", mode="scen")}, headers=dee)
    assert len(client.get("/users/me/friend-runs", headers=eli).json()["friends"]) == 1
    client.delete("/users/me/friends/runs_dee", headers=eli)
    assert client.get("/users/me/friend-runs", headers=eli).json()["friends"] == []
    res = client.request("DELETE", "/users/me", json={"confirm_username": "runs_dee"}, headers=dee)
    assert res.json()["removed"]["shared_runs"] == 1


def test_a_bad_code_is_refused_and_sharing_is_rate_limited():
    fay = signup("runs_fay")
    assert client.put("/users/me/friend-runs", json={"code": "meet me at noon"}, headers=fay).status_code == 422
    assert client.put("/users/me/friend-runs", json={"code": "R" * 3000}, headers=fay).status_code == 422
    statuses = [client.put("/users/me/friend-runs", json={"code": code()}, headers=fay).status_code for _ in range(125)]
    assert statuses[0] == 200 and statuses[-1] == 429
