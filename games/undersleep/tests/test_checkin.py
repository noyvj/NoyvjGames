"""The optional check-in: its rules, and the proof that what somebody writes there cannot reach the game, a save or a request."""

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import checkin
import game

GAME_DIR = Path(__file__).resolve().parent.parent
SECRET = "zebra-sentinel-9137"
SHOWN = {"char": "you", "wake": 450, "rhythm": 40}


def call(store, **request):
    request.setdefault("view", SHOWN)
    out = json.loads(checkin.handle(json.dumps(store) if isinstance(store, dict) else store, json.dumps(request)))
    return out


def on(**toggles):
    store = dict(checkin.empty_store(), enabled=True)
    store.update(toggles)
    return store


def week(wake="07:00", bed="23:00", n=7):
    return {"2026-12-%02d" % d: {"wake": wake, "bed": bed, "mood": 4} for d in range(1, n + 1)}


# ---- the rules ----

def test_everything_is_off_to_begin_with():
    for text in ("", "not json", "[1]", "{}"):
        out = call(text, action="view")
        assert out["store"] == checkin.empty_store() and out["total"] == 0
        assert out["effects"] == {"wake": None, "marker": "", "mood": None, "bonus": None, "meter": None, "lines": []}


def test_save_backfill_edit_and_delete():
    store = call(on(), action="save", date="2026-12-24", entry={"wake": "07:10", "mood": 4, "tags": ["exercise"]})["store"]
    store = call(store, action="save", date="2024-02-29", entry={"bed": "23:30"})["store"]     # any day can be filled in later
    out = call(store, action="view", date="2026-12-24")
    assert out["total"] == 2 and out["entry"]["mood"] == 4 and out["rows"][0]["date"] == "2026-12-24"
    store = call(store, action="save", date="2026-12-24", entry={"mood": 2})["store"]
    assert store["entries"]["2026-12-24"] == {"mood": 2}
    store = call(store, action="delete", date="2026-12-24")["store"]
    assert list(store["entries"]) == ["2024-02-29"]
    assert call(store, action="delete_all")["store"]["entries"] == {}


def test_only_the_default_tags_and_sensible_values_are_kept():
    entry = checkin.clean_entry({"bed": "24:00", "wake": "07:00\n", "sleep_q": 6, "mood": True, "energy": 1,
                                 "tags": ["caffeine", "my own tag", "screen-late", "caffeine"], "note": " two\n lines " + "x" * 300,
                                 "extra": 1})
    assert set(entry) == {"energy", "tags", "note"} and entry["tags"] == ["caffeine", "screen-late"]
    assert entry["note"].startswith("two lines x") and len(entry["note"]) <= checkin.NOTE_LIMIT
    assert checkin.clean_entry({"tags": [], "note": "  "}) is None
    for date in ("2026-02-29", "2026-13-01", "2026-1-1", "tomorrow", None):
        assert not checkin.valid_date(date), date
    assert not call(on(), action="save", date="2026-12-25", entry={})["ok"]


def test_pause_stops_new_check_ins_and_rests_the_extras():
    store = on(mirror=True, rhythm=True, paused=True, entries=week())
    out = call(store, action="save", date="2026-12-25", entry={"mood": 3})
    assert not out["ok"] and "2026-12-25" not in out["store"]["entries"]
    assert out["effects"]["lines"] == [] and out["effects"]["marker"] == ""
    assert call(store, action="export", format="json")["ok"] and call(store, action="delete", date="2026-12-01")["ok"]


def test_export_and_import_round_trip():
    store = on(entries={"2026-12-24": {"wake": "07:10", "note": '=SUM(A1) "quoted", comma', "tags": ["stress"]}})
    text = call(store, action="export", format="json")["export"]
    data = json.loads(text)
    assert set(data) == {"game", "kind", "schema", "entries"} and data["entries"] == store["entries"]
    table = call(store, action="export", format="csv")["export"]
    assert table.splitlines()[0] == "date,bed,wake,sleep_quality,mood,energy,tags,note"
    assert '"\'=SUM(A1) ""quoted"", comma"' in table                     # never a formula in a spreadsheet
    other = on(mirror=True, entries={"2026-12-24": {"mood": 1}, "2026-12-01": {"mood": 2}})
    check = call(other, action="import_check", text=text)
    assert check["replaces"] == 1 and check["store"]["entries"] == checkin.clean_entries(other["entries"])
    merged = call(other, action="import", text=text)["store"]
    assert merged["entries"]["2026-12-24"] == store["entries"]["2026-12-24"] and "2026-12-01" in merged["entries"] and merged["mirror"]
    for junk in ("", "nope", "[]", '{"entries": {}}', '{"kind": "check-in", "entries": {}}', "x" * 1100000, "[" * 100000):
        assert not call(other, action="import", text=junk)["ok"]


def test_rhythm_extra_is_capped_and_never_negative():
    assert checkin.rhythm_bonus(week()) == 10
    assert checkin.rhythm_bonus(week(n=2)) is None
    jumbled = {"2026-12-%02d" % d: {"wake": "%02d:00" % ((d * 5) % 24)} for d in range(1, 8)}
    assert 0 <= checkin.rhythm_bonus(jumbled) <= 10
    out = call(on(rhythm=True, entries=week()), action="view", view={"char": "you", "wake": 450, "rhythm": 95})
    assert out["effects"]["bonus"] == 10 and out["effects"]["meter"] == [95, 100] and "100 with it" in out["effects"]["lines"][0]


