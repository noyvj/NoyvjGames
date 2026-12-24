import copy

import content
from content import CONTENT


def test_shipped_content_is_clean():
    assert content.problems(content.load()) == []
    assert len(CONTENT.module_rows) == 12
    assert len(CONTENT.enemy_rows) == 10
    assert [m["id"] for m in CONTENT.module_rows if m["starter"]] == ["laser", "shield", "coolant", "repair", "amplifier"]


def test_bad_content_is_named():
    data = copy.deepcopy(content.load())
    data["modules"].append(dict(data["modules"][0]))
    data["enemies"][0]["script"].append(["explode", 3])
    data["ships"][0]["default"] = ["laser"]
    text = " ".join(content.problems(data))
    assert "used twice" in text and "bad intent" in text and "default ring" in text
