"""Dev tool: evaluate every legal build for every challenge and report passes, par, the Broken build and any rule broken.

    /usr/bin/python3 games/loadout-lab/tools/enumerate.py [challenge id ...]

`passes`, `par` and `broken` in the data must match what this prints (tests/test_challenges.py checks them)."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import calc  # noqa: E402
import challenges  # noqa: E402
import parts  # noqa: E402
import proofs  # noqa: E402


def main(ids):
    for cid in ids or challenges.ORDER:
        data = challenges.BY_ID[cid]
        passes = calc.passing(data["rig"], data["req"])
        top, leaders = calc.best(data["rig"], data["head"])
        rows = calc.table(data["rig"])
        wrong = proofs.problems(challenges.CHAPTER_OF[cid] + 1, data["rig"], data["head"], data["req"], passes)
        print("%s %-18s passes %2d  par %2d  %s: best pass %d, Broken %d (%s)%s" % (
            cid, data["name"], len(passes), min(rows[c]["mass"] for c in passes), data["head"], max(rows[c][data["head"]] for c in passes), top,
            parts.build_name(leaders[0]), "  PROBLEMS: " + "; ".join(wrong) if wrong else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
