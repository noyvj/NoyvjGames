"""R4-PI-21: bottle messages. Two words from fixed lists under a code, no sender shown, capped and withdrawable."""

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

import bottles
import rate_limits
import routes_bottles
from main import app

client = TestClient(app)
PAGE = (Path(__file__).resolve().parents[2] / "games" / "tide" / "bottles.js").read_text(encoding="utf-8")


def signup(name):
    res = client.post("/auth/signup", json={"username": name, "password": "pw"})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['bearer_token']}"}


def send(headers, shell="conch", note="wave"):
    return client.post("/users/me/bottles", json={"shell": shell, "note": note}, headers=headers)


def test_the_lists_match_the_page_and_the_request_model():
    for name, words in (("SHELLS", bottles.SHELLS), ("NOTES", bottles.NOTES)):
        block = PAGE.split("const %s = {" % name)[1].split("\n  };")[0]
        assert tuple(re.findall(r"^    (\w+): \{", block, re.M)) == words
    schema = routes_bottles.BottleIn.model_json_schema()["properties"]
    assert tuple(schema["shell"]["enum"]) == bottles.SHELLS and tuple(schema["note"]["enum"]) == bottles.NOTES


def test_a_bottle_opens_for_anyone_and_names_nobody():
    sender = signup("bottle_sender")
    code = send(sender).json()["bottles"][0]["code"]
    opened = client.get("/bottles/%s" % code.lower())
    assert opened.status_code == 200 and opened.json() == {"shell": "conch", "note": "wave"}
    assert "bottle_sender" not in opened.text


def test_only_listed_words_and_no_extra_keys():
    sender = signup("bottle_words")
    assert send(sender, shell="rude words").status_code == 422
    assert send(sender, note="hello there").status_code == 422
    res = client.post("/users/me/bottles", json={"shell": "conch", "note": "wave", "text": "hi"}, headers=sender)
    assert res.status_code == 422
    assert client.post("/users/me/bottles", json={"shell": "conch", "note": "wave"}).status_code == 401


def test_only_the_newest_ten_are_kept_and_any_can_be_taken_back():
    sender, other = signup("bottle_cap"), signup("bottle_other")
    first = send(sender).json()["bottles"][0]["code"]
    for _ in range(bottles.MAX_PER_ACCOUNT):
        out = send(sender, note="sun").json()
    assert len(out["bottles"]) == 10 and client.get("/bottles/%s" % first).status_code == 404
    code = out["bottles"][0]["code"]
    assert client.delete("/users/me/bottles/%s" % code, headers=other).status_code == 404
    assert len(client.delete("/users/me/bottles/%s" % code, headers=sender).json()["bottles"]) == 9
    assert client.get("/bottles/%s" % code).status_code == 404


def test_writes_and_lookups_are_limited():
    sender = signup("bottle_limit")
    for _ in range(rate_limits.BOTTLE_WRITE_LIMITER.max_failures):
        assert send(sender).status_code == 200
    assert send(sender).status_code == 429
    for _ in range(rate_limits.BOTTLE_LOOKUP_LIMITER.max_failures):
        assert client.get("/bottles/AAAA-AAAA-AAAA").status_code == 404
    assert client.get("/bottles/AAAA-AAAA-AAAA").status_code == 429


def test_a_full_sea_refuses_new_bottles(monkeypatch):
    sender = signup("bottle_full")
    monkeypatch.setattr(bottles, "MAX_ROWS", 0)
    assert send(sender).status_code == 503


def test_export_and_account_deletion():
    sender = signup("bottle_export")
    code = send(sender).json()["bottles"][0]["code"]
    block = client.get("/users/me/export", headers=sender).json()["bottles"]
    assert [b["code"] for b in block] == [code] and json.dumps(block)
    res = client.request("DELETE", "/users/me", json={"confirm_username": "bottle_export"}, headers=sender)
    assert res.json()["removed"]["bottles"] == 1 and client.get("/bottles/%s" % code).status_code == 404
