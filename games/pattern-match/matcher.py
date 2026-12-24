"""Pattern Match -- the game's own small regular expression matcher.

The player types the pattern, so it must never be able to freeze the page: this is a backtracking machine with an explicit stack and a step budget, not the
browser's or Python's engine. It supports a listed teaching subset and agrees with Python's `re` on everything in it (tests/test_matcher.py checks that on
tens of thousands of pairs); anything outside the subset is refused with a kind sentence.

    literals and .            [abc] [a-z] [^x]        \\d \\w \\s          \\. and other escaped marks
    * + ? {n} {n,} {n,m}      ^ $ \\b                  ( ) groups          | either

One deliberate limit keeps it simple and exact: a repeat must be of something that takes at least one character, so `(a*)*` and `\\b+` are refused."""

MAX_PATTERN = 60
MAX_REPEAT = 99
MAX_GROUPS = 9
MAX_PROGRAM = 1500
LINE_BUDGET = 20000

TANGLED = "That pattern is too tangled; try something simpler."
SUPPORTED = ("letters and numbers, . (any one), [abc] [a-z] [^x], \\d \\w \\s, * + ? {n,m}, ^ $ \\b, ( ) and |. "
             "To mean a mark itself, put a backslash first: \\. or \\( .")
ESCAPABLE = ".[](){}*+?^$|\\-/:#=!<>,'\"@%&;~` "


class PatternError(ValueError):
    """The pattern is outside the supported subset (the message says what to change)."""


class Tangled(Exception):
    """The step budget ran out."""


