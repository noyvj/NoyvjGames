"""R4-CLP-9: Chronicle badge cards. Opt-in, fixed lists only, read by code, naming nobody."""

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

import badges
import rate_limits
import routes_badges
from main import app

client = TestClient(app)
GAME = Path(__file__).resolve().parents[2] / "games" / "chronicle"
PAGE = (GAME / "badges.js").read_text(encoding="utf-8")


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def share(headers, emblem="owl", sets=()):
    return client.put("/users/me/badge-card", json={"emblem": emblem, "sets": list(sets)}, headers=headers)


def test_the_lists_match_the_game_and_the_request_model():
    emblems = PAGE.split("var EMBLEMS = {")[1].split("\n  };")[0]
    assert tuple(re.findall(r"^    (\w+): \{", emblems, re.M)) == badges.EMBLEMS
    names = PAGE.split("var SET_NAMES = {")[1].split("\n  };")[0]
    assert tuple(re.findall(r'^    "([a-z-]+)":', names, re.M)) == badges.SET_IDS
    built = {e["folder"] for e in json.loads((GAME / "sets" / "index.json").read_text(encoding="utf-8"))["sets"]}
    assert built <= set(badges.SET_IDS)
    schema = routes_badges.BadgeCardIn.model_json_schema()["properties"]
    assert tuple(schema["emblem"]["enum"]) == badges.EMBLEMS
    assert tuple(schema["sets"]["items"]["enum"]) == badges.SET_IDS


def test_nothing_is_shared_until_asked_and_the_card_names_nobody():
    mine = signup("badge_mine")
    assert client.get("/users/me/badge-card", headers=mine).json()["shared"] is False
    card = share(mine, sets=["presidents-sample", "presidents-sample"]).json()
    assert card["shared"] and card["sets"] == ["presidents-sample"]
    seen = client.get("/badge-cards/%s" % card["code"].lower())
    assert seen.json() == {"emblem": "owl", "sets": ["presidents-sample"]} and "badge_mine" not in seen.text
    again = share(mine, emblem="key").json()
    assert again["code"] == card["code"] and again["emblem"] == "key" and again["sets"] == []


def test_only_listed_words_and_no_extra_keys():
    mine = signup("badge_words")
    assert share(mine, emblem="a rude word").status_code == 422
    assert share(mine, sets=["made-up-set"]).status_code == 422
    res = client.put("/users/me/badge-card", json={"emblem": "owl", "sets": [], "name": "x"}, headers=mine)
    assert res.status_code == 422
    assert client.put("/users/me/badge-card", json={"emblem": "owl", "sets": []}).status_code == 401


def test_stopping_removes_the_card():
    mine = signup("badge_stop")
    code = share(mine).json()["code"]
    assert client.delete("/users/me/badge-card", headers=mine).json() == {"removed": True}
    assert client.get("/badge-cards/%s" % code).status_code == 404
    assert client.delete("/users/me/badge-card", headers=mine).status_code == 404


def test_writes_lookups_and_rows_are_limited(monkeypatch):
    mine = signup("badge_limit")
    for _ in range(rate_limits.BADGE_WRITE_LIMITER.max_failures):
        assert share(mine).status_code == 200
    assert share(mine).status_code == 429
    for _ in range(rate_limits.BADGE_LOOKUP_LIMITER.max_failures):
        assert client.get("/badge-cards/AAAA-AAAA-AAAA").status_code == 404
    assert client.get("/badge-cards/AAAA-AAAA-AAAA").status_code == 429
    monkeypatch.setattr(badges, "MAX_ROWS", 0)
    assert share(signup("badge_late")).status_code == 503


def test_export_and_account_deletion():
    mine = signup("badge_export")
    code = share(mine).json()["code"]
    assert client.get("/users/me/export", headers=mine).json()["chronicle_badges"]["code"] == code
    res = client.request("DELETE", "/users/me", json={"confirm_username": "badge_export"}, headers=mine)
    assert res.json()["removed"]["badge_cards"] == 1 and client.get("/badge-cards/%s" % code).status_code == 404
