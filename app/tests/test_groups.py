"""QI-46: private board groups. Opt-in, unguessable codes, members only, "hide my score" enforced on the server."""

from fastapi.testclient import TestClient

import groups
import rate_limits
from database import SessionLocal
from main import app
from models import BoardGroup, BoardGroupMember

client = TestClient(app)
BOARD = "canopy/community_investment"


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def make(headers, **extra):
    res = client.post("/users/me/groups", json={"opt_in": True, **extra}, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


def join(headers, code, **extra):
    return client.post("/users/me/groups/join", json={"code": code, "opt_in": True, **extra}, headers=headers)


def post_score(headers, score):
    res = client.post("/scores", json={"game": "canopy", "board": "community_investment", "score": score, "opt_in": True},
                      headers=headers)
    assert res.status_code == 200, res.text


def table(headers, group_id):
    return client.get(f"/users/me/groups/{group_id}/board/{BOARD}", headers=headers)


def test_every_route_needs_an_account_and_opting_in():
    for method, path in (("get", "/users/me/groups"), ("post", "/users/me/groups"), ("post", "/users/me/groups/join"),
                         ("put", "/users/me/groups/x"), ("delete", "/users/me/groups/x"),
                         ("post", "/users/me/groups/x/code"), ("delete", "/users/me/groups/x/members/y"),
                         ("get", f"/users/me/groups/x/board/{BOARD}")):
        kwargs = {"json": {}} if method in ("post", "put") else {}
        assert getattr(client, method)(path, **kwargs).status_code in (401, 422), path
    a = signup("gr_optin")
    assert client.post("/users/me/groups", json={}, headers=a).status_code == 400
    assert client.post("/users/me/groups/join", json={"code": "AAAA"}, headers=a).status_code == 400
    assert client.get("/users/me/groups", headers=a).json()["groups"] == []


def test_the_code_is_long_random_and_shown_only_to_the_owner():
    a, b = signup("gr_owner"), signup("gr_guest")
    group = make(a)
    raw = group["code"].replace("-", "")
    assert len(raw) == 12 and set(raw) <= set(groups.CODE_ALPHABET)
    assert len(groups.CODE_ALPHABET) ** groups.CODE_LENGTH >= 2 ** 60
    assert len(group["name"].split()) == 2
    joined = join(b, " " + group["code"].lower() + " ").json()
    assert joined["code"] is None and joined["owner"] is False and joined["name"] == group["name"]
    assert [m["username"] for m in joined["members"]] == ["gr_guest", "gr_owner"]
    assert join(b, group["code"]).status_code == 200      # twice changes nothing
    assert len(client.get("/users/me/groups", headers=b).json()["groups"]) == 1


def test_only_members_can_read_and_an_outsider_looks_like_a_made_up_id():
    a, c = signup("gr_in"), signup("gr_out")
    group = make(a)
    outside, missing = table(c, group["id"]), table(c, "no-such-group")
    assert outside.status_code == missing.status_code == 404 and outside.json() == missing.json()
    assert client.put(f"/users/me/groups/{group['id']}", json={"hide_score": True}, headers=c).status_code == 404
    assert client.delete(f"/users/me/groups/{group['id']}", headers=c).status_code == 404


def test_hide_my_score_is_applied_by_the_server():
    a, b, c = signup("gr_s1"), signup("gr_s2"), signup("gr_s3")
    for headers, score in ((a, 10), (b, 30), (c, 20)):
        post_score(headers, score)
    group = make(a)
    join(b, group["code"], hide_score=True)     # hidden from the first moment
    join(c, group["code"])
    seen = table(a, group["id"]).json()
    assert [(e["username"], e["rank"]) for e in seen["entries"]] == [("gr_s3", 1), ("gr_s1", 2)]
    assert "gr_s2" not in str(seen["entries"]) and seen["hidden"] is False
    own = table(b, group["id"]).json()
    assert own["hidden"] is True and [e["username"] for e in own["entries"]] == ["gr_s2", "gr_s3", "gr_s1"]
    client.put(f"/users/me/groups/{group['id']}", json={"hide_score": False}, headers=b)
    assert [e["username"] for e in table(a, group["id"]).json()["entries"]][0] == "gr_s2"


def test_owner_can_remove_and_the_code_changes():
    a, b = signup("gr_boss"), signup("gr_gone")
    group = make(a)
    join(b, group["code"])
    assert client.delete(f"/users/me/groups/{group['id']}/members/gr_boss", headers=b).status_code == 403
    assert client.post(f"/users/me/groups/{group['id']}/code", headers=b).status_code == 403
    assert client.delete(f"/users/me/groups/{group['id']}/members/gr_boss", headers=a).status_code == 404
    res = client.delete(f"/users/me/groups/{group['id']}/members/gr_gone", headers=a)
    assert res.status_code == 200 and res.json()["code"] != group["code"]
    assert join(b, group["code"]).status_code == 404
    assert table(b, group["id"]).status_code == 404


def test_leaving_hands_the_group_on_and_the_last_one_out_deletes_it():
    a, b = signup("gr_first"), signup("gr_next")
    group = make(a)
    join(b, group["code"])
    assert client.delete(f"/users/me/groups/{group['id']}", headers=a).json() == {"left": True}
    mine = client.get("/users/me/groups", headers=b).json()["groups"][0]
    assert mine["owner"] is True and mine["code"] != group["code"]
    client.delete(f"/users/me/groups/{group['id']}", headers=b)
    db = SessionLocal()
    assert db.query(BoardGroup).filter(BoardGroup.id == group["id"]).first() is None
    assert db.query(BoardGroupMember).filter(BoardGroupMember.group_id == group["id"]).count() == 0
    db.close()


def test_wrong_codes_are_limited(monkeypatch):
    a = signup("gr_guesser")
    for _ in range(rate_limits.GROUP_JOIN_LIMITER.max_failures):
        assert join(a, "ZZZZ-ZZZZ-ZZZZ").status_code == 404
    assert join(a, "ZZZZ-ZZZZ-ZZZZ").status_code == 429
    b = signup("gr_guesser2")   # a new account from the same address still hits the address limit
    for _ in range(rate_limits.GROUP_JOIN_MISS_LIMITER.max_failures - rate_limits.GROUP_JOIN_LIMITER.max_failures):
        join(b, "ZZZZ-ZZZZ-ZZZZ")
    assert join(b, "ZZZZ-ZZZZ-ZZZZ").status_code == 429


def test_a_full_group_and_too_many_groups_are_refused(monkeypatch):
    monkeypatch.setattr(groups, "MAX_MEMBERS", 1)
    a, b = signup("gr_full"), signup("gr_late")
    group = make(a)
    full = join(b, group["code"])
    assert full.status_code == 404 and full.json() == join(b, "ZZZZ-ZZZZ-ZZZZ").json()
    monkeypatch.setattr(groups, "MAX_GROUPS", 1)
    assert client.post("/users/me/groups", json={"opt_in": True}, headers=a).status_code == 409


def test_export_and_account_deletion_cover_groups():
    a, b = signup("gr_exp"), signup("gr_stay")
    group = make(a)
    join(b, group["code"])
    block = client.get("/users/me/export", headers=a).json()["board_groups"]
    assert block[0]["name"] == group["name"] and "id" not in block[0]
    res = client.request("DELETE", "/users/me", json={"confirm_username": "gr_exp"}, headers=a)
    assert res.status_code == 200 and res.json()["removed"]["board_groups"] == 1
    left = client.get("/users/me/groups", headers=b).json()["groups"][0]
    assert left["owner"] is True and [m["username"] for m in left["members"]] == ["gr_stay"]
