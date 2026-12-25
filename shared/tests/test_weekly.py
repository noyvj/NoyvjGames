"""Z-6, the weekly hub-wide challenge, Python side: the schedule file (every entry names a real game and a modifier that game's
adapter implements, every challenge fits the 1-2 hour rule, the texts fit the loader's limits) and shared/weekly.py's adapter
(nothing shows when it is not that game's week, nothing is judged until the player takes it on, a setup step runs once, a failing
check never breaks the game, and nothing is ever described as missed)."""

import json
import re
import sys
import types
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared"))

import weekly as weekly_lib  # noqa: E402

SCHEDULE = json.loads((ROOT / "shared" / "weekly-schedule.json").read_text(encoding="utf-8"))
PILOT_GAMES = {"grid", "drift", "thaw", "aftermath", "sol"}
ADOPTING_GAMES = PILOT_GAMES | {"loop", "herd", "tide", "canopy", "continuum", "trade-empire"}   # FY-D6


def adapter_path(game):
    return ROOT / "games" / game / f"{'trade' if game == 'trade-empire' else game}_weekly.py"


def prefix(game):
    return game.replace("-", "_")        # a modifier id has no hyphen (weekly.js)


# ---- the schedule file ------------------------------------------------------------------------
def test_the_schedule_has_at_least_twelve_weeks_and_a_monday_anchor():
    assert SCHEDULE["version"] == 1
    assert len(SCHEDULE["rotation"]) >= 12
    assert date.fromisoformat(SCHEDULE["anchor"]).weekday() == 0      # a Monday: weeks run Monday to Sunday (UTC)


def test_every_entry_names_a_real_game_and_a_modifier_its_adapter_implements():
    for entry in SCHEDULE["rotation"]:
        game = entry["game"]
        assert (ROOT / "games" / game).is_dir(), game
        adapter = adapter_path(game)
        assert adapter.is_file(), f"{game} has no weekly adapter"
        assert f'"{entry["modifier"]}"' in adapter.read_text(encoding="utf-8"), f"{adapter.name} does not implement {entry['modifier']}"


def test_every_modifier_an_adapter_implements_is_in_the_schedule():
    wanted = {entry["modifier"] for entry in SCHEDULE["rotation"]}
    for game in ADOPTING_GAMES:
        source = adapter_path(game).read_text(encoding="utf-8")
        found = set(re.findall(rf'"({prefix(game)}_[a-z0-9_]+)"', source)) - {f"{prefix(game)}_weekly"}
        assert found and found <= wanted, (game, found - wanted)


def test_modifiers_are_unique_and_only_the_adopting_games_appear():
    modifiers = [entry["modifier"] for entry in SCHEDULE["rotation"]]
    assert len(modifiers) == len(set(modifiers))
    assert {entry["game"] for entry in SCHEDULE["rotation"]} == ADOPTING_GAMES
    assert all(entry["modifier"].startswith(prefix(entry["game"]) + "_") for entry in SCHEDULE["rotation"])


def test_no_game_comes_up_two_weeks_in_a_row_including_the_wrap():
    games = [entry["game"] for entry in SCHEDULE["rotation"]]
    assert all(games[i] != games[(i + 1) % len(games)] for i in range(len(games)))


def test_every_challenge_fits_the_one_to_two_hour_rule_and_the_loaders_text_limits():
    for entry in SCHEDULE["rotation"]:
        assert 10 <= entry["minutes"] <= 120, entry["modifier"]
        assert 0 < len(entry["title"]) <= 90 and 0 < len(entry["rules"]) <= 240 and 0 < len(entry["done_when"]) <= 240, entry["modifier"]
        assert entry["title"].split(":")[0].lower().replace(" ", "-") == entry["game"], entry["title"]       # "Grid: ...", "SOL: ..."


def test_no_entry_uses_words_that_punish_or_press():
    banned = re.compile(r"\b(fail|failed|lose|lost|miss|missed|deadline|hurry|timer|countdown|streak)\b", re.I)
    for entry in SCHEDULE["rotation"]:
        for field in ("title", "rules", "done_when"):
            assert not banned.search(entry[field]), (entry["modifier"], field, entry[field])


# ---- shared/weekly.py -------------------------------------------------------------------------
class FakeApi:
    """Stands in for window.NoyvjWeekly: the plain strings, numbers and booleans the Python side may call."""

    def __init__(self, status=None):
        self.status = status
        self.reports, self.finished = [], 0
        self.raise_on = set()

    def statusJson(self, game):  # noqa: N802 -- the JavaScript name
        if "statusJson" in self.raise_on:
            raise RuntimeError("page gone")
        return json.dumps(self.status) if self.status is not None else ""

    def report(self, game, text, done, note):
        if "report" in self.raise_on:
            raise RuntimeError("page gone")
        self.reports.append((game, text, done, note))
        return True

    def finish(self, game):
        self.finished += 1
        return self.finished == 1


