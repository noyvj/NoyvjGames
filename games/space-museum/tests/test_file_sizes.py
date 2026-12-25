"""No file in this folder grows past about 12,000 estimated tokens (bytes / 4), and CLAUDE.md stays short. catalogue.json is generated data."""

from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent


def test_every_file_stays_small():
    for path in GAME_DIR.rglob("*"):
        if path.is_file() and path.suffix in {".py", ".js", ".css", ".html", ".json", ".md"} and path.name not in ("pc.html", "catalogue.json"):
            assert path.stat().st_size <= 48_000, path.name
    assert (GAME_DIR / "CLAUDE.md").stat().st_size < 30_000
