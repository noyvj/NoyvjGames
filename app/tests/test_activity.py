"""Y-11: the community activity feed."""

from fastapi.testclient import TestClient

import activity
from main import app

client = TestClient(app)


def signup(name):
    token = client.post("/auth/signup", json={"username": name, "password": "pw"}).json()["bearer_token"]
    return {"Authorization": "Bearer " + token}


def save(game, headers=None, achievements=()):
    res = client.post("/saves", json={"game_id": game, "save_data": {"achievements_earned": list(achievements), "note": "secret words"}},
                      headers=headers or {})
    assert res.status_code == 200, res.text
    if headers:   # an account's save is one it claimed
        assert client.post("/saves/%s/claim" % res.json()["save_code"], headers=headers).status_code == 200
    return res.json()


def lines(kind=None):
    activity.clear_cache()
    body = client.get("/activity").json()
    assert body["days"] == 7
    return [x for x in body["lines"] if kind is None or x["kind"] == kind]


def test_counts_are_anonymous_and_small_groups_are_left_out():
    for _ in range(3):
        save("feed-counted")
    for _ in range(2):
        save("feed-small")
    counted = [x for x in lines("saves") if x["game"].startswith("feed-")]
    assert counted == [{"kind": "saves", "game": "feed-counted", "count": 3}]
    assert "secret words" not in client.get("/activity").text


def test_a_player_is_named_only_after_switching_it_on_and_only_once():
    amy = signup("feed_amy")
    save("canopy", amy, ["first_clear", "first_replant"])
    save("tide", amy)
    assert [x for x in lines("player") if x["username"] == "feed_amy"] == []
    assert client.get("/users/me/activity", headers=amy).json() == {"show_username": False}
    assert client.put("/users/me/activity", json={"show_username": True}, headers=amy).json() == {"show_username": True}
    mine = [x for x in client.get("/activity").json()["lines"] if x.get("username") == "feed_amy"]
    assert len(mine) == 1 and mine[0]["game"] in ("canopy", "tide") and mine[0]["profile"] is False and len(mine[0]["day"]) == 10
    assert set(mine[0]) == {"kind", "username", "game", "day", "achievements", "profile"}
    assert client.get("/users/me/export", headers=amy).json()["activity_feed"] == {"show_username": True}
    client.put("/users/me/activity", json={"show_username": False}, headers=amy)
    assert [x for x in client.get("/activity").json()["lines"] if x.get("username") == "feed_amy"] == []


def test_deleting_the_account_removes_the_line_and_the_setting_needs_a_session():
    ben = signup("feed_ben")
    save("grid", ben)
    client.put("/users/me/activity", json={"show_username": True}, headers=ben)
    assert any(x.get("username") == "feed_ben" for x in client.get("/activity").json()["lines"])
    assert client.request("DELETE", "/users/me", json={"confirm_username": "feed_ben"}, headers=ben).status_code == 200
    assert not any(x.get("username") == "feed_ben" for x in client.get("/activity").json()["lines"])
    assert client.get("/users/me/activity").status_code == 401
    assert client.put("/users/me/activity", json={"show_username": True}).status_code == 401
    cat = signup("feed_cat")
    assert client.put("/users/me/activity", json={"show_username": "yes"}, headers=cat).status_code == 422
