"""Night Plates' own rules: sliding, what counts as fixed or loose, marking, and that every survey has exactly one answer."""

import levels
import plates
import rules


def test_lining_up_and_loose_dots():
    one = [[1, 1, 2], [3, 3, 1], [5, 5, 3]]
    two = [[2, 1, 2], [4, 3, 1], [0, 0, 1]]
    assert plates.best_offs([one, two], 1) == [(-1, 0)]
    fixed, loose = plates.sort_things([one, two], [(0, 0), (-1, 0)])
    assert fixed == {(1, 1), (3, 3)} and loose[0] == [(5, 5)] and loose[1] == [(-1, 0)]


def test_every_survey_has_exactly_one_answer():
    total = 0
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            offs = [tuple(o) for o in level["offs"]]
            p = level["plates"]
            for night in range(1, len(p)):
                assert plates.best_offs(p, night) == [offs[night]], (level["id"], night)
            sky = [tuple((x + offs[n][0], y + offs[n][1]) for n, (x, y) in enumerate(track)) for track in level["movers"]]
            assert sorted(tuple(t) for t in plates.tracks(p, offs)) == sorted(sky), level["id"]
            want = [tuple(level["flicker"]["at"])] if level["flicker"] else []
            assert plates.flickering(p, offs) == want, level["id"]
            assert rules.solved(level, rules.answer(level, rules.start(level))), level["id"]
            total += 1
    assert total == 30


def test_either_wanderer_may_take_either_letter():
    level = levels.CHAPTERS[2]["levels"][0]
    done = rules.answer(level, rules.start(level))
    swapped = {"off": done["off"], "tags": sorted([n, r, c, {"A": "B", "B": "A"}.get(m, m)] for n, r, c, m in done["tags"])}
    assert rules.solved(level, swapped)
    mixed = {"off": done["off"], "tags": [list(t) for t in done["tags"]]}
    mixed["tags"][0][3] = "B" if mixed["tags"][0][3] == "A" else "A"
    assert not rules.solved(level, mixed)
    words = rules.hint(level, mixed)
    assert words["marks"]["night"] is not None


def test_sliding_and_marking():
    level = levels.CHAPTERS[0]["levels"][0]
    work = rules.start(level)
    one, _ = rules.move(level, work, {"do": "slide", "night": 1, "way": "left"})
    assert one["off"][0] == [0, 1] and work["off"][0] == [1, 1]
    assert rules.move(level, one, {"do": "slide", "night": 1, "way": "left"})[0] is None
    x, y, _ = level["plates"][0][0]
    tagged, _ = rules.move(level, work, {"do": "tag", "night": 0, "r": y, "c": x, "as": "A"})
    assert tagged["tags"] == [[0, y, x, "A"]]
    assert rules.move(level, tagged, {"do": "tag", "night": 0, "r": y, "c": x, "as": "A"})[0]["tags"] == []
    for bad in ({"do": "slide", "night": 0, "way": "up"}, {"do": "slide", "night": 1, "way": "in"}, {"do": "slide", "night": 9, "way": "up"},
                {"do": "tag", "night": 0, "r": 99, "c": 0, "as": "A"}, {"do": "tag", "night": 0, "r": y, "c": x, "as": "Z"}, {"do": "slide", "night": 1, "way": ["up"]}):
        assert rules.move(level, work, bad)[0] is None, bad
    assert rules.clean(level, {"off": [[3, 1]] * (len(level["plates"]) - 1), "tags": []}) is None


def test_the_suggested_answer_gives_each_wanderers_step_in_the_sky_not_on_the_slid_plates():
    for chapter in levels.CHAPTERS:
        for level in chapter["levels"]:
            said = rules.hint(level, rules.start(level))["answer"]
            for letter, track in zip("AB", level["movers"]):
                sky = [(x + o[0], y + o[1]) for (x, y), o in zip(track, level["offs"])]
                across, down = sky[1][0] - sky[0][0], sky[1][1] - sky[0][1]
                parts = []
                if across:
                    parts.append("%d %s" % (abs(across), "right" if across > 0 else "left"))
                if down:
                    parts.append("%d %s" % (abs(down), "down" if down > 0 else "up"))
                assert "wanderer %s steps %s each night" % (letter, " and ".join(parts)) in said, level["id"]
