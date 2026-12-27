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


def test_each_find_reads_only_keys_its_game_saves():
    text = (ROOT / "shared" / "pw-finds.js").read_text(encoding="utf-8")
    rules = text[text.index("const RULES = {"):text.index("function check(")]
    shared = {"first_loop_closed_cycle", "trade_link_investment", "regional_trade_investment", "overseas_trade_investment"}
    slug = None
    seen = 0
    for line in rules.splitlines():
        head = re.match(r"^    ([a-z-]+): \[", line)
        if head:
            slug = head.group(1)
            continue
        keys = set(re.findall(r"\bs\.([a-z_0-9]+)", line))
        if not keys:
            continue
        code = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "games" / slug).glob("*.py"))
        for key in keys | (shared if slug == "loop" else set()) | ({"renewable_50_reached", "cumulative_built"} if slug == "grid" else set()):
            assert re.search(rf'["\']{key}["\']', code), f"{slug}: no saved key {key}"
            seen += 1
    assert seen >= 15
