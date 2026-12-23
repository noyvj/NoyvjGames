"""Wiring checks for the plan table (R4-GRPC-8) and the round scrubber (C-15): the ids Python reaches for are in the
page, the Desktop page has them too, and the setup() code binds them."""
import re
from pathlib import Path

from .pagefiles import page_text

HERE = Path(__file__).resolve().parents[1]
PY_IDS = ("plan-body", "scrub-slider", "scrub-readout", "plan-sort-plant", "plan-sort-cost", "plan-sort-output",
          "plan-sort-emissions", "plan-sort-payback")


def test_every_id_python_uses_is_in_both_pages():
    for page in ("index.html", "pc.html"):
        html = (HERE / page).read_text(encoding="utf-8")
        for element_id in PY_IDS + ("plan-table", "scrub-panel"):
            assert f'id="{element_id}"' in html, (page, element_id)


def test_setup_binds_the_plan_table_and_the_scrubber():
    source = (HERE / "game.py").read_text(encoding="utf-8")
    assert 'getElementById("scrub-slider").addEventListener("input"' in source
    assert 'getElementById("plan-body").addEventListener("click"' in source
    assert re.search(r'getElementById\(f"plan-sort-\{plan_key\}"\)\.addEventListener\(\s*"click"', source)


def test_the_plan_table_and_scrubber_live_in_a_desktop_window_zone():
    html = (HERE / "pc.html").read_text(encoding="utf-8")
    assert '#scrub-panel' in html  # in pc-config zones.side
    assert "plan-table" in page_text("pc.html")