@pytest.fixture
def api(monkeypatch):
    fake_js = types.ModuleType("js")
    fake = FakeApi()
    fake_js.NoyvjWeekly = fake
    monkeypatch.setitem(sys.modules, "js", fake_js)
    return fake


def week(modifier="game_a_one", accepted=True, done=False):
    return {"week": "2026-W52", "modifier": modifier, "title": "T", "accepted": accepted, "done": done}


def make_adapter(**extra):
    calls = {"checks": 0, "applies": 0}

    def check(ctx):
        calls["checks"] += 1
        return (ctx or {}).get("done", False), "progress " + str(calls["checks"]), (ctx or {}).get("note", "")

    def apply(ctx):
        calls["applies"] += 1
        return "set up"

    adapter = weekly_lib.Adapter("game-a", {"game_a_one": check}, {"game_a_one": apply} if extra.get("apply") else None)
    return adapter, calls


def test_without_a_page_there_is_simply_no_weekly_challenge(monkeypatch):
    monkeypatch.setitem(sys.modules, "js", types.ModuleType("js"))
    assert weekly_lib.status("grid") is None and weekly_lib.report("grid", "x") is False and weekly_lib.finish("grid") is False


def test_status_reads_json_and_rejects_anything_malformed(api):
    api.status = week()
    assert weekly_lib.status("game-a") == {"week": "2026-W52", "modifier": "game_a_one", "title": "T", "accepted": True, "done": False}
    api.status = {"modifier": "Bad Id!"}
    assert weekly_lib.status("game-a") is None
    api.status = None
    assert weekly_lib.status("game-a") is None
    api.raise_on.add("statusJson")
    assert weekly_lib.status("game-a") is None


def test_not_this_games_week_shows_nothing_and_judges_nothing(api):
    adapter, calls = make_adapter()
    assert adapter.sync() is None
    api.status = week("some_other_game_modifier")
    assert adapter.sync() is None
    assert api.reports == [] and calls["checks"] == 0


def test_a_week_not_taken_on_shows_the_card_but_never_runs_the_check(api):
    adapter, calls = make_adapter()
    api.status = week(accepted=False)
    adapter.sync({"done": True})
    assert api.reports == [("game-a", "", False, "")] and calls["checks"] == 0 and api.finished == 0


def test_taken_on_runs_the_check_and_reports_progress(api):
    adapter, calls = make_adapter()
    api.status = week()
    adapter.sync({"done": False, "note": "hello"})
    assert api.reports[-1] == ("game-a", "progress 1", False, "hello") and api.finished == 0 and adapter.rule_active("game_a_one") is True


def test_the_first_done_check_records_the_week_once_and_a_done_week_stops_checking(api):
    adapter, calls = make_adapter()
    api.status = week()
    adapter.sync({"done": True})
    assert api.reports[-1][2] is True and api.finished == 1
    api.status = week(done=True)
    adapter.sync({"done": True})
    assert api.reports[-1] == ("game-a", "", True, "") and calls["checks"] == 1 and adapter.rule_active("game_a_one") is False


def test_the_setup_step_runs_once_per_taking_it_on_and_again_after_stepping_back(api):
    adapter, calls = make_adapter(apply=True)
    api.status = week()
    adapter.sync()
    assert calls["applies"] == 1 and adapter.just_applied is True and api.reports[-1][3] == "set up"
    adapter.sync()
    assert calls["applies"] == 1 and adapter.just_applied is False and api.reports[-1][3] == "set up"   # the note stays on the card
    api.status = week(accepted=False)
    adapter.sync()
    api.status = week()
    adapter.sync()
    assert calls["applies"] == 2


def test_a_failing_check_or_setup_never_breaks_the_game(api):
    def boom(ctx):
        raise ValueError("bad state")

    adapter = weekly_lib.Adapter("game-a", {"game_a_one": boom}, {"game_a_one": boom})
    api.status = week()
    assert adapter.sync()["modifier"] == "game_a_one"
    assert api.reports[-1] == ("game-a", "", False, "")


def test_a_broken_page_never_raises_into_the_game(api):
    adapter, _ = make_adapter()
    api.status = week()
    api.raise_on.add("report")
    assert adapter.sync() is not None


def test_listen_is_quiet_where_there_is_no_page(monkeypatch):
    monkeypatch.setitem(sys.modules, "js", types.ModuleType("js"))
    assert weekly_lib.listen(lambda: None) is False
