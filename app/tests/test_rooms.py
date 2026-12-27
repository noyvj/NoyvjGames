"""R4-PW-14: co-op rooms. Invite code, two seats, turns, preset messages only, nobody named."""

from fastapi.testclient import TestClient

from database import SessionLocal
from main import app
from models import CoopRoom

client = TestClient(app)


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def open_room(headers, game="signal", **extra):
    return client.post("/users/me/rooms", json={"game": game, "opt_in": True, **extra}, headers=headers)


def join(headers, code):
    return client.post("/users/me/rooms/join", json={"code": code, "opt_in": True}, headers=headers)


def say(headers, room_id, message):
    return client.post(f"/users/me/rooms/{room_id}/say", json={"message": message}, headers=headers)


def test_needs_an_account_an_opt_in_and_a_real_game():
    assert client.get("/users/me/rooms").status_code == 401
    a = signup("ro_new")
    assert client.post("/users/me/rooms", json={"game": "signal"}, headers=a).status_code == 400
    assert open_room(a, "nothing-like-this").status_code == 404
    assert open_room(a, note="hello").status_code == 422


def test_two_players_take_turns_with_preset_messages_only():
    a, b, c = signup("ro_a"), signup("ro_b"), signup("ro_c")
    room = open_room(a).json()
    assert room["code"] and not room["partner_joined"]
    assert say(a, room["id"], "yes").status_code == 422
    joined = join(b, room["code"].lower()).json()
    assert joined["partner_joined"] and joined["code"] is None and not joined["your_turn"]
    assert join(c, room["code"]).status_code == 404
    assert say(c, room["id"], "yes").status_code == 404
    assert say(b, room["id"], "yes").status_code == 409             # not b's turn
    assert say(a, room["id"], "meet me outside").status_code in (400, 422)
    assert say(a, room["id"], "look").status_code == 200
    seen = client.get("/users/me/rooms", headers=b).json()["rooms"][0]
    assert seen["your_turn"] and seen["log"] == [{"who": "partner", "message": "look"}]
    assert "ro_a" not in str(seen)


def test_leaving_resets_the_room_and_the_last_one_out_removes_it():
    a, b = signup("ro_d"), signup("ro_e")
    room = open_room(a).json()
    join(b, room["code"])
    say(a, room["id"], "done")
    assert client.delete(f"/users/me/rooms/{room['id']}", headers=a).status_code == 200
    left = client.get("/users/me/rooms", headers=b).json()["rooms"][0]
    assert left["log"] == [] and not left["partner_joined"] and left["code"] != room["code"]
    client.delete(f"/users/me/rooms/{room['id']}", headers=b)
    with SessionLocal() as db:
        assert db.query(CoopRoom).filter(CoopRoom.id == room["id"]).count() == 0


def test_a_room_limit_export_and_account_deletion():
    a = signup("ro_f")
    for _ in range(6):
        assert open_room(a).status_code == 200
    assert open_room(a).status_code == 409
    assert len(client.get("/users/me/export", headers=a).json()["coop_rooms"]) == 6
    res = client.request("DELETE", "/users/me", json={"confirm_username": "ro_f"}, headers=a)
    assert res.status_code == 200 and res.json()["removed"]["coop_rooms"] == 6
