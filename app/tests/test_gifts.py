"""QI-48: keepsake gifts. Opt-in to receive, friends only, only what you have collected, one a day."""

from fastapi.testclient import TestClient

import friends
from database import SessionLocal
from main import app
from models import KeepsakeGift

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


def collect(headers, game, earned=("first",)):
    res = client.put(f"/users/me/saves/{game}/slots/1", json={"save_data": {"achievements_earned": list(earned)}}, headers=headers)
    assert res.status_code == 200, res.text


def receive(headers, on=True):
    return client.put("/users/me/gifts/settings", json={"accept_gifts": on}, headers=headers)


def give(headers, name, game="canopy"):
    return client.post("/users/me/gifts", json={"username": name, "game": game}, headers=headers)


def mine(headers):
    return client.get("/users/me/gifts", headers=headers).json()


def test_needs_an_account_and_receiving_starts_off():
    assert client.get("/users/me/gifts").status_code == 401
    assert client.post("/users/me/gifts", json={"username": "x", "game": "sol"}).status_code == 401
    a = signup("gi_new")
    assert mine(a) == {"accept_gifts": False, "keepsakes": [], "sent_today": False, "friends": [], "received": []}


def test_only_collected_keepsakes_only_to_willing_friends():
    a, b = befriend("gi_giver", "gi_taker")
    stranger = signup("gi_stranger")
    receive(stranger)
    collect(a, "canopy")
    collect(a, "grid", earned=())
    assert mine(a)["keepsakes"] == [{"game": "canopy", "keepsake": "a seedling"}]
    closed, not_friend, nobody = give(a, "gi_taker"), give(a, "gi_stranger"), give(a, "gi_nobody_here")
    assert closed.status_code == not_friend.status_code == nobody.status_code == 404
    assert closed.json() == not_friend.json() == nobody.json()
    receive(b)
    assert mine(a)["friends"] == ["gi_taker"]
    assert give(a, "gi_taker", "grid").status_code == 403
    assert give(a, "gi_taker", "be-rude").status_code == 404
    assert give(a, "gi_taker").status_code == 200


def test_one_a_day_even_after_it_is_put_away():
    a, b = befriend("gi_daily_a", "gi_daily_b")
    collect(a, "sol")
    receive(b)
    assert give(a, "gi_daily_b", "sol").json()["sent_today"] is True
    got = mine(b)["received"]
    assert [(g["from"], g["keepsake"], g["date"]) for g in got] == [("gi_daily_a", "a pocket sun", friends.today())]
    assert client.delete(f"/users/me/gifts/{got[0]['id']}", headers=a).status_code == 404    # not the sender's
    assert client.delete(f"/users/me/gifts/{got[0]['id']}", headers=b).json()["received"] == []
    assert give(a, "gi_daily_b", "sol").status_code == 409
    db = SessionLocal()
    db.query(KeepsakeGift).filter(KeepsakeGift.id == got[0]["id"]).one().day = "2000-01-01"
    db.commit()
    db.close()
    assert give(a, "gi_daily_b", "sol").status_code == 200


def test_export_and_account_deletion_cover_gifts():
    a, b = befriend("gi_exp_a", "gi_exp_b")
    collect(a, "loop")
    receive(b)
    give(a, "gi_exp_b", "loop")
    assert client.get("/users/me/export", headers=a).json()["keepsakes"]["sent"] == [{"game": "loop", "date": friends.today()}]
    client.request("DELETE", "/users/me", json={"confirm_username": "gi_exp_a"}, headers=a)
    assert mine(b)["received"] == []
    db = SessionLocal()
    assert db.query(KeepsakeGift).filter(KeepsakeGift.game_id == "loop").count() == 0
    db.close()
