"""scripts/run-tests.py, run against a tiny made-up repository."""
import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("run_tests", Path(__file__).resolve().parents[1] / "run-tests.py")
run_tests = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run_tests)


def put(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    put(tmp_path, "games/alpha/tests/test_a.py", "def test_ok():\n    assert 1\n")
    put(tmp_path, "games/alpha/tests/test_a_page.py", "import browser_helpers\n")  # would fail to import
    put(tmp_path, "games/beta/tests/test_b.py", "def test_no():\n    assert 0, 'beta is broken'\n")
    put(tmp_path, "shared/tests/test_page_browser.py", "import playwright_that_is_not_there\n")
    return tmp_path


def test_every_game_and_the_shared_folders_are_found(repo):
    assert list(run_tests.suites(repo)) == ["alpha", "beta", "shared"]


def test_the_real_repository_has_a_suite_for_each_game():
    found = run_tests.suites()
    games = {p.parent.name for p in run_tests.ROOT.glob("games/*/tests")}
    assert games and games | {"shared", "scripts", "app"} == set(found)


def test_a_failing_suite_is_reported_with_its_output(repo, capsys):
    assert run_tests.main(["beta"], root=repo) == 1
    out = capsys.readouterr().out
    assert "FAIL beta" in out and "beta is broken" in out and "1 suite(s), 1 failed" in out


def test_no_browser_leaves_out_browser_files_and_an_empty_suite_passes(repo, capsys):
    assert run_tests.main(["alpha", "shared", "--no-browser", "-j", "2"], root=repo) == 0
    assert "2 suite(s), 0 failed" in capsys.readouterr().out
    assert run_tests.main(["alpha"], root=repo) == 1, "without the flag the page test runs (and here cannot import)"


def test_a_game_with_no_tests_yet_is_not_a_failure(repo, capsys):
    put(repo, "games/gamma/tests/conftest.py", "")
    assert run_tests.main(["gamma"], root=repo) == 0
    assert "no tests ran" in capsys.readouterr().out


def test_an_unknown_name_runs_nothing(repo, capsys):
    assert run_tests.main(["delta"], root=repo) == 2
    assert "delta" in capsys.readouterr().err
