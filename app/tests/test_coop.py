"""Z-16: the co-op forest. The merge rules of COOP-MERGE-RULES.md, joining by code, one turn a day, account export and
deletion."""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

import coop
import rate_limits
from database import SessionLocal
from main import app
from models import CoopMember, CoopWorld

client = TestClient(app)
START = date(2026, 12, 24)


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    now = {"day": START}
    monkeypatch.setattr(coop, "today", lambda: now["day"])
    return now


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def make(headers):
    res = client.post("/users/me/coop", json={"opt_in": True}, headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


def join(headers, code):
    return client.post("/users/me/coop/join", json={"code": code, "opt_in": True}, headers=headers)


def turn(headers, world, action, plot):
    return client.post(f"/users/me/coop/{world['id']}/turn", json={"action": action, "plot": plot}, headers=headers)


def mine(headers):
    return client.get("/users/me/coop", headers=headers).json()["worlds"]


def pair(name):
    a, b = signup(name + "_a"), signup(name + "_b")
    world = make(a)
    assert join(b, world["code"]).status_code == 200
    return a, b, world


# -- the pure rules -----------------------------------------------------------------------------
def test_both_turns_are_resolved_from_the_same_forest_so_order_does_not_matter():
    one, two = coop.new_state(START), coop.new_state(START)
    coop.resolve_day(one, {1: ("clear", 0), 2: ("tend", 1)})
    coop.resolve_day(two, {2: ("tend", 1), 1: ("clear", 0)})
    assert one == two
    assert one["income"] == 1.0 and one["plots"][0] == {"s": "bare", "age": 0, "clears": 1, "days": 0}
    assert one["plots"][1]["age"] == 3 and one["plots"][2]["age"] == 1       # +2 tending, then a day's growth
    assert one["day"] == (START + timedelta(days=1)).isoformat()


def test_same_plot_same_action_happens_once_and_a_clash_goes_to_the_gentler():
    state = coop.new_state(START)
    coop.resolve_day(state, {1: ("clear", 4), 2: ("clear", 4)})
    assert state["income"] == 1.0 and state["plots"][4]["clears"] == 1
    assert [m["set_aside"] for m in state["log"][0]["moves"]] == [False, False]
    state = coop.new_state(START)
    coop.resolve_day(state, {1: ("clear", 4), 2: ("tend", 4)})
    assert state["income"] == 0 and state["plots"][4] == {"s": "forest", "age": 3, "clears": 0, "days": 0}
    assert state["log"][0]["moves"] == [{"seat": 1, "action": "clear", "plot": 4, "set_aside": True},
                                        {"seat": 2, "action": "tend", "plot": 4, "set_aside": False}]


def test_replanting_takes_four_days_and_a_cleared_plot_is_worth_less():
    state = coop.new_state(START)
    coop.resolve_day(state, {1: ("clear", 0)})
    coop.resolve_day(state, {1: ("replant", 0)})
    assert state["plots"][0]["s"] == "replanting" and state["plots"][0]["days"] == 4
    for left in (3, 2, 1):
        coop.resolve_day(state, {})
        assert state["plots"][0]["days"] == left
    coop.resolve_day(state, {})
    assert state["plots"][0] == {"s": "forest", "age": 0, "clears": 1, "days": 0}
    assert coop.worth(state["plots"][0]) == 0.8
    assert coop.worth({"s": "forest", "age": 0, "clears": 20}) == 0.4
    for _ in range(100):
        coop.resolve_day(state, {})
    assert state["plots"][0]["age"] == coop.MAX_AGE


def test_a_turn_that_does_not_fit_changes_nothing():
    state = coop.new_state(START)
    coop.resolve_day(state, {1: ("replant", 0), 2: ("clear", 99)})
    assert state["income"] == 0 and state["log"] == [] and state["plots"][0]["s"] == "forest"


# -- joining ------------------------------------------------------------------------------------
def test_every_route_needs_an_account_and_opting_in():
    for method, path in (("get", "/users/me/coop"), ("post", "/users/me/coop"), ("post", "/users/me/coop/join"),
                         ("post", "/users/me/coop/x/turn"), ("delete", "/users/me/coop/x")):
        kwargs = {"json": {}} if method == "post" else {}
        assert getattr(client, method)(path, **kwargs).status_code in (401, 422), path
    a = signup("co_optin")
    assert client.post("/users/me/coop", json={}, headers=a).status_code == 400
    assert client.post("/users/me/coop/join", json={"code": "AAAA"}, headers=a).status_code == 400
    assert mine(a) == []


def test_a_code_lets_exactly_one_partner_in_and_names_are_never_shown():
    a, b, c = signup("co_names_a"), signup("co_names_b"), signup("co_names_c")
    world = make(a)
    assert len(world["code"].replace("-", "")) == 12 and world["partner_joined"] is False
    res = join(b, world["code"].lower())
    assert res.status_code == 200 and res.json()["partner_joined"] is True and res.json()["code"] is None
    full, wrong = join(c, world["code"]), join(c, "2222-2222-2222")
    assert full.status_code == wrong.status_code == 404 and full.json() == wrong.json()
    for headers in (a, b):
        text = client.get("/users/me/coop", headers=headers).text
        assert "co_names" not in text
    assert turn(c, world, "tend", 0).status_code == 404
    assert client.delete(f"/users/me/coop/{world['id']}", headers=c).status_code == 404
    assert join(b, "2222-2222-2222").status_code == 404
    again = mine(a)[0]
    assert again["partner_joined"] is True and again["code"] is None


def test_wrong_codes_are_throttled_and_a_player_has_at_most_three_worlds(monkeypatch):
    import routes_coop
    from throttle import FailureLimiter

    monkeypatch.setattr(routes_coop, "COOP_JOIN_MISS_LIMITER", FailureLimiter(max_failures=2, window_seconds=3600))
    a = signup("co_guess")
    for _ in range(2):
        assert join(a, "2222-2222-2222").status_code == 404
    assert join(a, "2222-2222-2222").status_code == 429
    for _ in range(coop.MAX_WORLDS):
        make(a)
    assert client.post("/users/me/coop", json={"opt_in": True}, headers=a).status_code == 409
    assert rate_limits.COOP_WRITE_LIMITER in rate_limits.WRITE_LIMITERS


# -- turns and merging --------------------------------------------------------------------------
def test_one_waiting_turn_can_be_changed_and_the_day_merges_when_both_have_one():
    a, b, world = pair("co_merge")
    res = turn(a, world, "clear", 0)
    assert res.status_code == 200 and res.json()["your_turn"] == {"action": "clear", "plot": 0, "plot_name": "A1"}
    assert res.json()["merged_today"] is False and res.json()["plots"][0]["state"] == "forest"
    seen = mine(b)[0]
    assert seen["partner_played"] is True and seen["your_turn"] is None and "clear" not in str(seen["log"])
    assert turn(a, world, "clear", 6).status_code == 200                  # changed before the merge
    done = turn(b, world, "tend", 1).json()
    assert done["merged_today"] is True and done["your_turn"] is None
    assert done["plots"][0]["state"] == "forest" and done["plots"][6]["state"] == "bare"
    assert done["income"] == 1.0 and done["plots"][1]["age"] == 3
    assert {(m["who"], m["plot_name"]) for m in done["log"][0]["moves"]} == {("you", "B1"), ("partner", "B2")}
    assert {(m["who"], m["plot_name"]) for m in mine(a)[0]["log"][0]["moves"]} == {("partner", "B1"), ("you", "B2")}
    for headers in (a, b):
        assert turn(headers, world, "tend", 2).status_code == 409


def test_a_lone_turn_merges_when_the_day_ends_and_only_once(clock):
    a, b, world = pair("co_late")
    assert turn(a, world, "clear", 0).status_code == 200
    clock["day"] = START + timedelta(days=1)
    seen = mine(b)[0]
    assert seen["plots"][0]["state"] == "bare" and seen["income"] == 1.0 and seen["merged_today"] is False
    assert seen["day"] == clock["day"].isoformat()
    assert mine(a)[0]["income"] == 1.0 and mine(a)[0]["plots"][1]["age"] == 1
    assert turn(a, world, "replant", 0).status_code == 200


def test_a_long_absence_is_capped_and_lands_on_today(clock):
    a = signup("co_away")
    world = make(a)
    turn(a, world, "clear", 0)
    clock["day"] = START + timedelta(days=4000)
    seen = mine(a)[0]
    assert seen["day"] == clock["day"].isoformat() and seen["income"] == 1.0
    assert seen["plots"][1]["age"] == coop.MAX_AGE and seen["plots"][0]["state"] == "bare"


def test_bad_turns_are_refused():
    a = signup("co_bad")
    world = make(a)
    assert turn(a, world, "replant", 0).status_code == 422
    for body in ({"action": "burn", "plot": 0}, {"action": "tend", "plot": 25}, {"action": "tend", "plot": -1},
                 {"action": "tend", "plot": "1"}, {"action": "tend"}):
        assert client.post(f"/users/me/coop/{world['id']}/turn", json=body, headers=a).status_code == 422, body


def test_a_newcomer_does_not_change_days_already_due(clock):
    a, b = signup("co_new_a"), signup("co_new_b")
    world = make(a)
    turn(a, world, "clear", 0)
    clock["day"] = START + timedelta(days=2)
    seen = join(b, world["code"]).json()
    assert seen["income"] == 1.0 and seen["day"] == clock["day"].isoformat()
    assert seen["log"][0]["moves"][0]["who"] == "partner"


# -- leaving, export, deletion ------------------------------------------------------------------
def test_leaving_drops_the_waiting_turn_changes_the_code_and_an_empty_world_goes():
    a, b = signup("co_leave_a"), signup("co_leave_b")
    world = make(a)
    old = world["code"]
    join(b, old)
    turn(b, world, "clear", 0)
    assert client.delete(f"/users/me/coop/{world['id']}", headers=b).json() == {"left": True}
    left = mine(a)[0]
    assert left["partner_joined"] is False and left["partner_played"] is False and left["code"] != old
    assert join(b, old).status_code == 404
    client.delete(f"/users/me/coop/{world['id']}", headers=a)
    db = SessionLocal()
    assert db.query(CoopWorld).filter(CoopWorld.id == world["id"]).count() == 0
    assert db.query(CoopMember).filter(CoopMember.world_id == world["id"]).count() == 0
    db.close()


def test_export_holds_the_forest_and_deleting_the_account_removes_the_player():
    a, b, world = pair("co_del")
    solo = make(a)
    turn(a, world, "tend", 3)
    exported = client.get("/users/me/export", headers=a).json()["coop_forests"]
    assert len(exported) == 2 and "co_del_b" not in str(exported)
    assert any(e["your_turn"] == {"action": "tend", "plot": 3, "plot_name": "D1"} for e in exported)
    res = client.request("DELETE", "/users/me", json={"confirm_username": "co_del_a"}, headers=a)
    assert res.status_code == 200 and res.json()["removed"]["coop_forests"] == 2
    left = mine(b)[0]
    assert left["partner_joined"] is False and left["partner_played"] is False
    db = SessionLocal()
    assert db.query(CoopWorld).filter(CoopWorld.id == solo["id"]).count() == 0
    assert db.query(CoopMember).filter(CoopMember.world_id == world["id"]).count() == 1
    db.close()
