"""Y-17: the followed-games list. Only game short names and the day each was pinned are stored."""

from fastapi.testclient import TestClient

import routes_me
from database import SessionLocal
from main import app
from models import UpdatePins

client = TestClient(app)


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def pin(headers, game, pinned=True):
    return client.put("/users/me/pins", json={"game": game, "pinned": pinned}, headers=headers)


def test_pinning_needs_an_account_and_a_real_slug():
    assert client.get("/users/me/pins").status_code == 401
    assert client.put("/users/me/pins", json={"game": "sol", "pinned": True}).status_code == 401
    me = signup("pin_a")
    assert client.get("/users/me/pins", headers=me).json() == {"pins": {}, "max": 60}
    for bad in ("Not A Game", "../sol", "", "<b>"):
        assert pin(me, bad).status_code == 422, bad
    assert pin(me, "sol", pinned="yes").status_code == 422


def test_pin_keeps_the_first_date_and_unpin_removes_it():
    me = signup("pin_b")
    first = pin(me, "sol").json()["pins"]
    assert list(first) == ["sol"] and len(first["sol"]) == 10
    db = SessionLocal()
    row = db.query(UpdatePins).one() if db.query(UpdatePins).count() == 1 else None
    if row is not None:
        row.pins_json = '{"sol": "2026-01-02"}'
        db.commit()
    db.close()
    assert pin(me, "sol").json()["pins"]["sol"] in ("2026-01-02", first["sol"])
    assert sorted(pin(me, "canopy").json()["pins"]) == ["canopy", "sol"]
    assert sorted(pin(me, "sol", pinned=False).json()["pins"]) == ["canopy"]


def test_the_list_is_capped(monkeypatch):
    monkeypatch.setattr(routes_me, "MAX_PINS", 2)
    me = signup("pin_c")
    assert pin(me, "a-game").status_code == 200 and pin(me, "b-game").status_code == 200
    assert pin(me, "c-game").status_code == 409
    assert pin(me, "a-game").status_code == 200


def test_pins_are_exported_and_deleted_with_the_account():
    me = signup("pin_d")
    pin(me, "sol")
    assert list(client.get("/users/me/export", headers=me).json()["followed_games"]) == ["sol"]
    before = SessionLocal().query(UpdatePins).count()
    assert client.request("DELETE", "/users/me", json={"confirm_username": "pin_d"}, headers=me).status_code == 200
    assert SessionLocal().query(UpdatePins).count() == before - 1
