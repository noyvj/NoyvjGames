"""Pattern Match -- is a tape cleared? A pure function of the pattern and the tape.

A tape is cleared when every keep line is caught, no drop line is, and (on Pull It Out tapes) the bracket groups hold the asked-for values, in order. The
same must be true of the tape's hidden lines, which are more lines of the same kind, so typing the visible lines out one by one does not work."""

import matcher

TAPE_BUDGET = 150000


def _order(text):
    """A fixed shuffle, so keep and drop lines are mixed the same way every time without any randomness."""
    value = 2166136261
    for ch in text:
        value = ((value ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return value


def lines_of(tape, hidden=False):
    """[(text, keep, wanted values)] for the visible (or hidden) half of a tape, in display order."""
    prefix = "hidden_" if hidden else ""
    out = []
    for item in tape[prefix + "keep"]:
        if isinstance(item, str):
            out.append((item, True, ()))
        else:
            out.append((item[0], True, tuple(item[1:])))
    out += [(text, False, ()) for text in tape[prefix + "drop"]]
    return sorted(out, key=lambda row: _order(row[0]))


def check_lines(pattern, rows, labels, budget):
    """One result per line. `budget` is a one-item list of steps left for the whole tape."""
    out = []
    for text, keep, want in rows:
        mine = [min(matcher.LINE_BUDGET, max(0, budget[0]))]
        before = mine[0]
        found = pattern.search(text, mine)
        budget[0] -= before - max(0, mine[0])
        row = {"text": text, "keep": keep, "caught": found is not None, "span": None, "values": None, "want": list(want) if labels and keep else None}
        if found is not None:
            row["span"] = [found[0], found[1]]
            if labels:
                row["values"] = [found[2][i] if i < len(found[2]) else None for i in range(len(labels))]
        if keep:
            row["ok"] = row["caught"] and (not labels or row["values"] == list(want))
        else:
            row["ok"] = not row["caught"]
        out.append(row)
    return out


def _counts(rows):
    return {"missed": sum(1 for r in rows if r["keep"] and not r["caught"]),
            "static": sum(1 for r in rows if not r["keep"] and r["caught"]),
            "wrong_pull": sum(1 for r in rows if r["keep"] and r["caught"] and not r["ok"])}


def judge(text, tape):
    """Everything the page needs to know about one pattern on one tape."""
    labels = tape.get("labels") or []
    idle = [{"text": t, "keep": k, "caught": False, "span": None, "values": None, "want": list(w) if labels and k else None, "ok": None}
            for t, k, w in lines_of(tape)]
    out = {"status": "empty", "error": "", "lines": idle, "cleared": False, "counts": None, "hidden": None, "tools": [], "groups": 0}
    if not text:
        return out
    try:
        pattern = matcher.compile(text)
        budget = [TAPE_BUDGET]
        lines = check_lines(pattern, lines_of(tape), labels, budget)
        hidden = check_lines(pattern, lines_of(tape, True), labels, budget) if all(r["ok"] for r in lines) else None
    except matcher.PatternError as error:
        out.update(status="error", error=str(error))
        return out
    except matcher.Tangled:
        out.update(status="tangled", error=matcher.TANGLED)
        return out
    out.update(status="ok", lines=lines, counts=_counts(lines), tools=sorted(pattern.tools), groups=pattern.groups)
    if hidden is not None:
        bad = [r for r in hidden if not r["ok"]]
        example = None
        if bad:
            row = bad[0]
            example = {"text": row["text"], "keep": row["keep"], "caught": row["caught"]}
        out["hidden"] = dict(_counts(hidden), total=len(hidden), bad=len(bad), example=example)
        out["cleared"] = not bad
    return out


def clears(text, tape):
    return judge(text, tape)["cleared"]
