"""Repair the Ship's Code: the shape of a level, and how a one-line repair is written.

A level stores the broken code and only the lines that fix it (`edits`: line number -> new text, which may be several lines, or None to remove the line), so
the answer shown by the hint and the reference fix can never disagree. `tests` are (arguments, expected) pairs; the first SHOWN are on screen, the rest are the
hidden extra cases."""

SHOWN = 5


def apply_edits(code, edits):
    lines = code.split("\n")
    out = []
    for number, line in enumerate(lines, 1):
        if number in edits:
            if edits[number] is not None:
                out.extend(edits[number].split("\n"))
        else:
            out.append(line)
    return "\n".join(out)


def level(lid, bug, title, system, func, code, edits, tests, note, hint, wrong, choices=None, uses=()):
    """choices: {lines in the broken code: [other ways to write them]} offered in tap mode where swapping one word is not enough."""
    return {"id": lid, "bug": bug, "title": title, "system": system, "func": func, "code": code, "edits": edits, "fix": apply_edits(code, edits),
            "tests": [(list(a), e) for a, e in tests], "note": note, "hint": hint, "wrong": wrong, "choices": dict(choices or {}), "uses": tuple(uses)}
