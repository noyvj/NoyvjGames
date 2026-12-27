"""Every job is proved: one pile part per slot, no stray fits, and no half-built machine can ever be stuck."""

import build
import jobs
import logs
import parts
import solver

CODES = list(range(1, 301)) + [build.MAX_ODD]
ALL = [job["id"] for job in jobs.JOBS] + [build.ODD_PREFIX + str(c) for c in CODES]


def signature(x):
    return (x["shape"], x["pins"], x["band"])


def test_there_are_thirty_jobs_in_five_crates_with_logs():
    assert jobs.TOTAL == len(jobs.BY_ID) == 30
    assert [sum(1 for j in jobs.JOBS if j["crate"] == c["id"]) for c in jobs.CRATES] == [6] * 5
    assert logs.TOTAL >= 20 and set(logs.LOGS) <= set(jobs.BY_ID)
    for job in jobs.JOBS:
        assert job["kind"] in parts.KINDS and len(set(job["parts"])) == len(job["parts"]), job["id"]


def test_every_part_appears_in_some_hand_made_job():
    met = {"%s:%s" % (j["kind"], p) for j in jobs.JOBS for p in j["parts"]}
    assert met == set(parts.ALL_KEYS), set(parts.ALL_KEYS) - met


def test_every_library_dependency_is_known_and_every_part_fits_the_drawing():
    for kind, data in parts.KINDS.items():
        for p in data["parts"]:
            assert all(n in parts.BY_ID[kind] for n in p["needs"]), p["id"]
            assert p["shape"] in parts.SHAPES
            assert p["x"] - p["w"] / 2 >= 0 and p["x"] + p["w"] / 2 <= 200 and p["y"] - p["h"] / 2 >= 0 and p["y"] + p["h"] / 2 <= 190, p["id"]


def test_each_slot_is_matched_by_exactly_one_pile_part_and_no_stray_fits():
    for jid in ALL:
        job = build.build(jid)
        slots = [signature(p) for p in job["parts"]]
        assert len(set(slots)) == len(slots), jid
        real = [signature(i) for i in job["pile"] if i["part"]]
        strays = [signature(i) for i in job["pile"] if not i["part"]]
        assert sorted(real) == sorted(slots) and len(strays) == build.spec_for(jid)["strays"], jid
        assert not set(strays) & set(slots), jid


def test_every_job_can_be_finished_from_every_reachable_state():
    for jid in ALL:
        job = build.build(jid)
        assert all(n in job["needs"] for need in job["needs"].values() for n in need), jid
        ok, ways = solver.prove(job["needs"], job["follow"])
        assert ok and ways >= 1, jid


def test_the_repair_sheet_says_every_rule_and_nothing_more():
    for jid in ALL:
        job = build.build(jid)
        said = {(line["a"], line["b"]) for line in job["lines"]}
        rules = {(n, p) for p, needs in job["needs"].items() for n in needs} | set(job["follow"])
        assert said == rules and len(job["lines"]) == len(rules), jid


def test_hand_made_jobs_offer_more_than_one_way_and_grow_by_crate():
    for job in jobs.JOBS:
        built = build.build(job["id"])
        assert solver.prove(built["needs"], built["follow"])[1] >= 2, job["id"]
    sizes = [max(len(j["parts"]) for j in jobs.JOBS if j["crate"] == c) for c in range(1, 6)]
    assert sizes == sorted(sizes) and sizes[0] <= 6 and sizes[-1] >= 10
    assert all(not j["next"] for j in jobs.JOBS if j["crate"] < 3) and all(len(j["next"]) == 2 for j in jobs.JOBS if j["crate"] == 5)


def test_the_solver_spots_stuck_and_broken_rule_sets():
    assert solver.prove({"a": (), "b": ("a",)}, ()) == (True, 1)
    assert solver.prove({"a": ("b",), "b": ("a",)}, ()) == (False, 0)
    assert solver.prove({"a": (), "b": (), "c": ()}, (("a", "b"), ("b", "c"))) == (False, 0)
    assert solver.prove({"a": ()}, (("a", "zz"),)) == (False, 0)


def test_building_is_the_same_every_time():
    first = build.build.__wrapped__("c5-3")
    assert first == build.build.__wrapped__("c5-3")
    assert build.odd_spec(77) == build.odd_spec(77)
