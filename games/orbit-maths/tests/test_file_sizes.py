"""Orbit Maths is split into small files so a small local AI (it must read a whole file to edit it) can edit them: none passes about 12,000 estimated
tokens (bytes / 4)."""

from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent.parent
MAX_TOKENS = 12_000
EXEMPT = {"CLAUDE.md", "pc.html"}            # documentation, and the generated Desktop page
SUFFIXES = {".py", ".js", ".css", ".html", ".md", ".txt"}


def test_no_editable_file_is_over_the_token_limit():
    too_big = {}
    for path in sorted(GAME_DIR.rglob("*")):
        if not path.is_file() or path.suffix not in SUFFIXES or path.name in EXEMPT or "__pycache__" in path.parts or ".pytest_cache" in path.parts:
            continue
        tokens = len(path.read_bytes().replace(b"\r\n", b"\n")) // 4
        if tokens > MAX_TOKENS:
            too_big[str(path.relative_to(GAME_DIR))] = tokens
    assert not too_big, "split these files (limit %d tokens): %s" % (MAX_TOKENS, too_big)
