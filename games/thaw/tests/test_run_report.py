"""G-7: the shareable run report (printable poster and PNG)."""

import json
import re
import xml.etree.ElementTree as ET

from .pagefiles import GAME_DIR

NS = {"s": "http://www.w3.org/2000/svg"}


def _data(m):
    return json.loads(m.run_report())


def _svg(m):
    return ET.fromstring(_data(m)["svg"])


def _texts(root):
    return ["".join(t.itertext()) for t in root.iter("{http://www.w3.org/2000/svg}text")]


def test_the_report_is_valid_standalone_svg_with_plain_attributes(game_env):
    m = game_env.module
    root = _svg(m)
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.get("viewBox") == f"0 0 {m.POSTER_W} {m.POSTER_H}"
    text = _data(m)["svg"]
    assert "var(--" not in text and "class=" not in text and "<style" not in text  # nothing that needs the page's CSS


def test_a_new_game_says_no_rounds_yet_and_still_names_everything(game_env):
    m = game_env.module
    texts = _texts(_svg(m))
    assert texts.count("No rounds played yet") == 3
    assert "Thaw: run report" in texts
    assert any("saved" in t for t in texts)
    assert "Nothing logged yet." in texts or any("Round" in t for t in texts)


def test_after_play_it_has_three_region_graphs_the_saved_figure_best_region_and_log_lines(game_env):
    m = game_env.module
    game_env.region.funds = 900
    for _ in range(3):
        game_env.invest("preserve")
    for _ in range(12):
        game_env.advance_round()
    root = _svg(m)
    assert len(root.findall(".//s:polyline", NS)) == 3
    texts = _texts(root)
    saved = max(0.0, m.average_saved())
    assert f"{m.deg(saved)} saved" in texts
    for label in "ABC":
        assert any(t.startswith(f"Region {label}: ") for t in texts)
    assert "Best region" in texts
    assert any(m.best_region_identifier() in t for t in texts if t.startswith("Region "))
    assert any(t.startswith("Round ") and "Region" in t for t in texts)  # a quoted log line


def test_the_plain_text_summary_carries_the_same_facts(game_env):
    m = game_env.module
    for _ in range(5):
        game_env.advance_round()
    summary = _data(m)["summary"]
    assert "5 rounds" in summary and "saved" not in summary.split(".")[0]
    assert "Temperature saved" in summary and "Region A ends at" in summary and m.best_region_message() in summary


def test_pinned_log_lines_come_first_and_text_is_escaped(game_env):
    m = game_env.module
    m.science_log[:] = [
        {"region": "A", "round": 1, "text": "first <b>&</b> note", "pinned": True},
        {"region": "B", "round": 2, "text": "second"},
        {"region": "C", "round": 3, "text": "third"},
        {"region": "A", "round": 4, "text": "fourth"},
    ]
    lines = m.report_log_lines()
    assert len(lines) == 3 and lines[0].startswith("Round 1, Region A: first")
    assert "fourth" in lines[-1]
    root = _svg(m)  # still parses: the angle brackets were escaped
    assert any("<b>&</b>" in t for t in _texts(root))


def test_long_log_lines_are_shortened(game_env):
    m = game_env.module
    m.science_log[:] = [{"region": "A", "round": 1, "text": "x" * 400}]
    assert all(len(line) <= m.REPORT_LINE_CHARS for line in m.report_log_lines())


def test_the_temperature_unit_setting_is_honoured(game_env):
    m = game_env.module
    for _ in range(4):
        game_env.advance_round()
    m.set_temp_unit("f")
    assert "°F" in " ".join(_texts(_svg(m)))


def test_the_report_changes_no_state(game_env):
    m = game_env.module
    for _ in range(3):
        game_env.advance_round()
    before = json.dumps(m.get_state(), sort_keys=True)
    m.run_report()
    assert json.dumps(m.get_state(), sort_keys=True) == before


def test_run_report_is_a_global_the_page_can_look_up_by_name(game_env):
    assert callable(game_env.module.run_report)
    assert 'globals.get("run_report")' in (GAME_DIR / "run-report.js").read_text(encoding="utf-8")


def test_both_pages_load_the_script_the_print_sheet_and_have_the_mount():
    for name in ("index.html", "pc.html"):
        html = (GAME_DIR / name).read_text(encoding="utf-8")
        assert '<script src="run-report.js"></script>' in html
        assert '<link rel="stylesheet" href="../../shared/print-summary.css" media="print">' in html
        assert html.count('id="run-report"') == 1


def test_the_script_builds_print_and_png_buttons_and_a_print_summary_poster():
    js = (GAME_DIR / "run-report.js").read_text(encoding="utf-8")
    assert 'className = "print-summary run-report-poster"' in js
    assert "window.print()" in js and "toBlob" in js and "thaw-run-report.png" in js
    assert "thaw-run-report.svg" in js  # the fallback when no canvas
    assert re.search(r'aria-expanded', js) and 'setAttribute("role", "status")' in js


def test_the_report_script_is_listed_for_the_desktop_archive_window():
    cfg = json.loads((GAME_DIR / "pc-config.json").read_text(encoding="utf-8"))
    members = [m for c in cfg["composites"] for m in c["members"]]
    assert "#run-report" in members
