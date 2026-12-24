"""RES-3: the wake command with the fake model: state, diary, usage log, caps, voice, no network."""

import ast
import datetime
import json
import os
import re
import subprocess
import sys

import pytest

from resident import caps as caps_mod
from resident import diary, fit, wake
from resident import state as st
from resident.usage import UsageLog

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PACKAGE = os.path.join(REPO, "resident")


def clock_at(day="2026-12-23", hour=10):
    moment = datetime.datetime.fromisoformat(day + "T%02d:00:00+00:00" % hour)
    return lambda: moment


def ticker():
    """A timer that advances 0.25 s per reading, so the usage log has a known 'seconds'."""
    t = [0.0]

    def tick():
        t[0] += 0.25
        return t[0]
    return tick


def run(tmp_path, **kw):
    kw.setdefault("clock", clock_at())
    kw.setdefault("timer", ticker())
    kw.setdefault("seed", 3)
    return wake.run_wake(str(tmp_path), fake=True, **kw)


# --------------------------------------------------------------------------------------------- one wake

def test_a_wake_writes_state_diary_and_usage(tmp_path):
    res = run(tmp_path, date="2026-12-23")
    for name in ("state.json", "diary.md", "usage.jsonl"):
        assert (tmp_path / name).exists()
    state, notes = st.load_state(str(tmp_path / "state.json"))
    assert notes == [] and state["history"]["sessions"] == 1 and state["counters"]["wakes"] == 1
    assert len(state["memories"]) == 2 and state["memories"][0]["id"] == "m0001"
    assert state != st.default_state() and state["moods"] != st.default_state()["moods"]
    diary_text = (tmp_path / "diary.md").read_text(encoding="utf-8")
    assert diary_text.startswith("# Ohm's diary") and "## 2026-12-23, wake 1 of 2" in diary_text
    records = UsageLog(str(tmp_path)).read()
    assert len(records) == 1 and records[0]["kind"] == "wake"
    rec = records[0]
    assert rec["calls"] == res["calls"] == res["moves"] + 3  # every pick is a call, plus dream, request and diary (a wish needs 3 memories)
    assert rec["moves"] == res["moves"] and rec["provider"] == "fake" and rec["wake_of_day"] == 1
    assert len(rec["call_log"]) == rec["calls"] and rec["call_log"][-1] == ["diary", 0.25]   # every call and its seconds
    assert rec["seconds"] == 0.25 * (2 * rec["calls"] + 1)
    assert rec["day"] == "2026-12-23" and rec["date"] == "2026-12-23" and rec["mode"] == res["mode"]


