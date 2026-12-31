import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "stamp-shelf-assets.py"
spec = importlib.util.spec_from_file_location("stamp_shelf_assets", SCRIPT)
stamps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stamps)


def test_every_shelf_asset_address_carries_its_current_hash():
    page = (stamps.SHELF / "index.html").read_text(encoding="utf-8")
    assert len(stamps.ASSET.findall(page)) >= 5
    assert stamps.stamped(page) == page, "run python3 scripts/stamp-shelf-assets.py"
