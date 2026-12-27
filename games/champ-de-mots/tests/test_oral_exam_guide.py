"""The oral exam guide (games/champ-de-mots/oral-exam-guide.html) is generated and its vocabulary comes from the game's catalog."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "generate-oral-exam-guide.py"


def test_the_page_is_up_to_date():
    result = subprocess.run([sys.executable, str(SCRIPT), "--check"])
    assert result.returncode == 0, "run: python3 scripts/generate-oral-exam-guide.py"


def test_every_vocabulary_topic_the_guide_names_is_in_the_catalog():
    # The generator skips a title it cannot find, so a renamed topic would silently drop its word table.
    spec = importlib.util.spec_from_file_location("oral_guide", SCRIPT)
    guide = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guide)
    catalog = json.loads(guide.CATALOG.read_text(encoding="utf-8"))
    have = {t["title"] for w in catalog["weeks"] for t in w["topics"]}
    assert [t for titles in guide.TOPICS.values() for t in titles if t not in have] == []