def test_gaps_between_check_ins_cost_nothing():
    spread = {d: {"wake": "07:00"} for d in ("2024-01-03", "2025-06-09", "2026-12-24")}
    assert checkin.rhythm_bonus(spread) == 10


def test_mirror_mode_draws_a_mark_and_a_rim_for_your_own_character_only():
    store = on(mirror=True, entries=week(wake="06:40"))
    out = call(store, action="view")["effects"]
    assert out["wake"] == 400 and out["mood"] == 4 and "us-you-wake" in out["marker"] and out["bonus"] is None
    assert call(store, action="view", view={"char": "juno", "wake": 450, "rhythm": 40})["effects"]["lines"] == []
    assert call(dict(store, enabled=False), action="view")["effects"]["lines"] == []


def test_nothing_it_says_advises_or_pushes():
    text = (GAME_DIR / "checkin.py").read_text(encoding="utf-8") + (GAME_DIR / "app-checkin.js").read_text(encoding="utf-8")
    assert not re.search(r"\b(should|streak\w*|missed|you forgot|try to|need more|too little|too late)\b", text, re.I)


def test_an_error_never_repeats_what_was_written():
    for request in ("[1]", "null", json.dumps({"action": "save", "date": [SECRET], "entry": SECRET})):
        assert SECRET not in checkin.handle(json.dumps(on()), request)


# ---- separability ----

def _imports(path):
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module.split(".")[0])
    return names


def test_the_game_never_imports_the_check_in_and_the_check_in_never_imports_game_state():
    for path in GAME_DIR.glob("*.py"):
        if path.name != "checkin.py":
            assert "checkin" not in _imports(path), path.name
    assert _imports(GAME_DIR / "checkin.py") == {"json", "re", "curve", "render", "blocks"}
    for name in ("curve", "render", "blocks"):
        assert not _imports(GAME_DIR / (name + ".py")) & {"world", "runs", "day", "view", "game"}, name


def test_the_page_script_has_no_way_to_pass_check_ins_on():
    script = (GAME_DIR / "app-checkin.js").read_text(encoding="utf-8")
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", script, flags=re.S)
    assert re.findall(r"fetch\(([^)]*)\)", code) == ['"checkin.py", { cache: "no-cache" }']
    for banned in ("XMLHttpRequest", "sendBeacon", "WebSocket", "console.", "A.send", "A.persist", "A.engine.", "cookie",
                   "indexedDB", "sessionStorage", "clipboard", "location", "postMessage"):
        assert banned not in code, banned
    for path in GAME_DIR.glob("*.js"):
        if path.name != "app-checkin.js":
            assert "checkin" not in path.read_text(encoding="utf-8").lower().replace("app-checkin", ""), path.name
    assert "checkin.py" not in (GAME_DIR / "app-1-core.js").read_text(encoding="utf-8")


DAYS = [{"action": "reset"}, {"action": "open"}, {"action": "run"}, {"action": "choose", "i": 0}, {"action": "run"},
        {"action": "choose", "i": 1}, {"action": "add", "kind": "rest"}, {"action": "run"}, {"action": "keepsake"},
        {"action": "touch", "field": "wake", "value": 480}, {"action": "open"}]


def _play(with_check_ins):
    replies, store = [], on(mirror=True, rhythm=True)
    for request in DAYS:
        replies.append(game.handle(json.dumps(request)))
        if with_check_ins:
            store = call(store, action="save", date="2026-12-%02d" % len(replies),
                         entry={"wake": "03:17", "bed": "19:41", "mood": 1, "note": SECRET})["store"]
            call(store, action="export", format="json")
    return replies, json.dumps(game.get_state(), sort_keys=True), store


def test_the_game_and_its_save_are_identical_with_and_without_check_ins():
    plain_replies, plain_state, _ = _play(False)
    replies, state, store = _play(True)
    assert replies == plain_replies and state == plain_state
    assert len(store["entries"]) == len(DAYS) and SECRET in json.dumps(store)
    for text in replies + [state]:
        assert SECRET not in text and "03:17" not in text and "19:41" not in text
    game.handle(json.dumps({"action": "reset"}))


def test_the_save_cannot_be_given_check_in_data():
    game.load_state({"schema": 2, "intro_seen": True, "checkin": on(entries=week()), "entries": week(), "note": SECRET})
    state = json.dumps(game.get_state())
    assert "entries" not in state and SECRET not in state and "checkin" not in state
    game.handle(json.dumps({"action": "reset"}))


def test_the_engine_works_with_the_check_in_deleted():
    code = ("import sys, json; sys.modules['checkin'] = None; sys.path.insert(0, %r); import game; "
            "[game.handle(json.dumps(r)) for r in %r]; assert game.get_state()") % (str(GAME_DIR), DAYS)
    subprocess.run([sys.executable, "-c", code], check=True)


def test_no_achievement_is_tied_to_the_check_in():
    for name in ("achievements.py", "achievements.json"):
        text = (GAME_DIR / name).read_text(encoding="utf-8").lower()
        assert "check-in" not in text and "checkin" not in text
