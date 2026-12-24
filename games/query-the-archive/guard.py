"""Query the Archive -- the locked runner. A player's query only ever reads: the text is checked first, then SQLite itself is told (through an
authorizer) to refuse everything except SELECT, reading the seven tables and a short list of read functions, on a database already set to
`query_only`. A step budget stops a runaway question and the number of rows that come back is capped. "The Archive does not forget."

`run(conn, text)` -> {"ok": True, "columns", "rows", "truncated", "tables"} or {"ok": False, "kind", "message", "raw"}. Kinds: empty, long, many,
write (refused), notask, syntax, name, steps, value. Nothing here reads a clock or a random source.
"""

import sqlite3

import archive
import explain
import sqltext

MAX_LENGTH = 1200
MAX_ROWS = 500
STEP_TICK = 1000            # virtual-machine steps between two looks at the budget
MAX_TICKS = 2000            # about two million steps; every slip needs far fewer than one tick
MAX_VALUE = 100000          # longest text a query may build (where Python can set the limit)

# SQLite authorizer codes (the numbers are part of SQLite's C interface and do not change)
_READ, _SELECT, _FUNCTION = 20, 21, 31
_DENY, _OK = 1, 0
FUNCTIONS = frozenset(("abs", "avg", "coalesce", "count", "glob", "group_concat", "ifnull", "iif", "instr", "length", "like", "lower", "ltrim", "max",
                       "min", "nullif", "replace", "round", "rtrim", "substr", "sum", "total", "trim", "upper"))
WRITE_WORDS = frozenset(("INSERT", "UPDATE", "DELETE", "DROP", "CREATE", "ALTER", "REPLACE", "ATTACH", "DETACH", "PRAGMA", "VACUUM", "REINDEX",
                         "ANALYZE", "BEGIN", "COMMIT", "END", "ROLLBACK", "SAVEPOINT", "RELEASE", "UPSERT", "TRUNCATE"))
_HIDDEN_WRITES = frozenset(("INSERT", "UPDATE", "DELETE"))     # words that could hide behind a WITH


def _authorize(action, arg1, arg2, database, source):
    if action == _SELECT:
        return _OK
    if action == _READ:
        return _DENY if str(arg1).lower().startswith(("sqlite_", "pragma_")) else _OK
    if action == _FUNCTION:
        return _OK if str(arg2).lower() in FUNCTIONS else _DENY
    return _DENY


def lock(conn):
    """Put the authorizer on a freshly built database (once per connection)."""
    conn.set_authorizer(_authorize)
    if hasattr(conn, "setlimit"):                   # Python 3.11 and later (the browser's Python)
        conn.setlimit(getattr(sqlite3, "SQLITE_LIMIT_LENGTH", 0), MAX_VALUE)
    return conn


def open_archive(which=archive.REAL):
    return lock(archive.build(which))


def _no(kind, message, raw=""):
    return {"ok": False, "kind": kind, "message": message, "raw": raw}


def check_text(text):
    """-> None when the text is one reading question, else the refusal."""
    if not isinstance(text, str):
        return _no("empty", "Write a question first. It starts with SELECT.")
    if len(text) > MAX_LENGTH:
        return _no("long", "That is longer than the Archive will read (%d characters). A shorter question will do." % MAX_LENGTH)
    try:
        found = sqltext.tokens(text)
    except sqltext.Unfinished as error:
        if error.what == "quote":
            return _no("syntax", "A quotation mark opens and never closes. Text goes between two single quotes, like 'night'.")
        return _no("syntax", "A comment opens with /* and never closes with */.")
    while found and found[-1][1] == ";":
        found.pop()
    if not found:
        return _no("empty", "Write a question first. It starts with SELECT.")
    if any(t == ";" for _k, t in found):
        return _no("many", "One question at a time, please. Take out everything after the semicolon.")
    said = sqltext.words(found)
    first = next((t for _k, t in found if t != "("), "").upper()
    write = first if first in WRITE_WORDS else next((w for w in said if first == "WITH" and w in _HIDDEN_WRITES), None)
    if write:
        return _no("write", "The Archive does not forget, and it does not take dictation. It only answers questions, so %s is turned down. "
                            "Nothing has changed." % write)
    if first not in ("SELECT", "WITH"):
        return _no("notask", explain.not_a_question(first))
    return None


def run(conn, text):
    refusal = check_text(text)
    if refusal:
        return refusal
    ticks = [0]

    def tick():
        ticks[0] += 1
        return 1 if ticks[0] > MAX_TICKS else 0

    conn.set_progress_handler(tick, STEP_TICK)
    cursor = None
    try:
        cursor = conn.execute(text)
        if cursor.description is None:
            return _no("notask", "That is not a question the Archive can answer. Start with SELECT.")
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchmany(MAX_ROWS + 1)
    except (sqlite3.Error, sqlite3.Warning, OverflowError, MemoryError, ValueError) as error:
        raw = str(error)
        if ticks[0] > MAX_TICKS:
            return _no("steps", "That question would keep the Archive busy far too long, so it stopped. Joined tables usually need a rule after ON.", raw)
        kind, message = explain.error(raw, text)
        return _no(kind, message, raw)
    finally:
        if cursor is not None:
            cursor.close()
        conn.set_progress_handler(None, STEP_TICK)
    truncated = len(rows) > MAX_ROWS
    rows = [[_plain(value) for value in row] for row in rows[:MAX_ROWS]]
    return {"ok": True, "columns": columns, "rows": rows, "truncated": truncated, "tables": tables_in(text)}


def _plain(value):
    """A cell the page (and JSON) can hold."""
    if isinstance(value, bytes):
        return "(raw bytes)"
    if isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
        return "(not a number)"
    return value


def tables_in(text):
    """The Archive tables a query names, in the Archive's order."""
    try:
        said = {w.lower() for w in sqltext.words(sqltext.tokens(text))}
    except sqltext.Unfinished:
        return []
    return [t for t in archive.TABLES if t in said]
