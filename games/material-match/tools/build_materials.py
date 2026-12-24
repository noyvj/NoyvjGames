#!/usr/bin/env python3
"""Read the source pages named in sheet.py and write the data file.

    python3 tools/build_materials.py                 fetch the pages, write sources_sheet.json and materials.json
    python3 tools/build_materials.py --cache DIR     the same, keeping (and reusing) the pages in DIR
    python3 tools/build_materials.py --check         fetch afresh, write nothing, list values that moved more than 10%
    python3 tools/build_materials.py --from-sheet    rebuild materials.json from the stored sheet (no network)

Pages are only read as text: nothing in them is run. A value that cannot be found stops the build rather than being
guessed."""

import argparse
import datetime
import html
import json
import re
import sys
import tempfile
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sheet  # noqa: E402

GAME = HERE.parent
SHEET_FILE = HERE / "sources_sheet.json"
DATA_FILE = GAME / "materials.json"
AGENT = "NoyvjGamesBuild/1.0 (static reference lookup)"
FLAT = ("density", "stiffness", "strength", "crush", "hardness", "heat", "thermal", "conductivity")


class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows, self.row, self.cell, self.skip = [], None, None, 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.cell = []
        elif tag == "sup" and self.cell is not None:
            self.cell.append("^")
        elif tag == "br" and self.cell is not None:
            self.cell.append(" ")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip -= 1
        elif tag in ("td", "th") and self.cell is not None:
            if self.row is None:
                self.row = []
            self.row.append(re.sub(r"\s+", " ", "".join(self.cell)).strip())
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None

    def handle_data(self, data):
        if not self.skip and self.cell is not None:
            self.cell.append(data)


def strip_notes(text):
    return re.sub(r"\^?\[[^\]]{0,40}\]", "", text).strip()


def rows_of(page_html):
    parser = Tables()
    parser.feed(page_html)
    return [[strip_notes(cell) for cell in row] for row in parser.rows]


def text_of(page_html):
    """The page as plain lines: table rows joined with ' | ', then the prose without footnote marks."""
    lines = [" | ".join(row) for row in rows_of(page_html)]
    prose = re.sub(r"<(script|style)\b.*?</\1>", "", page_html, flags=re.S)
    prose = re.sub(r"<sup\b.*?</sup>", "", prose, flags=re.S)
    prose = re.sub(r"</(p|li|h\d|tr)>", "\n", prose)
    prose = html.unescape(re.sub(r"<[^>]+>", "", prose))
    lines += [re.sub(r"\s+", " ", line).strip() for line in prose.split("\n")]
    return "\n".join(line for line in lines if line)


def numbers(raw):
    """'2.6 - 2.8' -> (2.6, 2.8); '69' -> (69, 69). Commas in thousands are dropped."""
    clean = re.sub(r"(?<=\d),(?=\d{3})", "", raw)
    span = re.match(r"^\D{0,3}?(\d+(?:\.\d+)?)\s*(?:-|–|—|to)\s*(\d+(?:\.\d+)?)", clean)
    if span:
        low, high = float(span.group(1)), float(span.group(2))
        return min(low, high), max(low, high)
    one = re.match(r"^\D{0,3}?(\d+(?:\.\d+)?)", clean)
    if not one:
        raise ValueError("no number in %r" % raw)
    return float(one.group(1)), float(one.group(1))


def tidy(value):
    value = float("%.4g" % value)
    return int(value) if value == int(value) else value


def parsed(row):
    """A sheet row (with its raw text) -> (low, high) in the game's unit."""
    raw = row["raw"]
    if row.get("kind") == "resistivity":
        match = re.match(r"^([\d.]+)\s*×\s*10\^-8", raw)
        if not match:
            raise ValueError("not a resistivity: %r" % raw)
        value = tidy(100.0 / float(match.group(1)))
        return value, value
    if raw == "10^6":
        return 1, 1
    low, high = numbers(raw)
    return tidy(low * row.get("scale", 1)), tidy(high * row.get("scale", 1))


class Pages:
    def __init__(self, cache):
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.seen = {}

    def get(self, page_id):
        if page_id not in self.seen:
            path = self.cache / (page_id + ".html")
            if not path.exists():
                request = urllib.request.Request(sheet.PAGES[page_id][2], headers={"User-Agent": AGENT})
                with urllib.request.urlopen(request, timeout=60) as response:
                    path.write_bytes(response.read())
            page = path.read_text(encoding="utf-8", errors="replace")
            self.seen[page_id] = (rows_of(page), text_of(page))
        return self.seen[page_id]


