"""Query the Archive -- a small reader for the text of a query: words, quoted text and marks, with comments left out. It only reads text; nothing here
runs anything. Used by the guard (is this a question at all?), the Clause Drawer (which words did you use?) and the tidy-query length."""

WORD = "word"      # a bare word or number
STRING = "string"  # 'text in single quotes'
NAME = "name"      # "a quoted name", [a name] or `a name`
MARK = "mark"      # ( ) , ; = < > and the rest


class Unfinished(ValueError):
    """A quote or a /* comment that never closes. `what` says which."""

    def __init__(self, what):
        ValueError.__init__(self, what)
        self.what = what


def tokens(text):
    """-> [(kind, text), ...] in order; raises Unfinished."""
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c.isspace():
            i += 1
        elif text.startswith("--", i):
            end = text.find("\n", i)
            i = n if end < 0 else end + 1
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                raise Unfinished("comment")
            i = end + 2
        elif c in "'\"`[":
            close = "]" if c == "[" else c
            j = i + 1
            while True:
                j = text.find(close, j)
                if j < 0:
                    raise Unfinished("quote")
                if close != "]" and text.startswith(close * 2, j):
                    j += 2
                    continue
                break
            out.append((STRING if c == "'" else NAME, text[i:j + 1]))
            i = j + 1
        elif c.isalnum() or c == "_":
            j = i + 1
            while j < n and (text[j].isalnum() or text[j] in "_."):
                j += 1
            word = text[i:j]
            if word[0].isdigit():
                out.append((WORD, word))
            else:
                parts = word.split(".")
                for k, part in enumerate(parts):
                    if k:
                        out.append((MARK, "."))
                    if part:
                        out.append((WORD, part))
            i = j
        else:
            two = text[i:i + 2]
            if two in ("<=", ">=", "<>", "!=", "==", "||", "<<", ">>"):
                out.append((MARK, two))
                i += 2
            else:
                out.append((MARK, c))
                i += 1
    return out


def words(token_list):
    """The bare words in capitals, in order (quoted text and marks are left out)."""
    return [t.upper() for kind, t in token_list if kind == WORD]


def length(text):
    """How long a query is for the tidy count: its tokens, with a closing semicolon left out. 0 when it cannot be read."""
    try:
        found = tokens(text)
    except Unfinished:
        return 0
    while found and found[-1][1] == ";":
        found.pop()
    return len(found)