# ---- parsing: nodes are tuples (kind, ...) -----------------------------------------------------------------------------------------------------
class _Parser:
    def __init__(self, text):
        self.text = text
        self.i = 0
        self.groups = 0
        self.tools = set()

    def peek(self):
        return self.text[self.i] if self.i < len(self.text) else ""

    def take(self):
        ch = self.peek()
        self.i += 1
        return ch

    def alternatives(self):
        branches = [self.sequence()]
        while self.peek() == "|":
            self.i += 1
            self.tools.add("either")
            branches.append(self.sequence())
        return branches[0] if len(branches) == 1 else ("alt", branches)

    def sequence(self):
        items = []
        while self.peek() not in ("", "|", ")"):
            items.append(self.repeated())
        return ("seq", items)

    def repeated(self):
        node = self.atom()
        ch = self.peek()
        if ch not in ("*", "+", "?", "{"):
            return node
        if ch == "{":
            low, high = self.counts()
            self.tools.add("count")
        else:
            self.i += 1
            low, high = {"*": (0, None), "+": (1, None), "?": (0, 1)}[ch]
            self.tools.add({"*": "star", "+": "plus", "?": "optional"}[ch])
        if min_width(node) == 0:
            raise PatternError("A repeat needs something that takes at least one character in front of it.")
        if self.peek() in ("*", "+", "?", "{"):
            raise PatternError("Two repeats in a row are not supported. Use one, or put the first in ( ) brackets.")
        return ("rep", node, low, high)

    def counts(self):
        self.i += 1                                    # the {
        low = self.number()
        high = low
        if low is not None and self.peek() == ",":
            self.i += 1
            high = self.number()
        if low is None or self.peek() != "}":
            raise PatternError("A count looks like {3}, {2,} or {2,4}. To mean a { itself, write \\{.")
        self.i += 1
        if high is not None and high < low:
            raise PatternError("In {n,m} the second number cannot be smaller than the first.")
        if low > MAX_REPEAT or (high or 0) > MAX_REPEAT:
            raise PatternError("Counts stop at %d here." % MAX_REPEAT)
        return low, high

    def number(self):
        start = self.i
        while self.peek() and self.peek() in "0123456789":
            self.i += 1
        return int(self.text[start:self.i][:4]) if self.i > start else None

    def atom(self):
        ch = self.take()
        if ch == "(":
            if self.peek() == "?":
                raise PatternError("The (? forms are not part of this receiver. Plain ( ) brackets work.")
            self.groups += 1
            if self.groups > MAX_GROUPS:
                raise PatternError("Nine pairs of brackets is the most this receiver holds.")
            number = self.groups
            self.tools.add("group")
            inner = self.alternatives()
            if self.take() != ")":
                raise PatternError("A ( is waiting for its ).")
            return ("group", number, inner)
        if ch == "[":
            return self.char_class()
        if ch == ".":
            self.tools.add("dot")
            return ("any",)
        if ch == "^":
            self.tools.add("start")
            return ("start",)
        if ch == "$":
            self.tools.add("end")
            return ("end",)
        if ch == "\\":
            return self.escape()
        if ch in "*+?{":
            raise PatternError("A %s repeats what is before it, and nothing is before this one. To mean the mark itself, write \\%s." % (ch, ch))
        if ch in "]}":
            raise PatternError("That %s has no partner. To mean the mark itself, write \\%s." % (ch, ch))
        self.tools.add("literal")
        return ("char", ch)

    def escape(self):
        ch = self.take()
        if ch in ("d", "w", "s"):
            self.tools.add({"d": "digit", "w": "word", "s": "space"}[ch])
            return ("cat", ch)
        if ch == "b":
            self.tools.add("boundary")
            return ("boundary",)
        if ch and ch in ESCAPABLE:
            self.tools.add("escape")
            return ("char", ch)
        if not ch:
            raise PatternError("A \\ at the end is waiting for something after it.")
        raise PatternError("\\%s is not one this receiver knows. It reads %s" % (ch, SUPPORTED))

    def char_class(self):
        negated = self.peek() == "^"
        if negated:
            self.i += 1
        singles, ranges, cats = [], [], []
        while True:
            ch = self.peek()
            if ch == "":
                raise PatternError("A [ is waiting for its ].")
            if ch == "]":
                self.i += 1
                break
            kind, value = self.class_item()
            if kind == "cat":
                cats.append(value)
                if self.peek() == "-" and self.text[self.i + 1:self.i + 2] not in ("]", ""):
                    raise PatternError("A range needs a single character at each end, such as a-z.")
                continue
            if self.peek() == "-" and self.text[self.i + 1:self.i + 2] not in ("]", ""):
                self.i += 1
                other_kind, other = self.class_item()
                if other_kind == "cat" or other < value:
                    raise PatternError("A range goes from a lower character to a higher one, such as a-z or 0-9.")
                ranges.append((value, other))
            else:
                singles.append(value)
        if not (singles or ranges or cats):
            raise PatternError("A [ ] pair needs something inside.")
        if negated:
            self.tools.add("not")
        if ranges:
            self.tools.add("range")
        elif not negated:
            self.tools.add("set")
        return ("class", negated, "".join(singles), tuple(ranges), "".join(cats))

    def class_item(self):
        ch = self.take()
        if ch == "[":
            raise PatternError("Inside [ ], write \\[ to mean a [ itself.")
        if ch != "\\":
            if ch and ch in "&~|-" and self.peek() == ch:
                raise PatternError("Two %s in a row inside [ ] are not supported." % ch)
            return "char", ch
        ch = self.take()
        if ch in ("d", "w", "s"):
            self.tools.add({"d": "digit", "w": "word", "s": "space"}[ch])
            return "cat", ch
        if ch and ch in ESCAPABLE:
            return "char", ch
        raise PatternError("\\%s is not one this receiver knows inside [ ]." % ch)


def min_width(node):
    kind = node[0]
    if kind in ("char", "any", "cat", "class"):
        return 1
    if kind in ("start", "end", "boundary"):
        return 0
    if kind == "seq":
        return sum(min_width(n) for n in node[1])
    if kind == "alt":
        return min(min_width(n) for n in node[1])
    if kind == "group":
        return min_width(node[2])
    return min_width(node[1]) * node[2]


# ---- compiling to a small program --------------------------------------------------------------------------------------------------------------
CHAR, ANY, CAT, CLASS, START, END, BOUNDARY, SPLIT, JUMP, SAVE, MATCH = range(11)


def _emit(node, prog):
    if len(prog) > MAX_PROGRAM:
        raise PatternError(TANGLED)
    kind = node[0]
    if kind == "char":
        prog.append((CHAR, node[1]))
    elif kind == "any":
        prog.append((ANY,))
    elif kind == "cat":
        prog.append((CAT, node[1]))
    elif kind == "class":
        prog.append((CLASS, node[1], node[2], node[3], node[4]))
    elif kind in ("start", "end", "boundary"):
        prog.append(({"start": START, "end": END, "boundary": BOUNDARY}[kind],))
    elif kind == "seq":
        for item in node[1]:
            _emit(item, prog)
    elif kind == "group":
        prog.append((SAVE, 2 * node[1] - 2))
        _emit(node[2], prog)
        prog.append((SAVE, 2 * node[1] - 1))
    elif kind == "alt":
        jumps = []
        for branch in node[1][:-1]:
            split = len(prog)
            prog.append(None)
            _emit(branch, prog)
            jumps.append(len(prog))
            prog.append(None)
            prog[split] = (SPLIT, split + 1, len(prog))
        _emit(node[1][-1], prog)
        for at in jumps:
            prog[at] = (JUMP, len(prog))
    else:
        _emit_repeat(node, prog)


