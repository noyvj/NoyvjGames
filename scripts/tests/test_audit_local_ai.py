"""The pure parts of scripts/audit_local_ai.py: reading commit subjects, scope, tooling, precache and findings."""

import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("audit_local_ai", Path(__file__).resolve().parent.parent / "audit_local_ai.py")
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


def test_subject_gives_the_round_4_id_and_ignores_tooling():
    assert audit.parse_subject("local-ai: R4-LHMO-9: Round 4 idea R4-LHMO-9: Keep four lamp-level buttons") == "R4-LHMO-9"
    assert audit.parse_subject("local-ai: sort_queue.py orders the queue easy to hard") is None
    assert audit.parse_subject("Merge remote-tracking branch 'origin/main'") is None


def test_game_and_scope():
    paths = ["games/herd/app.js", "games/herd/tests/test_x.py"]
    assert audit.game_of(paths) == "herd"
    assert audit.game_of(paths + ["games/thaw/app.js"]) == "*"
    assert audit.game_of(["local-ai/RULES.md"]) == ""
    assert audit.outside_scope(paths + ["shared/seed.js"], "herd") == ["shared/seed.js"]


def test_tooling_commits_only_touch_local_ai_and_dev_logs():
    assert audit.is_tooling(["local-ai/ai.ps1", "BCM206-DEV-LOG.md"])
    assert not audit.is_tooling(["local-ai/ai.ps1", "games/herd/app.js"])
    assert not audit.is_tooling([])


def test_ticked_ids_reads_only_checked_round_4_items():
    text = "- [x] R4-AB-1: done\n  - [ ] R4-AB-2: open\n  - [x] R4-CD-10: done too\n- [x] Z-3a: other list\n"
    assert audit.ticked_ids(text) == {"R4-AB-1", "R4-CD-10"}


def test_precache_check_flags_only_missing_files_inside_the_game_folder():
    html = '<script src="app.js"></script><script src="../../shared/seed.js"></script><link href="../../ad-bar.css"><script src="new.js"></script>'
    sw = '  "games/demo/app.js",\n'
    present = {"games/demo/app.js", "games/demo/new.js", "shared/seed.js", "ad-bar.css"}
    assert audit.missing_precache(html, "demo", sw, lambda p: p in present) == ["games/demo/new.js"]


def test_new_findings_ignore_line_number_shifts_and_the_all_clear_line():
    before = ["games/x/app.js:10 missing-id: no HTML, JS or Python writes id \"a\""]
    after = ["games/x/app.js:14 missing-id: no HTML, JS or Python writes id \"a\"",
             "games/x/app.js:20 hidden-dialog: use it", "static_check: no findings for x"]
    assert audit.new_findings(after, before) == ["games/x/app.js:20 hidden-dialog: use it"]


def test_tick_marks_only_the_named_open_items(tmp_path):
    todo = tmp_path / "TODO-NEXT.md"
    todo.write_text("- [ ] R4-AB-1: a\n  - [ ] R4-AB-2: b\n  - [ ] R4-AB-3: c\n")
    audit.tick(todo, ["R4-AB-1", "R4-AB-3"])
    assert todo.read_text() == "- [x] R4-AB-1: a\n  - [ ] R4-AB-2: b\n  - [x] R4-AB-3: c\n"


def test_chain_step_subjects_are_idea_commits():
    a = audit
    assert a.parse_subject("local-ai: R4-CLP-21-3: Same year, markup") == "R4-CLP-21-3"
    assert a.parse_subject("local-ai: F-3-1: Round replay part 1") == "F-3-1"
    assert a.parse_subject("local-ai: LA7-CANOPY-1: NEW file tests/test_x.py") == "LA7-CANOPY-1"
    assert a.parse_subject("local-ai: R4-LHMO-9: Round 4 idea") == "R4-LHMO-9"
    assert a.parse_subject("local-ai: make_r4_tasks: tooling") is None


def test_a_chain_ticks_its_items_only_when_every_step_is_accepted():
    a = audit
    info = {"R4-CLP-21": (3, ["R4-CLP-21"]), "LA7-CANOPY": (2, ["R4-CA-8", "R4-CA-14"])}
    assert a.items_to_tick(["R4-CLP-21-1", "R4-CLP-21-2"], info) == []
    assert a.items_to_tick(["R4-CLP-21-1", "R4-CLP-21-2", "R4-CLP-21-3"], info) == ["R4-CLP-21"]
    assert a.items_to_tick(["LA7-CANOPY-1", "LA7-CANOPY-2", "R4-AB-1"], info) == ["R4-AB-1", "R4-CA-8", "R4-CA-14"]


def test_a_replaces_line_keeps_only_the_item_ids(tmp_path):
    f = tmp_path / "incoming-tasks.txt"
    f.write_text("# replaces: LA7-X, CH-12 (the data part: already exists)\nchronicle | chain:LA7-X:1 | a.py | text\n", encoding="utf-8")
    assert audit.chain_info(f) == {"LA7-X": (1, ["LA7-X", "CH-12"])}


def test_tick_marks_items_in_either_list(tmp_path):
    nxt, live = tmp_path / "next.md", tmp_path / "live.md"
    nxt.write_text("- [ ] R4-A-1: x\n", encoding="utf-8")
    live.write_text("- [ ] FY-9: y\n", encoding="utf-8")
    assert audit.tick([nxt, live], ["R4-A-1", "FY-9", "NOPE-1"]) == 2
    assert "- [x] R4-A-1:" in nxt.read_text() and "- [x] FY-9:" in live.read_text()


def test_finish_commits_both_todo_lists_and_bumps_the_worker_version_when_it_precaches(tmp_path, monkeypatch):
    (tmp_path / "games" / "demo").mkdir(parents=True)
    (tmp_path / "planning").mkdir()
    (tmp_path / "games" / "demo" / "index.html").write_text('<script src="new.js"></script>', encoding="utf-8")
    (tmp_path / "games" / "demo" / "new.js").write_text("", encoding="utf-8")
    (tmp_path / "sw.js").write_text('const SW_VERSION = 7;\nconst PRECACHE_URLS = [\n  "games/demo/index.html",\n];\n', encoding="utf-8")
    (tmp_path / "planning" / "TODO-NEXT.md").write_text("- [ ] R4-AB-1: a \u2192 b\n", encoding="utf-8")
    (tmp_path / "planning" / "TODO.md").write_text("", encoding="utf-8")
    calls = []
    monkeypatch.setattr(audit, "ROOT", tmp_path)
    monkeypatch.setattr(audit, "git", lambda *args, **kwargs: calls.append(args) or "")
    monkeypatch.setattr(audit, "run", lambda cmd, **kwargs: (0, ""))
    audit.cmd_finish(audit.argparse.Namespace(slug="demo", accepted="R4-AB-1", partial="", delete_remote=False))
    sw = (tmp_path / "sw.js").read_text(encoding="utf-8")
    assert '"games/demo/new.js",' in sw and "const SW_VERSION = 8;" in sw
    commit = next(c for c in calls if c[0] == "commit")
    assert {"planning/TODO.md", "planning/TODO-NEXT.md"} <= set(commit[commit.index("--"):])
