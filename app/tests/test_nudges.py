"""QI-47: hint nudges. Only an accepted friend, only for a game the player asked about, once, with no text."""

from datetime import timedelta

from fastapi.testclient import TestClient

import friends
from database import SessionLocal
from main import app
from models import HintNudge, HintWish

client = TestClient(app)


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def befriend(a_name, b_name):
    a, b = signup(a_name), signup(b_name)
    client.put("/users/me/friends/settings", json={"accept_requests": True}, headers=b)
    client.post("/users/me/friends", json={"username": b_name}, headers=a)
    assert client.post(f"/users/me/friends/{a_name}/accept", headers=b).status_code == 200
    return a, b


def wish(headers, game="signal", **body):
    return client.put(f"/users/me/nudges/wishes/{game}", json=body or {"opt_in": True}, headers=headers)


def nudge(headers, name, game="signal"):
    return client.post("/users/me/nudges", json={"username": name, "game": game}, headers=headers)


def overview(headers):
    return client.get("/users/me/nudges", headers=headers).json()


def test_needs_an_account_an_opt_in_and_a_real_game():
    assert client.get("/users/me/nudges").status_code == 401
    assert client.post("/users/me/nudges", json={"username": "x", "game": "signal"}).status_code == 401
    a = signup("nu_new")
    assert wish(a, opt_in=False).status_code == 400
    assert wish(a, "you-are-silly").status_code == 404
    assert overview(a)["wishes"] == []


def test_a_nudge_answers_a_request_and_only_from_a_friend():
    a, b = befriend("nu_helper", "nu_stuck")
    stranger = signup("nu_stranger")
    before = nudge(a, "nu_stuck")
    assert before.status_code == 404
    assert wish(b).status_code == 200
    assert overview(a)["friends"] == [{"username": "nu_stuck", "game": "signal", "date": friends.today(), "sent": False}]
    assert overview(stranger)["friends"] == []
    outsider, missing = nudge(stranger, "nu_stuck"), nudge(stranger, "nu_nobody_here")
    assert outsider.status_code == missing.status_code == 404 and outsider.json() == missing.json() == before.json()
    assert nudge(a, "nu_stuck", "canopy").status_code == 404
    assert nudge(a, "nu_stuck").json() == {"sent": True} == nudge(a, "nu_stuck").json()
    assert overview(a)["friends"][0]["sent"] is True
    assert overview(b)["wishes"] == [{"game": "signal", "date": friends.today(), "from": ["nu_helper"]}]
    client.delete("/users/me/friends/nu_helper", headers=b)
    assert overview(b)["wishes"][0]["from"] == []


def test_three_open_requests_at_most_and_they_expire():
    a, b = befriend("nu_old_a", "nu_old_b")
    for game in ("signal", "canopy", "grid"):
        assert wish(b, game).status_code == 200
    assert wish(b, "tide").status_code == 409
    assert wish(b, "signal").status_code == 200
    db = SessionLocal()
    long_ago = (friends.now_utc().date() - timedelta(days=30)).isoformat()
    for row in db.query(HintWish).all():
        row.day = long_ago
    db.commit()
    db.close()
    assert overview(b)["wishes"] == [] and nudge(a, "nu_old_b").status_code == 404
    assert wish(b, "tide").status_code == 200


def test_cancelling_and_deleting_the_account_remove_the_rows():
    a, b = befriend("nu_del_a", "nu_del_b")
    wish(b, "loop")
    nudge(a, "nu_del_b", "loop")
    assert client.get("/users/me/export", headers=a).json()["hint_nudges"]["nudges_sent"] == 1
    assert client.delete("/users/me/nudges/wishes/loop", headers=b).json()["wishes"] == []
    wish(b, "drift")
    nudge(a, "nu_del_b", "drift")
    client.request("DELETE", "/users/me", json={"confirm_username": "nu_del_b"}, headers=b)
    db = SessionLocal()
    assert db.query(HintWish).filter(HintWish.game_id.in_(["loop", "drift"])).count() == 0
    assert db.query(HintNudge).join(HintWish, HintWish.id == HintNudge.wish_id).filter(HintWish.game_id == "drift").count() == 0
    db.close()
