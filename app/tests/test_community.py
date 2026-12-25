"""QI-49: the community bar. Opt-in, totals only, a daily cap per account, rows removed on leaving."""

from fastapi.testclient import TestClient

import community
from database import SessionLocal
from main import app
from models import CommunityDeed, User

client = TestClient(app)


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def join(headers, joined=True):
    return client.put("/users/me/community", json={"joined": joined}, headers=headers)


def play(headers, game):
    res = client.put("/users/me/profile", json={"progress": {"game": game, "add_seconds": 30}}, headers=headers)
    assert res.status_code == 200, res.text


def save(headers, game):
    res = client.put(f"/users/me/saves/{game}/slots/1", json={"save_data": {"a": 1}}, headers=headers)
    assert res.status_code == 200 and res.json()["game_id"] == game, res.text


def total():
    return client.get("/community").json()["total"]


def mine(headers):
    return client.get("/users/me/community", headers=headers).json()


def test_nothing_counts_until_a_player_joins():
    assert client.get("/users/me/community").status_code == 401
    assert client.put("/users/me/community", json={"joined": True}).status_code == 401
    a = signup("co_quiet")
    before = total()
    play(a, "sol")
    save(a, "canopy")
    assert total() == before and mine(a) == {"joined": False, "mine_this_month": 0, "daily_cap": 3}


def test_a_member_fills_it_once_per_game_and_at_most_three_a_day():
    a = signup("co_player")
    join(a)
    before = total()
    play(a, "sol")
    play(a, "sol")
    save(a, "sol")
    save(a, "canopy")           # the six games without the profile script count through their save
    assert total() == before + 2
    play(a, "grid")
    play(a, "tide")
    play(a, "not-a-game")
    assert total() == before + 3 and mine(a)["mine_this_month"] == 3


def test_the_public_answer_has_totals_only_and_leaving_takes_your_share_out():
    a = signup("co_leaver")
    join(a)
    before = total()
    play(a, "loop")
    body = client.get("/community").json()
    assert set(body) == {"month", "goal", "total", "percent", "reached", "last_month"}
    assert set(body["last_month"]) == {"month", "total", "reached"}
    assert "co_leaver" not in str(body)
    assert join(a, False).json()["mine_this_month"] == 0 and total() == before


def test_test_accounts_do_not_count_and_the_goal_can_be_reached(monkeypatch):
    a, t = signup("co_real"), signup("aitest_co")
    join(a)
    join(t)
    before = total()
    play(t, "sol")
    assert total() == before
    monkeypatch.setattr(community, "MONTHLY_GOAL", before + 1)
    play(a, "sol")
    body = client.get("/community").json()
    assert body["reached"] is True and body["percent"] == 100


def test_export_and_account_deletion_cover_the_bar():
    a = signup("co_gone")
    join(a)
    play(a, "drift")
    block = client.get("/users/me/export", headers=a).json()["community_bar"]
    assert block["joined"] is True and [d["game"] for d in block["play_days"]] == ["drift"]
    db = SessionLocal()
    uid = db.query(User.id).filter(User.username == "co_gone").scalar()
    client.request("DELETE", "/users/me", json={"confirm_username": "co_gone"}, headers=a)
    assert db.query(CommunityDeed).filter(CommunityDeed.user_id == uid).count() == 0
    db.close()
