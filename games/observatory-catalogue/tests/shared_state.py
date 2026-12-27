"""The site's own state check (shared/tests/smoke_support.py), loaded by path so the game's tests use the same rules as the smoke harness."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location("observatory_catalogue_smoke_support", ROOT / "shared" / "tests" / "smoke_support.py")
support = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(support)
state_problems = support.state_problems
fuzz_requests = support.fuzz_requests
