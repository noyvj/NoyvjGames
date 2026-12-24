"""Pattern Match -- the six chapters and their 36 tapes, in one list. Each chapter lives in its own tapes_N.py."""

import tapes_1
import tapes_2
import tapes_3
import tapes_4
import tapes_5
import tapes_6

CHAPTERS = (
    {"name": "Letters", "intro": "Plain characters catch themselves. A backslash before a mark such as . means the mark itself.",
     "tapes": tapes_1.TAPES},
    {"name": "Any Of", "intro": "A dot is any one character. [abc] is one of those, [a-z] a run of them, [^x] anything but x.", "tapes": tapes_2.TAPES},
    {"name": "How Many", "intro": "? is once or not at all, + once or more, * any number of times, {3} or {2,4} a count.", "tapes": tapes_3.TAPES},
    {"name": "Edges", "intro": "^ is the start of the line, $ the end, \\b the edge of a word.", "tapes": tapes_4.TAPES},
    {"name": "Either Or", "intro": "A | means either side. ( ) brackets hold a piece together.", "tapes": tapes_5.TAPES},
    {"name": "Pull It Out", "intro": "What ( ) brackets catch is kept: group 1, group 2 and so on, from the left.", "tapes": tapes_6.TAPES},
)

ALL = []
for _number, _chapter in enumerate(CHAPTERS):
    for _index, _tape in enumerate(_chapter["tapes"]):
        _tape["chapter"] = _number
        _tape["number"] = _index + 1
        _tape.setdefault("labels", [])
        ALL.append(_tape)

BY_ID = {tape["id"]: tape for tape in ALL}
ORDER = [tape["id"] for tape in ALL]
TOTAL = len(ALL)


def short_of(tape):
    """The shortest pattern known to clear the tape: its "short" entry when the plain reference can be golfed further (tools/shortest.py finds these)."""
    return tape.get("short") or tape["ref"]


def par(tape):
    return len(short_of(tape))
