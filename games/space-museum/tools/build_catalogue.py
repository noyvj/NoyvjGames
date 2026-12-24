"""Dev tool: write catalogue.json, one museum object for every achievement in games/*/achievements.json.

    python3 tools/build_catalogue.py           rewrite catalogue.json
    python3 tools/build_catalogue.py --check   exit 1 if it is out of date

The page also tops the catalogue up by itself for anything newer, so an out-of-date file never hides an object."""

import json
import re
import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
ROOT = GAME.parent.parent
for path in (GAME, GAME / "tools"):
    sys.path.insert(0, str(path))

import catalogue  # noqa: E402
from overrides import OVERRIDES  # noqa: E402


def game_name(folder):
    page = folder / "index.html"
    found = re.search(r"<title>([^<]*)</title>", page.read_text(encoding="utf-8")) if page.exists() else None
    name = re.split(r"\s[-|]\s", found.group(1))[0].strip() if found else ""
    return name.replace("&#39;", "'").replace("&amp;", "&") or catalogue.title_of(folder.name)


def build(root=ROOT):
    """(games, rows) from every achievements.json under root/games."""
    games, rows, used = {}, [], set()
    for path in sorted((root / "games").glob("*/achievements.json")):
        slug = path.parent.name
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data["achievements"] if isinstance(data, dict) else data
        if not entries:
            continue
        games[slug] = game_name(path.parent)
        for entry in entries:
            key = (slug, entry["id"])
            used.add(key)
            obj = catalogue.mint(slug, entry["id"], entry["label"], entry.get("description", ""), games[slug], OVERRIDES.get(key))
            rows.append([slug, entry["id"], obj["name"], obj["line"], obj["theme"], obj["size"], obj["era"], obj["shape"], obj["why"]])
    return games, rows, sorted(set(OVERRIDES) - used)


def text(games, rows):
    lines = ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in rows)
    return '{"games": %s,\n"objects": [\n%s\n]}\n' % (json.dumps(games, ensure_ascii=False, separators=(",", ":")), lines)


def main():
    games, rows, missing = build()
    if missing:
        raise SystemExit("overrides for achievements that no longer exist: %s" % missing)
    out = text(games, rows)
    target = GAME / "catalogue.json"
    if "--check" in sys.argv:
        if not target.exists() or target.read_text(encoding="utf-8") != out:
            raise SystemExit("catalogue.json is out of date: run python3 tools/build_catalogue.py")
        return
    target.write_text(out, encoding="utf-8")
    print("wrote %d objects from %d games" % (len(rows), len(games)))


if __name__ == "__main__":
    main()
