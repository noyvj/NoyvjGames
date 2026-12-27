"""R4-XG-18: run records and the record in words for the level-based games (shared/level-records.js)."""

import json
import re

import pytest

from conftest import ROOT
from extras_support import open_demo, open_tools

SOURCE = (ROOT / "shared" / "level-records.js").read_text(encoding="utf-8")
SAVES = ROOT / "shared" / "tests" / "fixtures" / "saves"
FAKE = "window.pyodide = {globals: {get: (n) => n === 'get_state' ? () => window.STATE : null}}; window.STATE = %s;"


def entries():
    """{slug: the source of its line or lines in GAMES}."""
    table = SOURCE[SOURCE.index("const GAMES = {"):SOURCE.index('// "c1s3"')]
    parts = re.split(r'^    "?([a-z-]+)"?: game\(', table, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))


@pytest.fixture(scope="module")
def page(chromium):
    page = chromium.new_page()
    page.set_content("<p></p>")
    page.add_script_tag(path=str(ROOT / "shared" / "level-records.js"))
    yield page
    page.close()


def test_every_game_is_real_and_every_key_it_reads_is_saved(page):
    games = entries()
    assert sorted(games) == sorted(page.evaluate("Object.keys(NoyvjLevelRecords.GAMES)")) and len(games) >= 45
    adapters = (ROOT / "shared" / "run-adapters.js").read_text(encoding="utf-8")
    for slug, text in games.items():
        assert f'runs.adapter("{slug}"' not in adapters, f"{slug} already has its own adapter"
        code = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "games" / slug).glob("*.py"))
        keys = set(re.findall(r'(?:map|list)\("([a-z_]+)"', text))
        keys |= set(re.findall(r'has\(s, "([a-z_]+)"', text)) | set(re.findall(r"\bs\.([a-z_]+)", text))
        assert code, slug
        for key in keys:
            assert re.search(rf'["\']{key}["\']', code), f"{slug}: no saved key {key}"


def test_a_new_game_has_no_record(page):
    for slug in entries():
        path = SAVES / f"{slug}.fresh.json"
        state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        out = page.evaluate("([s, st]) => NoyvjLevelRecords.runs(s, st)", [slug, state])
        assert out == {"current": None, "past": []}, slug
        assert page.evaluate("([s, st]) => NoyvjLevelRecords.describe(s, st)", [slug, state]) is None, slug


def test_a_hostile_state_never_raises(page):
    for state in (None, 3, "x", {"best": "no", "solved": None, "meta": 5, "records": [1], "sets": {"a": None}, "done": {}}):
        for slug in entries():
            assert page.evaluate("([s, st]) => NoyvjLevelRecords.records(s, st)", [slug, state]) is not None


SAMPLES = {
    "constellations": ({"solved": {"c1c1": 6, "c1c2": 9}, "hints": {"c1c2": 2}}, "Chart, chapter 1 number 1", "Lines drawn"),
    "hull-repair": ({"best": {"airlock-two": "A43"}}, "Board airlock two", "Hint steps opened"),
    "binary-bakery": ({"served": ["d1"], "best": {"d1": 3}, "first_ring": ["d1"]}, "Order d1", "Fewest flips"),
    "logic-gates": ({"meta": {"levels": {"invert": {"solved": True, "chips": 1, "par": True}, "both": {"hints": 1}}}},
                    "Circuit invert", "Fewest chips"),
    "housing-board": ({"records": {"r04": [{}]}}, "Round 4", "Plans kept"),
    "chronicle": ({"sets": {"presidents-sample": {"solved": {"a": 1}}, "empty": {}}}, "Card set presidents sample", "Timelines finished"),
}


@pytest.mark.parametrize("slug", sorted(SAMPLES))
def test_a_solved_level_becomes_a_record(page, slug):
    state, title, label = SAMPLES[slug]
    out = page.evaluate("([s, st]) => NoyvjLevelRecords.runs(s, st)", [slug, state])
    assert out["current"]["title"] == "Your progress so far" and out["current"]["metrics"][0]["value"] == len(out["past"])
    newest_first = out["past"][::-1]                                     # shared/runs.js turns the list round again
    assert newest_first[0]["title"] == title
    assert label in [m["label"] for m in newest_first[0]["metrics"]], newest_first[0]
    words = page.evaluate("([s, st]) => NoyvjLevelRecords.describe(s, st)", [slug, state])
    assert words["rows"][0][0] == title and label in words["rows"][0][1]


def test_in_a_game_the_report_and_the_text_view_use_the_record(chromium):
    state = {"solved": {"c1c1": 6, "c1c2": 9}, "hints": {"c1c2": 2}}
    harness = open_demo(chromium, slug="constellations", init_scripts=[FAKE % json.dumps(state)], size=(360, 740))
    page = harness.page
    page.wait_for_function("window.NoyvjReportCard && window.NoyvjRuns.supported()")
    assert [r["title"] for r in page.evaluate("window.NoyvjRuns.list()")] == [
        "Your progress so far", "Chart, chapter 1 number 1", "Chart, chapter 1 number 2"]
    page.evaluate("window.NoyvjRuns.keep(window.NoyvjRuns.read().current)")
    assert page.evaluate("window.NoyvjRuns.kept()[0].title") == "Kept progress"
    open_tools(harness)
    page.click("#noyvj-tool-textview")
    assert "Charts solved: 2." in page.inner_text("dialog")
    assert page.evaluate("document.documentElement.scrollWidth") <= 360
    assert not harness.errors
    harness.close()
