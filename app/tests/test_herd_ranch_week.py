"""Herd's Ranch of the Week board (herd_ranch_week.py) through the existing score routes."""

import uuid

from fastapi.testclient import TestClient

import boards
from main import app

client = TestClient(app)


def _headers():
    name = "ranch" + uuid.uuid4().hex[:10]
    res = client.post("/auth/signup", json={"username": name, "password": "correct horse battery"})
    assert res.status_code == 200, res.text
    return {"Authorization": "Bearer " + res.json()["bearer_token"]}


def _post(headers, score, **extra):
    body = {"game": "herd", "board": "ranch_week", "score": score, "detail": "No capture systems", "opt_in": True}
    body.update(extra)
    return client.post("/scores", json=body, headers=headers)


def test_the_board_is_weekly_whole_numbers_and_allows_a_negative_score():
    config = boards.board_config("herd", "ranch_week")
    assert config["windows"] == ("weekly",) and config["integer"] and config["order"] == "desc"
    assert boards.valid_board_score(config, -250) == -250
    assert boards.valid_board_score(config, 12.5) is None


def test_a_score_is_filed_under_the_current_week_and_the_best_is_kept():
    headers = _headers()
    assert _post(headers, 400).status_code == 200
    assert _post(headers, 300).status_code == 200
    res = client.get("/leaderboard/herd/ranch_week", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["window"] == "weekly"
    assert data["period"] == boards.window_period("weekly", boards.current_time())
    assert data["mine"]["score"] == 400


def test_nothing_is_stored_without_opting_in():
    headers = _headers()
    assert _post(headers, 400, opt_in=False).status_code != 200
    assert client.get("/leaderboard/herd/ranch_week", headers=headers).json()["mine"] is None
