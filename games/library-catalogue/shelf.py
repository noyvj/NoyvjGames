"""The shelving logic with no DOM: what each clue means, its words, and a solver that counts every shelf that fits all clues."""

from itertools import permutations

ATTRS = ("title", "author", "colour", "subject")
KINDS = ("at", "end", "not_end", "left", "beside", "apart", "together", "gap", "just_left")


def matches(book, sel):
    return book[sel[0]] == sel[1]


def places(books, order, sel):
    """Shelf places (0 based) of the books on a full or partial shelf that match the selector."""
    return [p for p, b in enumerate(order) if b is not None and matches(books[b], sel)]


def holds(books, order, clue):
    """True or False for a full shelf."""
    kind, args = clue[0], clue[1:]
    a = places(books, order, args[0])
    last = len(order) - 1
    if kind == "at":
        return args[1] in a
    if kind == "end":
        return 0 in a or last in a
    if kind == "not_end":
        return 0 not in a and last not in a
    if kind == "together":
        return max(a) - min(a) == len(a) - 1
    b = places(books, order, args[1])
    if kind == "left":
        return max(a) < min(b)
    if kind == "beside":
        return any(abs(i - j) == 1 for i in a for j in b)
    if kind == "apart":
        return all(abs(i - j) != 1 for i in a for j in b)
    if kind == "gap":
        return any(abs(i - j) == 2 for i in a for j in b)
    return any(j - i == 1 for i in a for j in b)                     # just_left


def completions(order, count):
    """Every full shelf that keeps the books already placed. An empty place is None."""
    free = [p for p, b in enumerate(order) if b is None]
    rest = [b for b in range(count) if b not in order]
    for perm in permutations(rest, len(free)):
        full = list(order)
        for p, b in zip(free, perm):
            full[p] = b
        yield full


def solutions(books, clues, limit=2, start=None):
    """Full shelves that satisfy every clue, at most `limit` of them."""
    start = start or [None] * len(books)
    out = []
    for full in completions(start, len(books)):
        if all(holds(books, full, c) for c in clues):
            out.append(full)
            if len(out) >= limit:
                break
    return out


def state(books, order, clue):
    """"holds" when every way of finishing the shelf keeps the clue, "broken" when none does, else "open"."""
    seen = set()
    for full in completions(order, len(books)):
        seen.add(holds(books, full, clue))
        if len(seen) == 2:
            return "open"
    return "holds" if True in seen else "broken"


def _noun(sel):
    """(bare noun phrase) for a selector: 'green book', 'book about bees', 'book by Ada Fenn'."""
    attr, value = sel
    if attr == "title":
        return "“%s”" % value
    if attr == "colour":
        return "%s book" % value
    if attr == "author":
        return "book by %s" % value
    return "book about %s" % value


def a_noun(sel):
    if sel[0] == "title":
        return _noun(sel)
    word = _noun(sel)
    return ("an " if word[0] in "aeiou" else "a ") + word


def every(sel):
    return _noun(sel) if sel[0] == "title" else "every " + _noun(sel)


def none_of(sel):
    return _noun(sel) if sel[0] == "title" else "no " + _noun(sel)


def plural(sel):
    attr, value = sel
    if attr == "colour":
        return "%s books" % value
    if attr == "author":
        return "books by %s" % value
    return "books about %s" % value


ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth")


def words(clue):
    kind, args = clue[0], clue[1:]
    a = args[0]
    if kind == "at":
        text = "The %s place holds %s." % (ORDINALS[args[1]], a_noun(a))
    elif kind == "end":
        text = "%s stands at one end of the shelf." % a_noun(a)
    elif kind == "not_end":
        text = "%s does not stand at either end." % none_of(a) if a[0] == "title" else "No %s stands at either end." % _noun(a)
    elif kind == "together":
        text = "All the %s stand side by side." % plural(a)
    elif kind == "left":
        text = "%s stands somewhere left of %s." % (every(a), every(args[1]))
    elif kind == "beside":
        text = "%s stands right beside %s." % (a_noun(a), a_noun(args[1]))
    elif kind == "apart":
        text = "%s never stands beside %s." % (_noun(a), a_noun(args[1])) if a[0] == "title" else "No %s stands beside %s." % (_noun(a), a_noun(args[1]))
    elif kind == "gap":
        text = "Exactly one book stands between %s and %s." % (a_noun(a), a_noun(args[1]))
    else:
        text = "%s stands directly left of %s." % (a_noun(a), a_noun(args[1]))
    return text[0].upper() + text[1:]
