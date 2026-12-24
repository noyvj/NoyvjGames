"""Repair the Ship's Code: tap mode for small screens. The code is shown as words; tapping one offers a short list of things to put there instead, and
a few lines also offer other ways to write the whole line. The page only draws this: what is offered and what a choice does is decided here."""

import io
import keyword
import tokenize

GROUPS = (
    ("+", "-", "*", "/", "//", "%", "**"),
    ("<", "<=", ">", ">=", "==", "!="),
    ("=", "+=", "-=", "*="),
    ("and", "or"),
    ("True", "False"),
)
FUNCTION_GROUPS = (("min", "max"), ("len", "sum"), ("round", "int"))
METHOD_GROUPS = (("upper", "lower"), ("strip", "split"), ("append", "extend"), ("keys", "values", "items"), ("startswith", "endswith"))
NUMBERS = (0, 1, 2, 3, 10, 12, 24, 60, 100)
REMOVE = ""                  # the choice that takes a "not" away


def _read(code):
    try:
        return [t for t in tokenize.generate_tokens(io.StringIO(code).readline)
                if t.type in (tokenize.NAME, tokenize.NUMBER, tokenize.STRING, tokenize.OP) and t.start[0] == t.end[0]]
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return []


def _variables(toks):
    """Names used as values or written to: parameters, locals and the like."""
    out = []
    for i, t in enumerate(toks):
        if t.type != tokenize.NAME or keyword.iskeyword(t.string):
            continue
        before = toks[i - 1].string if i else ""
        after = toks[i + 1].string if i + 1 < len(toks) else ""
        if before in (".", "def") or after == "(" or t.string in ("math",):
            continue
        if t.string not in out:
            out.append(t.string)
    return out


def options_for(toks, i, strings):
    """What can go in place of token i, or [] when it cannot be tapped."""
    tok = toks[i]
    text = tok.string
    before = toks[i - 1].string if i else ""
    after = toks[i + 1].string if i + 1 < len(toks) else ""
    if tok.line.lstrip().startswith(("def ", "import ", "from ")):
        return []
    for group in GROUPS:
        if text in group:
            return [o for o in group if o != text]
    if text == "not":
        return [REMOVE]
    if tok.type == tokenize.NUMBER and text.isdigit():
        n = int(text)
        pool = sorted(set(NUMBERS) | {n + 1, max(n - 1, 0)})
        return [str(v) for v in pool if v != n]
    if tok.type == tokenize.STRING:
        return [s for s in strings if s != text]
    if tok.type != tokenize.NAME or keyword.iskeyword(text):
        return []
    if before == ".":
        for group in METHOD_GROUPS:
            if text in group:
                return [o for o in group if o != text]
        return []
    if after == "(":
        for group in FUNCTION_GROUPS:
            if text in group:
                return [o for o in group if o != text]
        return []
    names = _variables(toks)
    return [n for n in names if n != text] if text in names else []


def strings_of(code, extra=""):
    out = ['""', '" "']
    for t in _read(code) + _read(extra):
        if t.type == tokenize.STRING and t.string not in out:
            out.append(t.string)
    return sorted(out)


def tappable(code, helpers=""):
    """[(token, options)] for every token that can be swapped, in reading order."""
    toks = _read(code)
    strings = strings_of(code, helpers)
    out = []
    for i, tok in enumerate(toks):
        choices = options_for(toks, i, strings)
        if choices:
            out.append((tok, choices))
    return out


def swap(code, index, option, helpers=""):
    """The code with tappable token number `index` replaced by `option`, or None when that is not on offer."""
    found = tappable(code, helpers)
    if not 0 <= index < len(found) or option not in found[index][1]:
        return None
    tok = found[index][0]
    lines = code.split("\n")
    row, start, end = tok.start[0] - 1, tok.start[1], tok.end[1]
    line = lines[row]
    if option == REMOVE:
        while end < len(line) and line[end] == " ":
            end += 1
    lines[row] = line[:start] + option + line[end:]
    return "\n".join(lines)


def blocks(code, choices):
    """Where a level's other-line choices apply in the current code: {key number, first line, line count, options}."""
    lines = code.split("\n")
    out = []
    for number, (key, alts) in enumerate(choices.items()):
        variants = [key] + [a for a in alts if a != key]
        for text in sorted(variants, key=lambda v: -len(v.split("\n"))):          # the longest form that matches wins
            part = text.split("\n")
            at = next((i for i in range(len(lines) - len(part) + 1) if lines[i:i + len(part)] == part), None)
            if at is not None:
                out.append({"key": number, "line": at + 1, "count": len(part), "options": sorted(v for v in variants if v != text)})
                break
    return out


def choose_block(code, choices, number, option):
    """The code with that block rewritten, or None when that is not on offer."""
    for block in blocks(code, choices):
        if block["key"] == number and option in block["options"]:
            lines = code.split("\n")
            start = block["line"] - 1
            lines[start:start + block["count"]] = option.split("\n")
            return "\n".join(lines)
    return None


def segments(code, helpers=""):
    """The code line by line as pieces: {"t": text} or {"t": text, "i": token number, "options": [...]}."""
    by_row = {}
    for index, (tok, choices) in enumerate(tappable(code, helpers)):
        by_row.setdefault(tok.start[0], []).append((tok.start[1], tok.end[1], index, choices))
    out = []
    for row, line in enumerate(code.split("\n"), 1):
        parts = []
        at = 0
        for start, end, index, choices in by_row.get(row, []):
            if start > at:
                parts.append({"t": line[at:start]})
            parts.append({"t": line[start:end], "i": index, "options": choices})
            at = end
        if at < len(line):
            parts.append({"t": line[at:]})
        out.append(parts)
    return out
