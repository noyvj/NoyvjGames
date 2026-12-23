"""Y-4: the friends list. Everything is off until switched on, both sides must agree, and nothing
about a player is visible to a friend unless the player shares it."""

from fastapi.testclient import TestClient

import friends
import rate_limits
from database import SessionLocal
from main import app
from models import FriendActivity, FriendLink, FriendSettings

client = TestClient(app)


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def switches(headers, **values):
    res = client.put("/users/me/friends/settings", json=values, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()["settings"]


def add(headers, name):
    return client.post("/users/me/friends", json={"username": name}, headers=headers)


def listing(headers):
    res = client.get("/users/me/friends", headers=headers)
    assert res.status_code == 200
    return res.json()


def befriend(a_name, b_name):
    a, b = signup(a_name), signup(b_name)
    switches(b, accept_requests=True)
    assert add(a, b_name).json() == {"status": "sent"}
    assert client.post(f"/users/me/friends/{a_name}/accept", headers=b).json() == {"status": "friends"}
    return a, b


def progress(headers, game):
    res = client.put("/users/me/profile", json={"progress": {"game": game, "add_seconds": 30}}, headers=headers)
    assert res.status_code == 200, res.text


def test_everything_starts_off_and_every_route_needs_an_account():
    me = signup("fr_new")
    body = listing(me)
    assert body == {"settings": {"accept_requests": False, "share_activity": False, "profile_friends": False},
                    "friends": [], "incoming": [], "outgoing": []}
    for method, path in (("get", "/users/me/friends"), ("post", "/users/me/friends"),
                         ("put", "/users/me/friends/settings"), ("delete", "/users/me/friends/x")):
        kwargs = {"json": {"username": "x"}} if method in ("post", "put") else {}
        assert getattr(client, method)(path, **kwargs).status_code == 401


def test_a_name_that_does_not_exist_and_one_that_is_closed_look_the_same():
    a = signup("fr_asker")
    signup("fr_closed")
    closed, missing = add(a, "fr_closed"), add(a, "fr_nobody_at_all")
    assert closed.status_code == missing.status_code == 404
    assert closed.json() == missing.json()
    assert add(a, "fr_asker").status_code == 422
    assert listing(a)["outgoing"] == []


def test_request_accept_and_the_lists_on_both_sides():
    a, b = signup("fr_a"), signup("fr_b")
    switches(b, accept_requests=True)
    assert add(a, "  FR_B ").json() == {"status": "sent"}
    assert add(a, "fr_b").json() == {"status": "sent"}          # asking twice adds nothing
    assert listing(a)["outgoing"] == [{"username": "fr_b"}]
    assert listing(b)["incoming"] == [{"username": "fr_a"}]
    assert client.post("/users/me/friends/fr_b/accept", headers=a).status_code == 404   # not yours to accept
    assert client.post("/users/me/friends/fr_a/accept", headers=b).status_code == 200
    assert [f["username"] for f in listing(a)["friends"]] == ["fr_b"]
    assert [f["username"] for f in listing(b)["friends"]] == ["fr_a"]


def test_asking_back_accepts():
    a, b = signup("fr_back1"), signup("fr_back2")
    switches(b, accept_requests=True)
    assert add(a, "fr_back2").json() == {"status": "sent"}
    assert add(b, "fr_back1").json() == {"status": "friends"}   # a never switched requests on
    assert add(a, "fr_back2").json() == {"status": "friends"}


def test_remove_declines_cancels_and_unfriends():
    a, b = befriend("fr_un1", "fr_un2")
    assert client.delete("/users/me/friends/fr_un1", headers=b).json() == {"removed": True}
    assert listing(a)["friends"] == []
    assert client.delete("/users/me/friends/fr_un1", headers=b).status_code == 404


def test_a_friend_sees_nothing_until_sharing_is_on():
    a, b = befriend("fr_see1", "fr_see2")
    progress(b, "canopy")
    entry = listing(a)["friends"][0]
    assert entry["shares"] is False and entry["last_played"] is None and entry["streak_days"] is None
    db = SessionLocal()
    assert db.query(FriendActivity).filter(FriendActivity.last_game == "canopy").count() == 0   # nothing stored either
    db.close()
    switches(b, share_activity=True)
    progress(b, "canopy")
    entry = listing(a)["friends"][0]
    assert entry["shares"] is True and entry["streak_days"] == 1
    assert entry["last_played"] == {"game": "canopy", "date": friends.today()}
    switches(b, share_activity=False)
    assert listing(a)["friends"][0]["last_played"] is None
    db = SessionLocal()
    assert db.query(FriendActivity).filter(FriendActivity.last_game == "canopy").count() == 0
    db.close()


def test_the_run_of_days_counts_up_and_resets(monkeypatch):
    from datetime import datetime, timezone

    a, b = befriend("fr_run1", "fr_run2")
    switches(b, share_activity=True)
    moment = [datetime(2026, 5, 1, 12, tzinfo=timezone.utc)]
    monkeypatch.setattr(friends, "now_utc", lambda: moment[0])
    for day, expected in ((1, 1), (1, 1), (2, 2), (3, 3), (7, 1)):
        moment[0] = datetime(2026, 5, day, 12, tzinfo=timezone.utc)
        progress(b, "tide")
        assert listing(a)["friends"][0]["streak_days"] == expected, day
    moment[0] = datetime(2026, 5, 10, 12, tzinfo=timezone.utc)
    assert listing(a)["friends"][0]["streak_days"] == 0      # the run ended


def test_friends_only_profile():
    a, b = befriend("fr_pro1", "fr_pro2")
    stranger = signup("fr_pro3")
    client.put("/users/me/profile", json={"is_public": False}, headers=b)
    assert client.get("/profiles/fr_pro2", headers=a).status_code == 404
    switches(b, profile_friends=True)
    progress(b, "grid")
    assert client.get("/profiles/fr_pro2", headers=a).status_code == 200
    assert client.get("/profiles/fr_pro2", headers=b).status_code == 200
    assert client.get("/profiles/fr_pro2", headers=stranger).status_code == 404
    assert client.get("/profiles/fr_pro2").status_code == 404
    assert listing(a)["friends"][0]["profile_visible"] is True


def test_requests_are_rate_limited(monkeypatch):
    a = signup("fr_spam")
    import routes_friends
    from throttle import FailureLimiter

    monkeypatch.setattr(routes_friends, "FRIEND_REQUEST_LIMITER", FailureLimiter(max_failures=2, window_seconds=3600))
    assert add(a, "fr_ghost1").status_code == 404
    assert add(a, "fr_ghost2").status_code == 404
    assert add(a, "fr_ghost3").status_code == 429
    assert rate_limits.FRIEND_REQUEST_LIMITER in rate_limits.WRITE_LIMITERS


def test_export_and_delete_cover_the_friends_data():
    a, b = befriend("fr_del1", "fr_del2")
    switches(b, share_activity=True)
    progress(b, "loop")
    block = client.get("/users/me/export", headers=b).json()["friends"]
    assert block["settings"]["share_activity"] is True and block["list"][0]["username"] == "fr_del1"
    assert block["activity"]["last_game"] == "loop"
    before = SessionLocal()
    links, rows = before.query(FriendLink).count(), before.query(FriendSettings).count()
    before.close()
    res = client.request("DELETE", "/users/me", json={"confirm_username": "fr_del2"}, headers=b)
    assert res.status_code == 200 and res.json()["removed"]["friends"] == 1
    after = SessionLocal()
    assert after.query(FriendLink).count() == links - 1 and after.query(FriendSettings).count() == rows - 1
    assert after.query(FriendActivity).filter(FriendActivity.last_game == "loop").count() == 0
    after.close()
    assert listing(a)["friends"] == []


def test_the_friends_tab_of_a_board_holds_only_you_and_friends_who_share():
    a, b = befriend("fr_board_a", "fr_board_b")
    quiet = signup("fr_board_quiet")
    switches(quiet, accept_requests=True)
    add(a, "fr_board_quiet")
    client.post("/users/me/friends/fr_board_a/accept", headers=quiet)
    stranger = signup("fr_board_stranger")
    switches(b, share_activity=True)
    board = "/leaderboard/canopy/community_investment"
    for headers, score in ((a, 5), (b, 9), (quiet, 50), (stranger, 70)):
        res = client.post("/scores", json={"game": "canopy", "board": "community_investment", "score": score, "opt_in": True}, headers=headers)
        assert res.status_code == 200, res.text

    public = client.get(board, headers=a).json()
    assert public["scope"] == "all" and public["total"] >= 4
    mine = client.get(board, params={"scope": "friends"}, headers=a).json()
    assert mine["scope"] == "friends" and mine["suppressed"] is False and mine["total"] == 2
    assert [(row["name"], row["score"], row["you"]) for row in mine["entries"]] == [("fr_board_b", 9, False), ("fr_board_a", 5, True)]
    assert (mine["mine"]["rank"], mine["mine"]["name"]) == (2, "fr_board_a")
    assert client.get(board, params={"scope": "friends"}).status_code == 401
    assert client.get(board, params={"scope": "mine"}, headers=a).status_code == 422
