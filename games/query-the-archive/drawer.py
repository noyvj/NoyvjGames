"""Query the Archive -- the Clause Drawer: twenty query words, collected by using them in a Search that returns a table."""

import sqltext

# (name, what it does, the text its chip writes; "|" is where the cursor goes, shelf that introduces it)
CLAUSES = (
    ("SELECT", "Says which columns you want.", "SELECT |", 1),
    ("FROM", "Says which table to read.", " FROM |", 1),
    ("WHERE", "Keeps only the rows that match a rule.", " WHERE |", 2),
    ("AND", "Both rules must hold.", " AND |", 2),
    ("OR", "Either rule will do.", " OR |", 2),
    ("LIKE", "Matches text with gaps; % stands for any letters.", " LIKE '%|%'", 2),
    ("IN", "Is the value one of this list?", " IN (|)", 2),
    ("ORDER BY", "Puts the rows in order.", " ORDER BY |", 3),
    ("DESC", "Largest or latest first.", " DESC|", 3),
    ("LIMIT", "Stops after so many rows.", " LIMIT |", 3),
    ("DISTINCT", "Each different answer once.", "DISTINCT |", 3),
    ("COUNT", "How many.", "COUNT(*)|", 4),
    ("SUM", "Adds numbers up.", "SUM(|)", 4),
    ("AVG", "The average.", "AVG(|)", 4),
    ("MIN", "The smallest.", "MIN(|)", 4),
    ("MAX", "The largest.", "MAX(|)", 4),
    ("GROUP BY", "One answer for each group of rows.", " GROUP BY |", 5),
    ("HAVING", "Keeps only the groups that match a rule.", " HAVING |", 5),
    ("JOIN", "Reads two tables together; ON says how they match.", " JOIN | ON ", 6),
    ("IS NULL", "Is the cell empty?", " IS NULL|", 6),
)
NAMES = tuple(c[0] for c in CLAUSES)
TOTAL = len(CLAUSES)
AGGREGATES = ("COUNT", "SUM", "AVG", "MIN", "MAX")


def used(text):
    """The clauses a query uses, in drawer order. Words inside quotes and comments do not count."""
    try:
        found = sqltext.tokens(text)
    except sqltext.Unfinished:
        return []
    said = [(kind, t.upper()) for kind, t in found]
    out = set()
    for i, (kind, word) in enumerate(said):
        if kind != sqltext.WORD:
            continue
        after = said[i + 1][1] if i + 1 < len(said) else ""
        later = said[i + 2][1] if i + 2 < len(said) else ""
        if word in ("ORDER", "GROUP"):
            if after == "BY":
                out.add(word + " BY")
        elif word == "IS":
            if after == "NULL" or (after == "NOT" and later == "NULL"):
                out.add("IS NULL")
        elif word in AGGREGATES:
            if after == "(":
                out.add(word)
        elif word in NAMES:
            out.add(word)
    return [n for n in NAMES if n in out]


def view(known, shelf):
    """The drawer for the page, and the chips that write a clause (only those the shelf has reached; the free desk has them all)."""
    cards = [{"name": name, "known": name in known, "line": line} for name, line, _chip, _shelf in CLAUSES]
    chips = [{"label": name, "insert": chip} for name, _line, chip, first in CLAUSES if first <= shelf]
    return cards, chips
