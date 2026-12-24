"""No file of this game grows past about 12,000 estimated tokens (bytes / 4)."""

from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
LIMIT = 12_000 * 4


def test_every_source_file_is_small():
    files = [p for p in list(GAME_DIR.glob("*")) + list(GAME_DIR.glob("tests/*.py")) + list(GAME_DIR.glob("tools/*.py"))
             if p.suffix in (".py", ".js", ".css", ".html") and p.name != "pc.html"]
    too_big = ["%s: %d" % (p.name, p.stat().st_size) for p in files if p.stat().st_size > LIMIT]
    assert files and not too_big, too_big
