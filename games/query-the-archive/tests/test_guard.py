"""The safety suite: the Archive answers questions and nothing else. Every forbidden statement is turned down with a plain sentence, the database is
byte for byte the same afterwards, and the locks hold even if the text check is skipped."""

import sqlite3

import pytest

import archive
import guard

FORBIDDEN = (
    "DELETE FROM crew", "DELETE FROM crew WHERE id = 1", "UPDATE crew SET deck = 9", "INSERT INTO crew VALUES (99,'x','x',1,'day',1)",
    "REPLACE INTO crew VALUES (1,'x','x',1,'day',1)", "DROP TABLE crew", "CREATE TABLE t (a)", "CREATE VIEW v AS SELECT 1", "CREATE TEMP TABLE t (a)",
    "ALTER TABLE crew ADD COLUMN x", "PRAGMA query_only = OFF", "PRAGMA table_info(crew)", "ATTACH DATABASE ':memory:' AS other", "DETACH other",
    "VACUUM", "REINDEX", "ANALYZE", "BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT a", "EXPLAIN SELECT 1", "SELECT 1; DELETE FROM crew",
    "SELECT name FROM crew; DROP TABLE crew;", "/* SELECT */ DELETE FROM crew", "-- SELECT\nDELETE FROM crew", "  delete from crew  ",
    "(DELETE FROM crew)", "WITH x AS (SELECT 1) DELETE FROM crew", "WITH x AS (SELECT 1) UPDATE crew SET deck = 2",
    "WITH x AS (SELECT 1) INSERT INTO crew SELECT * FROM crew", "SELECT load_extension('evil')", "SELECT * FROM pragma_table_info('crew')",
    "SELECT * FROM sqlite_master", "SELECT sql FROM sqlite_schema", "SELECT random()", "SELECT randomblob(100)", "SELECT zeroblob(100)",
    "SELECT date('now')", "SELECT sqlite_version()", "SELECT printf('%999999d', 1)",
    "WITH RECURSIVE t(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM t) SELECT COUNT(*) FROM t",
)


@pytest.fixture()
def conn():
    return guard.open_archive()


def test_every_forbidden_statement_is_turned_down_and_nothing_changes(conn):
    before = archive.fingerprint(archive.build())
    for text in FORBIDDEN:
        result = guard.run(conn, text)
        assert not result["ok"], text
        assert result["message"] and "Traceback" not in result["message"], text
    check = guard.run(conn, "SELECT COUNT(*) FROM crew")
    assert check["rows"] == [[40]]
    after = {t: conn.execute("SELECT * FROM %s ORDER BY id" % t if t != "bays" else "SELECT * FROM bays ORDER BY bay").fetchall() for t in archive.TABLES}
    rows = archive.build_rows(archive.REAL)
    for table in archive.TABLES:
        assert after[table] == rows[table], table
    assert before == archive.fingerprint(archive.build())


def test_writes_are_named_as_writes_so_the_game_can_say_so_kindly(conn):
    for text in ("DELETE FROM crew", "drop table logs", "UPDATE parts SET quantity = 0", "PRAGMA user_version", "ATTACH 'x' AS y"):
        result = guard.run(conn, text)
        assert result["kind"] == "write" and "does not forget" in result["message"], text


def test_the_database_itself_refuses_writes_even_without_the_text_check(conn):
    for text in ("DELETE FROM crew", "DROP TABLE crew", "UPDATE crew SET deck = 1", "PRAGMA query_only = OFF", "ATTACH ':memory:' AS z",
                 "INSERT INTO logs VALUES (999, 1, 1, 'note', 'x')"):
        with pytest.raises(sqlite3.DatabaseError):
            conn.execute(text)
    assert conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0] == 62


def test_a_semicolon_inside_quotes_or_at_the_end_is_fine(conn):
    assert guard.run(conn, "SELECT name FROM crew WHERE name = 'a;b';")["ok"]
    assert guard.run(conn, "SELECT name FROM crew; -- that is all")["ok"]
    assert guard.run(conn, "SELECT name FROM crew WHERE name = 'DELETE'")["ok"]


def test_a_runaway_question_is_stopped_with_a_friendly_note(conn):
    result = guard.run(conn, "SELECT COUNT(*) FROM crew a, crew b, crew c, crew d, crew e, logs f")
    assert result["kind"] == "steps" and "stopped" in result["message"]
    assert guard.run(conn, "SELECT name FROM crew")["ok"]           # and the next question runs as usual


def test_output_is_capped(conn):
    result = guard.run(conn, "SELECT a.name FROM crew a, crew b")
    assert result["truncated"] and len(result["rows"]) == guard.MAX_ROWS


def test_long_empty_and_unfinished_questions(conn):
    for text, kind in (("", "empty"), ("   ;  ", "empty"), ("-- hello", "empty"), ("SELECT '" + "x" * 2000 + "'", "long"),
                       ("SELECT 'abc FROM crew", "syntax"), ("SELECT /* abc", "syntax")):
        assert guard.run(conn, text)["kind"] == kind, text
    assert guard.run(conn, None)["kind"] == "empty"


@pytest.mark.parametrize("text,words", (
    ("SELECT name FORM crew", "Did you mean FROM"),
    ("SELEC name FROM crew", "Did you mean SELECT"),
    ("SELECT name FROM crew WHER deck = 3", "Did you mean WHERE"),
    ("SELECT nmae FROM crew", "no column called nmae"),
    ("SELECT name FROM crews", "no table called crews"),
    ("SELECT id FROM crew, logs", "Two tables have a column"),
    ("SELECT name FROM crew WHERE COUNT(*) > 1", "not after WHERE"),
    ("SELECT name FROM", "stops early"),
    ("SELECT name FROM crew WHERE deck =", "stops early"),
))
def test_mistakes_are_explained_in_plain_words(conn, text, words):
    result = guard.run(conn, text)
    assert not result["ok"] and words in result["message"], result["message"]
