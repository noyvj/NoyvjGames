"""R4-PC-13: the shared grove. Joining by code, each player's half, help across the border, the daily allowance, what
one player is told about the other, leaving, account export and deletion."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

import grove
import rate_limits
from database import SessionLocal
from main import app
from models import GroveMember, GroveWorld

client = TestClient(app)
START = date(2026, 12, 26)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    now = {"day": START}
    monkeypatch.setattr(grove, "today", lambda: now["day"])
    return now


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def make(headers):
    res = client.post("/users/me/grove", json={"opt_in": True}, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


def join(headers, code):
    return client.post("/users/me/grove/join", json={"code": code, "opt_in": True}, headers=headers)


def act(headers, world, action, plot):
    return client.post(f"/users/me/grove/{world['id']}/act", json={"action": action, "plot": plot}, headers=headers)


def send(headers, world, kind, plot):
    return client.post(f"/users/me/grove/{world['id']}/help", json={"kind": kind, "plot": plot}, headers=headers)


def pair(name):
    a, b = signup(name + "_a"), signup(name + "_b")
    world = make(a)
    assert join(b, world["code"]).status_code == 200
    return a, b, world


def test_each_player_owns_a_half_and_three_moves_a_day(clock):
    a, b, world = pair("grove_half")
    assert [grove.owner_seat(i) for i in (0, 1, 2, 3)] == [1, 1, 2, 2]
    assert act(a, world, "plant", 2).status_code == 422          # the partner's half
    assert act(b, world, "plant", 1).status_code == 422
    assert act(a, world, "tend", 1).status_code == 422           # bare: nothing to tend
    for action in ("plant", "tend", "tend"):
        assert act(a, world, action, 1).status_code == 200
    out = act(a, world, "plant", 4)
    assert out.status_code == 409
    clock["day"] = START + timedelta(days=1)
    after = act(a, world, "plant", 4).json()
    assert after["acts_left"] == 2 and after["grown"] == 1 and after["plots"][1]["growth"] == 3


def test_help_crosses_the_border_once_a_day_and_both_sides_count_it(clock):
    a, b, world = pair("grove_help")
    assert send(a, world, "water", 0).status_code == 422         # your own half
    assert send(a, world, "nest", 3).status_code == 422          # not grown
    out = send(a, world, "water", 3).json()
    assert out["helps_sent"] == 1 and out["helps_left"] == 0 and out["plots"][3]["growth"] == 2
    assert send(a, world, "seedling", 2).status_code == 409
    seen = client.get("/users/me/grove", headers=b).json()["groves"][0]
    assert seen["helps_received"] == 1 and seen["log"][-1] == {
        "day": START.isoformat(), "who": "partner", "action": "water", "plot_name": "D1"}
    clock["day"] = START + timedelta(days=1)
    assert send(a, world, "seedling", 2).status_code == 200
    act(b, world, "tend", 3)
    clock["day"] = START + timedelta(days=2)
    assert send(a, world, "nest", 3).json()["plots"][3]["nest"] is True


def test_no_help_before_a_partner_joins():
    a = signup("grove_alone")
    assert send(a, make(a), "water", 3).status_code == 422


def test_opt_in_codes_full_groves_and_the_limits():
    a, b, world = pair("grove_join")
    c = signup("grove_join_c")
    assert client.post("/users/me/grove", json={}, headers=a).status_code == 400
    assert client.post("/users/me/grove", json={"opt_in": True, "name": "x"}, headers=a).status_code == 422
    assert join(c, world["code"]).status_code == 404             # full
    assert join(c, "nonsense").status_code == 404
    assert client.post("/users/me/grove/join", json={"code": world["code"]}, headers=c).status_code == 400
    assert client.post("/users/me/grove", json={"opt_in": True}).status_code == 401
    assert act(c, world, "plant", 1).status_code == 404          # not a member
    for _ in range(2):
        make(a)
    assert client.post("/users/me/grove", json={"opt_in": True}, headers=a).status_code == 409
    for _ in range(rate_limits.GROVE_WRITE_LIMITER.max_failures):
        last = act(b, world, "tend", 3)
    assert act(b, world, "tend", 3).status_code == 429 and last.status_code in (200, 409, 422, 429)


def test_neither_player_is_named_to_the_other():
    a, b, world = pair("grove_secret")
    act(a, world, "plant", 1)
    send(b, world, "water", 0)
    for headers in (a, b):
        text = client.get("/users/me/grove", headers=headers).text
        assert "grove_secret" not in text and "user_id" not in text
    db = SessionLocal()
    try:
        stored = db.query(GroveWorld).filter(GroveWorld.id == world["id"]).one()
        assert set(stored.state) == {"plots", "log", "helps"}
    finally:
        db.close()


def test_leaving_frees_the_seat_under_a_new_code_and_an_empty_grove_goes():
    a, b, world = pair("grove_leave")
    assert client.delete(f"/users/me/grove/{world['id']}", headers=b).json() == {"left": True}
    mine = client.get("/users/me/grove", headers=a).json()["groves"][0]
    assert mine["code"] and mine["code"] != world["code"] and not mine["partner_joined"]
    assert client.delete(f"/users/me/grove/{world['id']}", headers=a).status_code == 200
    db = SessionLocal()
    try:
        assert db.query(GroveWorld).filter(GroveWorld.id == world["id"]).count() == 0
        assert db.query(GroveMember).filter(GroveMember.grove_id == world["id"]).count() == 0
    finally:
        db.close()


def test_export_and_account_deletion():
    a, b, world = pair("grove_export")
    block = client.get("/users/me/export", headers=a).json()["shared_groves"]
    assert len(block) == 1 and "id" not in block[0] and "grove_export_b" not in str(block)
    res = client.request("DELETE", "/users/me", json={"confirm_username": "grove_export_a"}, headers=a)
    assert res.status_code == 200 and res.json()["removed"]["shared_groves"] == 1
    assert client.get("/users/me/grove", headers=b).json()["groves"][0]["partner_joined"] is False
