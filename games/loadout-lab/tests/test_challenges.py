"""Every challenge is proved by evaluating all 1,296 builds: solvable, several ways, with one Broken build far above them."""

import calc
import challenges
import parts
import proofs


def test_there_are_forty_in_five_chapters_of_eight():
    assert challenges.TOTAL == 40 and [len(c["challenges"]) for c in challenges.CHAPTERS] == [8] * 5
    assert len({c["name"] for c in challenges.BY_ID.values()}) == 40


def test_every_challenge_passes_the_rules_and_its_stored_numbers_are_true():
    for cid, data in challenges.BY_ID.items():
        rows = calc.table(data["rig"])
        passes = calc.passing(data["rig"], data["req"])
        chapter = challenges.CHAPTER_OF[cid] + 1
        assert proofs.problems(chapter, data["rig"], data["head"], data["req"], passes) == [], cid
        assert data["passes"] == len(passes), cid
        assert data["par"] == min(rows[c]["mass"] for c in passes), cid
        top, leaders = calc.best(data["rig"], data["head"])
        assert leaders == [data["broken"]], cid
        assert data["broken"] not in passes and top * 5 >= max(rows[c][data["head"]] for c in passes) * 9, cid


def test_the_broken_builds_are_not_all_the_same():
    kinds = {(d["head"], d["broken"]) for d in challenges.BY_ID.values()}
    assert len(kinds) >= 20


def test_the_catalogue_size_is_exact():
    assert challenges.PASS_TOTAL == sum(len(calc.passing(d["rig"], d["req"])) for d in challenges.BY_ID.values()) >= 200


def test_every_challenge_id_is_stable():
    assert challenges.ORDER == tuple("c%dw%d" % (c, n) for c in range(1, 6) for n in range(1, 9))


def test_every_part_appears_in_some_passing_build():
    seen = set()
    for data in challenges.BY_ID.values():
        for one in calc.passing(data["rig"], data["req"]):
            seen.update(p["id"] for p in parts.parts_of(one))
    assert seen == set(parts.BY_PART_ID)
