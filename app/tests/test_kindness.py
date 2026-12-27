"""R4-PW-13 and R4-PW-5: preset kind notes and "played together". Opt-in, friends only, no names, no free text."""

from fastapi.testclient import TestClient

from database import SessionLocal
from main import app
from models import KindNote, PlayDay, TogetherBadge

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


def switch(headers, **body):
    return client.put("/users/me/kind/settings", json=body, headers=headers)


def note(headers, name, what="proud"):
    return client.post("/users/me/kind/notes", json={"username": name, "note": what}, headers=headers)


def played(headers, game="signal"):
    return client.post("/users/me/kind/played", json={"game": game}, headers=headers)


def overview(headers):
    return client.get("/users/me/kind", headers=headers).json()


def test_everything_is_off_until_switched_on():
    assert client.get("/users/me/kind").status_code == 401
    a, b = befriend("kn_a", "kn_b")
    assert overview(a) == {"settings": {"accept_notes": False, "play_together": False}, "notes": [], "badges": [],
                           "friends": []}
    assert note(a, "kn_b").status_code == 404
    assert played(a).json() == {"together": False}
    with SessionLocal() as db:
        assert db.query(PlayDay).count() == 0
    assert switch(a, accept_notes="yes").status_code == 422
    assert switch(a, message="hello").status_code == 422


def test_a_note_is_a_preset_from_a_friend_and_names_nobody():
    a, b = befriend("kn_send", "kn_take")
    stranger = signup("kn_other")
    switch(b, accept_notes=True)
    assert overview(a)["friends"] == [{"username": "kn_take", "sent_today": False}]
    assert note(a, "kn_take", "you are bad").status_code == 400
    refused = note(stranger, "kn_take")
    assert refused.status_code == 404 and refused.json() == note(a, "kn_nobody").json()
    assert note(a, "kn_take").status_code == 200
    assert note(a, "kn_take", "no_rush").status_code == 200          # replaces, never piles up
    got = overview(b)["notes"]
    assert [n["note"] for n in got] == ["no_rush"] and "kn_send" not in str(got)
    assert overview(a)["friends"][0]["sent_today"] is True
    assert client.delete("/users/me/kind/notes", headers=b).json()["notes"] == []


def test_switching_off_or_unfriending_removes_waiting_notes():
    a, b = befriend("kn_c", "kn_d")
    switch(b, accept_notes=True)
    note(a, "kn_d")
    switch(b, accept_notes=False)
    with SessionLocal() as db:
        assert db.query(KindNote).count() == 0
    switch(b, accept_notes=True)
    note(a, "kn_d")
    assert client.delete("/users/me/friends/kn_c", headers=b).status_code == 200
    assert overview(b)["notes"] == []


def test_both_friends_playing_the_same_game_the_same_day_get_a_badge():
    a, b = befriend("kn_e", "kn_f")
    switch(a, play_together=True)
    assert played(a).json() == {"together": False}
    assert played(b).json() == {"together": False}                      # b has not opted in
    switch(b, play_together=True)
    assert played(b, "canopy").json() == {"together": False}            # a different game
    assert played(b).json() == {"together": True}
    assert [x["game"] for x in overview(a)["badges"]] == ["signal"] == [x["game"] for x in overview(b)["badges"]]
    assert "kn_e" not in str(overview(b)["badges"])
    assert played(a, "not-a-game").status_code == 404


def test_export_and_delete_cover_the_new_tables():
    a, b = befriend("kn_g", "kn_h")
    switch(a, play_together=True, accept_notes=True)
    switch(b, play_together=True)
    note(b, "kn_g")
    played(a)
    played(b)
    block = client.get("/users/me/export", headers=a).json()["kind_notes"]
    assert [n["note"] for n in block["notes_received"]] == ["proud"] and block["together_badges"]
    def counts():
        with SessionLocal() as db:
            return db.query(KindNote).count(), db.query(TogetherBadge).count()

    notes, badges = counts()
    res = client.request("DELETE", "/users/me", json={"confirm_username": "kn_g"}, headers=a)
    assert res.status_code == 200, res.text
    assert counts() == (notes - 1, badges - 1)          # this account's rows only; the friend keeps their badge
