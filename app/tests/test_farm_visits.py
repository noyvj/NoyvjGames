"""L-12: opt-in farm sharing, read-only visits by code and care packages."""

from fastapi.testclient import TestClient

import farm_visits
from database import SessionLocal
from main import app
from models import AuthSession, CarePackage, FarmShare, User

client = TestClient(app)
WORDS = ["fren151-w1-vocab001-i00", "fren151-w4-vocab-slide001-i03", "fren152-w2-vocab-fs01-i08"]


def signup(name):
    token = client.post("/auth/signup", json={"username": name, "password": "pw"}).json()["bearer_token"]
    return {"Authorization": "Bearer " + token}


def make_user(name):
    """An account with a session, made directly (signing up twenty would trip the signup brake)."""
    db = SessionLocal()
    user = User(username=name, password_hash="not-a-real-hash")
    db.add(user)
    db.commit()
    db.add(AuthSession(user_id=user.id, token="tok-" + name))
    db.commit()
    db.close()
    return {"Authorization": "Bearer tok-" + name}


def farm(**extra):
    weeks = [[1, 2, 0, 0, 0] for _ in range(23)]
    return dict({"day": 4, "weeks": weeks, "layout": {"0,0": "fence"}, "skin": "clay"}, **extra)


def share(headers, **extra):
    return client.put("/users/me/farm-share", json={"farm": farm(**extra)}, headers=headers)


def test_nothing_is_shared_until_asked_and_the_code_is_kept():
    owner = signup("farm-owner")
    assert client.get("/users/me/farm-share", headers=owner).json() == {"shared": False, "code": None, "date": None, "packages": []}
    first = share(owner).json()
    assert first["shared"] and farm_visits.clean_code(first["code"]) == first["code"]
    assert share(owner, day=9).json()["code"] == first["code"]
    seen = client.get("/farm-visits/FARM-%s-%s" % (first["code"][:4], first["code"][4:].lower())).json()
    assert seen == farm(day=9)
    assert "farm-owner" not in str(seen)


def test_sharing_and_visiting_need_the_right_things():
    assert client.get("/users/me/farm-share").status_code == 401
    assert client.put("/users/me/farm-share", json={"farm": farm()}).status_code == 401
    assert client.post("/farm-visits/22222222/care-package", json={"words": WORDS}).status_code == 401
    assert client.get("/farm-visits/22222222").status_code == 404
    assert client.get("/farm-visits/nonsense").status_code == 404


def test_a_bad_farm_is_refused():
    owner = signup("farm-strict")
    bad = [farm(skin="rainbow"), farm(layout={"9,9": "fence"}), farm(layout={"0,0": "moat"}), farm(day=-1),
           farm(day="4"), farm(weeks=[[1, 2]]), farm(weeks=[[0, 0, 0, 0, 9999]]), farm(name="me"),
           farm(weeks=[[0] * 5] * 41)]
    for body in bad:
        assert client.put("/users/me/farm-share", json={"farm": body}, headers=owner).status_code == 422, body
    assert client.put("/users/me/farm-share", json={"farm": farm(), "note": "x"}, headers=owner).status_code == 422
    assert client.get("/users/me/farm-share", headers=owner).json()["shared"] is False


def test_care_packages_reach_the_owner_without_the_sender():
    owner, visitor = signup("farm-host"), signup("farm-guest")
    code = share(owner).json()["code"]
    url = "/farm-visits/%s/care-package" % code
    assert client.post(url, json={"words": WORDS}, headers=owner).status_code == 422
    for words in ([], WORDS * 3, ["free text here"], [WORDS[0], WORDS[0]], [5]):
        assert client.post(url, json={"words": words}, headers=visitor).status_code == 422, words
    assert client.post(url, json={"words": WORDS[:1]}, headers=visitor).status_code == 200
    assert client.post(url, json={"words": WORDS}, headers=visitor).status_code == 200
    packages = client.get("/users/me/farm-share", headers=owner).json()["packages"]
    assert [p["words"] for p in packages] == [WORDS]
    assert "farm-guest" not in str(packages)
    stranger = signup("farm-stranger")
    assert client.delete("/users/me/farm-share/packages/%s" % packages[0]["id"], headers=stranger).status_code == 404
    assert client.delete("/users/me/farm-share/packages/%s" % packages[0]["id"], headers=owner).status_code == 200
    assert client.get("/users/me/farm-share", headers=owner).json()["packages"] == []


def test_only_the_newest_packages_are_kept():
    owner = signup("farm-popular")
    code = share(owner).json()["code"]
    for n in range(farm_visits.MAX_PACKAGES + 3):
        sender = make_user("farm-fan-%d" % n)
        assert client.post("/farm-visits/%s/care-package" % code, json={"words": WORDS}, headers=sender).status_code == 200
    assert len(client.get("/users/me/farm-share", headers=owner).json()["packages"]) == farm_visits.MAX_PACKAGES


def test_stop_sharing_removes_the_farm_and_its_packages():
    owner, visitor = signup("farm-quitter"), signup("farm-quitter-friend")
    code = share(owner).json()["code"]
    client.post("/farm-visits/%s/care-package" % code, json={"words": WORDS}, headers=visitor)
    assert client.delete("/users/me/farm-share", headers=owner).status_code == 200
    assert client.get("/farm-visits/%s" % code).status_code == 404
    assert client.delete("/users/me/farm-share", headers=owner).status_code == 404
    assert client.get("/users/me/farm-share", headers=owner).json()["packages"] == []


def test_export_and_account_deletion_cover_farm_visits():
    owner, visitor = signup("farm-leaver"), signup("farm-leaver-friend")
    code = share(owner).json()["code"]
    other = share(visitor).json()["code"]
    client.post("/farm-visits/%s/care-package" % code, json={"words": WORDS}, headers=visitor)
    client.post("/farm-visits/%s/care-package" % other, json={"words": WORDS[:2]}, headers=owner)
    block = client.get("/users/me/export", headers=owner).json()["farm_visits"]
    assert block["shared"]["code"] == code and block["shared"]["farm"] == farm()
    assert [p["words"] for p in block["care_packages_received"]] == [WORDS]
    assert [p["words"] for p in block["care_packages_sent"]] == [WORDS[:2]]
    db = SessionLocal()
    uid = db.query(User).filter(User.username == "farm-leaver").first().id
    db.close()
    assert client.request("DELETE", "/users/me", json={"confirm_username": "farm-leaver"}, headers=owner).status_code == 200
    db = SessionLocal()
    try:
        assert db.query(FarmShare).filter(FarmShare.code == code).count() == 0
        assert client.get("/users/me/farm-share", headers=visitor).json()["packages"] == []
        assert db.query(CarePackage).filter((CarePackage.owner_id == uid) | (CarePackage.sender_id == uid)).count() == 0
    finally:
        db.close()


def test_lookups_are_rate_limited():
    codes = [client.get("/farm-visits/22222222").status_code for _ in range(125)]
    assert codes[0] == 404 and codes[-1] == 429
