"""Query the Archive -- SQLite's complaints, put into plain words first. The raw message is kept and shown on request."""

import difflib
import re

import archive
import sqltext

KEYWORDS = ("SELECT", "FROM", "WHERE", "AND", "OR", "NOT", "LIKE", "IN", "IS", "NULL", "ORDER", "BY", "DESC", "ASC", "LIMIT", "DISTINCT", "COUNT",
            "SUM", "AVG", "MIN", "MAX", "GROUP", "HAVING", "JOIN", "ON", "AS", "BETWEEN", "LEFT", "INNER", "WITH", "UNION", "ROUND")
_NAMES = tuple(archive.TABLES) + tuple(sorted({c for cols in archive.COLUMNS.values() for c in cols}))


def did_you_mean(word):
    """A keyword that a misspelled word was probably meant to be, or None."""
    upper = word.upper()
    if upper in KEYWORDS or word.lower() in _NAMES or len(upper) < 3 or not upper.isalpha():
        return None
    close = difflib.get_close_matches(upper, KEYWORDS, n=1, cutoff=0.7)
    return close[0] if close else None


def misspelled(text):
    """(written, meant) for the first word in the query that looks like a mistyped keyword, or None."""
    try:
        found = sqltext.tokens(text)
    except sqltext.Unfinished:
        return None
    for kind, word in found:
        if kind == sqltext.WORD:
            meant = did_you_mean(word)
            if meant:
                return word, meant
    return None


def not_a_question(first):
    meant = did_you_mean(first) if first else None
    if meant:
        return "A question starts with SELECT. You wrote %s. Did you mean %s?" % (first, meant)
    return "A question starts with SELECT, then says what you want and FROM which table."


def _tables_list():
    return ", ".join(archive.TABLES)


def error(raw, text):
    """-> (kind, plain sentence) for a SQLite message."""
    slip = misspelled(text)
    hint = " You wrote %s. Did you mean %s?" % slip if slip else ""
    low = raw.lower()
    if low.startswith("no such table"):
        name = raw.split(":", 1)[-1].strip()
        return "name", "There is no table called %s. The Archive has: %s." % (name, _tables_list())
    if low.startswith("no such column"):
        name = raw.split(":", 1)[-1].strip()
        short = name.split(".")[-1]
        homes = [t for t in archive.TABLES if short.lower() in archive.COLUMNS[t]]
        where = (" That column lives in: %s." % ", ".join(homes)) if homes else (
            " Check the Archive index for the column names. Text goes in single quotes, like 'night'.")
        return "name", "There is no column called %s in the tables you named.%s%s" % (name, where, hint)
    if low.startswith("ambiguous column name"):
        name = raw.split(":", 1)[-1].strip()
        return "name", "Two tables have a column called %s. Say which one, with the table first, like crew.%s." % (name, name)
    if "misuse of aggregate" in low or "misuse of window" in low:
        return "syntax", "COUNT, SUM, AVG, MIN and MAX go after SELECT or HAVING, not after WHERE."
    if low.startswith("no such function") or low.startswith("not authorized to use function"):
        return "value", "The Archive does not offer that function. COUNT, SUM, AVG, MIN, MAX, ROUND, LENGTH, UPPER and LOWER are there."
    if low == "not authorized":
        return "value", "The Archive does not allow that kind of question. A plain SELECT from its tables is what it answers."
    if "not authorized" in low or "prohibited" in low:
        return "name", "The Archive will only read its seven tables: %s." % _tables_list()
    if "incomplete input" in low:
        return "syntax", "The question stops early. Is something missing at the end?%s" % hint
    near = re.search(r'near "(.*?)": syntax error', raw)
    if near:
        return "syntax", "I did not understand near %s.%s" % (near.group(1), hint)
    if "unrecognized token" in low:
        return "syntax", "There is a mark I cannot read. Text goes in single quotes, like 'night'."
    if "too big" in low or "out of memory" in low:
        return "value", "That would build something far too large. Ask for less."
    if "only execute one statement" in low:
        return "many", "One question at a time, please."
    return "syntax", "I could not read that question.%s" % hint
