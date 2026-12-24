"""The Archive is a fixed thing: the same rows on every build, a different set on the backup copy, and nothing from a clock or a random source."""

import re
from pathlib import Path

import archive

GAME_DIR = Path(__file__).resolve().parent.parent


def test_every_build_gives_the_same_rows():
    for which in (archive.REAL, archive.TWIN):
        assert archive.fingerprint(archive.build(which)) == archive.fingerprint(archive.build(which))
        assert archive.build_rows(which) == archive.build_rows(which)


def test_seven_tables_and_about_two_hundred_and_sixty_rows_in_each():
    assert len(archive.TABLES) == 7
    for which in (archive.REAL, archive.TWIN):
        rows = archive.build_rows(which)
        assert set(rows) == set(archive.TABLES)
        assert 250 <= sum(len(v) for v in rows.values()) <= 270
        for table, _line, columns in archive.SCHEMA:
            assert all(len(row) == len(columns) for row in rows[table])
            assert [row[0] for row in rows[table]] == list(range(1, len(rows[table]) + 1)), table


def test_the_backup_copy_has_the_same_tables_but_other_rows():
    real, twin = archive.build_rows("real"), archive.build_rows("twin")
    for table in archive.TABLES:
        assert real[table] != twin[table], table
    for table, column in (("crew", 1), ("visitors", 1)):
        assert not {r[column] for r in real[table]} & {r[column] for r in twin[table]}, table


def test_names_are_unique_and_the_references_between_tables_point_somewhere():
    for which in ("real", "twin"):
        rows = archive.build_rows(which)
        crew = {r[0] for r in rows["crew"]}
        parts = {r[0] for r in rows["parts"]}
        assert len({r[1] for r in rows["crew"]}) == len(rows["crew"])
        assert len({r[1] for r in rows["parts"]}) == len(rows["parts"])
        assert all(r[1] in crew for r in rows["logs"])
        assert all(r[1] in parts for r in rows["shipments"])
        assert all(r[3] in crew for r in rows["visitors"])
        assert all(r[2] is None or r[2] in crew for r in rows["repairs"])
        assert all(r[5] is None or r[5] in parts for r in rows["repairs"])
        assert all(r[3] is None or r[3] in crew for r in rows["bays"])
        assert all(r[5] is None or r[5] > r[4] for r in rows["visitors"])


def test_no_engine_module_reads_a_clock_or_a_random_source():
    for path in sorted(GAME_DIR.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from) (random|time|datetime)\b", text, re.M), path.name
