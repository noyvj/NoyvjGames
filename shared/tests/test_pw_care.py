"""R4-PW-27: every care rule reads a key the game really writes."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def rules():
    text = (ROOT / "shared" / "pw-care.js").read_text(encoding="utf-8")
    return re.findall(r'^\s*"([a-z-]+)": \{ key: "([a-z_]+)"', text, re.M)


def test_each_rule_names_a_real_game_and_a_saved_key():
    found = rules()
    assert len(found) >= 8
    for slug, key in found:
        folder = ROOT / "games" / slug
        code = "\n".join(p.read_text(encoding="utf-8") for p in folder.glob("*.py"))
        assert folder.is_dir() and re.search(rf'["\']{key}["\']', code), f"{slug}: no saved key {key}"
