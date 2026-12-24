#!/usr/bin/env python3
"""Writes resident/catalog.json: every current and planned game in a few lines, for the resident to read.

    python3 scripts/generate-resident-catalog.py           # rewrite the file
    python3 scripts/generate-resident-catalog.py --check   # exit 1 if the committed file is out of date

Run it after adding a game or a plan (resident/tests/test_catalog.py fails when it is stale). Everything comes from the
repo's own files, so nothing is written twice:
    current games   the "Current games" table in the root CLAUDE.md
    planned games   planning/<slug>-plan.md (a plan whose slug is in the table is that game's plan)
    pitch           built: the game's <meta name="description">; else the plan's "Pitch:" or one-line pitch
    how it plays    the plan's core rules or concept; else the game's CLAUDE.md concept; else the pitch
    built           the game has games/<slug>/index.html
    adapter         the resident has a door into it (resident/games/registry.py)
"""

import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "resident", "catalog.json")
NOT_GAMES = ("resident",)
LIMIT = 260


def _read(*parts):
    try:
        with open(os.path.join(ROOT, *parts), "r", encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return ""


def clean(text, limit=LIMIT):
    """Plain text of a markdown or HTML fragment, cut at a sentence end where possible."""
    text = html.unescape(str(text))
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\*\*|`|(?<![\w*])\*|\*(?![\w*])", "", text)
    text = re.sub(r"\s*\((?:a )?working title\)|\s*Working title\.?", "", text, flags=re.IGNORECASE)
    text = " ".join(text.split()).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("; "))
    if end >= limit // 3:
        return cut[:end].rstrip(";") + "."
    return cut[:cut.rfind(" ")].rstrip(",;:") + "…"


def table_rows():
    """{slug: (name, status)} from the Current games table."""
    text = _read("CLAUDE.md")
    start = text.find("## Current games")
    rows = {}
    for line in text[start:].split("\n")[1:] if start >= 0 else []:
        if line.startswith("## "):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|", 2)]
        if len(cells) == 3 and re.match(r"^[a-z0-9-]+$", cells[0]) and cells[0].strip("-"):
            rows[cells[0]] = (cells[1], cells[2])
    return rows


def plans():
    """{slug: plan text}."""
    out = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "planning", "*-plan.md"))):
        slug = os.path.basename(path)[:-len("-plan.md")]
        if slug not in NOT_GAMES:
            out[slug] = _read("planning", slug + "-plan.md")
    return out


def section(text, heading):
    """The lines under the first '## ...' heading whose words match ``heading`` (a regex)."""
    out, inside = [], False
    for line in text.split("\n"):
        if re.match(r"^## ", line):
            if inside:
                break
            inside = bool(re.match(r"^## (?:\d+\.\s*)?(?:%s)" % heading, line, re.IGNORECASE))
        elif inside:
            out.append(line)
    return out


def first_points(lines, count=2):
    """The first ``count`` paragraphs or bullets as one string (table rows and sub-headings skipped)."""
    points = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith(("|", "#", ">")):
            continue
        points.append(re.sub(r"^(?:[-*]|\d+\.)\s+", "", line))
        if len(points) >= count:
            break
    return " ".join(points)


def plan_pitch(text):
    m = re.search(r"^Pitch:\s*(.+)$", text, re.MULTILINE)
    if m:
        return m.group(1)
    m = re.search(r"One-line pitch:\*{0,2}\s*(.+)$", text, re.MULTILINE)
    if m:
        return m.group(1)
    para = first_points(section(text, r"(?:One-line pitch|Pitch)"), 1)
    if "Now:" in para:                      # a plan that was revised: take the new shape
        return para[para.index("Now:") + 4:].split(". ")[0].strip() + "."
    return para


def plan_name(text, slug):
    m = re.search(r"^# (.+)$", text, re.MULTILINE)
    name = m.group(1) if m else slug.replace("-", " ").title()
    name = re.split(r"\s+(?:\(|—|:|–| - )", name)[0]
    return clean(name, 60)


def meta_description(slug):
    m = re.search(r'<meta name="description" content="([^"]*)"', _read("games", slug, "index.html"))
    return m.group(1) if m else ""


def build():
    from resident.games import registry
    rows, plan_texts = table_rows(), plans()
    games = []
    for slug in sorted(set(rows) | set(plan_texts)):
        name, status = rows.get(slug, ("", ""))
        plan = plan_texts.get(slug, "")
        built = os.path.exists(os.path.join(ROOT, "games", slug, "index.html"))
        pitch = clean((meta_description(slug) if built else "") or plan_pitch(plan)
                      or first_points(section(plan, "Concept"), 1) or status)
        how = first_points(section(plan, r"(?:Core rules|Rules|Core loop)"))
        how = how or first_points(section(plan, "Concept"))
        how = clean(how or first_points(section(_read("games", slug, "CLAUDE.md"), "Concept")) or pitch)
        games.append({"slug": slug, "name": clean(name, 60) or plan_name(plan, slug), "pitch": pitch, "how": how,
                      "built": built, "listed": slug in rows, "adapter": registry.has_game(slug)})
    return {"version": 1, "games": games}


def render(data):
    return json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    sys.path.insert(0, ROOT)
    text = render(build())
    if "--check" in argv:
        current = _read("resident", "catalog.json")
        if current != text:
            sys.stderr.write("resident/catalog.json is out of date: run python3 scripts/generate-resident-catalog.py\n")
            return 1
        return 0
    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write(text)
    print("wrote %s: %d games" % (os.path.relpath(OUT, ROOT), len(build()["games"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
