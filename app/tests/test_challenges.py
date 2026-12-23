"""Z-2: challenge links. Stored only on opt-in, friends-only by default, names shown only to friends
unless the challenger chose "anyone with the link", and a note when somebody beats you."""

from fastapi.testclient import TestClient

from database import SessionLocal
from main import app
from models import Challenge, ChallengeResult

client = TestClient(app)


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def befriend(a, a_name, b, b_name):
    client.put("/users/me/friends/settings", json={"accept_requests": True}, headers=b)
    client.post("/users/me/friends", json={"username": b_name}, headers=a)
    assert client.post(f"/users/me/friends/{a_name}/accept", headers=b).status_code == 200


def create(headers, seed="P-H4K2Q7", score=5, **extra):
    body = {"game": "signal", "seed": seed, "score": score, "opt_in": True}
    body.update(extra)
    return client.post("/challenges", json=body, headers=headers)


def answer(headers, code, score):
    return client.post(f"/challenges/{code}/results", json={"score": score, "opt_in": True}, headers=headers)


def test_nothing_is_stored_without_an_account_and_the_tick():
    me = signup("ch_optin")
    assert client.post("/challenges", json={"game": "signal", "seed": "P-H4K2Q7", "score": 5, "opt_in": True}).status_code == 401
    assert create(me, opt_in=False).status_code == 400
    assert client.get("/challenges", headers=me).json() == {"created": [], "notes": []}


def test_only_real_seeds_scores_and_games():
    me = signup("ch_valid")
    for seed in ("P-H4K2Q7", "2026-12-24:easy", "2026-12-24:hard"):
        assert create(me, seed=seed).status_code == 200, seed
    for bad in ("hello there", "P-Z4K2Q7", "2026-12-24:wide", "<b>x</b>", "P-H4K2Q7 "):
        assert create(me, seed=bad).status_code == 422, bad
    assert create(me, score=99).status_code == 422 and create(me, score=4.5).status_code == 422
    assert create(me, audience="everyone").status_code == 422
    assert create(me, game="canopy").status_code == 404


def test_friends_only_by_default_and_the_note_when_beaten():
    a, b, stranger = signup("ch_a"), signup("ch_b"), signup("ch_c")
    befriend(a, "ch_a", b, "ch_b")
    made = create(a).json()
    assert made["audience"] == "friends" and made["score"] == 5
    code = made["code"]

    assert client.get(f"/challenges/{code}").json()["from"] is None          # anonymous link holder
    assert client.get(f"/challenges/{code}", headers=stranger).json()["from"] is None
    seen = client.get(f"/challenges/{code}", headers=b).json()
    assert seen["from"] == "ch_a" and seen["can_answer"] is True and seen["mine"] is False
    assert answer(stranger, code, 3).status_code == 403
    assert answer(a, code, 3).status_code == 400
    assert client.post(f"/challenges/{code}/results", json={"score": 3}, headers=b).status_code == 400

    assert answer(b, code, 6).json() == {"recorded": True, "beat": False, "their_score": 5.0}
    assert client.get("/challenges", headers=a).json()["notes"] == []
    assert answer(b, code, 3).json()["beat"] is True
    assert answer(b, code, 7).json()["beat"] is True                          # the best answer is kept
    mine = client.get("/challenges", headers=a).json()
    assert mine["created"][0]["results"] == [{"username": "ch_b", "score": 3.0, "beat": True}]
    note = mine["notes"][0]
    assert (note["from"], note["their_score"], note["your_score"], note["unit"]) == ("ch_b", 3.0, 5.0, "pings")

    inline = client.get("/users/me/friends", headers=b).json()["friends"][0]["challenges"]
    assert [(c["code"], c["your_score"]) for c in inline] == [(code, 3.0)]

    assert client.post("/challenges/seen", json={"ids": [note["id"]]}, headers=stranger).json() == {"seen": 0}
    assert client.post("/challenges/seen", json={"ids": [note["id"]]}, headers=a).json() == {"seen": 1}
    assert client.get("/challenges", headers=a).json()["notes"] == []


def test_unfriending_hides_the_name_again():
    a, b = signup("ch_u1"), signup("ch_u2")
    befriend(a, "ch_u1", b, "ch_u2")
    code = create(a, seed="P-H0000A").json()["code"]
    answer(b, code, 2)
    client.delete("/users/me/friends/ch_u2", headers=a)
    body = client.get("/challenges", headers=a).json()
    assert body["notes"] == [] and body["created"][0]["results"] == []


def test_anyone_with_the_link_when_chosen():
    a, b = signup("ch_l1"), signup("ch_l2")
    code = create(a, seed="P-H0000B", audience="link").json()["code"]
    assert client.get(f"/challenges/{code}").json()["from"] == "ch_l1"
    assert answer(b, code, 4).json()["beat"] is True
    assert client.get("/challenges", headers=a).json()["notes"][0]["from"] == "ch_l2"


def test_same_seed_keeps_one_row_and_one_code_with_the_best_score():
    a = signup("ch_same")
    first = create(a, seed="P-H0000C", score=6).json()
    second = create(a, seed="P-H0000C", score=4).json()
    third = create(a, seed="P-H0000C", score=8).json()
    assert first["code"] == second["code"] == third["code"] and third["score"] == 4


def test_delete_export_and_account_removal():
    a, b = signup("ch_d1"), signup("ch_d2")
    code = create(a, seed="P-H0000D", audience="link").json()["code"]
    other = create(b, seed="P-H0000E", audience="link").json()["code"]
    answer(b, code, 2)
    answer(a, other, 2)
    assert client.delete(f"/challenges/{code}", headers=b).status_code == 404
    block = client.get("/users/me/export", headers=b).json()["challenges"]
    assert block["sent"][0]["seed"] == "P-H0000E" and block["answers"][0]["score"] == 2
    res = client.request("DELETE", "/users/me", json={"confirm_username": "ch_d2"}, headers=b)
    assert res.json()["removed"]["challenges"] == 1 and res.json()["removed"]["challenge_results"] == 1
    db = SessionLocal()
    assert db.query(Challenge).filter(Challenge.seed == "P-H0000E").count() == 0
    row = db.query(Challenge).filter(Challenge.seed == "P-H0000D").one()
    assert db.query(ChallengeResult).filter(ChallengeResult.challenge_id == row.id).count() == 0
    db.close()
    assert client.delete(f"/challenges/{code}", headers=a).json() == {"removed": True}
    assert client.get(f"/challenges/{code}").status_code == 404


def test_creating_is_rate_limited(monkeypatch):
    import routes_challenges
    from throttle import FailureLimiter

    monkeypatch.setattr(routes_challenges, "CHALLENGE_LIMITER", FailureLimiter(max_failures=1, window_seconds=3600))
    me = signup("ch_rate")
    assert create(me, seed="P-H0000F").status_code == 200
    assert create(me, seed="P-H0000G").status_code == 429
