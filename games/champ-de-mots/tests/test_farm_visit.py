"""L-12 client: what is shared, the read-only visit, care packages, and a quiet failure without the server."""

import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[3] / "app" / "farm_visits.py"


def _visit(env):
    import champ_visit

    return champ_visit


def _server(cv, monkeypatch, replies, signed=True):
    """Stand in for farm-visit.js: record each call and answer it at once."""
    calls = []

    def call(method, path, body, done):
        calls.append((method, path, body))
        done(*replies.get((method, path), (False, 0, None)))
        return True

    monkeypatch.setattr(cv, "call_api", call)
    monkeypatch.setattr(cv, "signed_in", lambda: signed)
    return calls


def test_the_server_lists_match_the_game(game_env):
    import champ_layout
    import champ_watering

    source = APP.read_text()
    listed = lambda name: tuple(re.findall(r'"([a-z]*)"', re.search(name + r" = \((.*)\)", source).group(1)))  # noqa: E731
    assert listed("DECOR_IDS") == tuple(d[0] for d in champ_watering.DECOR)
    assert set(listed("SKIN_IDS")) == {""} | champ_watering.SKIN_IDS
    word = re.compile(re.search(r'WORD_ID_RE = re.compile\(r"(.*)"\)', source).group(1))
    for plot in game_env.state.plots:
        if plot.topic_type in ("vocab", "phrase"):
            assert word.match(plot.plot_id), plot.plot_id
    assert len(champ_layout.week_stages()) <= 40


def test_only_the_farm_picture_is_sent(game_env, monkeypatch):
    cv = _visit(game_env)
    calls = _server(cv, monkeypatch, {("PUT", "/users/me/farm-share"): (True, 200, {"shared": True, "code": "AB23CD45", "packages": []})})
    cv.share_farm()
    method, path, body = calls[0]
    assert set(body) == {"farm"} and set(body["farm"]) == {"day", "weeks", "layout", "skin"}
    assert cv.share["code"] == "AB23CD45" and not cv.share["busy"]


def test_codes_are_forgiving_and_a_damaged_farm_is_not_drawn(game_env, monkeypatch):
    cv = _visit(game_env)
    assert cv.clean_code("farm-ab23-cd45") == "AB23CD45" == cv.clean_code(" AB23 CD45 ")
    for bad in ("", "AB23", "AB23CD4O", "<script>"):
        assert cv.clean_code(bad) is None
    good = cv.farm_snapshot()
    assert cv.valid_farm(dict(good)) is not None
    for bad in (None, dict(good, day=-1), dict(good, weeks=[[0] * 5]), dict(good, layout={"3,3": "fence"}),
                dict(good, layout={"0,0": "<b>"}), dict(good, weeks=[["<b>"] * 5] * len(good["weeks"]))):
        assert cv.valid_farm(bad) is None
    _server(cv, monkeypatch, {("GET", "/farm-visits/AB23CD45"): (True, 200, good)})
    cv.look_up("FARM-AB23-CD45")
    assert cv.visit["farm"] is not None and len(cv.visit["picked"]) == 5


def test_a_care_package_goes_out_once_and_comes_back_as_practice(game_env, monkeypatch):
    cv, module = _visit(game_env), game_env.module
    good = cv.farm_snapshot()
    calls = _server(cv, monkeypatch, {("GET", "/farm-visits/AB23CD45"): (True, 200, good),
                                      ("POST", "/farm-visits/AB23CD45/care-package"): (True, 200, {"left": True})})
    cv.look_up("AB23CD45")
    words = list(cv.visit["picked"])
    assert cv.leave_package() is True and cv.visit["sent"] is True
    assert calls[-1][2] == {"words": words}
    assert cv.leave_package() is False
    assert cv.practise_package({"words": words[:2] + ["not-a-word", 7]}) is False or len(cv.quiz["words"]) == 2
    while cv.quiz["question"] is not None:
        cv.answer_package(cv.quiz["question"]["answer"])
    assert cv.quiz["done"] and cv.quiz["right"] == 2
    assert module.practice_ledger["carepackage"]["correct"] == 2


def test_without_the_server_the_panel_says_so_and_nothing_changes(game_env):
    cv, module = _visit(game_env), game_env.module
    before = module.get_state()
    cv.look_up("AB23CD45")
    assert cv.visit["message"] == cv.UNREACHABLE and cv.visit["farm"] is None
    cv.share_farm()
    assert cv.share["message"] == cv.UNREACHABLE
    assert module.get_state() == before


def test_the_panel_shows_the_code_and_packages(game_env, monkeypatch):
    cv = _visit(game_env)
    word = cv.tough_plots()[0].plot_id
    _server(cv, monkeypatch, {("GET", "/users/me/farm-share"): (True, 200, {
        "shared": True, "code": "AB23CD45", "packages": [{"id": "0123abcd-0000", "words": [word]}]})})
    game_env.elements["visit-toggle-button"].dispatch("click", None)
    assert game_env.elements["visit-my-code"].innerText == "Your farm code: FARM-AB23-CD45"
    game_env.elements["visit-practise-0-button"].dispatch("click", None)
    assert cv.quiz["words"] == [word]
