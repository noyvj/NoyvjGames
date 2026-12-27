#!/usr/bin/env python3
"""Run the repository's test suites, several at a time.

    python3 scripts/run-tests.py                    # every suite: each game, shared, scripts, app
    python3 scripts/run-tests.py canopy tide shared # only these
    python3 scripts/run-tests.py --no-browser       # leave out the files that open a browser (much quicker)
    python3 scripts/run-tests.py -j 2               # how many suites at once (default: half the processors)

Each suite runs in its own `python -m pytest` process, because every game has its own `tests/conftest.py`
and engine modules with the same names, so one process cannot hold two games. Browser tests start Pyodide
once per page and are most of the run time; running them all at once on a busy machine can time them out,
so the default leaves half the processors free.
"""
import argparse
import concurrent.futures
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BROWSER_MARKS = ("playwright", "browser_helpers", "chromium")
NO_TESTS = 5  # pytest's exit code when nothing was collected


def suites(root=ROOT):
    """{name: test folder}, games first."""
    found = {p.parent.name: p for p in sorted(root.glob("games/*/tests"))}
    for name in ("shared", "scripts", "app"):
        folder = root / name / "tests"
        if folder.is_dir():
            found[name] = folder
    return found


def browser_files(folder):
    """The test files in `folder` that need a browser."""
    out = []
    for path in sorted(folder.rglob("test_*.py")):
        text = path.read_text(encoding="utf-8", errors="replace")
        if any(mark in text for mark in BROWSER_MARKS):
            out.append(path)
    return out


def command(folder, no_browser=False, root=ROOT):
    cmd = [sys.executable, "-m", "pytest", str(folder.relative_to(root)), "-q", "-p", "no:cacheprovider"]
    if no_browser:
        cmd += ["--ignore=%s" % p.relative_to(root) for p in browser_files(folder)]
    return cmd


def run_one(name, folder, no_browser, root=ROOT):
    """(name, passed, seconds, last lines of output)."""
    start = time.monotonic()
    done = subprocess.run(command(folder, no_browser, root), cwd=root, capture_output=True, text=True,
                          env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    lines = (done.stdout + done.stderr).strip().splitlines()
    passed = done.returncode in (0, NO_TESTS)  # a new game's empty folder is not a failure
    return name, passed, time.monotonic() - start, lines[-1:] if passed else lines[-25:]


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("names", nargs="*", help="game slugs, or shared / scripts / app; all when left out")
    parser.add_argument("--no-browser", action="store_true", help="leave out test files that open a browser")
    parser.add_argument("-j", "--jobs", type=int, default=max(1, (os.cpu_count() or 2) // 2), help="suites at once")
    args = parser.parse_args(argv)

    everything = suites(root)
    unknown = [n for n in args.names if n not in everything]
    if unknown:
        print("no tests found for: " + ", ".join(unknown), file=sys.stderr)
        return 2
    chosen = args.names or list(everything)

    start, failed = time.monotonic(), []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        jobs = [pool.submit(run_one, n, everything[n], args.no_browser, root) for n in chosen]
        for job in concurrent.futures.as_completed(jobs):
            name, passed, seconds, lines = job.result()
            print("%s %-28s %6.1fs  %s" % ("ok  " if passed else "FAIL", name, seconds, lines[-1] if passed and lines else ""),
                  flush=True)
            if not passed:
                failed.append((name, lines))
    for name, lines in failed:
        print("\n----- %s -----" % name)
        print("\n".join(lines))
    print("\n%d suite(s), %d failed, %.0fs" % (len(chosen), len(failed), time.monotonic() - start))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