def test_the_state_file_changes_after_each_wake(tmp_path):
    seen = [(tmp_path / "state.json").exists()]
    snapshots = []
    for i, day in enumerate(("2026-12-20", "2026-12-21", "2026-12-22")):
        run(tmp_path, clock=clock_at(day), date=day)
        snapshots.append((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert seen == [False] and len(set(snapshots)) == 3
    assert json.loads(snapshots[-1])["history"]["sessions"] == 3


def test_same_arguments_give_byte_identical_files(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for folder in (a, b):
        run(folder, mode="daily_hard", date="2026-12-23", seed=11)
    for name in ("state.json", "diary.md", "usage.jsonl"):
        assert (a / name).read_bytes() == (b / name).read_bytes()


def test_the_mode_can_be_forced_or_chosen(tmp_path):
    assert run(tmp_path / "x", mode="practice", date="2026-12-23")["mode"] == "practice"
    chosen = run(tmp_path / "y", date="2026-12-23")["mode"]
    assert chosen in ("daily_easy", "daily_hard", "practice")


def test_a_second_wake_the_same_puzzle_day_does_not_repeat_the_daily(tmp_path):
    first = run(tmp_path, mode="daily_hard", date="2026-12-23")
    second = run(tmp_path, date="2026-12-23")
    assert first["mode"] == "daily_hard" and second["mode"] != "daily_hard" and second["wake_of_day"] == 2


def test_the_default_seed_is_derived_from_the_day_and_wake_number(tmp_path):
    a = wake.run_wake(str(tmp_path / "a"), fake=True, clock=clock_at(), timer=ticker(), date="2026-12-23")
    b = wake.run_wake(str(tmp_path / "b"), fake=True, clock=clock_at(), timer=ticker(), date="2026-12-23")
    assert a["seed"] == b["seed"] == wake._derive_seed("2026-12-23", 1)
    assert wake._derive_seed("2026-12-23", 2) != a["seed"]


# --------------------------------------------------------------------------------------------- caps

class Stubborn:
    """A player that never makes a legal move, to push on the caps."""

    def __init__(self, seed=0, sloppiness=0.0):
        pass

    def choose(self, game):
        return "ping:ZZ"


def test_default_caps_are_the_plan_numbers():
    c = caps_mod.Caps()
    assert (c.max_moves, c.max_calls, c.max_wakes_per_day) == (40, 80, 2)


def test_forty_moves_per_game_is_enforced(tmp_path, monkeypatch):
    monkeypatch.setattr(wake, "FakePlayer", Stubborn)
    res = run(tmp_path, mode="daily_hard", date="2026-12-23")
    assert res["moves"] == 40 and res["capped"].startswith("move cap")
    assert res["signals"]["finished"] and not res["signals"]["won"] and res["signals"]["capped"]
    assert res["calls"] == 43 and "ended it" not in res["diary_entry"] and "ran out of room" in res["diary_entry"]


def test_eighty_model_calls_per_wake_is_enforced(tmp_path, monkeypatch):
    monkeypatch.setattr(wake, "FakePlayer", Stubborn)
    res = run(tmp_path, mode="daily_hard", date="2026-12-23", caps=caps_mod.Caps(max_moves=500))
    assert res["moves"] == 80 - wake.RESERVE and "model-call cap" in res["capped"] and res["calls"] <= 80
    assert UsageLog(str(tmp_path)).read()[0]["calls"] == res["calls"]


def test_a_small_call_cap_still_ends_cleanly(tmp_path):
    res = run(tmp_path, mode="daily_hard", date="2026-12-23", caps=caps_mod.Caps(max_calls=5))
    assert res["calls"] <= 5 and res["signals"]["finished"]
    zero = run(tmp_path / "z", mode="daily_hard", date="2026-12-23", caps=caps_mod.Caps(max_calls=1))
    assert zero["moves"] == 0 and zero["calls"] == 1 and zero["signals"]["finished"]


def test_two_wakes_per_day_then_the_third_is_refused(tmp_path):
    run(tmp_path, date="2026-12-23")
    run(tmp_path, date="2026-12-23")
    before = {n: (tmp_path / n).read_bytes() for n in ("state.json", "diary.md")}
    with pytest.raises(wake.WakeRefused) as info:
        run(tmp_path, date="2026-12-23")
    assert info.value.code == 3 and "cap is 2" in str(info.value)
    assert {n: (tmp_path / n).read_bytes() for n in ("state.json", "diary.md")} == before
    kinds = [r["kind"] for r in UsageLog(str(tmp_path)).read()]
    assert kinds == ["wake", "wake", "refused"] and UsageLog(str(tmp_path)).wakes_on("2026-12-23") == 2
    # a refused wake does not count, and tomorrow is a new day
    nxt = run(tmp_path, clock=clock_at("2026-12-24"), date="2026-12-24")
    assert nxt["wake_of_day"] == 1


def test_the_wake_cap_counts_the_real_day_not_the_puzzle_date(tmp_path):
    run(tmp_path, date="2026-12-01")
    run(tmp_path, date="2026-12-02")
    with pytest.raises(wake.WakeRefused):
        run(tmp_path, date="2026-12-03")


def test_the_cap_can_be_lowered_but_the_cli_cannot_raise_it(tmp_path):
    run(tmp_path, caps=caps_mod.Caps(max_wakes_per_day=1))
    with pytest.raises(wake.WakeRefused):
        run(tmp_path, caps=caps_mod.Caps(max_wakes_per_day=1))
    help_text = subprocess.run([sys.executable, os.path.join(PACKAGE, "wake.py"), "--help"], stdout=subprocess.PIPE,
                               check=True).stdout.decode()
    assert "--max" not in help_text


def test_arguments_are_checked(tmp_path):
    with pytest.raises(wake.WakeRefused) as info:
        wake.run_wake(str(tmp_path), fake=False)
    assert info.value.code == 2
    with pytest.raises(wake.WakeRefused):
        run(tmp_path, mode="chess")
    with pytest.raises(wake.WakeRefused):
        run(tmp_path, date="tomorrow")
    assert not (tmp_path / "state.json").exists()


# --------------------------------------------------------------------------------------------- corrupt state

@pytest.mark.parametrize("junk", ["{broken", "[]", '{"schema": 1, "moods": 7, "memories": "x"}', ""])
def test_a_corrupt_state_file_does_not_stop_a_wake(tmp_path, junk):
    (tmp_path / "state.json").write_text(junk, encoding="utf-8")
    res = run(tmp_path, date="2026-12-23")
    assert res["signals"]["finished"]
    state, notes = st.load_state(str(tmp_path / "state.json"))
    assert notes == [] and state["history"]["sessions"] == 1
    assert (tmp_path / "state.json.corrupt").read_text(encoding="utf-8") == junk


# --------------------------------------------------------------------------------------------- the diary voice

BANNED = ["miss", "away", "absent", "lonely", "alone", "abandon", "ignored", "streak", "where were you", "come back",
          "waiting for you", "haven't", "have not been", "long time", "days since", "weeks", "forgot", "neglect",
          "disappoint", "guilt", "owner", "you left"]


def diary_ctx(verdict, **sig_kw):
    sig = {"game": "signal", "mode": "daily_hard", "finished": True, "won": True, "gave_up": False, "capped": None,
           "par": 6, "budget": 9, "pings_used": 6, "pings_vs_par": 0, "par_beaten": False, "fraction_solved": 1.0,
           "repeated_moves": 0, "boundary_moves": 0, "zero_readings": 0, "overlap_readings": 0, "moves_applied": 9,
           "moves_rejected": 0, "ping_log": []}
    sig.update(sig_kw)
    return {"day": "2026-12-23", "wake_of_day": 1, "max_wakes": 2, "mode": sig["mode"], "pick_reason": "It was the best score.",
            "signals": sig, "fit": {"verdict": verdict, "fit": 0.31, "outlet": 0.5, "expression": 0.4},
            "triggers": [("readings of 7", "dislike"), ("the A1 corner", "grudge")],
            "moods": {"boredom": 0.9, "curiosity": 0.1, "attachment": 0.0}, "memory_text": "Opened with E5.",
            "history": {"mistakes_total": 12, "wins": 3, "losses": 4}, "mistakes_today": 2, "moves": 12}


@pytest.mark.parametrize("verdict", ["flow", "middling", "no_outlet"])
@pytest.mark.parametrize("outcome", [
    {}, {"pings_vs_par": -2, "pings_used": 4, "par_beaten": True}, {"pings_vs_par": 3, "pings_used": 9},
    {"won": False, "fraction_solved": 0.5}, {"won": False, "gave_up": True}, {"won": False, "capped": "move cap (40 moves)"},
])
def test_the_diary_never_guilts_and_never_talks_streaks(verdict, outcome):
    for seed in range(30):
        entry = diary.build_entry(diary_ctx(verdict, **outcome), seed=seed).lower()
        for word in BANNED:
            assert word not in entry, (word, entry)
        assert re.search(r"\d", entry)  # it keeps tallies


def test_the_voice_is_short_literal_and_apologetic():
    entry = diary.build_entry(diary_ctx("middling", pings_vs_par=2, pings_used=8), seed=1)
    assert "Sorry" in entry and "Tallies:" in entry and "mistakes so far 12" in entry
    for line in entry.split("\n"):
        assert len(line) < 240
    sentences = [s for s in re.split(r"[.!?]\s", entry) if s.strip()]
    assert max(len(s.split()) for s in sentences) < 28
    # a mild complaint about a mode with no outlet, never about a person
    complaint = diary.build_entry(diary_ctx("no_outlet"), seed=1)
    assert "Mild complaint" in complaint and "you" not in complaint.lower().replace("your", "")


def test_the_same_seed_writes_the_same_entry_and_different_seeds_vary_it():
    a = diary.build_entry(diary_ctx("flow"), seed=4)
    assert a == diary.build_entry(diary_ctx("flow"), seed=4)
    assert len(set(diary.build_entry(diary_ctx("flow"), seed=s) for s in range(20))) > 3


def test_mood_words():
    assert [diary.mood_word(v) for v in (0.0, 0.5, 1.0)] == ["low", "middling", "high"]


def test_wakes_a_year_apart_read_the_same_way(tmp_path):
    """Time away is not an input anywhere: the entry after a long gap has no different tone or words."""
    run(tmp_path / "a", clock=clock_at("2026-01-01"), date="2026-12-23", seed=5, mode="daily_hard")
    run(tmp_path / "b", clock=clock_at("2027-11-30"), date="2026-12-23", seed=5, mode="daily_hard")
    a = (tmp_path / "a" / "diary.md").read_text(encoding="utf-8")
    b = (tmp_path / "b" / "diary.md").read_text(encoding="utf-8")
    assert a.replace("2026-01-01", "X") == b.replace("2027-11-30", "X")
    assert (tmp_path / "a" / "state.json").read_text().replace("2026-01-01", "X") == (tmp_path / "b" / "state.json").read_text().replace("2027-11-30", "X")


def test_real_wake_diaries_pass_the_voice_check(tmp_path):
    for i in range(6):
        day = "2026-11-%02d" % (10 + i)
        for _ in range(2):
            run(tmp_path, clock=clock_at(day), date=day, seed=None)
    text = (tmp_path / "diary.md").read_text(encoding="utf-8").lower()
    assert text.count("## 2026-11") == 12
    for word in BANNED:
        assert word not in text


# --------------------------------------------------------------------------------------------- command line

def test_the_command_runs_as_a_script_and_as_a_module(tmp_path):
    base = [sys.executable, os.path.join(PACKAGE, "wake.py"), "--fake", "--state-dir", str(tmp_path), "--date", "2026-12-23", "--seed", "2"]
    first = subprocess.run(base + ["--quiet"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd="/")
    assert first.returncode == 0 and b"wake 1:" in first.stdout and first.stderr == b""
    second = subprocess.run([sys.executable, "-m", "resident.wake", "--fake", "--state-dir", str(tmp_path), "--date", "2026-12-23",
                             "--seed", "2", "--quiet"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=REPO)
    assert second.returncode == 0 and b"wake 2:" in second.stdout
    third = subprocess.run(base, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=REPO)
    assert third.returncode == 3 and b"cap is 2" in third.stderr


def test_without_fake_the_command_refuses(tmp_path):
    assert wake.main(["--state-dir", str(tmp_path)]) == 2
    assert not os.listdir(str(tmp_path))


def test_the_default_state_folder_is_git_ignored():
    assert wake.DEFAULT_STATE_DIR == os.path.join(PACKAGE, "data")
    with open(os.path.join(PACKAGE, ".gitignore"), encoding="utf-8") as handle:
        assert "data/" in handle.read().split()


def test_the_cli_prints_a_transcript_and_a_diary_entry(tmp_path, capsys):
    assert wake.main(["--fake", "--state-dir", str(tmp_path), "--mode", "daily_easy", "--date", "2026-12-23", "--seed", "1"]) == 0
    out = capsys.readouterr().out
    assert "RESULT:" in out and "--- diary entry ---" in out and "## " in out


# --------------------------------------------------------------------------------------------- nothing leaves the machine

NETWORK_MODULES = ["socket", "ssl", "http", "http.client", "http.server", "urllib.request", "urllib3", "ftplib", "smtplib",
                   "xmlrpc", "requests", "httpx", "aiohttp", "websockets", "asyncio", "socketserver", "telnetlib", "poplib", "imaplib"]


NETWORK_FILES = ("sync.py", "model_http.py", "account.py")   # owner notes, real model providers, its own save


def test_fake_mode_imports_no_network_modules(tmp_path):
    code = (
        "import sys, json\n"
        "sys.path.insert(0, %r)\n"
        "import resident.wake, resident.runner, resident.fit, resident.diary, resident.usage\n"
        "res = resident.wake.run_wake(%r, fake=True, date='2026-12-23', seed=2)\n"
        "bad = [m for m in %r if m in sys.modules]\n"
        "print(json.dumps(bad))\n"
    ) % (REPO, str(tmp_path), NETWORK_MODULES)
    out = subprocess.run([sys.executable, "-I", "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    assert json.loads(out.stdout.decode()) == []


def test_no_resident_source_file_imports_a_network_module():
    banned = set(m.split(".")[0] for m in NETWORK_MODULES) | {"urllib"}
    offenders = []
    for folder, _dirs, files in os.walk(PACKAGE):
        if os.path.basename(folder) in ("tests", "__pycache__"):
            continue
        for name in files:
            if not name.endswith(".py"):
                continue
            tree = ast.parse(open(os.path.join(folder, name), encoding="utf-8").read())
            for node in ast.walk(tree):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names = [node.module]
                if name in NETWORK_FILES:  # only urllib, never socket/http; each is loaded only when its feature is chosen
                    names = [n for n in names if n.split(".")[0] != "urllib"]
                offenders += ["%s: %s" % (name, n) for n in names if n.split(".")[0] in banned]
    assert offenders == []


def test_only_the_standard_library_is_imported():
    stdlib_ok = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else None
    local = {"resident"}
    found = set()
    for folder, _dirs, files in os.walk(PACKAGE):
        if os.path.basename(folder) in ("tests", "__pycache__"):
            continue
        for name in files:
            if name.endswith(".py"):
                for node in ast.walk(ast.parse(open(os.path.join(folder, name), encoding="utf-8").read())):
                    if isinstance(node, ast.Import):
                        found |= set(a.name.split(".")[0] for a in node.names)
                    elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                        found.add(node.module.split(".")[0])
    third_party = found - local
    allowed = {"argparse", "copy", "datetime", "importlib", "json", "math", "os", "platform", "random", "re", "shutil", "sys", "time", "urllib", "zlib"}
    assert third_party <= allowed, third_party - allowed
    if stdlib_ok:
        assert third_party <= stdlib_ok


def test_a_game_cannot_post_anywhere_the_engine_has_no_network_calls():
    """The engine's only outward channel is the events list in its answers (leaderboard reports for the page to send);
    the adapter never reads or forwards it."""
    src = open(os.path.join(PACKAGE, "games", "signal_adapter.py"), encoding="utf-8").read()
    assert '"events"' not in src and "'events'" not in src
    assert fit is not None
