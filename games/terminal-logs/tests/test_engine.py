"""The file system and its rules, and the proofs about them (validate.py)."""

import random
import re
from pathlib import Path

import allfiles
import endings
import plan
import scripts
import shell
import validate
from fs import DIR_IDS, DOORS

GAME_DIR = Path(__file__).resolve().parent.parent
FILES = allfiles.FILES


def test_the_ship_has_its_files():
    assert len(FILES) == 140
    assert {r["dir"] for r in FILES.values()} == set(DIR_IDS) and len(DIR_IDS) == 9
    assert len(scripts.SCRIPTS) == 14 and len(scripts.FORK_IDS) == 12 and len(endings.ENDINGS) == 5
    assert all(p == p.lower() and " " not in p and r["text"] for p, r in FILES.items())
    for name in scripts.SCRIPT_IDS:
        assert "bin/%s.sh" % name in FILES


def test_every_fork_choice_writes_its_own_file():
    for name in scripts.FORK_IDS:
        for choice in scripts.SCRIPTS[name]["choices"]:
            assert [p for p, r in FILES.items() if r["made"] == "%s:%s" % (name, choice)], (name, choice)


def test_references_are_real_and_every_file_can_be_reached():
    assert validate.check_references() == []
    assert validate.unreachable_files() == []          # plan() also raises on a circular requirement


def test_all_five_endings_are_reachable_and_par_has_no_spare_step():
    pars = {}
    for end in endings.ENDING_IDS:
        path = validate.ending_path(end)
        assert validate.reaches(path, end), end
        assert validate.spare_steps(end) == [], end
        assert plan.par(end) == len(path)
        pars[end] = len(path)
    assert pars == {"logbook": 8, "burn": 13, "captain": 14, "standing-order": 11, "seal": 6}


def test_an_ending_command_is_learned_before_it_is_needed():
    for end in endings.ENDING_IDS:
        path = validate.ending_path(end)
        know = endings.ENDINGS[end]["know"]
        assert path.index("read " + know) < path.index("send " + end)
        assert end in FILES[know]["text"] or end == "burn", end
        assert "send " + end in FILES[know]["text"], end


def test_no_random_run_gets_stuck_and_the_quiet_archive_is_always_open():
    rng = random.Random(7)
    for _ in range(300):
        history, world, stuck = validate.walk(rng)
        assert not stuck, history
        if not world.ending:
            continue
        assert shell.replay(history)[0].ending == world.ending
    for _ in range(100):
        history, world, _ = validate.walk(rng, 40)
        if not world.ending:
            for command in plan.ending_plan(world, "seal"):
                assert world.execute(command)[1], command
            assert world.ending == "seal"


def test_a_locked_file_stays_shut_until_its_code_is_used():
    world = shell.World()
    assert not world.execute("read med/private-notes.txt")[0]
    assert not world.execute("unlock med")[0]
    world.execute("read crew/noor-note.txt")
    assert world.execute("unlock med")[1] and world.execute("read med/private-notes.txt")[1]
    assert not world.execute("read med/private-notes.txt")[1]          # reading again changes nothing


def test_parse_takes_typed_commands_and_refuses_the_rest():
    assert shell.parse("  LS /log ") == "list log"
    assert shell.parse("cat /log/day-001.log") == "read log/day-001.log"
    assert shell.parse("run bin/diag.sh") == "run diag"
    for bad in ("", "rm -rf /", "read a b c d", None, 7, "x" * 200):
        assert shell.parse(bad) == ""


def test_replay_drops_what_no_longer_applies():
    world, kept = shell.replay(["read crew/noor-note.txt", "read med/private-notes.txt", "nonsense", "unlock med", "unlock med"])
    assert kept == ["read crew/noor-note.txt", "unlock med"] and "med" in world.doors


def test_every_door_code_is_readable_without_its_own_door():
    for door, (_, key) in DOORS.items():
        steps = plan.plan(shell.World(), [("read", key)])
        assert "unlock " + door not in steps


def test_tone_and_determinism():
    words = re.compile(r"\b(dead|died|dies|death|kill\w*|blood\w*|corpse|suicid\w*|gore|murder\w*|body|bodies)\b", re.I)
    for path, record in FILES.items():
        assert not words.search(record["text"]), path
    for spec in endings.ENDINGS.values():
        assert not words.search(" ".join(spec["text"]))
    for source in GAME_DIR.glob("*.py"):
        assert not re.search(r"^\s*(import|from)\s+(random|time|datetime|secrets)\b", source.read_text(encoding="utf-8"), re.M) or source.name == "validate.py"
