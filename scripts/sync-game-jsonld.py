#!/usr/bin/env python3
"""Copy each game's generated JSON-LD (share/jsonld/<slug>.json) into the inline block of its index.html (adding the
block to a page that has none) and rebuild its pc.html, so the pages never go stale against the generated files.

    python3 scripts/sync-game-jsonld.py          rewrite what is out of date
    python3 scripts/sync-game-jsonld.py --check  exit 1 if anything is out of date, change nothing

Why: scripts/generate-seo.py rewrites every share/jsonld/<slug>.json with the game's last-updated date, and each
game's tests compare the inline copy in index.html with that file. Run this right after generate-seo.py (the
register_game.py tool does).
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOCK = re.compile(r'<script type="application/ld\+json"[^>]*>\n(.*?)\n</script>', re.S)


def stale_games():
    out = []
    for game in sorted((ROOT / "games").iterdir()):
        index, ld = game / "index.html", ROOT / "share" / "jsonld" / (game.name + ".json")
        if not index.exists() or not ld.exists():
            continue
        match = BLOCK.search(index.read_text(encoding="utf-8"))
        if not match:
            out.append(game.name)          # a game page that does not carry its block yet
            continue
        try:
            current = json.loads(match.group(1).replace("<\\/", "</"))
        except ValueError:
            continue
        if current != json.loads(ld.read_text(encoding="utf-8")):
            out.append(game.name)
    return out


def insert(text, body):
    """Add the block after the share-meta block (or after </title>): before the shared includes, which must stay last."""
    block = '<script type="application/ld+json" id="game-jsonld">\n' + body + "\n</script>\n"
    anchor = r"<!-- share-meta:end -->\n" if "<!-- share-meta:end -->" in text else r"</title>\n"
    return re.sub(anchor, lambda m: m.group(0) + block, text, count=1)


def main(argv):
    stale = stale_games()
    if "--check" in argv:
        print("out of date: %s" % (", ".join(stale) or "none"))
        return 1 if stale else 0
    spec = importlib.util.spec_from_file_location("gpc", ROOT / "scripts" / "generate-pc-pages.py")
    gpc = importlib.util.module_from_spec(spec)
    sys.modules["gpc"] = gpc
    spec.loader.exec_module(gpc)
    for slug in stale:
        index = ROOT / "games" / slug / "index.html"
        text = index.read_text(encoding="utf-8")
        match = BLOCK.search(text)
        expected = json.loads((ROOT / "share" / "jsonld" / (slug + ".json")).read_text(encoding="utf-8"))
        body = json.dumps(expected, indent=2, ensure_ascii=False).replace("</", "<\\/")
        index.write_text(text[:match.start(1)] + body + text[match.end(1):] if match else insert(text, body), encoding="utf-8")
        config = ROOT / "games" / slug / "pc-config.json"
        if config.exists():
            (ROOT / "games" / slug / "pc.html").write_text(gpc.build(slug, json.loads(config.read_text(encoding="utf-8"))), encoding="utf-8")
    print("synced: %s" % (", ".join(stale) or "nothing to do"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
