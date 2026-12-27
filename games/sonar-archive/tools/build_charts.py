"""Writes charts.py: the 36 campaign charts, each laid out and given instruments by maker.py from a fixed seed. Run after changing maker.py,
logic.py or a zone's species, then run the tests. The charts are kept as data so a change to the maker never moves a saved chart by surprise.

    python3 games/sonar-archive/tools/build_charts.py
"""

import sys
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GAME))
sys.path.append(str(GAME.parent.parent / "shared"))

import maker                                                    # noqa: E402
import seed                                                     # noqa: E402
import species                                                  # noqa: E402

# Which of a zone's six species (by position) each of its six charts holds. Every species is met at least twice.
MIXES = {
    2: ((0, 1), (2, 3), (4, 5), (1, 4), (0, 3), (2, 5)),
    3: ((0, 1, 2), (3, 4, 5), (0, 2, 4), (1, 3, 5), (0, 3, 4), (1, 2, 5)),
    4: ((0, 1, 2, 4), (1, 3, 4, 5), (0, 2, 3, 5), (0, 1, 4, 5), (1, 2, 3, 4), (0, 2, 3, 5)),
}
PER_CHART = {1: 2, 2: 3, 3: 3, 4: 3, 5: 3, 6: 4}
TITLES = (
    ("Below the harbour steps", "Sandbar shadow", "The crab pots", "Slack tide", "Old mooring", "Edge of the shelf"),
    ("Under the weed", "Green curtain", "The snagged line", "Holdfast field", "Narrow channel", "Where the bell was"),
    ("First drop", "Cold layer", "The ledge", "Falling snow", "Grey terraces", "Last of the light"),
    ("Black water", "The long furrow", "Silence at four", "Cable's end", "Unlit hollow", "Midnight watch"),
    ("The wide mud", "Manganese field", "Nothing for miles", "The soft crater", "Deep count", "Plain of small stones"),
    ("Trench lip", "The north wall", "Overhang", "Hadal gate", "The narrow floor", "The bottom of the chart"),
)


def chart(zone, index):
    mine = [s for s in species.SPECIES if s["zone"] == zone]
    chosen = [mine[i] for i in MIXES[PER_CHART[zone]][index]]
    n = species.ZONES[zone - 1]["size"]
    cid = "c%d-%d" % (zone, index + 1)
    rng = seed.Rng("SONARARCHIVE-" + cid)
    masks, instruments = maker.make(rng, n, [s["shape"] for s in chosen], maker.KINDS_BY_ZONE[zone])
    return cid, TITLES[zone - 1][index], n, [(s["id"], m) for s, m in zip(chosen, masks)], instruments


def main():
    lines = ['"""Sonar Archive -- the 36 campaign charts. Written by tools/build_charts.py: do not edit by hand."""', "",
             "# (id, title, size, ((species id, squares covered),), (instruments,))", "CHARTS = ("]
    for zone in range(1, 7):
        for index in range(6):
            cid, title, n, contacts, instruments = chart(zone, index)
            print(cid, len(instruments), "".join(i[0] for i in instruments), flush=True)
            lines.append('    ("%s", "%s", %d,' % (cid, title, n))
            lines.append("     (%s)," % "".join('("%s", 0x%x), ' % c for c in contacts).rstrip())
            lines.append("     (%s))," % "".join('("%s", %d), ' % i for i in instruments).rstrip())
    lines.append(")")
    (GAME / "charts.py").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