def find(pages, spec):
    rows, text = pages.get(spec["page"])
    if "pattern" in spec:
        match = re.search(spec["pattern"], text)
        if not match:
            raise ValueError("%s: pattern not found: %s" % (spec["page"], spec["pattern"]))
        return match.group(1) if match.groups() else match.group(0)
    key, col = spec["key"], spec["col"]
    for row in rows:
        if len(row) > max(key, col) and row[key] == spec["row"] and re.search(r"\d", row[col]):
            return row[col]
    raise ValueError("%s: no row %r with a value in column %d" % (spec["page"], spec["row"], col))


def build_sheet(pages, today):
    values, flags = [], []
    for material, props in sheet.NUMBERS.items():
        for prop, spec in props.items():
            row = {"material": material, "property": prop, "source": spec["page"],
                   "row": spec.get("row", "(in the text)"), "raw": find(pages, spec), "scale": spec["scale"],
                   "note": spec["note"], "read": today}
            if spec.get("resistivity"):
                row["kind"] = "resistivity"
            parsed(row)
            values.append(row)
    for flag, members in sheet.FLAGS.items():
        for material, (page, pattern, note) in members.items():
            if not re.search(pattern, pages.get(page)[1]):
                raise ValueError("%s: %s not supported for %s" % (page, flag, material))
            flags.append({"material": material, "flag": flag, "source": page, "note": note, "read": today})
    for material, entry in sheet.MATERIALS.items():
        if not re.search(entry[5], pages.get(entry[3])[1]):
            raise ValueError("%s: fact of %s not found" % (entry[3], material))
    return {"read": today, "values": values, "flags": flags}


def build_data(stored):
    """materials.json from the stored sheet: a pure function, so the tests can prove the two agree."""
    materials = []
    for mid, (name, family, price, fact_page, fact, _pattern) in sheet.MATERIALS.items():
        values, flags = {}, {}
        for row in stored["values"]:
            if row["material"] == mid:
                low, high = parsed(row)
                values[row["property"]] = {"lo": low, "hi": high, "src": row["source"], "row": row["row"],
                                           "raw": row["raw"], "read": row["read"]}
                if row["note"]:
                    values[row["property"]]["note"] = row["note"]
        for row in stored["flags"]:
            if row["material"] == mid:
                flags[row["flag"]] = {"src": row["source"], "read": row["read"]}
                if row["note"]:
                    flags[row["flag"]]["note"] = row["note"]
        materials.append({"id": mid, "name": name, "family": family, "price": price, "fact": fact, "fact_src": fact_page,
                          "values": {p: values[p] for p in FLAT if p in values}, "flags": flags})
    used = {v["src"] for m in materials for v in m["values"].values()}
    used |= {f["src"] for m in materials for f in m["flags"].values()} | {m["fact_src"] for m in materials}
    sources = {pid: {"publisher": p, "title": t, "url": u} for pid, (p, t, u) in sheet.PAGES.items() if pid in used}
    return {"read": stored["read"], "sources": sources, "materials": materials}


def dump(data, path):
    """One value or material per line, so a refresh shows as a small difference."""
    lines = ["{"]
    keys = list(data)
    for n, key in enumerate(keys):
        value, tail = data[key], "," if n < len(keys) - 1 else ""
        if isinstance(value, list):
            lines.append(' "%s": [' % key)
            lines += ["  " + json.dumps(v, ensure_ascii=False) + ("," if i < len(value) - 1 else "") for i, v in enumerate(value)]
            lines.append(" ]" + tail)
        else:
            lines.append(' "%s": %s%s' % (key, json.dumps(value, ensure_ascii=False), tail))
    lines.append("}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def moved(old, new):
    """The values whose low or high end differ by more than 10% between two sheets."""
    before = {(r["material"], r["property"]): parsed(r) for r in old["values"]}
    out = []
    for row in new["values"]:
        key = (row["material"], row["property"])
        if key not in before:
            out.append("%s %s: new value %r" % (key + (row["raw"],)))
            continue
        for a, b in zip(before[key], parsed(row)):
            if abs(a - b) > 0.1 * abs(a):
                out.append("%s %s: %s -> %s" % (key + (a, b)))
                break
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--from-sheet", action="store_true")
    args = parser.parse_args(argv)
    if args.from_sheet:
        dump(build_data(json.loads(SHEET_FILE.read_text(encoding="utf-8"))), DATA_FILE)
        return 0
    cache = args.cache if args.cache and not args.check else tempfile.mkdtemp(prefix="material-match-")
    stored = build_sheet(Pages(cache), datetime.date.today().isoformat())
    if args.check:
        changes = moved(json.loads(SHEET_FILE.read_text(encoding="utf-8")), stored)
        print("\n".join(changes) or "nothing moved by more than 10%")
        return 1 if changes else 0
    dump(stored, SHEET_FILE)
    dump(build_data(stored), DATA_FILE)
    print("wrote %d values and %d flags" % (len(stored["values"]), len(stored["flags"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
