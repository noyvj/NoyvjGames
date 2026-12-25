"""R4-PC-11 and PC-24: every story is whole: no broken choice, no unreachable scene, no dead end."""
import json


def test_every_tale_is_whole(game_env):
    m = game_env.module
    assert {"ranger", "logger", "warden", "owner"} <= set(m.TALES)
    for key, tale in m.TALES.items():
        nodes = tale["nodes"]
        reached, todo = set(), [tale["start"]]
        while todo:
            name = todo.pop()
            if name in reached:
                continue
            reached.add(name)
            node = nodes[name]
            assert node["text"].strip() and bool(node.get("choices")) != ("end" in node), (key, name)
            todo += [c["to"] for c in node.get("choices", [])]
        assert reached == set(nodes), (key, set(nodes) - reached)
        assert sum("end" in n for n in nodes.values()) >= 3


def test_choosing_rewinding_and_counting_endings(game_env):
    m = game_env.module
    assert json.loads(m.tale_json("ranger"))["step"] == 1 and m.tale_back("ranger") is False
    assert m.tale_choose("ranger", 9) is False and m.tale_choose("nope", 0) is False and m.tale_json("nope") == ""
    for _ in range(12):
        if json.loads(m.tale_json("ranger"))["end"]:
            break
        assert m.tale_choose("ranger", 0) is True
    state = json.loads(m.tale_json("ranger"))
    assert state["end"] and state["found"] == 1
    assert m.tale_back("ranger") is True and json.loads(m.tale_json("ranger"))["found"] == 1
    m.tale_restart("ranger")
    assert json.loads(m.tale_json("ranger"))["step"] == 1
