"""The brief's hard rules as tests: no timers, no energy, no randomness, nothing that loses progress, no audio, no leaderboards, every action
visibly counted, never colour alone."""

import ast
import json
import re
from pathlib import Path

import bays
import game

GAME_DIR = Path(__file__).resolve().parent.parent
APP = "\n".join(p.read_text(encoding="utf-8") for p in sorted(GAME_DIR.glob("app*.js")))
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")
CSS = (GAME_DIR / "style.css").read_text(encoding="utf-8")
BANNED = re.compile(r"\b(timer|countdown|stopwatch|energy|stamina|lives|hearts|streak|daily|premium|gems?|loot ?box|deck of cards|leaderboard|hurry|expires?|limited time|audio|sound effect)\b", re.IGNORECASE)


def call(**req):
    return json.loads(game.handle(json.dumps(req)))


def _py_strings(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body and isinstance(node.body[0], ast.Expr):
            skip.add(id(node.body[0].value))
    return [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip]


def test_no_banned_words_in_anything_the_player_reads():
    for path in GAME_DIR.glob("*.py"):
        if path.name == "info.py":                                     # the About page may say what the game will never do
            continue
        for text in _py_strings(path):
            hit = BANNED.search(text)
            assert not hit, "%s: %r in %r" % (path.name, hit and hit.group(0), text[:60])
    for chunk in re.findall(r'"((?:[^"\\\n]|\\.)*)"', APP):
        assert not BANNED.search(chunk), chunk
    assert not BANNED.search(re.sub(r"<[^>]+>", " ", HTML).replace("Advertisement", ""))


def test_the_engine_reads_no_clock_and_no_random_source():
    for path in GAME_DIR.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(time|datetime|random|secrets)\b", text, flags=re.M), path.name
    assert "Date" not in APP and "Math.random" not in APP and "performance.now" not in APP


def test_the_page_only_uses_cosmetic_timeouts_and_no_interval_and_no_audio():
    uses = re.findall(r"(setInterval|setTimeout)\(", APP)
    assert set(uses) == {"setTimeout"} and len(uses) == 1             # the screen-reader announcement
    assert "<audio" not in HTML and "new Audio" not in APP and "AudioContext" not in APP and re.findall(r"shared/(sfx[a-z-]*)\.js", HTML) == ["sfx", "sfx-cues"]   # AU-3: only the shared chimes, off by default


def test_no_leaderboard_or_network_calls_in_the_game_page():
    assert not re.search(r"fetch\([^)]*(http|/app/|leaderboard)", APP)
    assert "leaderboard" not in HTML.lower()


def test_nothing_can_be_lost_and_a_bay_can_always_be_started_again():
    game.game.__init__()
    for d in bays.BY_ID["first-pallet"].line:
        call(action="thrust", d=d)
    assert call(action="open")["totals"]["cleared"] == 1
    call(action="restart")
    v = call(action="open")
    assert v["totals"]["cleared"] == 1 and v["bay"]["status"] == "cleared" and v["bay"]["moves"] == 0           # states only go up
    for _ in range(50):
        call(action="thrust", d="D")
        call(action="restart")
        call(action="back")
        call(action="restart")
    assert call(action="open")["totals"]["cleared"] == 1


def test_a_wrong_move_is_never_a_dead_end_for_the_player():
    """From any position reached by any thrusts, Restart is available and the bay is back to its start."""
    game.game.__init__()
    for bay in bays.ALL_BAYS[:3]:
        call(action="pick", bay=bay.id)
        for d in "DRULDRULURDL":
            call(action="thrust", d=d)
        v = call(action="restart")
        assert v["bay"]["moves"] == 0 and v["bay"]["docked"] == 0 and v["ok"]


def test_no_state_is_told_by_colour_alone():
    for needle in (".zg-pad-outline", "stroke-dasharray", ".zg-crate-letter", ".zg-tick", ".zg-hatch-slat"):
        assert needle in CSS
    svg = call(action="open")["bay"]["svg"]
    assert ">A</text>" in svg                                               # the crate and its pad both carry the letter
    assert all("docked" in w or "loose" in w or "Dock pad" in w or w.startswith("You are") for w in call(action="open")["bay"]["words"])


def test_there_are_no_images_or_audio_files_in_the_folder():
    for path in GAME_DIR.rglob("*"):
        assert path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp3", ".ogg", ".wav"}, path
