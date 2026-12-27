"""R4-PW-27: every care rule reads a key the game really writes."""

import json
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
        head = re.match(r"""^    "?([a-z-]+)"?: \[""", line)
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


FINDS = {
    "thaw": {"region": {"round_number": 22, "tipping_events": 0, "capacity": {"output": 0}}},
    "drift": {"round_number": 20, "ever_critical_strain": False},
    "aftermath": {"event_log": [{}] * 5, "growth_capacity": 0, "resilience_capacity": 0, "resources": 3},
    "sol": {"lifetime_generators_built": 0, "lifetime_recyclers_built": 0, "visited_bodies": ["Earth", "Moon"]},
    "heist-committee": {"history": [{"cls": "clean", "gear": []}]},
    "signal": {"days": {"d:easy": {"result": "won", "pings_used": 3, "par": 4}}},
    "last-line": {"run": {"wave": 9, "towers": {"1": ["pebble", 1], "2": ["pebble", 2], "3": ["pebble", 1]}}},
    "trade-empire": {"total_sales_count": 30, "unlocked_research": []},
    "evidence-hunt": {"best": {str(i): 3 for i in range(5)}, "tally": {"accusations": 5}},
    "station-medic": {"best": {str(i): 3 for i in range(8)}, "tally": {"treats": 9}},
    "lighthouse": {"meta": {"ships_passed": 25}},
}


def test_each_newer_find_is_noticed_and_a_fresh_save_finds_nothing(chromium):
    page = chromium.new_page()
    page.set_content("<p></p>")
    page.add_script_tag(content="window.NoyvjPW = {get: () => ({}), set() {}};")
    page.add_script_tag(path=str(ROOT / "shared" / "pw-finds.js"))
    for slug, state in FINDS.items():
        assert page.evaluate("([s, st]) => NoyvjFinds.check(s, st)", [slug, state]), slug
    for slug in page.evaluate("Object.keys(NoyvjFinds.RULES)"):
        path = ROOT / "shared" / "tests" / "fixtures" / "saves" / f"{slug}.fresh.json"
        fresh = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}   # a newer game may have none yet
        assert page.evaluate("([s, st]) => NoyvjFinds.check(s, st)", [slug, fresh]) == [], slug
    page.close()
