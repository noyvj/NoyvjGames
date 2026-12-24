"""The engine through `handle`: commands, rewind, endings, hints, save and achievements."""

import json
from pathlib import Path

import achievements
import endings
import game
import scripts
import shell
from helpers import cmd, fresh, h, path_to, play

GAME_DIR = Path(__file__).resolve().parent.parent


def state():
    return json.loads(json.dumps(game.get_state()))


def test_a_fresh_game_saves_as_nothing_and_shows_the_first_view():
    view = fresh()
    assert state() == {} and view["intro"] and view["cwd"] == "tmp" and view["totals"]["files"] == 140
    assert view["files"] and view["map"].startswith("<svg") and view["ending"] is None


def test_commands_read_list_search_and_refuse():
    fresh()
    assert cmd("list crew")["cwd"] == "crew"
    view = cmd("read crew/roster.txt")
    assert view["totals"]["read"] == 1 and "read crew/roster.txt" in view["history"]
    assert cmd("read crew/roster.txt")["history"] == view["history"]           # again: nothing new
    assert cmd("search tendd")["ok"] and not cmd("search banana")["ok"]
    assert not cmd("delete everything")["ok"] and not cmd("run diag")["ok"]
    assert cmd("help")["ok"] and cmd("ls /log")["cwd"] == "log"


def test_a_locked_file_says_where_to_look_by_difficulty():
    for level, expected in (("easy", "mail/pim-to-cal.eml"), ("normal", "somewhere in /mail"), ("hard", None)):
        fresh()
        view = json.loads(game.handle(json.dumps({"action": "command", "text": "read eng/panel-notes.txt", "level": level})))
        said = " ".join(t for _, t in view["screen"][-1]["lines"])
        assert not view["ok"] and (expected in said if expected else "/mail" not in said)
    h("open", level="normal")


def test_every_ending_is_reached_and_closes_the_run():
    fresh()
    for end in endings.ENDING_IDS:
        h("rewind", n=0)
        view = play(path_to(end))
        assert view["ending"]["id"] == end and view["moves"] is not None
        assert not any(m.startswith(("run ", "send ")) for m in view["moves"])
        assert not cmd("run recover-spool")["ok"]
    assert state()["endings"] == list(endings.ENDING_IDS)
    assert {a["id"] for a in h("open")["achievements"] if a["earned"]} >= {"first_ending", "three_endings", "every_ending"}


def test_rewind_keeps_what_was_seen():
    fresh()
    play(["read bin/garden.sh", "read crew/benedek-tray.txt", "run garden water", "read crew/tray-sprouts.txt"])
    view = h("rewind", n=2)
    assert view["history"] == ["read bin/garden.sh", "read crew/benedek-tray.txt"] and view["totals"]["read"] == 3
    assert state()["rewinds"] == 1 and state()["ran"] == ["garden"]
    assert not cmd("read crew/tray-sprouts.txt")["ok"]                          # it is not written in this run
    assert cmd("run garden rest")["ok"]
    assert not h("rewind", n=99)["ok"] and not h("rewind", n=True)["ok"]


def test_the_hint_ladder_leads_to_every_ending_and_every_file():
    fresh()
    for _ in range(1500):
        out = None
        for _rung in range(3):
            out = h("hint")
        hint = out["hint"]
        if hint["command"]:
            assert cmd(hint["command"])["ok"], hint["command"]
        elif hint["rewind"] is not None:
            assert h("rewind", n=hint["rewind"])["ok"]
        else:
            break
    view = h("open")
    assert view["totals"]["endings"] == 5 and view["totals"]["read"] == 140 and view["totals"]["ran"] == len(scripts.SCRIPTS)
    earned = {a["id"] for a in view["achievements"] if a["earned"]}
    assert earned == set(achievements.IDS), set(achievements.IDS) - earned      # every achievement is reachable


def test_save_round_trip_and_bad_saves():
    fresh()
    play(path_to("standing-order"))
    h("rewind", n=3)
    h("hint")
    saved = state()
    game.load_state(json.loads(json.dumps(saved)))
    assert state() == saved
    for bad in (None, [], "x", {"history": "no", "read": [1, "nope"], "ran": {"a": 1}, "rewinds": -4, "hints": [1], "endings": ["zzz"]}):
        game.load_state(bad)
        assert state() == {}
    game.load_state({"history": ["send seal", "read crew/roster.txt", "unlock core"]})
    assert state()["history"] == ["read crew/roster.txt"]


def test_manifest_matches_the_code_and_bad_requests_are_answered():
    manifest = json.loads((GAME_DIR / "achievements.json").read_text(encoding="utf-8"))["achievements"]
    assert [a["id"] for a in manifest] == list(achievements.IDS) and len(manifest) == 14
    assert [a["label"] for a in manifest] == [a[1] for a in achievements.ACHIEVEMENTS]
    assert "error" in json.loads(game.handle("{")) and "error" in h("nonsense")
    assert shell.parse("RUN diag") == "run diag"