def _emit_repeat(node, prog):
    _kind, inner, low, high = node
    for _ in range(low):
        _emit(inner, prog)
    if high is None:
        loop = len(prog)
        prog.append(None)
        _emit(inner, prog)
        prog.append((JUMP, loop))
        prog[loop] = (SPLIT, loop + 1, len(prog))
        return
    splits = []
    for _ in range(high - low):
        splits.append(len(prog))
        prog.append(None)
        _emit(inner, prog)
    for at in splits:
        prog[at] = (SPLIT, at + 1, len(prog))


class Pattern:
    def __init__(self, text):
        if not isinstance(text, str):
            raise PatternError("A pattern is text.")
        if len(text) > MAX_PATTERN:
            raise PatternError("Keep it to %d characters; short patterns are the whole idea." % MAX_PATTERN)
        if any(not " " <= c <= "~" for c in text):
            raise PatternError("This receiver reads plain keyboard characters only (some keyboards swap in curly quotes or long dashes).")
        parser = _Parser(text)
        tree = parser.alternatives()
        if parser.i < len(text):
            raise PatternError("That ) has no ( before it. To mean the mark itself, write \\).")
        self.text = text
        self.tree = tree
        self.groups = parser.groups
        self.tools = frozenset(parser.tools)
        prog = []
        _emit(tree, prog)
        prog.append((MATCH,))
        if len(prog) > MAX_PROGRAM:
            raise PatternError(TANGLED)
        self.program = prog

    def search(self, line, budget=None):
        """(start, end, groups) of the leftmost match, or None. `budget` is a one-item list of steps left, shared between calls."""
        budget = [LINE_BUDGET] if budget is None else budget
        for start in range(len(line) + 1):
            found = _run(self.program, line, start, self.groups, budget)
            if found is not None:
                end, slots = found
                groups = tuple(None if slots[2 * g] is None or slots[2 * g + 1] is None else line[slots[2 * g]:slots[2 * g + 1]]
                               for g in range(self.groups))
                return start, end, groups
        return None


def _is_word(ch):
    return ch.isalnum() or ch == "_"


def _is_cat(ch, cat):
    if cat == "d":
        return ch.isdecimal()
    if cat == "s":
        return ch.isspace()
    return ch.isalnum() or ch == "_"


def _run(prog, line, pos, groups, budget):
    size = len(line)
    stack = [(0, pos, (None,) * (2 * groups))]
    while stack:
        pc, i, slots = stack.pop()
        while True:
            budget[0] -= 1
            if budget[0] < 0:
                raise Tangled()
            ins = prog[pc]
            op = ins[0]
            if op == SPLIT:
                stack.append((ins[2], i, slots))
                pc = ins[1]
                continue
            if op == JUMP:
                pc = ins[1]
                continue
            if op == SAVE:
                slot = ins[1]
                slots = slots[:slot] + (i,) + slots[slot + 1:]
                pc += 1
                continue
            if op == MATCH:
                return i, slots
            if op == START:
                if i != 0:
                    break
            elif op == END:
                if i != size:
                    break
            elif op == BOUNDARY:
                before = i > 0 and _is_word(line[i - 1])
                after = i < size and _is_word(line[i])
                if before == after:
                    break
            else:
                if i >= size:
                    break
                ch = line[i]
                if op == CHAR:
                    if ch != ins[1]:
                        break
                elif op == CAT:
                    if not _is_cat(ch, ins[1]):
                        break
                elif op == CLASS:
                    _op, negated, singles, ranges, cats = ins
                    hit = ch in singles or any(a <= ch <= b for a, b in ranges) or any(_is_cat(ch, c) for c in cats)
                    if hit == negated:
                        break
                i += 1
            pc += 1
    return None


def compile(text):
    return Pattern(text)
